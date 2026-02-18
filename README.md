# Personal Voice Assistant

A secure, modular personal voice assistant system capable of executing PC commands via voice, with a web-based management interface and audit logging.

## Project Structure

- **backend/**: FastAPI backend service for orchestration, NLU processing, and user management.
- **client/**: Python-based PC client for capturing audio and executing commands.
- **web/**: Next.js web management panel.
- **ml/**: Machine Learning and NLU resources (models, training scripts).

## Setup

Follow these steps to run the Personal Voice Assistant:

### 1. Backend

The backend is responsible for API, Database, and NLU processing.

1.  Navigate to the project root: `cd /home/abdullahismailov/Projects/aifinal`
2.  Install dependencies (if not done): `pip install -r backend/requirements.txt`
3.  Initialize Database (creates test user `client_user`): `python backend/init_db.py`
4.  Run Server: `python -m uvicorn backend.app.main:app --port 8000 --reload`
    - View API Docs: `http://localhost:8000/docs`

### 2. PC Client

The client connects to the backend and simulates command execution.

1.  Install dependencies (if not done): `pip install -r client/requirements.txt`
2.  Run Client: `python client/src/main.py`
    - Type commands like "open calculator", "search for python", "shutdown".
    - Type "exit" to quit.

### 3. Web Management Panel

The web panel displays audit logs.

1.  Navigate to web directory: `cd web`
2.  Install dependencies (if not done): `npm install`
3.  Run Dev Server: `npm run dev`
    - Open `http://localhost:3000` in your browser.

