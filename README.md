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
- Secure farmer and buyer registration with PBKDF2 password hashing
- JWT login sessions and role-based route access
- Farmer-owned crop operations and buyer-owned order operations
- Stock-aware order placement and order/delivery/payment status updates
- Live React marketplace integration
- Database row counts and inventory dashboard metrics
- Price, demand, buyer matching, logistics, crop-inspection, and Telugu assistant API foundations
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
| POST | `/api/v1/auth/farmer/register` | Register a farmer account |
| POST | `/api/v1/auth/buyer/register` | Register a buyer account |
| POST | `/api/v1/auth/login` | Login as farmer or buyer and receive a JWT |
| GET | `/api/v1/me` | Read the authenticated JWT identity |
| PATCH | `/api/v1/listings/{crop_id}` | Farmer updates an owned crop listing |
| DELETE | `/api/v1/listings/{crop_id}` | Farmer deletes an owned crop without orders |
| POST | `/api/v1/orders` | Buyer places an order and reduces available crop stock |
| GET | `/api/v1/orders` | List orders |
| PATCH | `/api/v1/orders/{order_id}/status` | Update order, delivery, or payment status |
| GET | `/api/v1/ai/prices/{crop}` | Database-backed price intelligence |
| GET | `/api/v1/ai/demand/{crop}` | Demand forecast baseline |
| GET | `/api/v1/ai/matches/{crop_id}` | Rank registered buyers for a crop |
| POST | `/api/v1/ai/crop-inspection` | Crop inspection service interface |
| POST | `/api/v1/ai/assistant` | Telugu and English assistant fallback |
| GET | `/api/v1/logistics/route` | Logistics routing response interface |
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

- The production CV module requires trained model weights and an image upload/inference service.
- Live demand, matching, routing, and assistant quality improve when real datasets and providers are configured.
- Payment processing requires a provider integration and credentials.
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
