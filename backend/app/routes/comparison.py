"""
Comparison routes for side-by-side candidate analysis.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List, Dict, Any
from app.database import get_db
from app.models import User, Job, Candidate, Interview, InterviewStatus
from app.auth import get_current_user

router = APIRouter(prefix="/compare", tags=["Comparison"])


@router.get("/candidates")
async def compare_candidates(
    candidate_ids: List[int] = Query(..., description="List of candidate IDs to compare"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Compare multiple candidates side-by-side.
    Returns scores, skills analysis, and recommendation.
    """
    if len(candidate_ids) < 2:
        raise HTTPException(status_code=400, detail="Need at least 2 candidates to compare")
    
    if len(candidate_ids) > 5:
        raise HTTPException(status_code=400, detail="Maximum 5 candidates per comparison")
    
    # Fetch all candidates with their interviews
    result = await db.execute(
        select(Candidate)
        .options(
            selectinload(Candidate.job),
            selectinload(Candidate.interviews)
        )
        .where(Candidate.id.in_(candidate_ids))
    )
    candidates = result.scalars().all()
    
    if len(candidates) != len(candidate_ids):
        raise HTTPException(status_code=404, detail="One or more candidates not found")
    
    # Verify all candidates belong to same job and user
    job_ids = set(c.job_id for c in candidates)
    if len(job_ids) > 1:
        raise HTTPException(status_code=400, detail="All candidates must be from the same job")
    
    if candidates[0].job.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Build comparison data
    comparison_data = []
    all_skills = set()
    
    for candidate in candidates:
        # Get latest completed interview
        completed_interviews = [
            i for i in candidate.interviews 
            if i.status == InterviewStatus.COMPLETED and i.overall_score is not None
        ]
        
        if not completed_interviews:
            continue
        
        latest = max(completed_interviews, key=lambda x: x.created_at)
        
        # Collect all skills
        if latest.skills_analysis:
            all_skills.update(latest.skills_analysis.keys())
        
        comparison_data.append({
            "candidate_id": candidate.id,
            "candidate_name": candidate.name,
            "overall_score": latest.overall_score,
            "communication_score": latest.communication_score,
            "skills_analysis": latest.skills_analysis or {},
            "strengths": latest.strengths or [],
            "weaknesses": latest.weaknesses or [],
            "red_flags": latest.red_flags or [],
            "summary": latest.summary
        })
    
    if len(comparison_data) < 2:
        raise HTTPException(
            status_code=400, 
            detail="Need at least 2 candidates with completed interviews"
        )
    
    # Build skills comparison matrix
    skills_comparison = {}
    for skill in all_skills:
        skills_comparison[skill] = []
        for cd in comparison_data:
            skill_data = cd["skills_analysis"].get(skill, {"score": 0, "evidence": "Not evaluated"})
            skills_comparison[skill].append({
                "candidate_id": cd["candidate_id"],
                "candidate_name": cd["candidate_name"],
                "score": skill_data.get("score", 0),
                "evidence": skill_data.get("evidence", "")
            })
    
    # Sort by overall score and generate recommendation
    sorted_candidates = sorted(comparison_data, key=lambda x: x["overall_score"], reverse=True)
    top_candidate = sorted_candidates[0]
    
    recommendation = _generate_recommendation(sorted_candidates)
    
    return {
        "job_title": candidates[0].job.title,
        "candidates": comparison_data,
        "skills_comparison": skills_comparison,
        "ranking": [
            {"rank": i+1, "candidate_id": c["candidate_id"], "candidate_name": c["candidate_name"], "score": c["overall_score"]}
            for i, c in enumerate(sorted_candidates)
        ],
        "recommendation": recommendation
    }


def _generate_recommendation(sorted_candidates: List[Dict[str, Any]]) -> str:
    """Generate a hiring recommendation based on comparison."""
    if not sorted_candidates:
        return "No candidates to compare."
    
    top = sorted_candidates[0]
    
    if len(sorted_candidates) == 1:
        if top["overall_score"] >= 75:
            return f"**{top['candidate_name']}** is a strong candidate with a score of {top['overall_score']}."
        elif top["overall_score"] >= 50:
            return f"**{top['candidate_name']}** shows potential but may need further evaluation."
        else:
            return f"**{top['candidate_name']}** may not be the best fit based on the interview performance."
    
    second = sorted_candidates[1]
    gap = top["overall_score"] - second["overall_score"]
    
    if gap > 15:
        return f"**{top['candidate_name']}** is the clear frontrunner with a score of {top['overall_score']}, significantly ahead of other candidates."
    elif gap > 5:
        return f"**{top['candidate_name']}** leads with {top['overall_score']} points, but **{second['candidate_name']}** ({second['overall_score']}) is also a viable choice."
    else:
        return f"Close competition between **{top['candidate_name']}** ({top['overall_score']}) and **{second['candidate_name']}** ({second['overall_score']}). Consider additional interviews or skills tests."


@router.get("/dashboard")
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get dashboard statistics for the recruiter."""
    # Get all jobs
    jobs_result = await db.execute(
        select(Job)
        .options(
            selectinload(Job.candidates).selectinload(Candidate.interviews)
        )
        .where(Job.owner_id == current_user.id)
    )
    jobs = jobs_result.scalars().all()
    
    total_jobs = len(jobs)
    total_candidates = 0
    total_interviews = 0
    completed_interviews = 0
    pending_interviews = 0
    avg_scores = []
    
    for job in jobs:
        total_candidates += len(job.candidates)
        for candidate in job.candidates:
            for interview in candidate.interviews:
                total_interviews += 1
                if interview.status == InterviewStatus.COMPLETED:
                    completed_interviews += 1
                    if interview.overall_score:
                        avg_scores.append(interview.overall_score)
                elif interview.status in [InterviewStatus.PENDING, InterviewStatus.PROCESSING]:
                    pending_interviews += 1
    
    return {
        "total_jobs": total_jobs,
        "total_candidates": total_candidates,
        "total_interviews": total_interviews,
        "completed_interviews": completed_interviews,
        "pending_interviews": pending_interviews,
        "average_score": round(sum(avg_scores) / len(avg_scores), 1) if avg_scores else None,
        "top_candidates": sorted(
            [
                {"name": c.name, "job": job.title, "score": max([i.overall_score for i in c.interviews if i.overall_score], default=0)}
                for job in jobs
                for c in job.candidates
                if any(i.overall_score for i in c.interviews)
            ],
            key=lambda x: x["score"],
            reverse=True
        )[:5]
    }
