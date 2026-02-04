from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models import InterviewStatus


# ============ Auth Schemas ============

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None
    company: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: Optional[str]
    company: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None


# ============ Job Schemas ============

class JobCreate(BaseModel):
    title: str
    description: Optional[str] = None
    required_skills: List[str] = []


class JobResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    required_skills: List[str]
    created_at: datetime
    candidate_count: int = 0
    
    class Config:
        from_attributes = True


# ============ Candidate Schemas ============

class CandidateCreate(BaseModel):
    name: str
    email: Optional[EmailStr] = None
    resume_url: Optional[str] = None


class CandidateResponse(BaseModel):
    id: int
    job_id: int
    name: str
    email: Optional[str]
    resume_url: Optional[str]
    created_at: datetime
    latest_score: Optional[float] = None
    
    class Config:
        from_attributes = True


# ============ Interview Schemas ============

class InterviewResponse(BaseModel):
    id: int
    candidate_id: int
    file_type: Optional[str]
    duration_seconds: Optional[int]
    status: str
    transcript: Optional[str]
    skills_analysis: Optional[Dict[str, Any]]
    sentiment_analysis: Optional[Dict[str, Any]]
    communication_score: Optional[float]
    red_flags: Optional[List[str]]
    summary: Optional[str]
    strengths: Optional[List[str]]
    weaknesses: Optional[List[str]]
    overall_score: Optional[float]
    created_at: datetime
    processed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class InterviewSummary(BaseModel):
    """Condensed interview data for list views."""
    id: int
    candidate_name: str
    status: str
    overall_score: Optional[float]
    summary: Optional[str]
    created_at: datetime


# ============ Comparison Schemas ============

class CandidateComparison(BaseModel):
    """Side-by-side candidate comparison."""
    candidates: List[Dict[str, Any]]
    skills_comparison: Dict[str, List[Dict[str, Any]]]
    recommendation: Optional[str]


# ============ Analysis Schemas ============

class SkillScore(BaseModel):
    skill: str
    score: int  # 1-5
    evidence: str


class SentimentResult(BaseModel):
    overall: str  # positive, neutral, negative
    confidence: float
    enthusiasm: float
    hesitation_count: int


class AnalysisResult(BaseModel):
    skills: List[SkillScore]
    sentiment: SentimentResult
    communication_score: float
    red_flags: List[str]
    strengths: List[str]
    weaknesses: List[str]
    summary: str
    overall_score: float
