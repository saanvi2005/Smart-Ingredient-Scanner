from fastapi import FastAPI, UploadFile, File
import shutil
import os

from fastapi.middleware.cors import CORSMiddleware

from utils.ocr import extract_text
from utils.parser import extract_ingredients
from utils.classify import classify_ingredients

app = FastAPI()

# Set up CORS middleware to allow frontend requests
origins = [
    "http://localhost",
    "http://localhost:3000",
    "http://localhost:8000",
    "http://127.0.0.1",
    "http://127.0.0.1:8000"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure temp folder exists
if not os.path.exists("temp"):
    os.makedirs("temp")


@app.post("/scan")
async def scan_product(image: UploadFile = File(...)):
    """
    1. Save uploaded image
    2. Run OCR
    3. Extract ingredients
    4. Classify safety
    """
    temp_path = f"temp/{image.filename}"

    # Save the uploaded image temporarily
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(image.file, buffer)

    # Run OCR
    raw_text = extract_text(temp_path)

    # Extract possible ingredients
    ingredients = extract_ingredients(raw_text)

    # Classify them
    classified = classify_ingredients(ingredients)

    return {
        "raw_text": raw_text,
        "ingredients": classified
    }