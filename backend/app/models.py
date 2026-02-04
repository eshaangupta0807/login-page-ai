from sqlalchemy import Column, Integer, String, Text, DateTime, Float, ForeignKey, JSON, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class InterviewStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class User(Base):
    """Recruiter/Hiring Manager user."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    company = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    jobs = relationship("Job", back_populates="owner")


class Job(Base):
    """Job position for interview evaluation."""
    __tablename__ = "jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    required_skills = Column(JSON)  # List of skills to evaluate
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    owner = relationship("User", back_populates="jobs")
    candidates = relationship("Candidate", back_populates="job")


class Candidate(Base):
    """Candidate being interviewed."""
    __tablename__ = "candidates"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False)
    name = Column(String(255), nullable=False)
    email = Column(String(255))
    resume_url = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    job = relationship("Job", back_populates="candidates")
    interviews = relationship("Interview", back_populates="candidate")


class Interview(Base):
    """Interview recording and analysis."""
    __tablename__ = "interviews"
    
    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"), nullable=False)
    
    # File info
    file_path = Column(String(500))
    file_type = Column(String(50))  # audio, video, chat
    duration_seconds = Column(Integer)
    
    # Status
    status = Column(String(20), default=InterviewStatus.PENDING)
    
    # Transcript
    transcript = Column(Text)
    
    # AI Analysis Results
    skills_analysis = Column(JSON)  # {skill: {score: 1-5, evidence: "quote"}}
    sentiment_analysis = Column(JSON)  # {overall: "positive", confidence: 0.8, ...}
    communication_score = Column(Float)
    red_flags = Column(JSON)  # List of concerns
    
    # Summary
    summary = Column(Text)
    strengths = Column(JSON)  # List of strengths
    weaknesses = Column(JSON)  # List of weaknesses
    overall_score = Column(Float)  # 1-100
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True))
    
    # Relationships
    candidate = relationship("Candidate", back_populates="interviews")
