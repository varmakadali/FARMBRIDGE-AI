from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="FarmBridge AI", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class CropListing(BaseModel):
    name: str = Field(min_length=2)
    location: str
    quantity_kg: float = Field(gt=0)
    price_per_kg: float = Field(gt=0)
    seller: str

listings = [
    {"id": 1, "name": "Tomatoes", "location": "Guntur, AP", "quantity_kg": 2400, "price_per_kg": 38, "seller": "Ramesh Reddy"},
    {"id": 2, "name": "Red onions", "location": "Nashik, MH", "quantity_kg": 1800, "price_per_kg": 32, "seller": "Patil Farms"},
]
next_id = 3

@app.get("/api/v1/health")
def health():
    return {"status": "ok", "service": "FarmBridge AI"}

@app.get("/api/v1/listings")
def get_listings(search: str = ""):
    search = search.lower()
    return [item for item in listings if not search or search in item["name"].lower() or search in item["location"].lower()]

@app.post("/api/v1/listings", status_code=201)
def create_listing(payload: CropListing):
    global next_id
    listing = {"id": next_id, **payload.model_dump()}
    listings.append(listing)
    next_id += 1
    return listing

@app.get("/api/v1/prices/{crop}")
def crop_price(crop: str):
    crop_rows = [item for item in listings if item["name"].lower() == crop.lower()]
    if not crop_rows:
        raise HTTPException(status_code=404, detail="No market data available for this crop")
    prices = [item["price_per_kg"] for item in crop_rows]
    average = sum(prices) / len(prices)
    return {"crop": crop.title(), "current_average": round(average, 2), "suggested_range": [round(average * 0.95, 2), round(average * 1.05, 2)], "note": "Demo estimate; replace with trained price model."}

@app.get("/api/v1/dashboard")
def dashboard():
    quantity = sum(item["quantity_kg"] for item in listings)
    average_price = sum(item["price_per_kg"] for item in listings) / len(listings)
    return {"farmers": 128, "buyers": 64, "active_listings": len(listings), "quantity_kg": quantity, "average_price": round(average_price, 2), "orders_completed": 342}
