from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import Base, SessionLocal, engine
from .models import Buyer, Crop, Farmer, Order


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


class BuyerRegistration(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(
        min_length=5,
        max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )


class OrderRequest(BaseModel):
    buyer_id: int = Field(gt=0)
    crop_id: int = Field(gt=0)
    quantity_kg: float = Field(gt=0)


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


@app.post("/api/v1/buyers", status_code=201)
def register_buyer(payload: BuyerRegistration, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if db.scalar(select(Buyer).where(Buyer.email == email)):
        raise HTTPException(status_code=409, detail="A buyer with this email already exists")

    buyer = Buyer(name=payload.name.strip(), email=email)
    db.add(buyer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A buyer with this email already exists")
    db.refresh(buyer)
    return {"id": buyer.id, "name": buyer.name, "email": buyer.email}


@app.post("/api/v1/orders", status_code=201)
def place_order(payload: OrderRequest, db: Session = Depends(get_db)):
    buyer = db.get(Buyer, payload.buyer_id)
    if buyer is None:
        raise HTTPException(status_code=404, detail="Buyer not found")

    crop = db.get(Crop, payload.crop_id)
    if crop is None:
        raise HTTPException(status_code=404, detail="Crop not found")

    price_per_kg = crop.price_per_kg
    result = db.execute(
        update(Crop)
        .where(Crop.id == payload.crop_id, Crop.quantity_kg >= payload.quantity_kg)
        .values(quantity_kg=Crop.quantity_kg - payload.quantity_kg)
    )
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Insufficient crop quantity")

    order = Order(
        buyer_id=buyer.id,
        crop_id=crop.id,
        quantity_kg=payload.quantity_kg,
        price_per_kg=price_per_kg,
        total_price=payload.quantity_kg * price_per_kg,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return {
        "id": order.id,
        "buyer_id": order.buyer_id,
        "buyer": order.buyer.name,
        "crop_id": order.crop_id,
        "crop": order.crop.name,
        "quantity_kg": order.quantity_kg,
        "price_per_kg": order.price_per_kg,
        "total_price": order.total_price,
        "status": order.status,
    }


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
    farmer_count = db.scalar(select(func.count()).select_from(Farmer)) or 0
    buyer_count = db.scalar(select(func.count()).select_from(Buyer)) or 0
    order_count = db.scalar(select(func.count()).select_from(Order)) or 0
    completed_order_count = db.scalar(
        select(func.count()).select_from(Order).where(Order.status == "completed")
    ) or 0
    active_listing_count = db.scalar(
        select(func.count()).select_from(Crop).where(Crop.quantity_kg > 0)
    ) or 0
    quantity = db.scalar(
        select(func.coalesce(func.sum(Crop.quantity_kg), 0)).where(Crop.quantity_kg > 0)
    ) or 0
    average_price = db.scalar(
        select(func.avg(Crop.price_per_kg)).where(Crop.quantity_kg > 0)
    ) or 0
    return {
        "farmers": farmer_count,
        "buyers": buyer_count,
        "active_listings": active_listing_count,
        "quantity_kg": quantity,
        "average_price": round(average_price, 2),
        "orders_placed": order_count,
        "orders_completed": completed_order_count,
    }
