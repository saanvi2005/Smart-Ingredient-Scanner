from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import shutil
import os

from fastapi.middleware.cors import CORSMiddleware

from utils.ocr import extract_text
from utils.parser import extract_ingredients
from utils.classify import classify_ingredients
from utils.predictor import classify_with_ml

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


# Serve the frontend
@app.get("/")
async def read_root():
    """Serve the main HTML file"""
    return FileResponse(os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html"))


# Serve static files (CSS, JS)
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
app.mount("/static", StaticFiles(directory=frontend_path), name="static")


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

    # Classify them with ML
    classified = classify_with_ml(ingredients)

    return {
        "raw_text": raw_text,
        "ingredients": classified
    }
