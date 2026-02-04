"""
Interview routes for upload, processing, and analysis.
"""
import os
import uuid
import aiofiles
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List, Optional
from app.database import get_db
from app.models import User, Job, Candidate, Interview, InterviewStatus
from app.schemas import InterviewResponse
from app.auth import get_current_user
from app.config import settings
from app.services.transcription import transcription_service
from app.services.analysis import analysis_service
from app.services.scoring import scoring_engine

router = APIRouter(prefix="/interviews", tags=["Interviews"])

ALLOWED_EXTENSIONS = {".mp3", ".wav", ".mp4", ".webm", ".m4a", ".ogg"}


async def get_candidate_with_job(
    candidate_id: int,
    user_id: int,
    db: AsyncSession
) -> tuple:
    """Get candidate and verify ownership through job."""
    result = await db.execute(
        select(Candidate)
        .options(selectinload(Candidate.job))
        .where(Candidate.id == candidate_id)
    )
    candidate = result.scalar_one_or_none()
    
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    if candidate.job.owner_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return candidate, candidate.job


async def process_interview(interview_id: int, db_url: str):
    """Background task to process an uploaded interview."""
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
    from sqlalchemy.orm import sessionmaker
    
    engine = create_async_engine(db_url)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as db:
        # Get interview with candidate and job
        result = await db.execute(
            select(Interview)
            .options(
                selectinload(Interview.candidate).selectinload(Candidate.job)
            )
            .where(Interview.id == interview_id)
        )
        interview = result.scalar_one_or_none()
        
        if not interview:
            return
        
        try:
            # Update status to processing
            interview.status = InterviewStatus.PROCESSING
            await db.commit()
            
            # Step 1: Transcribe
            transcription = await transcription_service.transcribe(interview.file_path)
            interview.transcript = transcription["text"]
            interview.duration_seconds = int(transcription.get("duration", 0))
            
            # Step 2: Analyze
            job = interview.candidate.job
            analysis = await analysis_service.analyze_interview(
                transcript=transcription["text"],
                job_title=job.title,
                required_skills=job.required_skills or []
            )
            
            # Step 3: Store analysis results
            interview.skills_analysis = analysis.get("skills_analysis")
            interview.sentiment_analysis = analysis.get("sentiment_analysis")
            interview.communication_score = analysis.get("communication_score")
            interview.red_flags = analysis.get("red_flags", [])
            interview.summary = analysis.get("summary")
            interview.strengths = analysis.get("strengths", [])
            interview.weaknesses = analysis.get("weaknesses", [])
            
            # Step 4: Calculate overall score
            interview.overall_score = scoring_engine.calculate_overall_score(analysis)
            
            # Done!
            interview.status = InterviewStatus.COMPLETED
            interview.processed_at = datetime.utcnow()
            
        except Exception as e:
            interview.status = InterviewStatus.FAILED
            interview.summary = f"Processing failed: {str(e)}"
        
        await db.commit()


@router.post("/upload/{candidate_id}", response_model=InterviewResponse, status_code=status.HTTP_201_CREATED)
async def upload_interview(
    candidate_id: int,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Upload an interview recording (audio/video)."""
    candidate, job = await get_candidate_with_job(candidate_id, current_user.id, db)
    
    # Validate file extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Determine file type
    file_type = "audio" if ext in {".mp3", ".wav", ".m4a", ".ogg"} else "video"
    
    # Save file
    file_id = str(uuid.uuid4())
    file_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}{ext}")
    
    async with aiofiles.open(file_path, "wb") as out_file:
        content = await file.read()
        await out_file.write(content)
    
    # Create interview record
    interview = Interview(
        candidate_id=candidate_id,
        file_path=file_path,
        file_type=file_type,
        status=InterviewStatus.PENDING
    )
    db.add(interview)
    await db.commit()
    await db.refresh(interview)
    
    # Queue processing
    background_tasks.add_task(process_interview, interview.id, settings.DATABASE_URL)
    
    return interview


@router.post("/transcript/{candidate_id}", response_model=InterviewResponse, status_code=status.HTTP_201_CREATED)
async def submit_transcript(
    candidate_id: int,
    transcript: str = Form(...),
    background_tasks: BackgroundTasks = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Submit a text transcript (for chat interviews)."""
    candidate, job = await get_candidate_with_job(candidate_id, current_user.id, db)
    
    # Create interview record with transcript already set
    interview = Interview(
        candidate_id=candidate_id,
        file_type="chat",
        transcript=transcript,
        status=InterviewStatus.PROCESSING
    )
    db.add(interview)
    await db.commit()
    await db.refresh(interview)
    
    # Analyze directly (no transcription needed)
    try:
        analysis = await analysis_service.analyze_interview(
            transcript=transcript,
            job_title=job.title,
            required_skills=job.required_skills or []
        )
        
        interview.skills_analysis = analysis.get("skills_analysis")
        interview.sentiment_analysis = analysis.get("sentiment_analysis")
        interview.communication_score = analysis.get("communication_score")
        interview.red_flags = analysis.get("red_flags", [])
        interview.summary = analysis.get("summary")
        interview.strengths = analysis.get("strengths", [])
        interview.weaknesses = analysis.get("weaknesses", [])
        interview.overall_score = scoring_engine.calculate_overall_score(analysis)
        interview.status = InterviewStatus.COMPLETED
        interview.processed_at = datetime.utcnow()
        
    except Exception as e:
        interview.status = InterviewStatus.FAILED
        interview.summary = f"Analysis failed: {str(e)}"
    
    await db.commit()
    await db.refresh(interview)
    
    return interview


@router.get("/{interview_id}", response_model=InterviewResponse)
async def get_interview(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get interview details and analysis."""
    result = await db.execute(
        select(Interview)
        .options(
            selectinload(Interview.candidate).selectinload(Candidate.job)
        )
        .where(Interview.id == interview_id)
    )
    interview = result.scalar_one_or_none()
    
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    
    if interview.candidate.job.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return interview


@router.get("/candidate/{candidate_id}", response_model=List[InterviewResponse])
async def list_candidate_interviews(
    candidate_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List all interviews for a candidate."""
    await get_candidate_with_job(candidate_id, current_user.id, db)
    
    result = await db.execute(
        select(Interview)
        .where(Interview.candidate_id == candidate_id)
        .order_by(Interview.created_at.desc())
    )
    interviews = result.scalars().all()
    
    return interviews


@router.delete("/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_interview(
    interview_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete an interview."""
    result = await db.execute(
        select(Interview)
        .options(
            selectinload(Interview.candidate).selectinload(Candidate.job)
        )
        .where(Interview.id == interview_id)
    )
    interview = result.scalar_one_or_none()
    
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    
    if interview.candidate.job.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Delete file if exists
    if interview.file_path and os.path.exists(interview.file_path):
        os.remove(interview.file_path)
    
    await db.delete(interview)
    await db.commit()
