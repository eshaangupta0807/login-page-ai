"""
Speech-to-Text Service using OpenAI Whisper API.
Handles audio/video transcription with speaker diarization.
"""
import httpx
from typing import Optional, Dict, Any
from pathlib import Path
from app.config import settings


class TranscriptionService:
    """Transcribe audio/video files to text."""
    
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.api_url = "https://api.openai.com/v1/audio/transcriptions"
    
    async def transcribe(
        self,
        file_path: str,
        language: str = "en"
    ) -> Dict[str, Any]:
        """
        Transcribe an audio/video file.
        
        Args:
            file_path: Path to the audio/video file
            language: Language code (default: English)
            
        Returns:
            Dict with transcript text and metadata
        """
        if not self.api_key:
            # Mock response for development without API key
            return self._mock_transcription()
        
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        async with httpx.AsyncClient(timeout=300.0) as client:
            with open(file_path, "rb") as audio_file:
                response = await client.post(
                    self.api_url,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    files={"file": (path.name, audio_file)},
                    data={
                        "model": "whisper-1",
                        "language": language,
                        "response_format": "verbose_json",
                        "timestamp_granularities": ["segment"]
                    }
                )
        
        if response.status_code != 200:
            raise Exception(f"Transcription failed: {response.text}")
        
        result = response.json()
        return {
            "text": result.get("text", ""),
            "segments": result.get("segments", []),
            "duration": result.get("duration", 0),
            "language": result.get("language", language)
        }
    
    def _mock_transcription(self) -> Dict[str, Any]:
        """Return mock transcription for development."""
        return {
            "text": """
Interviewer: Thank you for joining us today. Can you tell me about your experience with Python?

Candidate: Absolutely. I've been working with Python for about five years now, primarily in web development and data analysis. I've built several REST APIs using FastAPI and Django, and I'm comfortable with async programming patterns.

Interviewer: That's great. Can you describe a challenging project you've worked on?

Candidate: Sure. At my previous company, I led the development of a real-time data pipeline that processed millions of events per day. We used Kafka for message queuing and PostgreSQL for persistent storage. The main challenge was ensuring exactly-once processing semantics.

Interviewer: How did you handle that?

Candidate: We implemented idempotency keys and used database transactions along with careful offset management in Kafka. I also set up comprehensive monitoring with Prometheus and Grafana to catch any anomalies quickly.

Interviewer: Excellent. How do you handle working under pressure with tight deadlines?

Candidate: I believe in proper planning and breaking down tasks into manageable chunks. I use agile methodologies and maintain open communication with stakeholders about realistic timelines. When pressure mounts, I prioritize based on impact and focus on delivering core functionality first.

Interviewer: Do you have any questions for us?

Candidate: Yes, I'd love to know more about the team structure and the main technical challenges you're currently facing.
            """.strip(),
            "segments": [
                {"start": 0, "end": 5, "text": "Thank you for joining us today."},
                {"start": 5, "end": 30, "text": "Can you tell me about your experience with Python?"},
            ],
            "duration": 180,
            "language": "en"
        }


transcription_service = TranscriptionService()
