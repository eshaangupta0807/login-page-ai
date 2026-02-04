from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List
from app.database import get_db
from app.models import User, Job, Candidate, Interview
from app.schemas import CandidateCreate, CandidateResponse
from app.auth import get_current_user

router = APIRouter(prefix="/jobs/{job_id}/candidates", tags=["Candidates"])


async def get_job_for_user(job_id: int, user_id: int, db: AsyncSession) -> Job:
    """Helper to get a job owned by the user."""
    result = await db.execute(
        select(Job).where(Job.id == job_id, Job.owner_id == user_id)
    )
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.post("/", response_model=CandidateResponse, status_code=status.HTTP_201_CREATED)
async def create_candidate(
    job_id: int,
    candidate_data: CandidateCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Add a candidate to a job."""
    await get_job_for_user(job_id, current_user.id, db)
    
    candidate = Candidate(
        job_id=job_id,
        name=candidate_data.name,
        email=candidate_data.email,
        resume_url=candidate_data.resume_url
    )
    db.add(candidate)
    await db.commit()
    await db.refresh(candidate)
    
    return CandidateResponse(
        id=candidate.id,
        job_id=candidate.job_id,
        name=candidate.name,
        email=candidate.email,
        resume_url=candidate.resume_url,
        created_at=candidate.created_at,
        latest_score=None
    )


@router.get("/", response_model=List[CandidateResponse])
async def list_candidates(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List all candidates for a job."""
    await get_job_for_user(job_id, current_user.id, db)
    
    result = await db.execute(
        select(Candidate)
        .options(selectinload(Candidate.interviews))
        .where(Candidate.job_id == job_id)
        .order_by(Candidate.created_at.desc())
    )
    candidates = result.scalars().all()
    
    responses = []
    for candidate in candidates:
        # Get latest interview score
        latest_score = None
        if candidate.interviews:
            completed = [i for i in candidate.interviews if i.overall_score is not None]
            if completed:
                latest_score = max(completed, key=lambda x: x.created_at).overall_score
        
        responses.append(CandidateResponse(
            id=candidate.id,
            job_id=candidate.job_id,
            name=candidate.name,
            email=candidate.email,
            resume_url=candidate.resume_url,
            created_at=candidate.created_at,
            latest_score=latest_score
        ))
    
    return responses


@router.get("/{candidate_id}", response_model=CandidateResponse)
async def get_candidate(
    job_id: int,
    candidate_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific candidate."""
    await get_job_for_user(job_id, current_user.id, db)
    
    result = await db.execute(
        select(Candidate)
        .options(selectinload(Candidate.interviews))
        .where(Candidate.id == candidate_id, Candidate.job_id == job_id)
    )
    candidate = result.scalar_one_or_none()
    
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    latest_score = None
    if candidate.interviews:
        completed = [i for i in candidate.interviews if i.overall_score is not None]
        if completed:
            latest_score = max(completed, key=lambda x: x.created_at).overall_score
    
    return CandidateResponse(
        id=candidate.id,
        job_id=candidate.job_id,
        name=candidate.name,
        email=candidate.email,
        resume_url=candidate.resume_url,
        created_at=candidate.created_at,
        latest_score=latest_score
    )


@router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_candidate(
    job_id: int,
    candidate_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a candidate."""
    await get_job_for_user(job_id, current_user.id, db)
    
    result = await db.execute(
        select(Candidate).where(Candidate.id == candidate_id, Candidate.job_id == job_id)
    )
    candidate = result.scalar_one_or_none()
    
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    
    await db.delete(candidate)
    await db.commit()
