"""
AI Analysis Service using OpenAI GPT-4.
Handles skills extraction, sentiment analysis, and red flag detection.
"""
import json
from typing import Dict, Any, List, Optional
from openai import AsyncOpenAI
from app.config import settings


class AnalysisService:
    """Analyze interview transcripts using LLM."""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY) if settings.OPENAI_API_KEY else None
    
    async def analyze_interview(
        self,
        transcript: str,
        job_title: str,
        required_skills: List[str]
    ) -> Dict[str, Any]:
        """
        Perform comprehensive interview analysis.
        
        Args:
            transcript: Full interview transcript
            job_title: Title of the position
            required_skills: List of skills to evaluate
            
        Returns:
            Complete analysis results
        """
        if not self.client:
            return self._mock_analysis(required_skills)
        
        prompt = self._build_analysis_prompt(transcript, job_title, required_skills)
        
        response = await self.client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[
                {
                    "role": "system",
                    "content": """You are an expert interview analyst. Analyze the interview transcript and provide structured feedback. 
                    Be objective, fair, and evidence-based. Always provide specific quotes to support your assessments.
                    Return your analysis as valid JSON matching the specified schema exactly."""
                },
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.3
        )
        
        result = json.loads(response.choices[0].message.content)
        return result
    
    def _build_analysis_prompt(
        self,
        transcript: str,
        job_title: str,
        required_skills: List[str]
    ) -> str:
        """Build the analysis prompt."""
        skills_list = ", ".join(required_skills) if required_skills else "general professional skills"
        
        return f"""Analyze this interview transcript for a **{job_title}** position.

**Required Skills to Evaluate:** {skills_list}

**Interview Transcript:**
{transcript}

---

Provide your analysis in the following JSON structure:

{{
    "skills_analysis": {{
        "<skill_name>": {{
            "score": <1-5 integer>,
            "evidence": "<direct quote from transcript>",
            "notes": "<brief explanation>"
        }}
    }},
    "sentiment_analysis": {{
        "overall": "<positive|neutral|negative>",
        "confidence_level": <0.0-1.0>,
        "enthusiasm": <0.0-1.0>,
        "hesitation_indicators": ["<specific examples>"]
    }},
    "communication_score": <1-100>,
    "communication_notes": "<explanation of score>",
    "red_flags": ["<list of concerns if any>"],
    "strengths": ["<top 3-5 strengths>"],
    "weaknesses": ["<top 2-3 areas for improvement>"],
    "summary": "<3-5 sentence executive summary>",
    "overall_score": <1-100>,
    "hiring_recommendation": "<strong_hire|hire|maybe|no_hire>",
    "follow_up_questions": ["<suggested follow-up questions>"]
}}

Be thorough but concise. Focus on evidence from the transcript."""
    
    def _mock_analysis(self, required_skills: List[str]) -> Dict[str, Any]:
        """Return mock analysis for development without API key."""
        skills_analysis = {}
        for skill in (required_skills or ["Python", "Communication", "Problem Solving"]):
            skills_analysis[skill] = {
                "score": 4,
                "evidence": "Demonstrated strong knowledge during technical discussion",
                "notes": "Candidate showed solid understanding with specific examples"
            }
        
        return {
            "skills_analysis": skills_analysis,
            "sentiment_analysis": {
                "overall": "positive",
                "confidence_level": 0.85,
                "enthusiasm": 0.78,
                "hesitation_indicators": ["Brief pause when discussing deadlines"]
            },
            "communication_score": 82,
            "communication_notes": "Clear and structured responses. Good use of specific examples.",
            "red_flags": [],
            "strengths": [
                "Strong technical background with 5 years of Python experience",
                "Leadership experience in complex projects",
                "Good understanding of system design and scalability",
                "Proactive about monitoring and observability"
            ],
            "weaknesses": [
                "Could provide more specific metrics on project outcomes",
                "Limited discussion of collaboration with non-technical stakeholders"
            ],
            "summary": "Strong technical candidate with proven experience in Python development and data systems. Demonstrated leadership capabilities and good problem-solving approach. Communication is clear and professional. Recommended for further consideration.",
            "overall_score": 78,
            "hiring_recommendation": "hire",
            "follow_up_questions": [
                "Can you share specific KPIs from the data pipeline project?",
                "How do you approach mentoring junior developers?"
            ]
        }


analysis_service = AnalysisService()
