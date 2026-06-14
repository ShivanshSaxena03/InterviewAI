from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime

# --- Common / Enums ---
class RoleEnum(BaseModel):
    role: str

# --- User & Recruiter ---
class UserBase(BaseModel):
    email: EmailStr
    name: Optional[str] = None
    image: Optional[str] = None
    role: str = "RECRUITER"

class UserCreate(UserBase):
    organizationId: Optional[str] = None

class UserResponse(UserBase):
    id: str
    organizationId: Optional[str] = None
    createdAt: datetime
    updatedAt: datetime
    class Config:
        from_attributes = True

class RecruiterProfileCreate(BaseModel):
    title: Optional[str] = None
    department: Optional[str] = None

class RecruiterProfileResponse(BaseModel):
    id: str
    userId: str
    title: Optional[str] = None
    department: Optional[str] = None
    user: Optional[UserResponse] = None
    class Config:
        from_attributes = True

# --- Organization ---
class OrganizationBase(BaseModel):
    name: str
    logoUrl: Optional[str] = None

class OrganizationCreate(OrganizationBase):
    pass

class OrganizationResponse(OrganizationBase):
    id: str
    stripeId: Optional[str] = None
    createdAt: datetime
    class Config:
        from_attributes = True

# --- Candidate ---
class CandidateBase(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    skills: List[str] = []

class CandidateCreate(CandidateBase):
    resumeUrl: Optional[str] = None
    resumeText: Optional[str] = None

class CandidateResponse(CandidateBase):
    id: str
    resumeUrl: Optional[str] = None
    resumeText: Optional[str] = None
    experience: Optional[Any] = None
    projects: Optional[Any] = None
    createdAt: datetime
    class Config:
        from_attributes = True

# --- Interview ---
class InterviewBase(BaseModel):
    candidateId: str
    roleApplied: str
    requiredSkills: List[str]
    meetLink: str
    scheduledAt: datetime

class InterviewCreate(InterviewBase):
    pass

class InterviewResponse(InterviewBase):
    id: str
    organizationId: str
    recruiterId: str
    status: str
    recordingUrl: Optional[str] = None
    reportUrl: Optional[str] = None
    startedAt: Optional[datetime] = None
    endedAt: Optional[datetime] = None
    durationSeconds: Optional[int] = None
    timeElapsedSeconds: int
    candidateConfidence: float
    interviewerConfidence: float
    recruiterOverride: bool
    overallScore: float
    recommendation: Optional[str] = None
    recommendationReason: Optional[str] = None
    createdAt: datetime
    candidate: Optional[CandidateResponse] = None
    class Config:
        from_attributes = True

# --- Transcript ---
class TranscriptSegmentBase(BaseModel):
    startTime: float
    endTime: float
    speakerTag: str
    speakerRole: str
    text: str

class TranscriptSegmentCreate(TranscriptSegmentBase):
    interviewId: str

class TranscriptSegmentResponse(TranscriptSegmentBase):
    id: str
    createdAt: datetime
    class Config:
        from_attributes = True

# --- Question & Answer ---
class AnswerBase(BaseModel):
    text: str
    startTime: float
    endTime: float

class AnswerCreate(AnswerBase):
    questionId: str

class AnswerResponse(AnswerBase):
    id: str
    technicalAccuracy: Optional[float] = None
    depthOfKnowledge: Optional[float] = None
    communication: Optional[float] = None
    confidence: Optional[float] = None
    problemSolving: Optional[float] = None
    clarity: Optional[float] = None
    relevance: Optional[float] = None
    practicalExp: Optional[float] = None
    industryReadiness: Optional[float] = None
    overallScore: Optional[float] = None
    strengths: List[str] = []
    weaknesses: List[str] = []
    missedPoints: List[str] = []
    improvement: List[str] = []
    class Config:
        from_attributes = True

class QuestionBase(BaseModel):
    text: str
    type: str
    difficulty: str
    startTime: float
    endTime: float

class QuestionCreate(QuestionBase):
    interviewId: str

class QuestionResponse(QuestionBase):
    id: str
    answer: Optional[AnswerResponse] = None
    class Config:
        from_attributes = True

# --- Cheating Flag ---
class CheatingFlagResponse(BaseModel):
    id: str
    type: str
    description: str
    timestamp: float
    confidence: float
    createdAt: datetime
    class Config:
        from_attributes = True

# --- Communication Score ---
class CommunicationScoreResponse(BaseModel):
    id: str
    confidence: float
    speechQuality: float
    fillersUsed: List[str] = []
    clarity: float
    professionalism: float
    grammar: float
    overallCommScore: float
    class Config:
        from_attributes = True

# --- PDF / Report ---
class ReportResponse(BaseModel):
    id: str
    interviewId: str
    pdfUrl: str
    resumeMatchScore: float
    skillMatchScore: float
    missingSkills: List[str] = []
    redFlags: List[str] = []
    consistencyScore: float
    generatedAt: datetime
    class Config:
        from_attributes = True

# --- Live Dashboard Status ---
class LiveDashboardUpdate(BaseModel):
    interviewId: str
    status: str
    timeElapsedSeconds: int
    candidateConfidence: float
    interviewerConfidence: float
    overallScore: float
    transcripts: List[TranscriptSegmentResponse]
    questions: List[QuestionResponse]
    cheatingFlags: List[CheatingFlagResponse]

# --- Analytics ---
class AnalyticsOverview(BaseModel):
    totalInterviews: int
    avgCandidateScore: float
    hiringTrends: List[Dict[str, Any]]
    topSkills: List[Dict[str, Any]]
    commonWeaknesses: List[str]
    interviewSuccessRate: float
    recruiterPerformance: List[Dict[str, Any]]
    monthlyAnalytics: List[Dict[str, Any]]
