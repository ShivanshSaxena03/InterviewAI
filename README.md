# InterviewAI

InterviewAI is an AI-powered interview intelligence and candidate assessment platform. It automatically joins scheduled Google Meet links, transcribes conversations, separates interviewer and candidate speaking tracks, assesses response quality across 9 categories in real-time, monitors for suspicious cheating behaviors, and generates downloadable PDF summaries.

---

## Technical Architecture

* **Frontend**: Next.js 15 (App Router), TypeScript, TailwindCSS, ShadCN UI, Zustand, React Query, and NextAuth (Google OAuth).
* **Backend**: FastAPI (Python 3.12), SQLAlchemy, PostgreSQL, and WebSockets.
* **Meeting Bot**: Playwright-based browser agent that joins Google Meet, mutes audio/video, and streams incoming audio buffers.
* **AI Engine**: Whisper, Pyannote, and GPT-4o evaluation pipelines.

```
                  ┌───────────────────────┐
                  │ Next.js 15 Recruiter  │
                  │       Dashboard       │
                  └───────────┬───────────┘
                              │ API / WS
                              ▼
                  ┌───────────────────────┐
                  │    FastAPI Backend    │
                  ├───────────────────────┤
                  │  ► Live Audio Stream  │
                  │  ► AI QA Eval Engine  │
                  │  ► PDF Generator      │
                  └──────┬──────────┬─────┘
                         │          │
            Prisma Schema│          │ Spawns Browser
                         ▼          ▼
                  ┌──────────┐ ┌──────────┐
                  │PostgreSQL│ │Playwright│
                  │ Database │ │ Meet Bot │
                  └──────────┘ └──────────┘
```

---

## Getting Started

### Local Setup (Using Docker Compose)

The easiest way to run the entire system (Database, Backend, Frontend) is using Docker Compose:

```bash
docker-compose up --build
```

* Frontend: `http://localhost:3000`
* Backend API: `http://localhost:8000`

---

## Directory Structure

```
├── prisma/                  # Database schema definitions
├── backend/                 # FastAPI backend application
│   ├── app/
│   │   ├── api/             # REST & WebSockets router endpoints
│   │   ├── bot/             # Playwright Google Meet bot
│   │   ├── core/            # Configs & Security middlewares
│   │   ├── services/        # AI engines, storage, email, PDF renderers
│   │   └── models.py        # SQLAlchemy schema models
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                # Next.js 15 client dashboard
│   ├── src/
│   │   ├── app/             # App Router layout, pages, auth
│   │   ├── components/      # UI Cards, charts, landing layouts
│   │   └── hooks/           # Zustand stores & React Query hooks
│   └── package.json
└── docker-compose.yml       # Docker container coordinator
```

---

## Core Workflows

1. **Scheduling**: A recruiter schedules an interview, inputs candidate details, and uploads their resume.
2. **Bot Entry**: At the scheduled time, FastAPI spawns the Playwright bot, which joins the Google Meet room, disables its mic/camera, and connects back to the backend.
3. **Real-time Processing**: The bot streams WebRTC audio chunks. The backend transcribes the audio, runs diarization, calculates candidate role confidence, and evaluates answers.
4. **Live Dashboard**: The recruiter sees the live transcript, question-by-question scoring, and cheating warnings update in real-time.
5. **Finalization**: When the bot exits, the backend builds a professional PDF report complete with a custom radar chart and unique verification QR code.
