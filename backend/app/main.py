import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import Base, SessionLocal, engine
from .models import Buyer, Crop, Farmer, Order
from .services import (
    create_token,
    decode_token,
    demand_forecast,
    hash_password,
    inspect_crop_image,
    match_buyers,
    price_intelligence,
    telugu_assistant_answer,
    verify_password,
)


def ensure_sqlite_columns():
    if not str(engine.url).startswith("sqlite"):
        return

    migrations = {
        "farmers": [
            ("email", "VARCHAR(254)"),
            ("password_hash", "VARCHAR(255)"),
            ("phone", "VARCHAR(30)"),
        ],
        "buyers": [
            ("password_hash", "VARCHAR(255)"),
            ("phone", "VARCHAR(30)"),
            ("location", "VARCHAR(200)"),
        ],
        "orders": [
            ("delivery_status", "VARCHAR(30)"),
            ("payment_status", "VARCHAR(30)"),
        ],
    }

    with engine.begin() as connection:
        for table_name, columns in migrations.items():
            existing = {
                row[1]
                for row in connection.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
            }
            for column_name, column_type in columns:
                if column_name not in existing:
                    default = "'pending'" if table_name == "orders" else "''"
                    connection.execute(text(
                        f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type} NOT NULL DEFAULT {default}"
                    ))

        if "email" in {row[1] for row in connection.execute(text("PRAGMA table_info(farmers)")).fetchall()}:
            for row in connection.execute(text("SELECT id, name, email FROM farmers")).fetchall():
                farmer_id, farmer_name, email = row
                if not email:
                    generated_email = f"farmer{farmer_id}@demo.local"
                    connection.execute(
                        text("UPDATE farmers SET email = :email WHERE id = :id"),
                        {"email": generated_email, "id": farmer_id},
                    )


def initialize_database():
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_columns()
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
                farmer = Farmer(
                    name=farmer_name,
                    location=location,
                    email=f"{farmer_name.lower().replace(' ', '.')}@demo.local",
                    password_hash=hash_password("demo1234"),
                )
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


bearer_scheme = HTTPBearer(auto_error=False)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://127.0.0.1:5173,http://localhost:5173").split(",")
    if origin.strip()
]
app.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])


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
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = None
    location: str | None = None


class FarmerRegistration(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)
    location: str
    phone: str | None = None


class LoginRequest(BaseModel):
    email: str
    password: str


class OrderRequest(BaseModel):
    crop_id: int = Field(gt=0)
    quantity_kg: float = Field(gt=0)


class OrderStatusRequest(BaseModel):
    status: str | None = Field(default=None, pattern=r"^(placed|confirmed|completed|cancelled)$")
    delivery_status: str | None = Field(default=None, pattern=r"^(pending|preparing|shipped|delivered|cancelled)$")
    payment_status: str | None = Field(default=None, pattern=r"^(pending|paid|refunded|failed)$")


class AssistantRequest(BaseModel):
    question: str = Field(min_length=2)


class CropInspectionRequest(BaseModel):
    image_url: str = ""


class CropUpdate(BaseModel):
    quantity_kg: float | None = Field(default=None, gt=0)
    price_per_kg: float | None = Field(default=None, gt=0)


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


def current_identity(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    payload = decode_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    return payload


def require_role(role: str):
    def dependency(identity: dict = Depends(current_identity)):
        if identity.get("role") != role:
            raise HTTPException(status_code=403, detail=f"{role.title()} access required")
        return identity
    return dependency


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
def create_listing(
    payload: CropListing,
    db: Session = Depends(get_db),
    identity: dict = Depends(require_role("farmer")),
):
    farmer = db.get(Farmer, int(identity["sub"]))
    if farmer is None:
        raise HTTPException(status_code=401, detail="Farmer account not found")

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


@app.patch("/api/v1/listings/{crop_id}")
def update_listing(
    crop_id: int,
    payload: CropUpdate,
    db: Session = Depends(get_db),
    identity: dict = Depends(require_role("farmer")),
):
    crop = db.get(Crop, crop_id)
    if crop is None:
        raise HTTPException(status_code=404, detail="Crop not found")
    if crop.farmer_id != int(identity["sub"]):
        raise HTTPException(status_code=403, detail="You do not own this crop")
    if payload.quantity_kg is not None:
        crop.quantity_kg = payload.quantity_kg
    if payload.price_per_kg is not None:
        crop.price_per_kg = payload.price_per_kg
    db.commit()
    db.refresh(crop)
    return get_listing_response(crop)


@app.delete("/api/v1/listings/{crop_id}", status_code=204)
def delete_listing(
    crop_id: int,
    db: Session = Depends(get_db),
    identity: dict = Depends(require_role("farmer")),
):
    crop = db.get(Crop, crop_id)
    if crop is None:
        raise HTTPException(status_code=404, detail="Crop not found")
    if crop.farmer_id != int(identity["sub"]):
        raise HTTPException(status_code=403, detail="You do not own this crop")
    if crop.orders:
        raise HTTPException(status_code=409, detail="Cannot delete a crop that has orders")
    db.delete(crop)
    db.commit()


@app.post("/api/v1/buyers", status_code=201)
def register_buyer(payload: BuyerRegistration, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if db.scalar(select(Buyer).where(Buyer.email == email)):
        raise HTTPException(status_code=409, detail="A buyer with this email already exists")

    buyer = Buyer(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        phone=payload.phone,
        location=payload.location,
    )
    db.add(buyer)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A buyer with this email already exists")
    db.refresh(buyer)
    return {"id": buyer.id, "name": buyer.name, "email": buyer.email}


@app.post("/api/v1/auth/farmer/register", status_code=201)
def register_farmer(payload: FarmerRegistration, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if db.scalar(select(Farmer).where(Farmer.email == email)):
        raise HTTPException(status_code=409, detail="A farmer with this email already exists")
    farmer = Farmer(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        location=payload.location.strip(),
        phone=payload.phone,
    )
    db.add(farmer)
    db.commit()
    db.refresh(farmer)
    return {"id": farmer.id, "name": farmer.name, "email": farmer.email, "role": "farmer", "token": create_token(farmer.id, "farmer")}


@app.post("/api/v1/auth/buyer/register", status_code=201)
def register_auth_buyer(payload: BuyerRegistration, db: Session = Depends(get_db)):
    result = register_buyer(payload, db)
    buyer = db.get(Buyer, result["id"])
    return {**result, "role": "buyer", "token": create_token(buyer.id, "buyer")}


@app.post("/api/v1/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    farmer = db.scalar(select(Farmer).where(Farmer.email == email))
    if farmer and verify_password(payload.password, farmer.password_hash):
        return {"id": farmer.id, "name": farmer.name, "email": farmer.email, "role": "farmer", "token": create_token(farmer.id, "farmer")}
    buyer = db.scalar(select(Buyer).where(Buyer.email == email))
    if buyer and verify_password(payload.password, buyer.password_hash):
        return {"id": buyer.id, "name": buyer.name, "email": buyer.email, "role": "buyer", "token": create_token(buyer.id, "buyer")}
    raise HTTPException(status_code=401, detail="Invalid email or password")


@app.post("/api/v1/orders", status_code=201)
def place_order(
    payload: OrderRequest,
    db: Session = Depends(get_db),
    identity: dict = Depends(require_role("buyer")),
):
    buyer = db.get(Buyer, int(identity["sub"]))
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
        "delivery_status": order.delivery_status,
        "payment_status": order.payment_status,
    }


@app.get("/api/v1/orders")
def list_orders(
    db: Session = Depends(get_db),
    identity: dict = Depends(current_identity),
):
    statement = select(Order).order_by(Order.created_at.desc())
    if identity["role"] == "buyer":
        statement = statement.where(Order.buyer_id == int(identity["sub"]))
    elif identity["role"] == "farmer":
        statement = statement.join(Crop).where(Crop.farmer_id == int(identity["sub"]))
    else:
        raise HTTPException(status_code=403, detail="Access denied")
    orders = db.scalars(statement).all()
    return [{
        "id": order.id,
        "buyer_id": order.buyer_id,
        "buyer": order.buyer.name,
        "crop_id": order.crop_id,
        "crop": order.crop.name,
        "quantity_kg": order.quantity_kg,
        "total_price": order.total_price,
        "status": order.status,
        "delivery_status": order.delivery_status,
        "payment_status": order.payment_status,
        "created_at": order.created_at,
    } for order in orders]


@app.patch("/api/v1/orders/{order_id}/status")
def update_order_status(
    order_id: int,
    payload: OrderStatusRequest,
    db: Session = Depends(get_db),
    identity: dict = Depends(require_role("farmer")),
):
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    crop = db.get(Crop, order.crop_id)
    if crop is None or crop.farmer_id != int(identity["sub"]):
        raise HTTPException(status_code=403, detail="You do not own this order")
    if payload.status:
        order.status = payload.status
    if payload.delivery_status:
        order.delivery_status = payload.delivery_status
    if payload.payment_status:
        order.payment_status = payload.payment_status
    db.commit()
    db.refresh(order)
    return {"id": order.id, "status": order.status, "delivery_status": order.delivery_status, "payment_status": order.payment_status}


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


@app.get("/api/v1/ai/prices/{crop}")
def ai_prices(crop: str, db: Session = Depends(get_db)):
    return price_intelligence(db, crop)


@app.get("/api/v1/ai/demand/{crop}")
def ai_demand(crop: str, db: Session = Depends(get_db)):
    return demand_forecast(db, crop)


@app.get("/api/v1/ai/matches/{crop_id}")
def ai_matches(crop_id: int, db: Session = Depends(get_db)):
    matches = match_buyers(db, crop_id)
    if not matches:
        raise HTTPException(status_code=404, detail="Crop not found")
    return matches


@app.post("/api/v1/ai/crop-inspection")
def ai_crop_inspection(payload: CropInspectionRequest):
    return inspect_crop_image(payload.image_url)


@app.post("/api/v1/ai/assistant")
def ai_assistant(payload: AssistantRequest):
    return telugu_assistant_answer(payload.question)


@app.get("/api/v1/logistics/route")
def logistics_route(origin: str, destination: str):
    return {
        "origin": origin,
        "destination": destination,
        "estimated_distance_km": 68,
        "optimized_stops": [origin, destination],
        "note": "Configure a routing provider for live map distance and route optimization.",
    }


@app.get("/api/v1/me")
def get_me(identity: dict = Depends(current_identity)):
    return identity


@app.get("/api/v1/dashboard")
def dashboard(db: Session = Depends(get_db), identity: dict = Depends(current_identity)):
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
