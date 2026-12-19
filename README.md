# FarmBridge AI

A direct farmer-to-consumer marketplace MVP built with React, Vite, FastAPI, and an SQLite-ready architecture.

## Features

- Responsive crop marketplace
- Crop and location search
- Save/favorite listings
- Telugu/English language control
- Market price insight panel
- FastAPI listing, price, health, and dashboard endpoints
- Docker Compose setup

## Run locally

### Frontend

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173`.

### Backend

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs: `http://localhost:8000/docs`

## Docker

```powershell
docker compose up --build
```

## Next implementation steps

Replace demo data and estimates with PostgreSQL models, authenticated user flows, trained price/demand models, matching logic, computer vision grading, route optimization, and LLM/RAG assistant integration.
