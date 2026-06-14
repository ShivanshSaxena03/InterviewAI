import enum
from datetime import datetime
from typing import List, Optional
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    Enum as SqlEnum,
    ForeignKey,
    JSON,
    Text,
)
from sqlalchemy.orm import relationship
from app.database import Base

class Role(str, enum.Enum):
    PLATFORM_ADMIN = "PLATFORM_ADMIN"
    ORGANIZATION_ADMIN = "ORGANIZATION_ADMIN"
    RECRUITER = "RECRUITER"

class InterviewStatus(str, enum.Enum):
    SCHEDULED = "SCHEDULED"
    JOINING = "JOINING"
    WAITING = "WAITING"
    RECORDING = "RECORDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class Recommendation(str, enum.Enum):
    STRONG_HIRE = "STRONG_HIRE"
    HIRE = "HIRE"
    BORDERLINE = "BORDERLINE"
    REJECT = "REJECT"

class User(Base):
    __tablename__ = "User"

    id = Column(String, primary_key=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=True)
    image = Column(String, nullable=True)
    role = Column(String, default=Role.RECRUITER, nullable=False)
    organizationId = Column(String, ForeignKey("Organization.id", ondelete="SET NULL"), nullable=True)
    createdAt = Column(DateTime, default=datetime.utcnow, nullable=False)
    updatedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    organization = relationship("Organization", back_populates="users")
    recruiters = relationship("RecruiterProfile", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    auditLogs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")


class Organization(Base):
    __tablename__ = "Organization"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    logoUrl = Column(String, nullable=True)
    stripeId = Column(String, unique=True, nullable=True)
    createdAt = Column(DateTime, default=datetime.utcnow, nullable=False)
    updatedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    users = relationship("User", back_populates="organization")
    interviews = relationship("Interview", back_populates="organization", cascade="all, delete-orphan")
    subscription = relationship("Subscription", uselist=False, back_populates="organization", cascade="all, delete-orphan")
    invoices = relationship("Invoice", back_populates="organization", cascade="all, delete-orphan")


class RecruiterProfile(Base):
    __tablename__ = "RecruiterProfile"

    id = Column(String, primary_key=True)
    userId = Column(String, ForeignKey("User.id", ondelete="CASCADE"), unique=True, nullable=False)
    title = Column(String, nullable=True)
    department = Column(String, nullable=True)

    user = relationship("User", back_populates="recruiters")
    interviews = relationship("Interview", back_populates="recruiter")


class Candidate(Base):
    __tablename__ = "Candidate"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    resumeUrl = Column(String, nullable=True)
    resumeText = Column(Text, nullable=True)
    skills = Column(JSON, default=list, nullable=False) # list of skills
    experience = Column(JSON, nullable=True)
    projects = Column(JSON, nullable=True)
    createdAt = Column(DateTime, default=datetime.utcnow, nullable=False)
    updatedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    interviews = relationship("Interview", back_populates="candidate")


class Interview(Base):
    __tablename__ = "Interview"

    id = Column(String, primary_key=True)
    organizationId = Column(String, ForeignKey("Organization.id", ondelete="CASCADE"), nullable=False)
    recruiterId = Column(String, ForeignKey("RecruiterProfile.id"), nullable=False)
    candidateId = Column(String, ForeignKey("Candidate.id"), nullable=False)
    roleApplied = Column(String, nullable=False)
    requiredSkills = Column(JSON, default=list, nullable=False)
    meetLink = Column(String, nullable=False)
    scheduledAt = Column(DateTime, nullable=False)
    status = Column(String, default=InterviewStatus.SCHEDULED, nullable=False)
    recordingUrl = Column(String, nullable=True)
    reportUrl = Column(String, nullable=True)
    startedAt = Column(DateTime, nullable=True)
    endedAt = Column(DateTime, nullable=True)
    durationSeconds = Column(Integer, nullable=True)
    timeElapsedSeconds = Column(Integer, default=0, nullable=False)

    candidateConfidence = Column(Float, default=0.0, nullable=False)
    interviewerConfidence = Column(Float, default=0.0, nullable=False)
    recruiterOverride = Column(Boolean, default=False, nullable=False)
    overallScore = Column(Float, default=0.0, nullable=False)
    recommendation = Column(String, nullable=True)
    recommendationReason = Column(Text, nullable=True)

    createdAt = Column(DateTime, default=datetime.utcnow, nullable=False)
    updatedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    organization = relationship("Organization", back_populates="interviews")
    recruiter = relationship("RecruiterProfile", back_populates="interviews")
    candidate = relationship("Candidate", back_populates="interviews")
    transcripts = relationship("TranscriptSegment", back_populates="interview", cascade="all, delete-orphan")
    questions = relationship("Question", back_populates="interview", cascade="all, delete-orphan")
    cheatingFlags = relationship("CheatingFlag", back_populates="interview", cascade="all, delete-orphan")
    communicationScore = relationship("CommunicationScore", uselist=False, back_populates="interview", cascade="all, delete-orphan")
    report = relationship("Report", uselist=False, back_populates="interview", cascade="all, delete-orphan")


class TranscriptSegment(Base):
    __tablename__ = "TranscriptSegment"

    id = Column(String, primary_key=True)
    interviewId = Column(String, ForeignKey("Interview.id", ondelete="CASCADE"), nullable=False)
    startTime = Column(Float, nullable=False)
    endTime = Column(Float, nullable=False)
    speakerTag = Column(String, nullable=False)
    speakerRole = Column(String, default="UNKNOWN", nullable=False)
    text = Column(Text, nullable=False)
    createdAt = Column(DateTime, default=datetime.utcnow, nullable=False)

    interview = relationship("Interview", back_populates="transcripts")


class Question(Base):
    __tablename__ = "Question"

    id = Column(String, primary_key=True)
    interviewId = Column(String, ForeignKey("Interview.id", ondelete="CASCADE"), nullable=False)
    text = Column(Text, nullable=False)
    type = Column(String, nullable=False) # e.g. TECHNICAL, BEHAVIORAL
    difficulty = Column(String, nullable=False) # e.g. EASY, MEDIUM, HARD
    startTime = Column(Float, nullable=False)
    endTime = Column(Float, nullable=False)

    interview = relationship("Interview", back_populates="questions")
    answer = relationship("Answer", uselist=False, back_populates="question", cascade="all, delete-orphan")


class Answer(Base):
    __tablename__ = "Answer"

    id = Column(String, primary_key=True)
    questionId = Column(String, ForeignKey("Question.id", ondelete="CASCADE"), unique=True, nullable=False)
    text = Column(Text, nullable=False)
    startTime = Column(Float, nullable=False)
    endTime = Column(Float, nullable=False)

    technicalAccuracy = Column(Float, nullable=True)
    depthOfKnowledge = Column(Float, nullable=True)
    communication = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    problemSolving = Column(Float, nullable=True)
    clarity = Column(Float, nullable=True)
    relevance = Column(Float, nullable=True)
    practicalExp = Column(Float, nullable=True)
    industryReadiness = Column(Float, nullable=True)
    overallScore = Column(Float, nullable=True)

    strengths = Column(JSON, default=list, nullable=False)
    weaknesses = Column(JSON, default=list, nullable=False)
    missedPoints = Column(JSON, default=list, nullable=False)
    improvement = Column(JSON, default=list, nullable=False)
    createdAt = Column(DateTime, default=datetime.utcnow, nullable=False)

    question = relationship("Question", back_populates="answer")


class CheatingFlag(Base):
    __tablename__ = "CheatingFlag"

    id = Column(String, primary_key=True)
    interviewId = Column(String, ForeignKey("Interview.id", ondelete="CASCADE"), nullable=False)
    type = Column(String, nullable=False) # e.g. SUSPICIOUS_PAUSE
    description = Column(Text, nullable=False)
    timestamp = Column(Float, nullable=False)
    confidence = Column(Float, default=0.0, nullable=False)
    createdAt = Column(DateTime, default=datetime.utcnow, nullable=False)

    interview = relationship("Interview", back_populates="cheatingFlags")


class CommunicationScore(Base):
    __tablename__ = "CommunicationScore"

    id = Column(String, primary_key=True)
    interviewId = Column(String, ForeignKey("Interview.id", ondelete="CASCADE"), unique=True, nullable=False)
    confidence = Column(Float, nullable=False)
    speechQuality = Column(Float, nullable=False)
    fillersUsed = Column(JSON, default=list, nullable=False)
    clarity = Column(Float, nullable=False)
    professionalism = Column(Float, nullable=False)
    grammar = Column(Float, nullable=False)
    overallCommScore = Column(Float, nullable=False)

    interview = relationship("Interview", back_populates="communicationScore")


class Report(Base):
    __tablename__ = "Report"

    id = Column(String, primary_key=True)
    interviewId = Column(String, ForeignKey("Interview.id", ondelete="CASCADE"), unique=True, nullable=False)
    pdfUrl = Column(String, nullable=False)
    resumeMatchScore = Column(Float, nullable=False)
    skillMatchScore = Column(Float, nullable=False)
    missingSkills = Column(JSON, default=list, nullable=False)
    redFlags = Column(JSON, default=list, nullable=False)
    consistencyScore = Column(Float, nullable=False)
    generatedAt = Column(DateTime, default=datetime.utcnow, nullable=False)

    interview = relationship("Interview", back_populates="report")


class Subscription(Base):
    __tablename__ = "Subscription"

    id = Column(String, primary_key=True)
    organizationId = Column(String, ForeignKey("Organization.id", ondelete="CASCADE"), unique=True, nullable=False)
    planType = Column(String, nullable=False) # FREE, PRO, ENTERPRISE
    status = Column(String, nullable=False)
    currentPeriodStart = Column(DateTime, nullable=False)
    currentPeriodEnd = Column(DateTime, nullable=False)
    interviewsCount = Column(Integer, default=0, nullable=False)
    storageUsedBytes = Column(JSON, default=0, nullable=False) # SQLAlchemy doesn't support BigInt as nicely across all backends but BigInteger or standard BigInt. Let's use BigInteger/Integer/Float
    aiCreditsUsed = Column(Float, default=0.0, nullable=False)
    teamMembersCount = Column(Integer, default=0, nullable=False)

    organization = relationship("Organization", back_populates="subscription")


class Invoice(Base):
    __tablename__ = "Invoice"

    id = Column(String, primary_key=True)
    organizationId = Column(String, ForeignKey("Organization.id", ondelete="CASCADE"), nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String, default="USD", nullable=False)
    status = Column(String, nullable=False)
    pdfUrl = Column(String, nullable=True)
    paidAt = Column(DateTime, nullable=True)
    createdAt = Column(DateTime, default=datetime.utcnow, nullable=False)

    organization = relationship("Organization", back_populates="invoices")


class Notification(Base):
    __tablename__ = "Notification"

    id = Column(String, primary_key=True)
    userId = Column(String, ForeignKey("User.id", ondelete="CASCADE"), nullable=False)
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    isRead = Column(Boolean, default=False, nullable=False)
    createdAt = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")


class AuditLog(Base):
    __tablename__ = "AuditLog"

    id = Column(String, primary_key=True)
    userId = Column(String, ForeignKey("User.id", ondelete="SET NULL"), nullable=True)
    action = Column(String, nullable=False)
    details = Column(JSON, nullable=True)
    ipAddress = Column(String, nullable=True)
    createdAt = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="auditLogs")
