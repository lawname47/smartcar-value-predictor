"""Train country/market-specific car price prediction models.

Run:
    python train_model.py
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.svm import SVR
from sklearn.model_selection import train_test_split

from utils.evaluation import evaluate_classification, evaluate_regression
from utils.preprocessing import (
    FEATURE_COLUMNS,
    build_preprocessor,
    clean_dataset,
    filter_market,
    generate_feature_options,
    load_dataset,
    make_price_categories,
    standardize_dataset,
)

DATASET_PATH = Path("dataset/cars_dataset.csv")
MODELS_DIR = Path("models")
MODELS_DIR.mkdir(exist_ok=True)

MARKET_CONFIG = {
    "pakistan": {"target": "price_pkr", "currency": "PKR", "label": "Pakistan"},
    "india": {"target": "price_inr", "currency": "INR", "label": "India"},
    "international": {"target": "price_usd", "currency": "USD", "label": "Europe / International"},
}


def build_regression_models() -> Dict[str, Pipeline]:
    """Create regression pipelines with their own preprocessing."""
    return {
        "Linear Regression": Pipeline(
            steps=[
                ("preprocess", build_preprocessor(scale_numeric=True)),
                ("model", LinearRegression()),
            ]
        ),
        "Random Forest Regressor": Pipeline(
            steps=[
                ("preprocess", build_preprocessor(scale_numeric=False)),
                (
                    "model",
                    RandomForestRegressor(
                        n_estimators=90,
                        random_state=42,
                        max_depth=22,
                        min_samples_leaf=2,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "Support Vector Regression": Pipeline(
            steps=[
                ("preprocess", build_preprocessor(scale_numeric=True)),
                ("model", SVR(kernel="rbf", C=80, epsilon=0.08, gamma="scale")),
            ]
        ),
    }


def build_logistic_model() -> Pipeline:
    """Create Logistic Regression pipeline for price category classification."""
    return Pipeline(
        steps=[
            ("preprocess", build_preprocessor(scale_numeric=True)),
            (
                "model",
                LogisticRegression(
                    max_iter=2000,
                    class_weight="balanced",
                ),
            ),
        ]
    )


def train_for_market(df: pd.DataFrame, market: str) -> Tuple[str, Dict]:
    """Train regression and logistic models for one market."""
    config = MARKET_CONFIG[market]
    target = config["target"]
    market_df = filter_market(df, market)
    market_df = market_df.dropna(subset=[target]).reset_index(drop=True)

    X = market_df[FEATURE_COLUMNS].copy()
    y_reg = market_df[target].astype(float)
    y_cls = make_price_categories(y_reg)

    X_train, X_test, y_train, y_test, y_cls_train, y_cls_test = train_test_split(
        X,
        y_reg,
        y_cls,
        test_size=0.20,
        random_state=42,
        stratify=y_cls if y_cls.nunique() > 1 else None,
    )

    regression_results = []
    best_name = ""
    best_score = -float("inf")
    best_model = None

    print(f"\nTraining market: {config['label']} ({config['currency']})")
    print("-" * 72)

    for model_name, pipeline in build_regression_models().items():
        pipeline.fit(X_train, y_train)
        preds = pipeline.predict(X_test)
        metrics = evaluate_regression(y_test, preds)
        regression_results.append({"model": model_name, **metrics})
        print(
            f"{model_name:<28} R²={metrics['r2_score']:.4f}  "
            f"MAE={metrics['mae']:.2f}  RMSE={metrics['rmse']:.2f}"
        )
        if metrics["r2_score"] > best_score:
            best_score = metrics["r2_score"]
            best_name = model_name
            best_model = pipeline

    if best_model is None:
        raise RuntimeError(f"No model trained for market: {market}")

    logistic = build_logistic_model()
    logistic.fit(X_train, y_cls_train)
    cls_preds = logistic.predict(X_test)
    cls_metrics = evaluate_classification(y_cls_test, cls_preds)
    print(
        f"Logistic Regression Category Accuracy={cls_metrics['accuracy']:.4f}  "
        f"F1={cls_metrics['f1_weighted']:.4f}"
    )

    # Save models. Keep both prompt-friendly and explicit filenames.
    joblib.dump(best_model, MODELS_DIR / f"{market}_best_regression_model.pkl")
    joblib.dump(best_model, MODELS_DIR / f"{market}_best_model.pkl")
    joblib.dump(logistic, MODELS_DIR / f"{market}_logistic_model.pkl")

    metrics_payload = {
        "market": market,
        "market_label": config["label"],
        "currency": config["currency"],
        "target_column": target,
        "rows_after_cleaning": int(len(market_df)),
        "training_rows": int(len(X_train)),
        "testing_rows": int(len(X_test)),
        "train_test_split": "80/20",
        "features_used": FEATURE_COLUMNS,
        "number_of_brands": int(market_df["brand"].nunique()),
        "number_of_models": int(market_df["model"].nunique()),
        "best_regression_model": best_name,
        "best_r2_score": float(best_score),
        "regression_models": regression_results,
        "logistic_regression": cls_metrics,
        "price_categories": sorted(y_cls.dropna().unique().tolist()),
        "note": (
            "Linear Regression, Random Forest, and SVR predict exact prices. "
            "Logistic Regression predicts Budget, Mid-Range, Premium, or Luxury category."
        ),
    }
    (MODELS_DIR / f"{market}_metrics.json").write_text(
        json.dumps(metrics_payload, indent=2), encoding="utf-8"
    )
    return best_name, metrics_payload


def main() -> None:
    """Train all market-specific models and export metadata."""
    raw_df = load_dataset(DATASET_PATH)
    canonical_df, mapping = standardize_dataset(raw_df)
    cleaned_df = clean_dataset(canonical_df)

    # Save a cleaned copy for transparency and reproducibility.
    cleaned_df.to_csv(MODELS_DIR / "cleaned_training_data.csv", index=False)
    generate_feature_options(cleaned_df, MODELS_DIR / "feature_options.json")

    profile = {
        "dataset_rows_original": int(len(raw_df)),
        "dataset_rows_after_cleaning": int(len(cleaned_df)),
        "detected_column_mapping": mapping,
        "total_brands": int(cleaned_df["brand"].nunique()),
        "total_models": int(cleaned_df["model"].nunique()),
        "supported_markets": list(MARKET_CONFIG.keys()),
        "fuel_types": sorted(cleaned_df["fuel_type"].dropna().unique().tolist()),
        "transmissions": sorted(cleaned_df["transmission"].dropna().unique().tolist()),
        "best_accuracy_hint": 0,
    }

    all_metrics = {}
    for market in MARKET_CONFIG:
        _, metrics = train_for_market(cleaned_df, market)
        all_metrics[market] = metrics

    best_r2 = max(m["best_r2_score"] for m in all_metrics.values())
    profile["best_accuracy_hint"] = round(best_r2 * 100, 2)
    (MODELS_DIR / "dataset_profile.json").write_text(
        json.dumps(profile, indent=2), encoding="utf-8"
    )
    (MODELS_DIR / "all_metrics.json").write_text(
        json.dumps(all_metrics, indent=2), encoding="utf-8"
    )

    print("\nTraining completed successfully.")
    print(f"Best market R² score: {best_r2:.4f}")
    print(f"Saved models and metrics inside: {MODELS_DIR.resolve()}")


if __name__ == "__main__":
    main()
