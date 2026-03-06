import pandas as pd
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.linear_model import LinearRegression
import joblib

# Load data
df = pd.read_csv("data/ingredients_dataset.csv")

# Convert Yes/No → 1/0
yn_cols = [
    "unsafe_for_diabetes","unsafe_for_hypertension",
    "unsafe_for_heart_disease","unsafe_for_obesity",
    "unsafe_for_kidney_disease","contains_gluten",
    "contains_lactose","contains_nuts","common_allergen"
]
for c in yn_cols:
    df[c] = df[c].map({"Yes":1,"No":0})

# Encode text
label_encoders = {}
for col in ["ingredient_name","ingredient_category","harm_level"]:
    le = LabelEncoder()
    df[col] = le.fit_transform(df[col])
    label_encoders[col] = le

# Drop unused
df = df.drop(columns=["ingredient_id","daily_safe_limit",
                      "side_effects","recommended_alternative","notes"])

X = df.drop(columns=[
    "unsafe_for_diabetes","unsafe_for_hypertension",
    "unsafe_for_heart_disease","unsafe_for_obesity",
    "unsafe_for_kidney_disease"
])

yD = df["unsafe_for_diabetes"]
yH = df["unsafe_for_hypertension"]
yHe = df["unsafe_for_heart_disease"]
yO = df["unsafe_for_obesity"]
yK = df["unsafe_for_kidney_disease"]

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

models = {
    "diabetes_model.pkl": LinearRegression().fit(X_scaled, yD),
    "hypertension_model.pkl": LinearRegression().fit(X_scaled, yH),
    "heart_model.pkl": LinearRegression().fit(X_scaled, yHe),
    "obesity_model.pkl": LinearRegression().fit(X_scaled, yO),
    "kidney_model.pkl": LinearRegression().fit(X_scaled, yK),
}

for name, model in models.items():
    joblib.dump(model, f"models/{name}")

joblib.dump(label_encoders, "models/label_encoders.pkl")
joblib.dump(scaler, "models/scaler.pkl")

print("✅ Models trained and saved.")