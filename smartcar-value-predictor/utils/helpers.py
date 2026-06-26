"""General helper utilities for formatting, uploads, and market handling."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict
from uuid import uuid4

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

MARKETS: Dict[str, Dict[str, str]] = {
    "pakistan": {
        "label": "Pakistan Market",
        "region": "Pakistan",
        "currency": "PKR",
        "price_column": "price_pkr",
        "symbol": "PKR",
        "flag": "🇵🇰",
    },
    "india": {
        "label": "India Market",
        "region": "India",
        "currency": "INR",
        "price_column": "price_inr",
        "symbol": "INR",
        "flag": "🇮🇳",
    },
    "international": {
        "label": "Europe / International Market",
        "region": "Europe",
        "currency": "USD",
        "price_column": "price_usd",
        "symbol": "USD",
        "flag": "🌍",
    },
}

COLOR_MAP = {
    "White": "#F8FAFC",
    "Black": "#020617",
    "Silver": "#CBD5E1",
    "Grey": "#64748B",
    "Red": "#EF4444",
    "Blue": "#2563EB",
    "Green": "#16A34A",
    "Brown": "#92400E",
    "Gold": "#D97706",
    "Other": "linear-gradient(135deg,#3b82f6,#ec4899,#f59e0b)",
}


def normalize_market(value: str | None) -> str:
    """Normalize incoming market/country value."""
    if not value:
        return "pakistan"
    value = value.strip().lower()
    aliases = {
        "pak": "pakistan",
        "pk": "pakistan",
        "pkr": "pakistan",
        "ind": "india",
        "in": "india",
        "inr": "india",
        "europe": "international",
        "eu": "international",
        "usd": "international",
        "global": "international",
    }
    return aliases.get(value, value if value in MARKETS else "pakistan")


def format_currency(amount: float, market: str) -> str:
    """Format predicted amount for the selected market."""
    market = normalize_market(market)
    currency = MARKETS[market]["currency"]
    if currency == "USD":
        return f"USD {amount:,.0f}"
    if currency == "INR":
        return f"INR {amount:,.0f}"
    return f"PKR {amount:,.0f}"


def allowed_file(filename: str) -> bool:
    """Check whether an uploaded image extension is allowed."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_upload(file: FileStorage | None, upload_folder: str) -> str | None:
    """Safely save an optional image upload and return a web path."""
    if not file or file.filename == "":
        return None
    if not allowed_file(file.filename):
        raise ValueError("Only PNG, JPG, JPEG, WEBP, and GIF images are allowed.")

    Path(upload_folder).mkdir(parents=True, exist_ok=True)
    original = secure_filename(file.filename)
    extension = original.rsplit(".", 1)[1].lower()
    filename = f"{uuid4().hex}.{extension}"
    save_path = os.path.join(upload_folder, filename)
    file.save(save_path)
    return save_path.replace("static/", "")
