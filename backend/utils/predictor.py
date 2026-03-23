"""
ML-based Ingredient Safety Predictor
Uses sklearn models trained on ingredients dataset for disease risk prediction
"""

import pandas as pd
import os
import json
import joblib
import numpy as np
from difflib import get_close_matches
from sklearn.preprocessing import LabelEncoder

# Global model loading
MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
diabetes_model = joblib.load(os.path.join(MODELS_DIR, "diabetes_model.pkl"))
hypertension_model = joblib.load(os.path.join(MODELS_DIR, "hypertension_model.pkl"))
heart_model = joblib.load(os.path.join(MODELS_DIR, "heart_model.pkl"))
kidney_model = joblib.load(os.path.join(MODELS_DIR, "kidney_model.pkl"))
obesity_model = joblib.load(os.path.join(MODELS_DIR, "obesity_model.pkl"))
scaler = joblib.load(os.path.join(MODELS_DIR, "scaler.pkl"))
label_encoders = joblib.load(os.path.join(MODELS_DIR, "label_encoders.pkl"))

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "smart_scanner_model (1)", "smart_scanner", "data", "ingredients_dataset.csv")

# Load the ingredients database
try:
    DB = pd.read_csv(DATA_PATH)
    DB["ingredient_name"] = DB["ingredient_name"].str.lower()
    DATABASE_LOADED = True
except Exception as e:
    print(f"Warning: Could not load ML dataset: {e}")
    DATABASE_LOADED = False

# Risk weights for each disease
RISK_WEIGHTS = {
    "diabetes": {
        "unsafe_for_diabetes": 1.0,
        "contains_gluten": 0.3,
        "contains_lactose": 0.2,
        "toxicity_score": 0.1
    },
    "hypertension": {
        "unsafe_for_hypertension": 1.0,
        "toxicity_score": 0.1
    },
    "heart": {
        "unsafe_for_heart_disease": 1.0,
        "unsafe_for_hypertension": 0.5,
        "toxicity_score": 0.1
    },
    "obesity": {
        "unsafe_for_obesity": 1.0,
        "unsafe_for_diabetes": 0.5,
        "toxicity_score": 0.1
    },
    "kidney": {
        "unsafe_for_kidney_disease": 1.0,
        "toxicity_score": 0.15
    }
}

# Safe thresholds
SAFE_THRESHOLD = 0.3
MODERATE_THRESHOLD = 0.6


def safe_transform(encoder, value):
    """Transform value using label encoder, safest defaults"""
    try:
        return encoder.transform([str(value)])[0]
    except:
        # Default to most common class index (usually safe/low risk)
        return 0


def prepare_features(ingredient_name, category, harm_level, toxicity_score, contains_gluten, contains_lactose, contains_nuts, common_allergen):
    """Prepare feature vector matching training: [name_enc, cat_enc, harm_enc, tox, gluten, lact, nuts, allergen]"""
    features = [
        safe_transform(label_encoders['ingredient_name'], ingredient_name),
        safe_transform(label_encoders['ingredient_category'], category),
        safe_transform(label_encoders['harm_level'], harm_level),
        float(toxicity_score),
        float(contains_gluten),
        float(contains_lactose),
        float(contains_nuts),
        float(common_allergen)
    ]
    return np.array(features).reshape(1, -1)

def predict_disease_risk(ingredient_name, category="Unknown", harm_level="Moderate", 
                         toxicity_score=5, contains_gluten=0, contains_lactose=0, 
                         contains_nuts=0, common_allergen=0):
    """
    Predict disease risk using loaded sklearn models. LinearRegression → risk score 0-1 → %.
    """
    X = prepare_features(ingredient_name, category, harm_level, toxicity_score, 
                        contains_gluten, contains_lactose, contains_nuts, common_allergen)
    X_scaled = scaler.transform(X)
    
    risks = {
        'diabetes': max(0, min(100, diabetes_model.predict(X_scaled)[0] * 100)),
        'heart': max(0, min(100, heart_model.predict(X_scaled)[0] * 100)),
        'hypertension': max(0, min(100, hypertension_model.predict(X_scaled)[0] * 100)),
        'kidney': max(0, min(100, kidney_model.predict(X_scaled)[0] * 100)),
        'obesity': max(0, min(100, obesity_model.predict(X_scaled)[0] * 100))
    }
    
    return risks


def get_ingredient_info(ingredient_name):
    """Get ingredient info from database"""
    if not DATABASE_LOADED:
        return None
    
    match = DB[DB["ingredient_name"] == ingredient_name.lower()]
    
    if match.empty:
        # Try fuzzy matching
        close = get_close_matches(ingredient_name.lower(), DB["ingredient_name"], n=1, cutoff=0.8)
        if close:
            match = DB[DB["ingredient_name"] == close[0]]
    
    if not match.empty:
        row = match.iloc[0]
        return {
            "name": row["ingredient_name"],
            "category": row["ingredient_category"],
            "harm_level": row["harm_level"],
            "toxicity_score": row["toxicity_score"],
            "unsafe_for_diabetes": row["unsafe_for_diabetes"],
            "unsafe_for_hypertension": row["unsafe_for_hypertension"],
            "unsafe_for_heart_disease": row["unsafe_for_heart_disease"],
            "unsafe_for_obesity": row["unsafe_for_obesity"],
            "unsafe_for_kidney_disease": row["unsafe_for_kidney_disease"],
            "contains_gluten": row["contains_gluten"],
            "contains_lactose": row["contains_lactose"],
            "contains_nuts": row["contains_nuts"],
            "common_allergen": row["common_allergen"]
        }
    
    return None


def classify_with_ml(ingredients_list):
    """
    Main function to classify ingredients with ML predictions
    Returns list of ingredients with disease risk predictions
    """
    results = []
    total_ingredients = len(ingredients_list)
    
    # Aggregate risk scores
    aggregate_risks = {
        "diabetes": 0,
        "hypertension": 0,
        "heart": 0,
        "obesity": 0,
        "kidney": 0
    }
    
    for ing in ingredients_list:
        ing_info = get_ingredient_info(ing)
        
        if ing_info:
            # Use database info
            risks = predict_disease_risk(
                ingredient_name=ing_info["name"],
                category=ing_info["category"],
                harm_level=ing_info["harm_level"],
                toxicity_score=ing_info["toxicity_score"],
                contains_gluten=ing_info["contains_gluten"],
                contains_lactose=ing_info["contains_lactose"],
                contains_nuts=ing_info["contains_nuts"],
                common_allergen=ing_info["common_allergen"]
            )
            
            # Determine overall risk level
            avg_risk = sum(risks.values()) / len(risks)
            if avg_risk < 30:
                risk_level = "safe"
            elif avg_risk < 60:
                risk_level = "caution"
            else:
                risk_level = "harmful"
                
            result = {
                "ingredient": ing,
                "category": ing_info["category"],
                "harm_level": ing_info["harm_level"],
                "risk_level": risk_level,
                "risks": risks,
                "source": "database"
            }
        else:
            # Use ML fallback
            risks = predict_disease_risk(ingredient_name=ing)
            
            avg_risk = sum(risks.values()) / len(risks)
            if avg_risk < 30:
                risk_level = "safe"
            elif avg_risk < 60:
                risk_level = "caution"
            else:
                risk_level = "harmful"
                
            result = {
                "ingredient": ing,
                "category": "Unknown",
                "harm_level": "Unknown",
                "risk_level": risk_level,
                "risks": risks,
                "source": "ml_prediction"
            }
        
        results.append(result)
        
        # Aggregate risks
        for disease, risk in risks.items():
            aggregate_risks[disease] += risk
    
    # Calculate overall risks (average across all ingredients)
    if total_ingredients > 0:
        for disease in aggregate_risks:
            aggregate_risks[disease] = aggregate_risks[disease] / total_ingredients
    
    # Determine overall product safety
    overall_risk = sum(aggregate_risks.values()) / len(aggregate_risks)
    if overall_risk < 30:
        overall_status = "Safe"
    elif overall_risk < 60:
        overall_status = "Moderate Risk"
    else:
        overall_status = "High Risk"
    
    return {
        "ingredients": results,
        "aggregate_risks": aggregate_risks,
        "overall_status": overall_status,
        "total_ingredients": total_ingredients
    }