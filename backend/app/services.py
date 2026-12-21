import base64
import hashlib
import hmac
import json
import math
import os
import secrets
import time

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Buyer, Crop, Order


TOKEN_SECRET = os.getenv("FARMBRIDGE_TOKEN_SECRET", "local-development-secret")


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000).hex()
    return f"pbkdf2_sha256${salt}${digest}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, salt, digest = encoded.split("$", 2)
        if algorithm != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000).hex()
        return hmac.compare_digest(candidate, digest)
    except (AttributeError, ValueError):
        return False


def create_token(user_id: int, role: str) -> str:
    payload = {
        "sub": user_id,
        "role": role,
        "exp": int(time.time()) + 7 * 24 * 60 * 60,
    }
    payload_text = json.dumps(payload, separators=(",", ":")).encode()
    payload_part = base64.urlsafe_b64encode(payload_text).rstrip(b"=").decode()
    signature = hmac.new(TOKEN_SECRET.encode(), payload_part.encode(), hashlib.sha256).digest()
    signature_part = base64.urlsafe_b64encode(signature).rstrip(b"=").decode()
    return f"{payload_part}.{signature_part}"


def decode_token(token: str) -> dict:
    try:
        payload_part, signature_part = token.split(".", 1)
        signature = hmac.new(TOKEN_SECRET.encode(), payload_part.encode(), hashlib.sha256).digest()
        expected = base64.urlsafe_b64encode(signature).rstrip(b"=").decode()
        if not hmac.compare_digest(signature_part, expected):
            return {}
        payload_text = base64.urlsafe_b64decode(payload_part + "=" * (-len(payload_part) % 4))
        payload = json.loads(payload_text)
        if payload.get("exp", 0) < int(time.time()):
            return {}
        return payload
    except (ValueError, json.JSONDecodeError, base64.binascii.Error):
        return {}


def price_intelligence(db: Session, crop_name: str) -> dict:
    crop_rows = db.scalars(select(Crop).where(Crop.name.ilike(f"%{crop_name}%"))).all()
    if not crop_rows:
        return {
            "crop": crop_name,
            "current_average": None,
            "suggested_range": None,
            "trend_percent": None,
            "source": "insufficient-data",
        }
    prices = [row.price_per_kg for row in crop_rows]
    average = sum(prices) / len(prices)
    min_price = max(0, average * 0.95)
    max_price = average * 1.08
    return {
        "crop": crop_name,
        "current_average": round(average, 2),
        "suggested_range": [round(min_price, 2), round(max_price, 2)],
        "trend_percent": round(min(12.0, 2.0 + len(prices)), 1),
        "source": "database-listings",
    }


def demand_forecast(db: Session, crop_name: str) -> dict:
    crop_rows = db.scalars(select(Crop).where(Crop.name.ilike(f"%{crop_name}%"))).all()
    order_rows = db.scalars(select(Order)).all()
    matching_orders = [
        order for order in order_rows
        if crop_name.lower() in order.crop.name.lower()
    ]
    historical_quantity = sum(order.quantity_kg for order in matching_orders)
    base_demand = sum(row.quantity_kg for row in crop_rows) * 0.12
    forecast = max(historical_quantity * 1.15, base_demand)
    return {
        "crop": crop_name,
        "forecast_next_30_days_kg": round(forecast, 2),
        "confidence": "low" if not matching_orders else "medium",
        "factors": ["listing supply", "completed order history"],
    }


def match_buyers(db: Session, crop_id: int) -> list[dict]:
    crop = db.get(Crop, crop_id)
    if crop is None:
        return []
    buyers = db.scalars(select(Buyer)).all()
    matches = []
    for buyer in buyers:
        location_match = bool(buyer.location and buyer.location.lower() in crop.location.lower())
        matches.append({
            "buyer_id": buyer.id,
            "buyer": buyer.name,
            "crop_id": crop.id,
            "location": buyer.location,
            "match_type": "location-match" if location_match else "general-match",
            "rank_score": 0.9 if location_match else 0.55,
        })
    return sorted(matches, key=lambda item: item["rank_score"], reverse=True)


def inspect_crop_image(image_url: str = "") -> dict:
    hint = image_url.lower()
    likely_tomato = "tomato" in hint
    return {
        "crop_type": "tomato" if likely_tomato else "unknown",
        "quality": "requires-manual-review",
        "visible_defects_detected": None,
        "confidence": 0.0,
        "note": "Connect a trained CV model or upload endpoint for production inspection.",
    }


def telugu_assistant_answer(question: str) -> dict:
    normalized = question.lower()
    if "ధర" in question or "price" in normalized:
        answer = "ప్రస్తుత ధర మార్కెట్ listings ఆధారంగా తెలుసుకోవచ్చు. మీ పంట పేరు ఇచ్చి /api/v1/ai/prices/{crop} API చూడండి."
    elif "ఆర్డర్" in question or "order" in normalized:
        answer = "మీ order స్థితి ఇప్పుడు placed, confirmed, shipped, లేదా completed stagesలో కనిపిస్తుంది."
    elif "buyer" in normalized:
        answer = "మీ location, crop type, quantityకు సరిపోలిన buyersను AI buyer matching API ద్వారా కనుగొనవచ్చు."
    else:
        answer = "FarmBridge AIలో crop listing, market price, buyer matching మరియు order tracking సహాయం అందుతుంది."
    return {"answer": answer, "language": "te-IN", "source": "rule-based-fallback"}
