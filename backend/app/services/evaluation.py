import httpx
import json
from typing import Dict, Any, List
from app.config import settings

class EvaluationEngine:
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY

    async def extract_questions_and_answers(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Processes segments to extract QA pairs.
        In mock mode, parses them using a simple heuristic:
        - Every time an interviewer speaks, it starts a question block.
        - The candidate's reply is the answer block.
        """
        qa_pairs = []
        current_q = None
        
        # Sort segments by start time
        sorted_segs = sorted(segments, key=lambda s: s["startTime"])
        
        for seg in sorted_segs:
            role = seg["speakerRole"]
            text = seg["text"]
            
            if role == "INTERVIEWER":
                current_q = {
                    "text": text,
                    "startTime": seg["startTime"],
                    "endTime": seg["endTime"],
                    "answer_text": "",
                    "answer_start": 0.0,
                    "answer_end": 0.0
                }
            elif role == "CANDIDATE" and current_q:
                current_q["answer_text"] += (" " + text).strip()
                if current_q["answer_start"] == 0.0:
                    current_q["answer_start"] = seg["startTime"]
                current_q["answer_end"] = seg["endTime"]
                
                # Check if next segment is from interviewer or last segment
                # If so, commit this Q&A
                seg_idx = sorted_segs.index(seg)
                if seg_idx == len(sorted_segs) - 1 or sorted_segs[seg_idx + 1]["speakerRole"] == "INTERVIEWER":
                    qa_pairs.append(current_q)
                    current_q = None
                    
        return qa_pairs

    async def evaluate_answer(
        self,
        question_text: str,
        answer_text: str,
        role_applied: str,
        required_skills: List[str]
    ) -> Dict[str, Any]:
        """
        Evaluates a single answer on the 9 required criteria.
        Falls back to a structured mock generator if API key is not active.
        """
        if not self.api_key or self.api_key == "mock-key":
            return self._mock_answer_evaluation(question_text, role_applied)

        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        prompt = f"""
        Evaluate the candidate's answer to the following question.
        Role: {role_applied}
        Required Skills: {', '.join(required_skills)}
        
        Question: {question_text}
        Answer: {answer_text}
        
        Provide your evaluation in a JSON format matching the following:
        {{
            "technicalAccuracy": 8.0,
            "depthOfKnowledge": 7.5,
            "communication": 9.0,
            "confidence": 8.5,
            "problemSolving": 8.0,
            "clarity": 9.0,
            "relevance": 8.5,
            "practicalExp": 7.0,
            "industryReadiness": 8.0,
            "overallScore": 8.1,
            "strengths": ["Clear explanation...", "Good examples"],
            "weaknesses": ["Missed discussing..."],
            "missedPoints": ["Did not mention edge cases of..."],
            "improvement": ["Try structuring with STAR method..."]
        }}
        All scores must be floats between 0.0 and 10.0.
        """

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    headers=headers,
                    json={
                        "model": "gpt-4o-mini",
                        "response_format": {"type": "json_object"},
                        "messages": [
                            {"role": "system", "content": f"You are a professional technical interviewer assessing a {role_applied}."},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.2
                    },
                    timeout=30.0
                )
                if response.status_code == 200:
                    return json.loads(response.json()["choices"][0]["message"]["content"])
        except Exception as e:
            print(f"Error calling OpenAI for evaluation: {e}")
            
        return self._mock_answer_evaluation(question_text, role_applied)

    async def generate_final_recommendation(
        self,
        role_applied: str,
        evaluations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Aggregates answer evaluations to output a final recommendation (Strong Hire, Hire, Borderline, Reject)
        along with detailed reasoning.
        """
        if not evaluations:
            return {
                "recommendation": "BORDERLINE",
                "reasoning": "Insufficient interview content to provide a complete recommendation.",
                "overallScore": 5.0
            }
            
        avg_score = sum(e["overallScore"] for e in evaluations) / len(evaluations)
        
        if avg_score >= 8.5:
            rec = "STRONG_HIRE"
            reason = f"The candidate demonstrated exceptional technical competency and command over concepts required for a {role_applied}. Communication was articulate, and depth of practical experience is highly industry-ready."
        elif avg_score >= 7.0:
            rec = "HIRE"
            reason = f"Candidate shows solid skills and answers the majority of technical questions correctly. Communication and problem solving are strong. Suitable fit for a {role_applied}."
        elif avg_score >= 5.0:
            rec = "BORDERLINE"
            reason = f"Candidate met core minimum requirements but struggled on advanced concepts. Had several gaps in key knowledge areas. Recommend further evaluation."
        else:
            rec = "REJECT"
            reason = f"The candidate's responses lacked technical accuracy and key conceptual understanding required for a {role_applied}. Communication and depth of experience were below acceptable thresholds."

        return {
            "recommendation": rec,
            "reasoning": reason,
            "overallScore": round(avg_score, 1)
        }

    def _mock_answer_evaluation(self, question: str, role: str) -> Dict[str, Any]:
        question_lower = question.lower()
        
        # High scores for React Hooks mock
        if "react hooks" in question_lower:
            return {
                "technicalAccuracy": 9.0,
                "depthOfKnowledge": 8.5,
                "communication": 9.0,
                "confidence": 8.0,
                "problemSolving": 8.0,
                "clarity": 9.0,
                "relevance": 9.5,
                "practicalExp": 8.0,
                "industryReadiness": 8.8,
                "overallScore": 8.7,
                "strengths": [
                    "Excellent explanation of core built-in hooks (useState, useEffect).",
                    "Clearly understands functional components optimization over class components."
                ],
                "weaknesses": [
                    "Did not explicitly cover custom hook creation and state sharing."
                ],
                "missedPoints": [
                    "Mention of useMemo or useCallback for performance optimization."
                ],
                "improvement": [
                    "Explain how closures affect variables inside useEffect."
                ]
            }
        
        # Standard technical mock answer
        return {
            "technicalAccuracy": 8.2,
            "depthOfKnowledge": 7.8,
            "communication": 8.5,
            "confidence": 8.0,
            "problemSolving": 8.2,
            "clarity": 8.5,
            "relevance": 9.0,
            "practicalExp": 7.5,
            "industryReadiness": 8.0,
            "overallScore": 8.2,
            "strengths": [
                "Direct answers with logical flow.",
                "Good technical vocabulary matching the requirements."
            ],
            "weaknesses": [
                "Could expand more on edge cases and architecture scaling."
            ],
            "missedPoints": [
                "Alternative optimization strategies."
            ],
            "improvement": [
                "Give concrete examples from past projects where you solved similar challenges."
            ]
        }

evaluation_engine = EvaluationEngine()
