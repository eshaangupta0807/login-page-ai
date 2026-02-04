# AI Interview Intelligence Platform

> AI-powered interview analysis and candidate evaluation platform for recruiters and hiring managers.

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+ (optional, for live server)

### 1. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file and configure
copy .env.example .env
# Edit .env and add your OpenAI API key

# Run the server
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Option 1: Use Python's built-in server
python -m http.server 3000

# Option 2: Use any static file server
# npx serve -p 3000
```

### 3. Access the Application

- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs

## 📁 Project Structure

```
ai interview mvp/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI application
│   │   ├── config.py         # Configuration settings
│   │   ├── database.py       # Database setup
│   │   ├── models.py         # SQLAlchemy models
│   │   ├── schemas.py        # Pydantic schemas
│   │   ├── auth.py           # JWT authentication
│   │   ├── routes/           # API routes
│   │   │   ├── auth.py       # Auth endpoints
│   │   │   ├── jobs.py       # Jobs CRUD
│   │   │   ├── candidates.py # Candidates CRUD
│   │   │   ├── interviews.py # Interview upload/analysis
│   │   │   └── comparison.py # Candidate comparison
│   │   └── services/         # AI services
│   │       ├── transcription.py  # Speech-to-text
│   │       ├── analysis.py       # LLM analysis
│   │       └── scoring.py        # Scoring engine
│   ├── requirements.txt
│   └── .env.example
│
└── frontend/
    ├── index.html            # Main HTML structure
    ├── styles.css            # Premium dark theme
    └── app.js                # JavaScript application
```

## 🔑 API Overview

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/register` | POST | Create new user |
| `/api/auth/login` | POST | Get access token |
| `/api/jobs/` | GET/POST | List/Create jobs |
| `/api/jobs/{id}/candidates/` | GET/POST | Manage candidates |
| `/api/interviews/upload/{candidate_id}` | POST | Upload audio/video |
| `/api/interviews/transcript/{candidate_id}` | POST | Submit text transcript |
| `/api/compare/candidates` | GET | Compare candidates |

## 🤖 AI Features

1. **Speech-to-Text**: Uses OpenAI Whisper for transcription
2. **Skills Extraction**: GPT-4 analyzes skills against job requirements
3. **Sentiment Analysis**: Evaluates confidence, enthusiasm, hesitation
4. **Red Flag Detection**: Identifies concerning patterns
5. **Weighted Scoring**: Combines all factors into 1-100 score

## ⚙️ Configuration

Edit `backend/.env`:

```env
# Required for AI features
OPENAI_API_KEY=sk-your-key-here

# Optional (defaults work for development)
SECRET_KEY=change-in-production
DATABASE_URL=sqlite+aiosqlite:///./interviews.db
```

> **Note:** The app works without API keys using mock data for development.

## 📊 Features

- ✅ User authentication (JWT)
- ✅ Job position management
- ✅ Candidate tracking
- ✅ Audio/Video/Chat interview upload
- ✅ AI-powered analysis
- ✅ Skill scoring and evaluation
- ✅ Candidate comparison
- ✅ Dashboard with statistics

## 🛣️ Roadmap

- [ ] Real-time transcription
- [ ] Calendar integration
- [ ] Email notifications
- [ ] Team collaboration
- [ ] Custom scoring weights
- [ ] Export reports (PDF)

---

Built with ❤️ for recruiters who want to make better hiring decisions.
