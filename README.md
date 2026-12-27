# Twiggy Genie

Twiggy Genie is an AI-powered food discovery and ordering application. It brings restaurant browsing, menu exploration, cart management, checkout, order tracking, and a conversational food assistant into one web application.

The project is built with a Next.js frontend and a FastAPI backend. PostgreSQL stores application data, while the Genie assistant uses Groq-hosted language models and a LangChain/LangGraph-based agent workflow. The backend also exposes an MCP server for structured tool access.

## Features

- **Restaurant discovery** — browse restaurants and filter the available listings by city.
- **Menu browsing** — view dishes and their restaurant details.
- **Cart management** — add items, update quantities, and manage cart contents.
- **Checkout** — submit orders through the checkout workflow, including multi-restaurant checkout support.
- **Order management** — view orders and their status.
- **Genie AI assistant** — ask natural-language questions about food and restaurants.
- **Conversational context** — maintain assistant conversation state using the agent memory/checkpoint layer.
- **Authentication** — register and sign in using token-based authentication.
- **MCP integration** — expose backend capabilities through a Model Context Protocol server.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Backend API | Python, FastAPI |
| Database | PostgreSQL |
| ORM and migrations | SQLAlchemy, Alembic |
| AI integration | LangChain, LangGraph, ChatGroq |
| Tool integration | Model Context Protocol (MCP) |
| Authentication | JWT-based authentication |
| Local database environment | Docker Compose |
| Frontend deployment | Vercel |
| Backend deployment | Render |
| Managed database | Neon PostgreSQL |

## Repository Structure

```text
twiggy-genie/
├── backend/
│   ├── app/
│   │   ├── agent/          # Genie LLM, prompts, tools, memory and orchestration
│   │   ├── api/            # FastAPI route handlers
│   │   ├── core/           # Configuration, JWT and security utilities
│   │   ├── database/       # Database connection and dependencies
│   │   ├── mcp/            # MCP server and token verification
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   ├── services/       # Application and business logic
│   │   ├── workers/        # Background order simulation
│   │   └── main.py         # FastAPI application entry point
│   ├── migrations/         # Alembic database migrations
│   ├── scripts/            # Seed and utility scripts
│   └── requirements.txt
├── dataset/                # Restaurant, dish and intent data
├── frontend/               # Next.js application
├── docker-compose.yml      # Local PostgreSQL service
└── README.md
```

## Getting Started

### Prerequisites

- Python (use the version configured for the backend)
- Node.js and npm
- Docker Desktop (for the local PostgreSQL service)
- A Groq API key for Genie AI features

### 1. Clone the repository

```bash
git clone https://github.com/Kavinkumar-S08/twiggy-genie.git
cd twiggy-genie
```

### 2. Start PostgreSQL

From the repository root:

```bash
docker compose up -d postgres
```

The Compose file publishes PostgreSQL on host port `5433`. Use the credentials and database name configured in your local Compose environment. For production, use a managed PostgreSQL database and separate credentials.

### 3. Configure the backend

Create a `.env` file inside `backend/` and provide the environment variables required by the backend configuration.

Typical settings include:

```env
DATABASE_URL=your_postgresql_connection_url
CHECKPOINT_DATABASE_URL=your_checkpoint_database_url
JWT_SECRET_KEY=replace_with_a_long_random_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
GROQ_API_KEY=your_groq_api_key
```

Use the exact variable names expected by the configuration modules. Keep real credentials in local environment files or your deployment provider's secret settings. Never commit API keys, database URLs, or production secrets.

Install backend dependencies and start the API:

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

Then install and run:

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The local API is available at `http://127.0.0.1:8000`. Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

Apply database migrations from the backend directory when setting up or updating the schema:

```bash
alembic upgrade head
```

### 4. Configure the frontend

Open a second terminal:

```bash
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Start the development server:

```bash
npm run dev
```

Open `http://localhost:3000` in your browser.

## Deployment

The production deployment is organized as three services:

- **Frontend:** deploy the `frontend/` directory as a Next.js project on Vercel.
- **Backend:** deploy the `backend/` directory as a Python web service on Render.
- **Database:** use a managed PostgreSQL database such as Neon.

Set `NEXT_PUBLIC_API_URL` in the Vercel project environment to the public backend URL. Configure backend secrets such as `DATABASE_URL`, `CHECKPOINT_DATABASE_URL`, `JWT_SECRET_KEY`, and `GROQ_API_KEY` in Render. Configure the backend CORS allowlist with the deployed frontend origin.

Do not expose the Groq API key or database credentials through frontend environment variables. Only values intentionally designed to be public should use the `NEXT_PUBLIC_` prefix.

## Main Backend API Areas

The API is organized by feature. The interactive Swagger documentation at `/docs` is the source of truth for the current routes and request schemas.

| Area | Responsibility |
|---|---|
| Authentication | User registration and login |
| Restaurants | Restaurant discovery and listing |
| Menu | Restaurant menu and dish data |
| Cart | Cart items and quantity management |
| Checkout | Order creation and checkout operations |
| Orders | Order retrieval and status |
| Genie | Conversational assistant and streamed responses |
| Evaluation | Assistant evaluation/token-related operations |

## Data and Configuration Notes

- The `dataset/` directory contains restaurant, dish, and intent data used by the project.
- Database schema changes are managed with Alembic migrations.
- The local Docker Compose configuration is intended for development; do not reuse local credentials in production.
- The order simulator is implemented as a backend worker. Its behavior is controlled by backend configuration.
- Keep environment files and generated database backups out of source control.

## Documentation

- [System architecture](ARCHITECTURE.md)
- [Frontend application](frontend/README.md)
- [FastAPI interactive documentation](http://127.0.0.1:8000/docs) when the backend is running

## License

No license has been specified yet. Unless a license is added to this repository, standard copyright applies to the source code.
