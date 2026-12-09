from .llm import ask_claude, load_prompt

FACT_LABELS = [
    ("bedrooms", "bedrooms"),
    ("bathrooms", "bathrooms"),
    ("area_m2", "area (m²)"),
    ("year", "year"),
    ("mileage", "mileage (km)"),
    ("brand", "brand/model"),
]


def _facts(details):
    lines = []
    for key in ("title", "category", "listing_type", "city", "address", "price", "currency", "rent_period"):
        if details.get(key):
            lines.append(f"{key}: {details[key]}")
    for key, label in FACT_LABELS:
        if details.get(key):
            lines.append(f"{label}: {details[key]}")
    return lines


def fallback_description(details):
    """Deterministic description built only from supplied facts."""
    kind = (details.get("category") or "property").replace("_", " ").title()
    offer = "for rent" if details.get("listing_type") == "RENT" else "for sale"
    where = ", ".join(x for x in (details.get("address"), details.get("city")) if x)
    parts = [f"{kind} {offer}" + (f" in {where}." if where else ".")]
    specs = [f"{details[k]} {label}" for k, label in FACT_LABELS if details.get(k)]
    if specs:
        parts.append("Key details: " + ", ".join(specs) + ".")
    if details.get("price"):
        period = f" per {details['rent_period']}" if details.get("rent_period") else ""
        parts.append(f"Price: {details['price']} {details.get('currency', '')}{period}.".replace("  ", " "))
    parts.append("Get in touch through the contact buttons to arrange a visit.")
    return " ".join(parts)


def generate_description(details):
    text = ask_claude(load_prompt("description_writer.txt"), "\n".join(_facts(details)), max_tokens=300)
    return (text or "").strip() or fallback_description(details)
