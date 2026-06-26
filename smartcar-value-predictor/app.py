"""SMARTCAR VALUE PREDICTOR Flask application."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List

import joblib
import pandas as pd
from dotenv import load_dotenv
from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from utils.database import (
    authenticate_user,
    create_user,
    get_prediction,
    init_db,
    insert_contact_message,
    insert_prediction,
)
from utils.helpers import COLOR_MAP, MARKETS, format_currency, normalize_market, save_upload
from utils.preprocessing import FEATURE_COLUMNS, clean_dataset, generate_feature_options, load_dataset, standardize_dataset

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "smartcar-dev-secret")
app.config["UPLOAD_FOLDER"] = os.getenv("UPLOAD_FOLDER", "static/uploads")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

DATASET_PATH = Path("dataset/cars_dataset.csv")
MODELS_DIR = Path("models")


def load_json(path: Path, default):
    """Load JSON from disk with a safe default."""
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def get_feature_options() -> Dict:
    """Return frontend selector options, creating them from dataset when needed."""
    options_path = MODELS_DIR / "feature_options.json"
    if options_path.exists():
        return load_json(options_path, {})
    raw = load_dataset(DATASET_PATH)
    canonical, _ = standardize_dataset(raw)
    cleaned = clean_dataset(canonical)
    return generate_feature_options(cleaned)


def get_dataset_profile() -> Dict:
    """Return project stats for homepage cards."""
    profile = load_json(MODELS_DIR / "dataset_profile.json", {})
    if profile:
        return profile
    raw = load_dataset(DATASET_PATH)
    canonical, _ = standardize_dataset(raw)
    cleaned = clean_dataset(canonical)
    return {
        "dataset_rows_original": int(len(raw)),
        "dataset_rows_after_cleaning": int(len(cleaned)),
        "total_brands": int(cleaned["brand"].nunique()),
        "total_models": int(cleaned["model"].nunique()),
        "supported_markets": ["pakistan", "india", "international"],
        "best_accuracy_hint": 0,
    }


def load_market_metrics() -> Dict:
    """Load metrics for all markets."""
    metrics = {}
    for market in MARKETS:
        metrics[market] = load_json(MODELS_DIR / f"{market}_metrics.json", {})
    return metrics


def load_models(market: str):
    """Load the regression and logistic models for a selected market."""
    market = normalize_market(market)
    reg_path = MODELS_DIR / f"{market}_best_regression_model.pkl"
    cls_path = MODELS_DIR / f"{market}_logistic_model.pkl"
    if not reg_path.exists() or not cls_path.exists():
        raise FileNotFoundError(
            "Model files are missing. Please run 'python train_model.py' before starting the app."
        )
    return joblib.load(reg_path), joblib.load(cls_path)


def validate_prediction_form(form) -> List[str]:
    """Server-side prediction form validation."""
    errors = []
    required = {
        "country": "Country / market",
        "brand": "Brand",
        "model": "Model",
        "year": "Model year",
        "mileage": "Mileage",
        "fuel_type": "Fuel type",
        "transmission": "Transmission",
        "engine_capacity": "Engine capacity",
        "city": "City",
        "assembly_type": "Assembly type",
    }
    for key, label in required.items():
        if not str(form.get(key, "")).strip():
            errors.append(f"{label} is required.")

    try:
        year = int(form.get("year", 0))
        if year < 1990 or year > 2026:
            errors.append("Year must be between 1990 and 2026.")
    except ValueError:
        errors.append("Year must be a valid number.")

    for key, label in [("mileage", "Mileage"), ("engine_capacity", "Engine capacity")]:
        try:
            value = int(float(form.get(key, 0)))
            if value <= 0:
                errors.append(f"{label} must be greater than zero.")
        except ValueError:
            errors.append(f"{label} must be a valid number.")

    return errors


@app.context_processor
def inject_globals():
    """Make common data available to templates."""
    return {
        "markets": MARKETS,
        "color_map": COLOR_MAP,
        "current_user": session.get("user_name"),
    }


@app.route("/")
def index():
    """Homepage."""
    profile = get_dataset_profile()
    options = get_feature_options()
    top_brands = []
    for market_options in options.values():
        top_brands.extend(market_options.get("brands", [])[:10])
    top_brands = list(dict.fromkeys(top_brands))[:18]
    best_accuracy = profile.get("best_accuracy_hint") or 0
    return render_template(
        "index.html",
        profile=profile,
        top_brands=top_brands,
        best_accuracy=best_accuracy,
    )


@app.route("/predict", methods=["GET", "POST"])
def predict():
    """Prediction page and form submission."""
    feature_options = get_feature_options()

    if request.method == "POST":
        errors = validate_prediction_form(request.form)
        if errors:
            for error in errors:
                flash(error, "error")
            return render_template("predict.html", feature_options=feature_options)

        market = normalize_market(request.form.get("country"))
        market_info = MARKETS[market]

        try:
            image_path = save_upload(request.files.get("image"), app.config["UPLOAD_FOLDER"])
            regression_model, logistic_model = load_models(market)

            model_input = pd.DataFrame(
                [
                    {
                        "brand": request.form["brand"].strip(),
                        "model": request.form["model"].strip(),
                        "year": int(request.form["year"]),
                        "mileage": int(float(request.form["mileage"])),
                        "fuel_type": request.form["fuel_type"].strip(),
                        "transmission": request.form["transmission"].strip(),
                        "engine_capacity": int(float(request.form["engine_capacity"])),
                        "city": request.form["city"].strip(),
                        "assembly_type": request.form["assembly_type"].strip(),
                    }
                ],
                columns=FEATURE_COLUMNS,
            )

            predicted_price = float(regression_model.predict(model_input)[0])
            predicted_price = max(predicted_price, 0.0)
            price_category = str(logistic_model.predict(model_input)[0])

            data = {
                "country": market,
                "currency": market_info["currency"],
                "brand": request.form["brand"].strip(),
                "model": request.form["model"].strip(),
                "year": int(request.form["year"]),
                "mileage": int(float(request.form["mileage"])),
                "fuel_type": request.form["fuel_type"].strip(),
                "transmission": request.form["transmission"].strip(),
                "engine_capacity": int(float(request.form["engine_capacity"])),
                "city": request.form["city"].strip(),
                "assembly_type": request.form["assembly_type"].strip(),
                "color": request.form.get("color") or "Not selected",
                "condition": request.form.get("condition") or "Not selected",
                "predicted_price": predicted_price,
                "price_category": price_category,
                "remarks": request.form.get("remarks", "").strip(),
                "image_path": image_path,
            }
            prediction_id = insert_prediction(data)
            return redirect(url_for("result", prediction_id=prediction_id))

        except Exception as exc:  # noqa: BLE001 - show safe message to project user
            flash(str(exc), "error")
            return render_template("predict.html", feature_options=feature_options)

    return render_template("predict.html", feature_options=feature_options)


@app.route("/result/<int:prediction_id>")
def result(prediction_id: int):
    """Show prediction result."""
    prediction = get_prediction(prediction_id)
    if prediction is None:
        flash("Prediction record not found.", "error")
        return redirect(url_for("predict"))

    formatted_price = format_currency(prediction["predicted_price"], prediction["country"])
    metrics = load_json(MODELS_DIR / f"{prediction['country']}_metrics.json", {})
    return render_template(
        "result.html",
        prediction=prediction,
        formatted_price=formatted_price,
        metrics=metrics,
    )


@app.route("/about")
def about():
    """About page."""
    return render_template("about.html")


@app.route("/insights")
def insights():
    """Model insights page."""
    return render_template("insights.html", metrics=load_market_metrics())


@app.route("/api/brands")
def api_brands():
    """Return brands for a selected country/market."""
    market = normalize_market(request.args.get("country"))
    options = get_feature_options()
    return jsonify(options.get(market, {}).get("brands", []))


@app.route("/api/models/<brand>")
def api_models(brand: str):
    """Return models for a selected brand and market."""
    market = normalize_market(request.args.get("country"))
    options = get_feature_options()
    brand_models = options.get(market, {}).get("brand_models", {})
    return jsonify(brand_models.get(brand, []))


@app.route("/api/options/<country>")
def api_options(country: str):
    """Return all frontend options for a country."""
    market = normalize_market(country)
    options = get_feature_options()
    return jsonify(options.get(market, {}))


@app.route("/api/model-metrics/<country>")
def api_model_metrics(country: str):
    """Return model metrics for a country."""
    market = normalize_market(country)
    metrics = load_json(MODELS_DIR / f"{market}_metrics.json", {})
    return jsonify(metrics)


@app.route("/contact", methods=["POST"])
def contact():
    """Save contact messages."""
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    subject = request.form.get("subject", "").strip()
    message = request.form.get("message", "").strip()
    if not all([name, email, subject, message]):
        flash("Please complete all contact form fields.", "error")
    else:
        insert_contact_message(name, email, subject, message)
        flash("Your message has been saved successfully.", "success")
    return redirect(url_for("index") + "#contact")


@app.route("/signup", methods=["POST"])
def signup():
    """Simple optional signup route."""
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    if not name or not email or len(password) < 6:
        flash("Signup requires name, email, and a password of at least 6 characters.", "error")
    elif create_user(name, email, password):
        session["user_name"] = name
        flash("Account created successfully.", "success")
    else:
        flash("An account with this email already exists.", "error")
    return redirect(request.referrer or url_for("index"))


@app.route("/login", methods=["POST"])
def login():
    """Simple optional login route."""
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    user = authenticate_user(email, password)
    if user:
        session["user_name"] = user["name"]
        flash("Logged in successfully.", "success")
    else:
        flash("Invalid email or password.", "error")
    return redirect(request.referrer or url_for("index"))


@app.route("/logout")
def logout():
    """Logout route."""
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
