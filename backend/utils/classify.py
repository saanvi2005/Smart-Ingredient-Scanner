
import json
import os

# Load ingredient safety database
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "ingredient_db.json")

with open(DB_PATH, "r") as f:
    SAFETY_DB = json.load(f)


def classify_ingredients(ingredients):
    """
    Matches each ingredient against the safety database.
    If found → returns score & risk.
    If not found → marks as unknown.
    """
    results = []

    for ing in ingredients:
        matched = False

        for key in SAFETY_DB:
            # If keyword is present in ingredient name
            if key in ing:
                results.append({
                    "ingredient": ing,
                    "score": SAFETY_DB[key]["score"],
                    "risk": SAFETY_DB[key]["risk"]
                })
                matched = True
                break

        if not matched:
            results.append({
                "ingredient": ing,
                "score": "unknown",
                "risk": None
            })

    return results
