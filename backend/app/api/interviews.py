import os
import uuid
import asyncio
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from typing import List, Dict, Any, Optional
import json

from app.database import get_db
from app.models import (
    Interview, Candidate, RecruiterProfile, User, Organization,
    TranscriptSegment, Question, Answer, CheatingFlag, CommunicationScore, Report, InterviewStatus
)
from app.schemas.schemas import InterviewResponse, InterviewCreate, CandidateResponse
from app.core.security import get_current_user
from app.services.s3_storage import storage_service
from app.services.resume_analyzer import resume_analyzer
from app.services.transcription import transcription_service
from app.services.speaker_id import speaker_id_engine
from app.services.behavior_analyzer import behavior_analyzer
from app.services.evaluation import evaluation_engine
from app.services.pdf_generator import pdf_generator
from app.services.email import email_service
from app.config import settings

logger = logging.getLogger("InterviewsRouter")
router = APIRouter()

# --- WebSocket Connection Manager ---
class ConnectionManager:
    def __init__(self):
        # Maps interview_id -> list of recruiter WebSockets
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, interview_id: str, websocket: WebSocket):
        await websocket.accept()
        if interview_id not in self.active_connections:
            self.active_connections[interview_id] = []
        self.active_connections[interview_id].append(websocket)
        logger.info(f"Recruiter connected to WebSocket for interview: {interview_id}")

    def disconnect(self, interview_id: str, websocket: WebSocket):
        if interview_id in self.active_connections:
            self.active_connections[interview_id].remove(websocket)
            if not self.active_connections[interview_id]:
                del self.active_connections[interview_id]
        logger.info(f"Recruiter disconnected from WebSocket for interview: {interview_id}")

    async def broadcast_to_interview(self, interview_id: str, message: Dict[str, Any]):
        if interview_id in self.active_connections:
            # Send to all connected dashboards for this interview
            for connection in self.active_connections[interview_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.warning(f"Error sending message to WS connection: {e}")

ws_manager = ConnectionManager()

# --- REST Endpoints ---

@router.get("", response_model=List[InterviewResponse])
async def list_interviews(
    db: AsyncSession = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    org_id = current_user.get("organizationId")
    if not org_id:
        return []
    
    # Query interviews in organization
    result = await db.execute(
        select(Interview).where(Interview.organizationId == org_id).order_by(Interview.scheduledAt.desc())
    )
    interviews = result.scalars().all()
    
    # Fetch candidate details
    for interview in interviews:
        cand_result = await db.execute(select(Candidate).where(Candidate.id == interview.candidateId))
        interview.candidate = cand_result.scalar_one_or_none()
        
    return interviews

@router.get("/{interview_id}", response_model=InterviewResponse)
async def get_interview(
    interview_id: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Interview).where(Interview.id == interview_id))
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
        
    cand_result = await db.execute(select(Candidate).where(Candidate.id == interview.candidateId))
    interview.candidate = cand_result.scalar_one_or_none()
    return interview

@router.post("", response_model=InterviewResponse)
async def create_interview(
    candidateName: str = Form(...),
    candidateEmail: str = Form(...),
    candidatePhone: Optional[str] = Form(None),
    roleApplied: str = Form(...),
    requiredSkills: str = Form(...), # comma-separated string
    meetLink: str = Form(...),
    scheduledAt: str = Form(...), # ISO string
    resume: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    org_id = current_user.get("organizationId")
    if not org_id:
        raise HTTPException(status_code=400, detail="User does not belong to any organization")
        
    # Find recruiter profile
    rec_result = await db.execute(select(RecruiterProfile).where(RecruiterProfile.userId == current_user["id"]))
    recruiter = rec_result.scalar_one_or_none()
    if not recruiter:
        # Create a default profile
        recruiter = RecruiterProfile(
            id=str(uuid.uuid4()),
            userId=current_user["id"],
            title="Recruiter",
            department="HR"
        )
        db.add(recruiter)
        await db.flush()

    # Save Uploaded Resume File
    resume_filename = f"resumes/{uuid.uuid4()}_{resume.filename}"
    local_resume_path = storage_service.get_local_path(resume_filename)
    
    with open(local_resume_path, "wb") as f:
        f.write(await resume.read())
        
    resume_url = storage_service.upload_file(local_resume_path, resume_filename)
    
    # Extract resume text
    extracted_text = resume_analyzer.extract_text_from_pdf(local_resume_path)
    parsed_resume = await resume_analyzer.parse_resume(extracted_text)
    
    # Create Candidate
    candidate = Candidate(
        id=str(uuid.uuid4()),
        name=candidateName,
        email=candidateEmail,
        phone=candidatePhone,
        resumeUrl=resume_url,
        resumeText=extracted_text,
        skills=parsed_resume.get("skills", []),
        experience=parsed_resume.get("experience", []),
        projects=parsed_resume.get("projects", [])
    )
    db.add(candidate)
    await db.flush()

    skills_list = [s.strip() for s in requiredSkills.split(",") if s.strip()]

    # Create Interview
    interview = Interview(
        id=str(uuid.uuid4()),
        organizationId=org_id,
        recruiterId=recruiter.id,
        candidateId=candidate.id,
        roleApplied=roleApplied,
        requiredSkills=skills_list,
        meetLink=meetLink,
        scheduledAt=datetime.fromisoformat(scheduledAt.replace("Z", "+00:00")),
        status=InterviewStatus.SCHEDULED,
        candidateConfidence=0.0,
        interviewerConfidence=0.0,
        overallScore=0.0
    )
    db.add(interview)
    await db.commit()
    await db.refresh(interview)
    
    interview.candidate = candidate

    # Send confirmation email
    email_service.send_interview_scheduled(
        candidateName,
        candidateEmail,
        roleApplied,
        scheduledAt,
        meetLink
    )
    
    # Spawn Bot trigger
    asyncio.create_task(trigger_bot_at_scheduled_time(interview.id, meetLink))
    
    return interview

@router.post("/{interview_id}/status")
async def update_interview_status(
    interview_id: str,
    payload: Dict[str, str],
    db: AsyncSession = Depends(get_db)
):
    new_status = payload.get("status")
    if new_status not in InterviewStatus.__members__:
        raise HTTPException(status_code=400, detail="Invalid status")
        
    result = await db.execute(select(Interview).where(Interview.id == interview_id))
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
        
    interview.status = new_status
    if new_status == "RECORDING":
        interview.startedAt = datetime.utcnow()
    elif new_status in ["COMPLETED", "FAILED"]:
        interview.endedAt = datetime.utcnow()
        if interview.startedAt:
            interview.durationSeconds = int((interview.endedAt - interview.startedAt).total_seconds())

    await db.commit()
    
    # Notify dashboard of status change
    await ws_manager.broadcast_to_interview(interview_id, {
        "event": "status_changed",
        "status": new_status,
        "timeElapsedSeconds": interview.timeElapsedSeconds
    })
    
    return {"status": "updated"}

@router.post("/{interview_id}/override")
async def override_speaker_identification(
    interview_id: str,
    payload: Dict[str, str], # {"candidate_tag": "SPEAKER_00", "interviewer_tag": "SPEAKER_01"}
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Interview).where(Interview.id == interview_id))
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
        
    cand_tag = payload.get("candidate_tag")
    int_tag = payload.get("interviewer_tag")
    
    if cand_tag and int_tag:
        # Update all segments with the overridden mapping
        await db.execute(
            update(TranscriptSegment)
            .where(TranscriptSegment.interviewId == interview_id)
            .where(TranscriptSegment.speakerTag == cand_tag)
            .values(speakerRole="CANDIDATE")
        )
        await db.execute(
            update(TranscriptSegment)
            .where(TranscriptSegment.interviewId == interview_id)
            .where(TranscriptSegment.speakerTag == int_tag)
            .values(speakerRole="INTERVIEWER")
        )
        
        interview.recruiterOverride = True
        interview.candidateConfidence = 100.0
        interview.interviewerConfidence = 100.0
        await db.commit()
        
        # Broadcast update
        await ws_manager.broadcast_to_interview(interview_id, {
            "event": "override_completed",
            "candidateConfidence": 100.0,
            "interviewerConfidence": 100.0
        })
        
    return {"status": "success"}

@router.get("/{interview_id}/questions")
async def get_interview_questions(interview_id: str, db: AsyncSession = Depends(get_db)):
    q_res = await db.execute(select(Question).where(Question.interviewId == interview_id))
    questions = q_res.scalars().all()
    q_list = []
    for q in questions:
        a_res = await db.execute(select(Answer).where(Answer.questionId == q.id))
        ans = a_res.scalar_one_or_none()
        q_list.append({
            "id": q.id,
            "text": q.text,
            "type": q.type,
            "difficulty": q.difficulty,
            "startTime": q.startTime,
            "endTime": q.endTime,
            "answer": ans
        })
    return q_list

@router.get("/{interview_id}/report")
async def get_interview_report(interview_id: str, db: AsyncSession = Depends(get_db)):
    r_res = await db.execute(select(Report).where(Report.interviewId == interview_id))
    report = r_res.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report

@router.get("/{interview_id}/communication")
async def get_interview_communication(interview_id: str, db: AsyncSession = Depends(get_db)):
    c_res = await db.execute(select(CommunicationScore).where(CommunicationScore.interviewId == interview_id))
    comm = c_res.scalar_one_or_none()
    if not comm:
        raise HTTPException(status_code=404, detail="Communication score not found")
    return comm

# --- WebSocket: Meeting Bot streams audio chunks here ---
@router.websocket("/{interview_id}/stream-ws")
async def receive_audio_stream(websocket: WebSocket, interview_id: str):
    await websocket.accept()
    logger.info(f"Bot connected to audio streaming WebSocket for interview: {interview_id}")
    
    # Setup folders to hold raw audio recording
    rec_filename = f"recordings/{interview_id}.webm"
    local_rec_path = storage_service.get_local_path(rec_filename)
    
    out_file = open(local_rec_path, "wb")
    
    # Store audio segments counter to simulate incremental dialogues
    chunk_index = 0
    
    try:
        db_generator = get_db()
        db = await anext(db_generator)
        
        # Load interview & candidate details
        result = await db.execute(select(Interview).where(Interview.id == interview_id))
        interview = result.scalar_one_or_none()
        if not interview:
            await websocket.close()
            return
            
        cand_result = await db.execute(select(Candidate).where(Candidate.id == interview.candidateId))
        candidate = cand_result.scalar_one_or_none()
        
        while True:
            # Receive binary chunk from Playwright MediaRecorder
            data = await websocket.receive_bytes()
            out_file.write(data)
            out_file.flush()
            
            # Increment time elapsed
            interview.timeElapsedSeconds += 2
            
            # --- Live Simulation Logic (if in mock run) ---
            # Every 10 seconds (5 chunks), transcribe a segment
            if chunk_index % 5 == 0:
                speaker_role, text = transcription_service.get_simulated_segment(
                    interview.roleApplied, candidate.name, chunk_index // 5
                )
                
                start_time = float(chunk_index * 2)
                end_time = start_time + 8.0
                speaker_tag = "SPEAKER_00" if speaker_role == "CANDIDATE" else "SPEAKER_01"
                
                # Save Transcript segment
                seg = TranscriptSegment(
                    id=str(uuid.uuid4()),
                    interviewId=interview_id,
                    startTime=start_time,
                    endTime=end_time,
                    speakerTag=speaker_tag,
                    speakerRole=speaker_role,
                    text=text
                )
                db.add(seg)
                await db.flush()
                
                # Query all segments so far for Speaker ID and evaluations
                segs_result = await db.execute(select(TranscriptSegment).where(TranscriptSegment.interviewId == interview_id))
                all_segs = segs_result.scalars().all()
                all_segs_dicts = [
                    {"startTime": s.startTime, "endTime": s.endTime, "speakerTag": s.speakerTag, "speakerRole": s.speakerRole, "text": s.text}
                    for s in all_segs
                ]
                
                # Update Speaker confidence scoring
                speaker_id_res = speaker_id_engine.calculate_confidence(
                    candidate.name, candidate.email, candidate.skills, all_segs_dicts
                )
                
                if not interview.recruiterOverride:
                    interview.candidateConfidence = speaker_id_res["scores"].get(speaker_id_res["candidate_tag"], {}).get("candidate", 50.0)
                    interview.interviewerConfidence = speaker_id_res["scores"].get(speaker_id_res["interviewer_tag"], {}).get("interviewer", 50.0)
                
                # Check for cheating warning flags in Candidate response
                cheating_warnings = behavior_analyzer.analyze_cheating(
                    {"text": text, "startTime": start_time, "endTime": end_time, "speakerRole": speaker_role},
                    all_segs_dicts[:-1]
                )
                
                for flag_data in cheating_warnings:
                    cf = CheatingFlag(
                        id=str(uuid.uuid4()),
                        interviewId=interview_id,
                        type=flag_data["type"],
                        description=flag_data["description"],
                        timestamp=flag_data["timestamp"],
                        confidence=flag_data["confidence"]
                    )
                    db.add(cf)
                
                # Run evaluations if candidate just answered a question
                if speaker_role == "CANDIDATE":
                    # Simple rule: last interviewer text is the question
                    last_int = next((s for s in reversed(all_segs_dicts) if s["speakerRole"] == "INTERVIEWER"), None)
                    if last_int:
                        # Extract Question
                        q_id = str(uuid.uuid4())
                        question = Question(
                            id=q_id,
                            interviewId=interview_id,
                            text=last_int["text"],
                            type="TECHNICAL" if chunk_index > 0 else "HR",
                            difficulty="MEDIUM",
                            startTime=last_int["startTime"],
                            endTime=last_int["endTime"]
                        )
                        db.add(question)
                        await db.flush()
                        
                        # Evaluate Answer
                        eval_res = await evaluation_engine.evaluate_answer(
                            last_int["text"], text, interview.roleApplied, interview.requiredSkills
                        )
                        
                        ans = Answer(
                            id=str(uuid.uuid4()),
                            questionId=q_id,
                            text=text,
                            startTime=start_time,
                            endTime=end_time,
                            technicalAccuracy=eval_res["technicalAccuracy"],
                            depthOfKnowledge=eval_res["depthOfKnowledge"],
                            communication=eval_res["communication"],
                            confidence=eval_res["confidence"],
                            problemSolving=eval_res["problemSolving"],
                            clarity=eval_res["clarity"],
                            relevance=eval_res["relevance"],
                            practicalExp=eval_res["practicalExp"],
                            industryReadiness=eval_res["industryReadiness"],
                            overallScore=eval_res["overallScore"],
                            strengths=eval_res["strengths"],
                            weaknesses=eval_res["weaknesses"],
                            missedPoints=eval_res["missedPoints"],
                            improvement=eval_res["improvement"]
                        )
                        db.add(ans)
                        
                        # Update overall score
                        interview.overallScore = eval_res["overallScore"]
                
                await db.commit()
                
                # Broadcast live changes to recruiter dashboard
                # Fetch all questions/answers and cheating flags to send complete payload
                q_res = await db.execute(select(Question).where(Question.interviewId == interview_id))
                questions = q_res.scalars().all()
                
                q_list = []
                for q in questions:
                    a_res = await db.execute(select(Answer).where(Answer.questionId == q.id))
                    ans_obj = a_res.scalar_one_or_none()
                    q_list.append({
                        "id": q.id,
                        "text": q.text,
                        "type": q.type,
                        "difficulty": q.difficulty,
                        "startTime": q.startTime,
                        "endTime": q.endTime,
                        "answer": {
                            "text": ans_obj.text,
                            "overallScore": ans_obj.overallScore
                        } if ans_obj else None
                    })
                    
                flags_res = await db.execute(select(CheatingFlag).where(CheatingFlag.interviewId == interview_id))
                flags = flags_res.scalars().all()
                
                await ws_manager.broadcast_to_interview(interview_id, {
                    "event": "update",
                    "timeElapsedSeconds": interview.timeElapsedSeconds,
                    "candidateConfidence": interview.candidateConfidence,
                    "interviewerConfidence": interview.interviewerConfidence,
                    "overallScore": interview.overallScore,
                    "segment": {
                        "startTime": start_time,
                        "endTime": end_time,
                        "speakerRole": speaker_role,
                        "text": text
                    },
                    "questions": q_list,
                    "cheatingFlags": [
                        {"type": f.type, "description": f.description, "timestamp": f.timestamp} for f in flags
                    ]
                })
                
            chunk_index += 1
            
    except WebSocketDisconnect:
        logger.info(f"Bot disconnected from WebSocket stream for interview: {interview_id}")
    except Exception as e:
        logger.error(f"Error in WebRTC stream socket: {e}")
    finally:
        out_file.close()
        # Trigger Final PDF processing, clean up
        asyncio.create_task(finalize_interview(interview_id))

# --- WebSocket: Recruiter dashboard joins here for live updates ---
@router.websocket("/{interview_id}/live-ws")
async def live_dashboard_socket(websocket: WebSocket, interview_id: str):
    await ws_manager.connect(interview_id, websocket)
    try:
        while True:
            # Just keep connection open. Recruiter dashboard only receives broadcasts
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(interview_id, websocket)


# --- Helper Background Methods ---

async def trigger_bot_at_scheduled_time(interview_id: str, meet_link: str):
    """
    Subprocess launcher to spin up Playwright Meeting Bot.
    """
    # Simple delay or immediate launch for local testing
    # In production, this would look at scheduledAt and trigger a Celery task or cron.
    # We trigger the playwright script in the background immediately for direct trial!
    logger.info(f"Triggering Meeting Bot for {interview_id} immediately for test simulation.")
    
    bot_path = os.path.join(os.path.dirname(__file__), "..", "bot", "meeting_bot.py")
    cmd = f"python {bot_path} {meet_link} {interview_id} {settings.BACKEND_URL}"
    
    try:
        process = await asyncio.create_subprocess_shell(
            cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        if process.returncode != 0:
            logger.error(f"Playwright Bot execution failed: {stderr.decode()}")
    except Exception as e:
        logger.error(f"Failed to spawn Playwright process: {e}")

async def finalize_interview(interview_id: str):
    """
    Generates PDF report, saves to S3, calculates final scores, emails reports.
    """
    logger.info(f"Finalizing interview {interview_id}")
    db_gen = get_db()
    db = await anext(db_gen)
    
    try:
        # Load interview
        result = await db.execute(select(Interview).where(Interview.id == interview_id))
        interview = result.scalar_one_or_none()
        if not interview or interview.status in ["COMPLETED", "FAILED"]:
            return
            
        cand_result = await db.execute(select(Candidate).where(Candidate.id == interview.candidateId))
        candidate = cand_result.scalar_one_or_none()
        
        # Mark processing
        interview.status = InterviewStatus.PROCESSING
        await db.commit()

        # Fetch transcripts & questions
        segs_res = await db.execute(select(TranscriptSegment).where(TranscriptSegment.interviewId == interview_id))
        segments = segs_res.scalars().all()
        seg_dicts = [{"startTime": s.startTime, "endTime": s.endTime, "speakerRole": s.speakerRole, "text": s.text} for s in segments]
        
        q_res = await db.execute(select(Question).where(Question.interviewId == interview_id))
        questions = q_res.scalars().all()
        
        qa_pairs = []
        answer_evals = []
        for q in questions:
            a_res = await db.execute(select(Answer).where(Answer.questionId == q.id))
            ans_obj = a_res.scalar_one_or_none()
            if ans_obj:
                qa_pairs.append({"text": q.text, "answer_text": ans_obj.text})
                answer_evals.append({
                    "overallScore": ans_obj.overallScore,
                    "technicalAccuracy": ans_obj.technicalAccuracy,
                    "depthOfKnowledge": ans_obj.depthOfKnowledge,
                    "communication": ans_obj.communication,
                    "confidence": ans_obj.confidence,
                    "problemSolving": ans_obj.problemSolving,
                    "clarity": ans_obj.clarity,
                    "relevance": ans_obj.relevance,
                    "practicalExp": ans_obj.practicalExp,
                    "industryReadiness": ans_obj.industryReadiness,
                    "strengths": ans_obj.strengths,
                    "weaknesses": ans_obj.weaknesses
                })

        # Calculate final recommendations
        rec_res = await evaluation_engine.generate_final_recommendation(interview.roleApplied, answer_evals)
        
        interview.overallScore = rec_res["overallScore"]
        interview.recommendation = rec_res["recommendation"]
        interview.recommendationReason = rec_res["reasoning"]
        
        # Analyze communication
        comm_data = behavior_analyzer.analyze_communication(
            [{"speakerRole": s.speakerRole, "text": s.text} for s in segments]
        )
        comm_score = CommunicationScore(
            id=str(uuid.uuid4()),
            interviewId=interview_id,
            confidence=comm_data["confidence"],
            speechQuality=comm_data["speechQuality"],
            fillersUsed=comm_data["fillersUsed"],
            clarity=comm_data["clarity"],
            professionalism=comm_data["professionalism"],
            grammar=comm_data["grammar"],
            overallCommScore=comm_data["overallCommScore"]
        )
        db.add(comm_score)
        
        # Compare Resume
        full_transcript_text = " ".join(s.text for s in segments if s.speakerRole == "CANDIDATE")
        parsed_resume = {
            "skills": candidate.skills,
            "experience": candidate.experience,
            "projects": candidate.projects
        }
        res_comp = await resume_analyzer.compare_resume_with_transcript(
            parsed_resume, full_transcript_text, interview.requiredSkills
        )

        # Upload recording to S3
        rec_filename = f"recordings/{interview_id}.webm"
        local_rec_path = storage_service.get_local_path(rec_filename)
        recording_url = storage_service.upload_file(local_rec_path, rec_filename)
        interview.recordingUrl = recording_url
        
        # Aggregate scores
        category_scores = {
            "Technical_Accuracy": sum(e.get("technicalAccuracy", 0.0) for e in answer_evals)/len(answer_evals) if answer_evals else 5.0,
            "Depth_Of_Knowledge": sum(e.get("depthOfKnowledge", 0.0) for e in answer_evals)/len(answer_evals) if answer_evals else 5.0,
            "Communication": comm_data["overallCommScore"],
            "Confidence": comm_data["confidence"],
            "Problem_Solving": sum(e.get("problemSolving", 0.0) for e in answer_evals)/len(answer_evals) if answer_evals else 5.0,
            "Clarity": comm_data["clarity"],
            "Relevance": sum(e.get("relevance", 0.0) for e in answer_evals)/len(answer_evals) if answer_evals else 5.0,
            "Practical_Experience": sum(e.get("practicalExp", 0.0) for e in answer_evals)/len(answer_evals) if answer_evals else 5.0,
            "Industry_Readiness": sum(e.get("industryReadiness", 0.0) for e in answer_evals)/len(answer_evals) if answer_evals else 5.0
        }
        
        # Strengths & Weaknesses aggregation
        all_strengths = []
        all_weaknesses = []
        for e in answer_evals:
            all_strengths.extend(e.get("strengths", []))
            all_weaknesses.extend(e.get("weaknesses", []))
            
        # Deduplicate
        all_strengths = list(set(all_strengths))[:5]
        all_weaknesses = list(set(all_weaknesses))[:5]

        # Generate PDF report
        pdf_filename = f"reports/{interview_id}.pdf"
        local_pdf_path = storage_service.get_local_path(pdf_filename)
        
        pdf_generator.create_report(
            filepath=local_pdf_path,
            candidate_name=candidate.name,
            candidate_email=candidate.email,
            role_applied=interview.roleApplied,
            required_skills=interview.requiredSkills,
            scheduled_at=interview.scheduledAt,
            scores=category_scores,
            recommendation=interview.recommendation,
            reasoning=interview.recommendationReason,
            strengths=all_strengths,
            weaknesses=all_weaknesses,
            qa_pairs=qa_pairs
        )
        
        pdf_url = storage_service.upload_file(local_pdf_path, pdf_filename)
        interview.reportUrl = pdf_url
        
        # Save Report details
        report_detail = Report(
            id=str(uuid.uuid4()),
            interviewId=interview_id,
            pdfUrl=pdf_url,
            resumeMatchScore=res_comp["resumeMatchScore"],
            skillMatchScore=res_comp["skillMatchScore"],
            missingSkills=res_comp["missingSkills"],
            redFlags=res_comp["redFlags"],
            consistencyScore=res_comp["consistencyScore"]
        )
        db.add(report_detail)
        
        # Mark Complete
        interview.status = InterviewStatus.COMPLETED
        await db.commit()
        
        # Fetch recruiter details for email notify
        rec_res = await db.execute(select(RecruiterProfile).where(RecruiterProfile.id == interview.recruiterId))
        rec_profile = rec_res.scalar_one_or_none()
        rec_user_res = await db.execute(select(User).where(User.id == rec_profile.userId))
        rec_user = rec_user_res.scalar_one_or_none()
        
        if rec_user:
            # Send completion notification email to recruiter
            email_service.send_report_completed(
                rec_user.email,
                candidate.name,
                interview.roleApplied,
                f"{settings.BACKEND_URL}/reports/{interview_id}"
            )
            
        # Broadcast finished status
        await ws_manager.broadcast_to_interview(interview_id, {
            "event": "status_changed",
            "status": "COMPLETED",
            "reportUrl": pdf_url
        })
        
    except Exception as e:
        logger.error(f"Error finalizing interview {interview_id}: {e}")
        try:
            # Mark failed
            interview.status = InterviewStatus.FAILED
            await db.commit()
        except:
            pass
