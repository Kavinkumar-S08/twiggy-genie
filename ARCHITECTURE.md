# Twiggy Genie — System Architecture

This document describes the current high-level architecture of Twiggy Genie based on the repository structure and application components.

## 1. System Overview

Twiggy Genie follows a frontend/backend architecture:

- The **Next.js client** provides the user interface and calls the backend over HTTP.
- The **FastAPI application** exposes feature APIs, validates requests, applies authentication, and coordinates application services.
- **PostgreSQL** stores users, restaurants, dishes, carts, checkout/order data, and assistant checkpoint data.
- The **Genie agent layer** connects the conversational interface to a Groq-hosted chat model and application tools.
- The **MCP server** provides a structured tool interface for supported backend operations.
- A background **order simulator** handles order-status progression independently of the main page interaction.

## 2. High-Level Component Diagram

```mermaid
flowchart TB
    User[User]
    Browser[Next.js Frontend]
    API[FastAPI Application]
    Auth[Authentication and JWT]
    Services[Application Services]
    DB[(PostgreSQL)]
    Agent[Genie Agent]
    LLM[Groq Chat Model]
    Tools[Agent Tools]
    MCP[MCP Server]
    Worker[Order Simulator]

    User --> Browser
    Browser -->|HTTP / streaming HTTP| API
    API --> Auth
    API --> Services
    Services --> DB
    API --> Agent
    Agent --> LLM
    Agent --> Tools
    Tools --> Services
    MCP --> Tools
    Worker --> DB
    Agent --> DB
```

The diagram is a logical view. Exact call paths and enabled tools are defined by the implementation in `backend/app/`.

## 3. Frontend Layer

**Location:** `frontend/`

The frontend is a Next.js application built with React and TypeScript. It is responsible for:

- Rendering the food discovery and ordering experience.
- Collecting user input and calling backend API endpoints.
- Managing client-side interaction state such as selected restaurants, menu items, and cart interactions.
- Presenting authentication, checkout, order information, and Genie assistant responses.
- Reading the backend base URL from `NEXT_PUBLIC_API_URL`.

The frontend does not need the Groq API key. AI requests are sent to the backend, which owns model access.

## 4. Backend Layer

**Location:** `backend/app/`

The backend is organized into feature and responsibility-based modules.

### 4.1 Application entry point

`main.py` creates the FastAPI application, registers middleware such as CORS, and includes the API routers.

### 4.2 API routes

**Location:** `backend/app/api/`

Route modules separate HTTP concerns by feature:

- `auth.py` — authentication endpoints.
- `restaurants.py` — restaurant discovery.
- `menu.py` — menu and dish endpoints.
- `cart.py` — cart operations.
- `checkout.py` — checkout workflow.
- `orders.py` — order retrieval and related operations.
- `genie.py` — conversational assistant endpoints, including streaming.
- `evaluation.py` — evaluation-related endpoints.

Routes validate incoming data, obtain dependencies such as the database session and authenticated user, and delegate business operations to the appropriate service or agent module.

### 4.3 Services

**Location:** `backend/app/services/`

Services contain application and business logic so route handlers do not need to own the full workflow. The repository includes services for authentication, restaurants, menus, carts, checkout, orders, and evaluation.

### 4.4 Data models and schemas

- `models/` contains SQLAlchemy database models.
- `schemas/` contains Pydantic schemas used to validate and serialize API data.

This separation keeps database representation distinct from the API request and response contracts.

### 4.5 Database and migrations

**Locations:** `backend/app/database/`, `backend/migrations/`

SQLAlchemy is used for database access. Alembic manages schema migrations. PostgreSQL is used in local development and in the deployed environment.

The application uses database configuration from environment variables. The agent checkpoint connection is configured separately through `CHECKPOINT_DATABASE_URL`.

## 5. Genie AI Agent Architecture

**Location:** `backend/app/agent/`

The Genie assistant is a backend-owned agent workflow. The browser sends a user message to the Genie API; the backend coordinates model interaction, tools, and conversation state.

Key modules:

| Module | Responsibility |
|---|---|
| `config.py` | Agent and model configuration |
| `llm.py` | ChatGroq model initialization |
| `prompts.py` | System instructions and task prompts |
| `schemas.py` | Structured data contracts used by the agent |
| `tools.py` | Functions exposed to the agent as tools |
| `mcp_client.py` | MCP client integration |
| `memory.py` | Conversation memory/checkpoint integration |
| `orchestrator.py` | Coordinates the agent workflow |

### Request lifecycle

A typical assistant interaction follows this logical sequence:

1. The user submits a message in the frontend.
2. The frontend sends the message to the Genie API, with the required authentication context.
3. The API route validates the request and resolves the user/session context.
4. The orchestrator prepares the agent input and conversation configuration.
5. The agent invokes the configured Groq chat model.
6. When required, the agent uses available application tools to retrieve or act on project data.
7. Conversation state is read or persisted through the memory/checkpoint layer.
8. The backend streams or returns the assistant response to the frontend.
9. The frontend renders the response.

The actual tool selection and execution order depend on the prompt, agent graph, and user request. The sequence above is the conceptual lifecycle rather than a guarantee that every request invokes every component.

## 6. MCP Integration

**Location:** `backend/app/mcp/`

The repository contains an MCP server, authentication support, and token verification.

MCP (Model Context Protocol) provides a standardized way for an AI client or agent to discover and invoke supported tools. In this project, MCP complements the agent's tool layer by exposing selected application capabilities through a protocol interface.

Authentication and token verification are handled in the MCP module. The MCP server and the normal FastAPI routes are separate interfaces into backend capabilities; they should not be treated as separate databases.

## 7. Authentication and Request Security

Authentication-related code is located in:

- `backend/app/core/jwt.py`
- `backend/app/core/security.py`
- `backend/app/api/auth.py`
- `backend/app/api/dependencies.py`

The application uses JWT-based authentication for protected operations. Backend dependencies resolve the current user for routes that require an authenticated session.

Security boundaries:

- Password and token handling remain on the backend.
- The frontend receives only the authentication data needed by the client.
- Database credentials and the Groq API key are server-side environment variables.
- CORS should allow only the intended frontend origins in deployed environments.
- MCP requests use the token-verification mechanisms implemented in the MCP module.

## 8. Order Processing

Checkout and order behavior are implemented in the checkout and order services, with persistence in PostgreSQL.

The repository also contains:

`backend/app/workers/order_simulator.py`

The order simulator is responsible for background order-status progression. Its timing is configurable through backend environment settings. It updates persisted order state so that the application can retrieve and display the current status.

The simulator is an application worker, not a replacement for the checkout API or database.

## 9. Database Model Areas

The SQLAlchemy model package includes entities for:

- Users and user profiles.
- Restaurants and dishes.
- Carts and cart items.
- Checkout records.
- Orders and order items.

The exact relationships, constraints, and field definitions are maintained in `backend/app/models/` and the Alembic migration history.

## 10. Deployment Architecture

The deployed application uses independently hosted frontend, backend, and database services.

```mermaid
flowchart LR
    Client[Browser]
    Vercel[Vercel<br/>Next.js Frontend]
    Render[Render<br/>FastAPI Backend]
    Neon[(Neon<br/>PostgreSQL)]
    Groq[Groq<br/>LLM API]

    Client --> Vercel
    Vercel -->|HTTPS API requests| Render
    Render --> Neon
    Render -->|Server-side model requests| Groq
```

### Environment configuration

| Variable | Used by | Purpose |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | Frontend | Public base URL of the backend API |
| `DATABASE_URL` | Backend | Application PostgreSQL connection |
| `CHECKPOINT_DATABASE_URL` | Backend agent | Agent checkpoint/memory database connection |
| `GROQ_API_KEY` | Backend | Authenticates requests to Groq |
| `JWT_SECRET_KEY` | Backend | Signs/verifies JWTs |
| `JWT_ALGORITHM` | Backend | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Backend | Access-token lifetime |

Use the variable names required by the current configuration code. Additional worker and application settings may be configured in the backend environment.

### Deployment responsibilities

- **Vercel** builds and serves the Next.js frontend.
- **Render** runs the FastAPI backend.
- **Neon** hosts PostgreSQL.
- **Groq** provides the language-model API used by Genie.

The Groq key and database URLs must never be placed in public frontend variables.

## 11. Local Development Architecture

For local development, Docker Compose starts PostgreSQL. The FastAPI backend and Next.js frontend are run as separate development processes.

```text
Developer machine
├── Next.js development server
│   └── http://localhost:3000
├── FastAPI development server
│   └── http://localhost:8000
└── Docker Compose
    └── PostgreSQL
        └── host port 5433
```

The local frontend points to the local backend through `NEXT_PUBLIC_API_URL`. The backend connects to the PostgreSQL service using its configured database URL.

## 12. Design Principles

- **Separation of concerns:** UI, HTTP routes, services, data models, and agent orchestration have distinct responsibilities.
- **Backend-owned integrations:** model credentials and database access stay on the server.
- **Modular feature organization:** API and service modules are grouped by application capability.
- **Persistent state:** business data and assistant checkpoint state are stored in PostgreSQL.
- **Protocol-based tools:** MCP provides a standard interface for supported tool integrations.
- **Environment-based configuration:** local and production deployments use different environment values without hardcoding secrets.

## 13. Source of Truth

This document is an architectural overview. For implementation details, refer to the corresponding source files:

- `backend/app/main.py`
- `backend/app/api/`
- `backend/app/agent/`
- `backend/app/mcp/`
- `backend/app/services/`
- `backend/app/models/`
- `backend/app/workers/order_simulator.py`
- `backend/migrations/`
- `frontend/`

Update this document when the architecture, deployment topology, or major integrations change.
