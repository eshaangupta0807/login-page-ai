from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List
from app.database import get_db
from app.models import User, Job, Candidate
from app.schemas import JobCreate, JobResponse
from app.auth import get_current_user

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.post("/", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    job_data: JobCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new job position."""
    job = Job(
        owner_id=current_user.id,
        title=job_data.title,
        description=job_data.description,
        required_skills=job_data.required_skills
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    
    return JobResponse(
        id=job.id,
        title=job.title,
        description=job.description,
        required_skills=job.required_skills or [],
        created_at=job.created_at,
        candidate_count=0
    )


@router.get("/", response_model=List[JobResponse])
async def list_jobs(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List all jobs for the current user."""
    result = await db.execute(
        select(Job).where(Job.owner_id == current_user.id).order_by(Job.created_at.desc())
    )
    jobs = result.scalars().all()
    
    responses = []
    for job in jobs:
        # Count candidates
        count_result = await db.execute(
            select(func.count()).select_from(Candidate).where(Candidate.job_id == job.id)
        )
        count = count_result.scalar()
        
        responses.append(JobResponse(
            id=job.id,
            title=job.title,
            description=job.description,
            required_skills=job.required_skills or [],
            created_at=job.created_at,
            candidate_count=count
        ))
    
    return responses


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific job."""
    result = await db.execute(
        select(Job).where(Job.id == job_id, Job.owner_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Count candidates
    count_result = await db.execute(
        select(func.count()).select_from(Candidate).where(Candidate.job_id == job.id)
    )
    count = count_result.scalar()
    
    return JobResponse(
        id=job.id,
        title=job.title,
        description=job.description,
        required_skills=job.required_skills or [],
        created_at=job.created_at,
        candidate_count=count
    )


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a job."""
    result = await db.execute(
        select(Job).where(Job.id == job_id, Job.owner_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    await db.delete(job)
    await db.commit()
