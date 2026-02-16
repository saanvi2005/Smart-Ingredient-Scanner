import re

def extract_ingredients(text):
    """
    Cleans raw OCR text and extracts possible ingredients.
    We split using commas, semicolons, and parentheses.
    """
    if not text:
        return []

    # Lowercase
    text = text.lower()

    # Replace newlines with space
    text = text.replace("\n", " ")

    # Split using common separators
    parts = re.split(r",|;|\(|\)", text)

    # Clean each extracted part
    ingredients = []
    for p in parts:
        cleaned = p.strip()
        # Include only words that look like actual ingredients
        if len(cleaned) > 2 and any(c.isalpha() for c in cleaned):
            ingredients.append(cleaned)

    return ingredients