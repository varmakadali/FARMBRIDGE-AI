from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .database import Base, SessionLocal, engine
from .models import Crop, Farmer


def initialize_database():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(Crop)):
            return

        demo_crops = [
            ("Tomatoes", "Guntur, AP", 2400, 38, "Ramesh Reddy"),
            ("Red onions", "Nashik, MH", 1800, 32, "Patil Farms"),
        ]
        for name, location, quantity_kg, price_per_kg, farmer_name in demo_crops:
            farmer = db.scalar(
                select(Farmer).where(
                    Farmer.name == farmer_name,
                    Farmer.location == location,
                )
            )
            if farmer is None:
                farmer = Farmer(name=farmer_name, location=location)
                db.add(farmer)
                db.flush()
            db.add(
                Crop(
                    name=name,
                    location=location,
                    quantity_kg=quantity_kg,
                    price_per_kg=price_per_kg,
                    farmer=farmer,
                )
            )
        db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="FarmBridge AI", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


class CropListing(BaseModel):
    name: str = Field(min_length=2)
    location: str
    quantity_kg: float = Field(gt=0)
    price_per_kg: float = Field(gt=0)
    seller: str


def get_listing_response(crop: Crop):
    return {
        "id": crop.id,
        "name": crop.name,
        "location": crop.location,
        "quantity_kg": crop.quantity_kg,
        "price_per_kg": crop.price_per_kg,
        "seller": crop.farmer.name,
    }


def get_db():
    with SessionLocal() as db:
        yield db


@app.get("/api/v1/health")
def health():
    return {"status": "ok", "service": "FarmBridge AI"}


@app.get("/api/v1/listings")
def get_listings(search: str = "", db: Session = Depends(get_db)):
    statement = select(Crop).order_by(Crop.id)
    if search:
        search_pattern = f"%{search.strip()}%"
        statement = statement.where(
            func.lower(Crop.name).like(search_pattern.lower())
            | func.lower(Crop.location).like(search_pattern.lower())
        )
    return [get_listing_response(crop) for crop in db.scalars(statement).all()]


@app.post("/api/v1/listings", status_code=201)
def create_listing(payload: CropListing, db: Session = Depends(get_db)):
    farmer = db.scalar(
        select(Farmer).where(
            Farmer.name == payload.seller,
            Farmer.location == payload.location,
        )
    )
    if farmer is None:
        farmer = Farmer(name=payload.seller, location=payload.location)
        db.add(farmer)
        db.flush()

    crop = Crop(
        name=payload.name,
        location=payload.location,
        quantity_kg=payload.quantity_kg,
        price_per_kg=payload.price_per_kg,
        farmer=farmer,
    )
    db.add(crop)
    db.commit()
    db.refresh(crop)
    return get_listing_response(crop)


@app.get("/api/v1/prices/{crop}")
def crop_price(crop: str, db: Session = Depends(get_db)):
    crop_rows = db.scalars(
        select(Crop).where(func.lower(Crop.name) == crop.lower())
    ).all()
    if not crop_rows:
        raise HTTPException(status_code=404, detail="No market data available for this crop")
    prices = [item.price_per_kg for item in crop_rows]
    average = sum(prices) / len(prices)
    return {"crop": crop.title(), "current_average": round(average, 2), "suggested_range": [round(average * 0.95, 2), round(average * 1.05, 2)], "note": "Demo estimate; replace with trained price model."}


@app.get("/api/v1/dashboard")
def dashboard(db: Session = Depends(get_db)):
    listings = db.scalars(select(Crop)).all()
    quantity = sum(item.quantity_kg for item in listings)
    average_price = (
        sum(item.price_per_kg for item in listings) / len(listings)
        if listings
        else 0
    )
    return {"farmers": 128, "buyers": 64, "active_listings": len(listings), "quantity_kg": quantity, "average_price": round(average_price, 2), "orders_completed": 342}
