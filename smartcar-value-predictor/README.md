# SMARTCAR VALUE PREDICTOR

**Intelligent Car Price Prediction System using Machine Learning**

SMARTCAR VALUE PREDICTOR is a premium Flask-based machine learning web application for used-car price prediction. It uses the uploaded Pakistani used-car dataset and supports country-based predictions for Pakistan, India, and Europe / International markets.

## Main Features

- Premium dark futuristic car website UI inspired by Apple, Tesla, Stripe, and modern automotive landing pages
- Sticky navbar with Home, Predict, About, Model Insights, Contact, Login, and Sign Up
- Country selection before prediction
- Pakistan price prediction using PKR
- India price prediction using INR
- Europe / International price prediction using USD
- Animated brand selector generated from the dataset
- Dynamic model selector based on selected brand
- Fuel type visual cards with icons
- Transmission and assembly visual cards
- Color palette selector instead of manual color typing
- Optional car condition, owner remarks, and image upload
- Result page with CSS-based car assembly animation
- SQLite database storage for predictions, users, and contact messages
- Model Insights page with performance metrics

## Machine Learning Models

### Regression Models for Exact Price Prediction

1. Linear Regression
2. Random Forest Regressor
3. Support Vector Regression / SVM

### Classification Model for Price Category

1. Logistic Regression

Logistic Regression is used to classify the car into:

- Budget Car
- Mid-Range Car
- Premium Car
- Luxury Car

## Metrics Used

### Regression

- R² Score
- Mean Absolute Error
- Root Mean Squared Error

### Classification

- Accuracy
- Precision
- Recall
- F1 Score
- Confusion Matrix

## Project Structure

```text
smartcar-value-predictor/
├── app.py
├── train_model.py
├── requirements.txt
├── README.md
├── database.db
├── schema.sql
├── models/
│   ├── pakistan_best_model.pkl
│   ├── pakistan_best_regression_model.pkl
│   ├── pakistan_logistic_model.pkl
│   ├── india_best_model.pkl
│   ├── india_best_regression_model.pkl
│   ├── india_logistic_model.pkl
│   ├── international_best_model.pkl
│   ├── international_best_regression_model.pkl
│   ├── international_logistic_model.pkl
│   ├── pakistan_metrics.json
│   ├── india_metrics.json
│   ├── international_metrics.json
│   ├── feature_options.json
│   └── dataset_profile.json
├── dataset/
│   └── cars_dataset.csv
├── static/
│   ├── css/style.css
│   ├── js/main.js
│   ├── images/
│   └── uploads/
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── predict.html
│   ├── result.html
│   ├── about.html
│   └── insights.html
└── utils/
    ├── preprocessing.py
    ├── evaluation.py
    ├── database.py
    └── helpers.py
```

## Setup Instructions

### 1. Open the project folder

```bash
cd smartcar-value-predictor
```

### 2. Create virtual environment

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

Mac / Linux:

```bash
source venv/bin/activate
```

### 3. Install requirements

```bash
pip install -r requirements.txt
```

### 4. Train the models

```bash
python train_model.py
```

This trains separate market-aware models for:

- Pakistan / PKR
- India / INR
- Europe / USD

### 5. Run the Flask app

```bash
python app.py
```

Open the browser at:

```text
http://127.0.0.1:5000
```

## Important ML Rule

Only these fields are passed to the machine learning model:

- Brand
- Model
- Model Year
- Mileage / KM Driven
- Fuel Type
- Transmission Type
- Engine Capacity
- City
- Assembly Type

The following fields are optional and are not used by the model:

- Color
- Condition
- Remarks
- Image Upload

They are collected only for user experience and future improvements.

## Dataset Notes

The uploaded dataset includes 2026 country-based price columns:

- `Car_Price_PKR`
- `Car_Price_INR`
- `Car_Price_USD`

The app automatically detects and maps dataset columns. If city or assembly type is missing, the prepared project dataset includes deterministic market-based values so the required project features remain functional.

## Sample Screenshots Description

### Homepage

A premium dark automotive landing page with a glowing blue car visual, animated statistics cards, brand slider, feature cards, workflow, about section, and contact form.

### Prediction Page

A step-by-step prediction studio where the user selects Pakistan, India, or Europe first. After market selection, the user chooses a brand from animated brand cards, selects a model, fuel type, transmission, assembly type, city, mileage, year, and engine capacity.

### Result Page

A polished result screen with a CSS car assembly animation, highlighted predicted price, price category, selected country/currency, car color preview, uploaded image preview, vehicle summary, and prediction timestamp.

### Model Insights Page

A performance dashboard showing Linear Regression, Random Forest, SVR, and Logistic Regression metrics for each market.

## University Presentation Notes

This project demonstrates:

- Supervised machine learning
- Regression
- Classification
- Feature preprocessing
- One-Hot Encoding
- Scaling
- Model comparison
- Model persistence using Joblib
- Flask backend integration
- SQLite database integration
- Modern responsive frontend UI
