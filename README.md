# Autonomous AI Repository Repair Platform

This project is an autonomous platform that takes a GitHub repository URL, creates a sandbox environment using Docker, uses AI agents to diagnose and repair issues or failures, and submits the fixes.

## Codebase Analysis

### Architecture Overview
1.  **FastAPI Backend (`api` service)**: Handles REST endpoints and WebSocket connections.
    *   `POST /sessions`: Submits a new repository URL for repair. This queues a background Celery task.
    *   `GET /sessions/{session_id}`: Retrieves the current status of the repair session.
    *   `WS /sessions/{session_id}/stream`: WebSocket connection to stream real-time logs from the Celery worker to the client.
2.  **Celery Worker (`worker` service)**: Processes the heavy lifting in the background. It clones repositories, creates isolated Docker environments, runs builds/tests, and utilizes AI agents (via OpenRouter) to attempt repairs.
3.  **PostgreSQL (`postgres` service)**: Relational database to persist session data, repository metadata, and repair logs.
4.  **Redis (`redis` service)**: Used as the message broker for Celery to manage the task queue and potentially for caching.

### Key Technologies
*   **Python 3.12**
*   **FastAPI** for API and WebSockets
*   **Celery** for asynchronous task queuing
*   **SQLAlchemy** & **Alembic** for ORM and database migrations
*   **Docker Compose** for orchestration
*   **Docker SDK for Python** (`docker` package) to orchestrate nested Docker sandbox environments.

---

## Server Setup & Startup Instructions

The easiest way to run the entire stack (API, Worker, Database, Cache) is using Docker Compose.

### Prerequisites
1.  **Docker Desktop** must be installed and running on your system.
2.  Your `backend/.env` file should be properly populated. It must at least contain the necessary external API keys:
    *   `OPENROUTER_API_KEY` (required for AI agents)
    *   `GITHUB_APP_ID`, `GITHUB_APP_PRIVATE_KEY` (if utilizing GitHub integrations)

### Starting the Server using Docker Compose

1.  **Open a Terminal** (PowerShell, Command Prompt, or WSL).
2.  **Navigate to the project root directory** (where `docker-compose.yml` is located):
    ```powershell
    cd c:\Users\PRATEEK\Desktop\Deployer
    ```
3.  **Build and Start the containers**:
    ```powershell
    docker-compose up -d --build
    ```
    *   `-d` runs the containers in detached mode (in the background).
    *   `--build` ensures the images use the latest version of your code and requirements.

### Verifying the Setup

*   **API Documentation**: Once running, open your browser and navigate to [http://localhost:8000/docs](http://localhost:8000/docs) to see the interactive Swagger UI for your API.
*   **Check Logs**: If something isn't working, check the logs for all services:
    ```powershell
    docker-compose logs -f
    ```
    *(To check a specific service, append its name, e.g., `docker-compose logs -f api` or `docker-compose logs -f worker`)*

### Stopping the Server
To stop the services while preserving the database data:
```powershell
docker-compose down
```
To stop the services and **destroy** the database volume (useful if you need a clean slate):
```powershell
docker-compose down -v
```

### Local Development (Without Docker for Backend)
If you prefer running the backend locally for debugging:
1. Ensure PostgreSQL and Redis are running (you can start just them via `docker-compose up -d postgres redis`).
2. Create a virtual environment: `python -m venv backend/venv`
3. Activate it: `backend\venv\Scripts\activate`
4. Install dependencies: `pip install -r backend/requirements.txt`
5. Run the API: `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000` (Make sure your `main.py` is properly configured).
6. Run Celery: `celery -A app.tasks.worker worker --loglevel=info` (Note: Celery is not natively supported on Windows, so running the worker inside Docker is highly recommended).
