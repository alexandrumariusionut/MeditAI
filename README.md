# 📚 MeditAI — AI Math Tutor for Kids

An AI-powered Socratic math tutor for children in grades 1–8. MeditAI never gives direct answers — it guides students step-by-step through questions, building real understanding.

Built with **Claude (AWS Bedrock)** for AI, **FastAPI** for the backend, and **Next.js 16** for the frontend.

## ✨ Features

- 🎓 **Socratic Method** — AI guides through questions, never gives direct answers
- 📊 **Grade-Adaptive** — Topics and language complexity adjust to the child's grade (1–8)
- 🌍 **Bilingual** — Full Romanian and English support with one-click language toggle
- 👨‍👩‍👧 **Parent-Child Model** — Parents register, add children, and can monitor conversations
- ⚡ **Real-time Streaming** — Token-by-token AI responses via Server-Sent Events
- 🔢 **Math Verification** — SymPy-powered arithmetic checking catches calculation errors
- 📐 **LaTeX Rendering** — Beautiful math notation with KaTeX

## 📸 Screenshots

### Dashboard — Child Selection
Parents add children with their grade level. Each child gets age-appropriate topics.

![Dashboard](screenshots/04-dashboard-with-language.png)

### Topic Selector — Grade-Adaptive
Topics change based on the child's grade. Grade 1 gets Addition/Subtraction, Grade 8 gets Algebra/Equations.

| Grade 1 | Grade 2 | Grade 8 |
|---------|---------|---------|
| ![Grade 1](screenshots/06-topic-selector-grade1.png) | ![Grade 2](screenshots/08-topic-selector-grade2.png) | ![Grade 8](screenshots/02-topic-selector-grade8.png) |

### AI Chat — Socratic Tutoring
The AI asks guiding questions instead of giving answers directly.

![Chat](screenshots/05-chat-geometry.png)

## 🏗️ Architecture

```
┌─────────────┐     REST + SSE      ┌──────────────┐     Bedrock API     ┌─────────┐
│   Next.js   │ ◄──────────────────► │   FastAPI    │ ◄──────────────────► │  Claude │
│  Frontend   │                      │   Backend    │                      │   AI    │
└─────────────┘                      └──────┬───────┘                      └─────────┘
                                            │
                                     ┌──────┴───────┐
                                     │    SQLite    │
                                     └──────────────┘
```

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| AI/LLM | Claude via AWS Bedrock |
| Backend | Python 3.11+, FastAPI, aiosqlite, PyJWT, SymPy |
| Frontend | Next.js 16, React 19, TailwindCSS 4, KaTeX |
| Deployment | Docker Compose |

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- AWS credentials with Bedrock access (Claude model enabled)

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your AWS region and model ID

# Run
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install

# Configure environment
cp .env.local.example .env.local
# Set NEXT_PUBLIC_API_URL=http://localhost:8000

# Run
npm run dev
```

Open http://localhost:3000 — register a parent account, add a child, and start learning!

### Docker (Backend only)

```bash
docker-compose up --build
```

## 📁 Project Structure

```
meditAI/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry
│   │   ├── config.py            # Settings (AWS, JWT, DB)
│   │   ├── database.py          # SQLite schema & connection
│   │   ├── routers/
│   │   │   ├── auth.py          # Registration, login, child CRUD
│   │   │   └── chat.py          # Conversations & SSE streaming
│   │   ├── services/
│   │   │   ├── chat_service.py  # Claude streaming + message persistence
│   │   │   └── math_verify.py   # SymPy arithmetic verification
│   │   └── prompts/
│   │       └── socratic.py      # System prompts (RO/EN)
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js pages (login, register, dashboard, chat)
│   │   ├── components/          # React components
│   │   ├── hooks/               # useChat (SSE), useAuth
│   │   └── lib/                 # API client, translations, types
│   └── package.json
└── docker-compose.yml
```

## 🔑 Environment Variables

### Backend (`.env`)
| Variable | Description |
|----------|-------------|
| `AWS_REGION` | AWS region for Bedrock (e.g., `us-east-1`) |
| `BEDROCK_MODEL_ID` | Claude model ID |
| `JWT_SECRET` | Secret for JWT token signing |
| `FRONTEND_URL` | Frontend URL for CORS |

### Frontend (`.env.local`)
| Variable | Description |
|----------|-------------|
| `NEXT_PUBLIC_API_URL` | Backend API URL (e.g., `http://localhost:8000`) |

## 📄 License

MIT
