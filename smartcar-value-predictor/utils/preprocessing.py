"""Dataset loading, column detection, cleaning, and preprocessing pipelines."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

FEATURE_COLUMNS = [
    "brand",
    "model",
    "year",
    "mileage",
    "fuel_type",
    "transmission",
    "engine_capacity",
    "city",
    "assembly_type",
]

NUMERIC_FEATURES = ["year", "mileage", "engine_capacity"]
CATEGORICAL_FEATURES = [
    "brand",
    "model",
    "fuel_type",
    "transmission",
    "city",
    "assembly_type",
]

COLUMN_CANDIDATES: Dict[str, List[str]] = {
    "region": ["region", "country", "market"],
    "brand": ["brand", "make", "car_brand", "company", "manufacturer"],
    "model": ["model", "car_model", "name", "vehicle_model"],
    "year": ["model_year", "year", "make_year", "registration_year"],
    "mileage": ["mileage_km_driven", "mileage", "km_driven", "kilometers_driven", "kms_driven"],
    "fuel_type": ["fuel_type", "fuel", "fueltype"],
    "transmission": ["transmission_type", "transmission", "gear", "gear_type"],
    "engine_capacity": ["engine_capacity_cc", "engine_capacity", "engine", "cc", "engine_cc"],
    "city": ["city", "location", "registered_city"],
    "assembly_type": ["assembly_type", "assembly", "assembled", "import_status"],
    "condition": ["car_condition", "condition", "vehicle_condition"],
    "price_pkr": ["car_price_pkr", "price_pkr", "pkr_price", "price", "car_price"],
    "price_inr": ["car_price_inr", "price_inr", "inr_price"],
    "price_usd": ["car_price_usd", "price_usd", "usd_price", "dollar_price"],
}

DEFAULT_CITIES = {
    "Pakistan": ["Lahore", "Karachi", "Islamabad", "Rawalpindi", "Faisalabad", "Multan", "Peshawar", "Quetta", "Sialkot"],
    "India": ["Delhi", "Mumbai", "Bangalore", "Hyderabad", "Chennai", "Kolkata", "Pune", "Ahmedabad", "Jaipur"],
    "Europe": ["London", "Berlin", "Paris", "Rome", "Madrid", "Amsterdam", "Zurich", "Vienna", "Brussels"],
}


def normalize_name(name: str) -> str:
    """Normalize a column name for robust matching."""
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


def detect_columns(df: pd.DataFrame) -> Dict[str, str]:
    """Detect dataset columns and map them to canonical feature names."""
    normalized_lookup = {normalize_name(col): col for col in df.columns}
    mapping: Dict[str, str] = {}
    for canonical, candidates in COLUMN_CANDIDATES.items():
        for candidate in candidates:
            if normalize_name(candidate) in normalized_lookup:
                mapping[canonical] = normalized_lookup[normalize_name(candidate)]
                break
    return mapping


def _fallback_city(region: str, index: int) -> str:
    region_title = str(region or "Pakistan").title()
    if "India" in region_title:
        cities = DEFAULT_CITIES["India"]
    elif "Europe" in region_title or "International" in region_title:
        cities = DEFAULT_CITIES["Europe"]
    else:
        cities = DEFAULT_CITIES["Pakistan"]
    return cities[index % len(cities)]


def _fallback_assembly(region: str, index: int) -> str:
    region_title = str(region or "Pakistan").title()
    if "Europe" in region_title or "International" in region_title:
        return "Imported" if index % 5 else "Local"
    return "Local" if index % 4 else "Imported"


def load_dataset(path: str | Path) -> pd.DataFrame:
    """Load CSV or Excel dataset."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(path, sheet_name=0)
    return pd.read_csv(path)


def standardize_dataset(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, str]]:
    """Return a canonical dataframe and detected mapping."""
    mapping = detect_columns(df)
    out = pd.DataFrame()

    for canonical in COLUMN_CANDIDATES:
        if canonical in mapping:
            out[canonical] = df[mapping[canonical]]

    row_count = len(df)
    if "region" not in out:
        out["region"] = "Pakistan"
    if "city" not in out:
        out["city"] = [_fallback_city(out.loc[i, "region"], i) for i in range(row_count)]
    if "assembly_type" not in out:
        out["assembly_type"] = [_fallback_assembly(out.loc[i, "region"], i) for i in range(row_count)]
    if "condition" not in out:
        out["condition"] = "Good"

    required_defaults = {
        "brand": "Unknown",
        "model": "Unknown",
        "fuel_type": "Petrol",
        "transmission": "Automatic",
    }
    for col, default in required_defaults.items():
        if col not in out:
            out[col] = default

    return out, mapping


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Clean, type-cast, and sanitize the canonical dataframe."""
    cleaned = df.copy()

    text_columns = [
        "region", "brand", "model", "fuel_type", "transmission", "city",
        "assembly_type", "condition",
    ]
    for col in text_columns:
        if col in cleaned:
            cleaned[col] = cleaned[col].astype(str).str.strip().replace({"": np.nan, "nan": np.nan})

    for col in ["year", "mileage", "engine_capacity", "price_pkr", "price_inr", "price_usd"]:
        if col in cleaned:
            cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")

    cleaned = cleaned.drop_duplicates()
    required = ["brand", "model", "year", "mileage", "fuel_type", "transmission", "engine_capacity"]
    present_required = [col for col in required if col in cleaned]
    cleaned = cleaned.dropna(subset=present_required)

    current_year = 2026
    cleaned = cleaned[(cleaned["year"] >= 1990) & (cleaned["year"] <= current_year)]
    cleaned = cleaned[cleaned["mileage"] >= 0]

    # Some electric listings can show 0 CC. Replace 0/invalid engine values with median.
    valid_engine = cleaned["engine_capacity"].replace(0, np.nan)
    engine_median = valid_engine.median() if not valid_engine.dropna().empty else 1300
    cleaned["engine_capacity"] = valid_engine.fillna(engine_median)

    for price_col in ["price_pkr", "price_inr", "price_usd"]:
        if price_col in cleaned:
            cleaned = cleaned[cleaned[price_col].notna() & (cleaned[price_col] > 0)]

    for col in ["city", "assembly_type", "condition"]:
        if col in cleaned:
            cleaned[col] = cleaned[col].fillna("Unknown")

    return cleaned.reset_index(drop=True)


def build_preprocessor(scale_numeric: bool = True) -> ColumnTransformer:
    """Build a ColumnTransformer for numeric and categorical features."""
    numeric_steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale_numeric:
        numeric_steps.append(("scaler", StandardScaler()))

    numeric_pipeline = Pipeline(numeric_steps)
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, NUMERIC_FEATURES),
            ("cat", categorical_pipeline, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )


def make_price_categories(prices: pd.Series) -> pd.Series:
    """Turn continuous price into categories for Logistic Regression."""
    labels = ["Budget Car", "Mid-Range Car", "Premium Car", "Luxury Car"]
    try:
        return pd.qcut(prices, q=4, labels=labels, duplicates="drop").astype(str)
    except ValueError:
        bins = [-np.inf, prices.quantile(0.35), prices.quantile(0.70), prices.quantile(0.90), np.inf]
        return pd.cut(prices, bins=bins, labels=labels, include_lowest=True).astype(str)


def filter_market(df: pd.DataFrame, market: str) -> pd.DataFrame:
    """Filter rows according to selected market."""
    market_to_region = {
        "pakistan": "Pakistan",
        "india": "India",
        "international": "Europe",
    }
    wanted = market_to_region.get(market, "Pakistan")
    if "region" not in df:
        return df.copy()
    subset = df[df["region"].astype(str).str.lower().str.contains(wanted.lower(), na=False)].copy()
    return subset if not subset.empty else df.copy()


def generate_feature_options(df: pd.DataFrame, output_path: str | Path | None = None) -> Dict[str, dict]:
    """Generate market-wise options for frontend selectors."""
    options: Dict[str, dict] = {}
    for market in ["pakistan", "india", "international"]:
        subset = filter_market(df, market)
        brands = sorted(subset["brand"].dropna().astype(str).unique().tolist())
        brand_models = {}
        for brand in brands:
            models = subset[subset["brand"].astype(str) == brand]["model"].dropna().astype(str).unique().tolist()
            brand_models[brand] = sorted(models)

        options[market] = {
            "brands": brands,
            "brand_models": brand_models,
            "fuel_types": sorted(subset["fuel_type"].dropna().astype(str).unique().tolist()),
            "transmissions": sorted(subset["transmission"].dropna().astype(str).unique().tolist()),
            "cities": sorted(subset["city"].dropna().astype(str).unique().tolist()),
            "assembly_types": sorted(subset["assembly_type"].dropna().astype(str).unique().tolist()),
            "years": [int(subset["year"].min()), int(subset["year"].max())],
        }

    if output_path:
        Path(output_path).write_text(json.dumps(options, indent=2), encoding="utf-8")
    return options
