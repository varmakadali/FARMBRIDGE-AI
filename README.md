# FarmBridge AI

A direct farmer-to-consumer marketplace MVP built with React, Vite, FastAPI, SQLAlchemy, and Docker Compose.

## What is implemented

- Responsive crop marketplace UI
- English/Telugu language toggle
- Crop-name and location search
- Crop card and saved/favorite controls
- Market-price insight panel
- FastAPI health check
- SQLite-backed crop, farmer, buyer, and order records
- Buyer registration and stock-aware order placement
- Real database row counts for dashboard metrics
- Average crop-price and suggested-price range endpoints
- Demo marketplace dashboard metrics

## Technology stack

| Area | Technology |
| --- | --- |
| Frontend | React 18, Vite 5, Lucide icons |
| Backend | FastAPI, Pydantic, Uvicorn |
| Data | SQLAlchemy with SQLite persistence by default |
| Deployment | Docker and Docker Compose |

## Project structure

```text
frontend/   React marketplace interface
backend/    FastAPI application and SQLite database
  app/      API routes, database setup, and farmer/crop models
docker-compose.yml
```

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

Open the API documentation at `http://localhost:8000/docs`.
By default, the SQLite database is created as `backend/farmbridge.db`.

## Run with Docker Compose

```powershell
docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`
- API documentation: `http://localhost:8000/docs`
- SQLite data is persisted under `backend/data/` on the host.

## API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/v1/health` | Health check |
| GET | `/api/v1/listings` | Search and list crops |
| POST | `/api/v1/listings` | Create a crop listing |
| POST | `/api/v1/buyers` | Register a buyer |
| POST | `/api/v1/orders` | Place an order and reduce available crop stock |
| GET | `/api/v1/prices/{crop}` | Get demo average and suggested price range |
| GET | `/api/v1/dashboard` | Get real marketplace row counts and inventory totals |

Example listing request:

```json
{
  "name": "Rice",
  "location": "Vijayawada, AP",
  "quantity_kg": 5000,
  "price_per_kg": 42,
  "seller": "Krishna Farms"
}
```

## Current limitations

- Frontend crop cards use demo data rather than live backend listings.
- The order endpoint does not yet add authentication or payment processing.
- No authentication or payment flow is implemented.
- Market prices and dashboard metrics are demo values.
- Set `DATABASE_URL` to use a PostgreSQL connection instead of SQLite.

## Planned improvements

- Add farmer, buyer, and admin authentication
- Connect the React UI to backend APIs
- Add trained price and demand prediction models
- Add crop matching and order management
- Add computer-vision crop grading
- Add route and delivery optimization
- Add an LLM/RAG farming assistant
