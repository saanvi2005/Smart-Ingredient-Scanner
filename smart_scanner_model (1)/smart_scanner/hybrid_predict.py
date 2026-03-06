import pandas as pd
import joblib
from difflib import get_close_matches
import re
from PIL import Image
import pytesseract

pytesseract.pytesseract.tesseract_cmd = r"C:\Users\HP\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"

# ---------------- LOAD DATA ----------------
db = pd.read_csv("data/ingredients_dataset.csv")
db["ingredient_name"] = db["ingredient_name"].str.lower()

# ---------------- LOAD MODELS ----------------
diabetes = joblib.load("models/diabetes_model.pkl")
hypertension = joblib.load("models/hypertension_model.pkl")
heart = joblib.load("models/heart_model.pkl")
obesity = joblib.load("models/obesity_model.pkl")
kidney = joblib.load("models/kidney_model.pkl")
enc = joblib.load("models/label_encoders.pkl")
scaler = joblib.load("models/scaler.pkl")

# ---------------- SAFE ENCODER ----------------
def safe_transform(encoder, value):
    if value in encoder.classes_:
        return encoder.transform([value])[0]
    else:
        return -1

# ---------------- OCR ----------------
img = Image.open("i1.png")
ocr_text = pytesseract.image_to_string(img)

ocr_text = re.sub(r"ingredients:?", "", ocr_text, flags=re.I)

ingredients = re.split(",|\n", ocr_text.lower())
ingredients = [i.strip() for i in ingredients if i.strip()]

# ---------------- RISK COUNTER ----------------
risk_count = {
    "diabetes": 0,
    "hypertension": 0,
    "heart": 0,
    "obesity": 0,
    "kidney": 0
}

# ---------------- PROCESS INGREDIENTS ----------------
for ing in ingredients:
    match = db[db["ingredient_name"] == ing]

    if match.empty:
        close = get_close_matches(ing, db["ingredient_name"], n=1, cutoff=0.8)
        if close:
            match = db[db["ingredient_name"] == close[0]]

    # -------- DIRECT DATABASE --------
    if not match.empty:
        r = match.iloc[0]

        if r["unsafe_for_diabetes"] == "Yes":
            risk_count["diabetes"] += 1
        if r["unsafe_for_hypertension"] == "Yes":
            risk_count["hypertension"] += 1
        if r["unsafe_for_heart_disease"] == "Yes":
            risk_count["heart"] += 1
        if r["unsafe_for_obesity"] == "Yes":
            risk_count["obesity"] += 1
        if r["unsafe_for_kidney_disease"] == "Yes":
            risk_count["kidney"] += 1

    # -------- ML FALLBACK --------
    else:
        fake = {
            "ingredient_name": ing,
            "ingredient_category": "Unknown",
            "harm_level": "Moderate",
            "toxicity_score": 5,
            "contains_gluten": 0,
            "contains_lactose": 0,
            "contains_nuts": 0,
            "common_allergen": 0
        }

        df = pd.DataFrame([fake])

        
        for c in ["ingredient_name", "ingredient_category", "harm_level"]:
            df[c] = df[c].apply(lambda x: safe_transform(enc[c], x))

        
        df = df.astype(float)

       
        df = df[scaler.feature_names_in_]

        X = scaler.transform(df)

        if diabetes.predict(X)[0] > 0.5:
            risk_count["diabetes"] += 1
        if hypertension.predict(X)[0] > 0.5:
            risk_count["hypertension"] += 1
        if heart.predict(X)[0] > 0.5:
            risk_count["heart"] += 1
        if obesity.predict(X)[0] > 0.5:
            risk_count["obesity"] += 1
        if kidney.predict(X)[0] > 0.5:
            risk_count["kidney"] += 1

# ---------------- FINAL VERDICT ----------------
total = len(ingredients)

print("\n======= FINAL PRODUCT VERDICT =======")
print("------------------------------------")

for k, v in risk_count.items():
    if v == 0:
        status = "SAFE"
    elif v <= total * 0.3:
        status = "MODERATE"
    else:
        status = "NOT SAFE"

    print(f"{k.title()} Risk: {status} ({v} risky ingredients)")