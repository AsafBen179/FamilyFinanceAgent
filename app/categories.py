"""Bilingual category definitions for expense tracking."""

# Category definitions: key -> {en: English name, he: Hebrew name}
CATEGORIES = {
    "insurance": {"en": "Insurance", "he": "ביטוח"},
    "unexpected": {"en": "Unexpected Expenses", "he": "הוצאות בלתי צפויות"},
    "entertainment": {"en": "Entertainment", "he": "בידור"},
    "smoking": {"en": "Smoking", "he": "עישון"},
    "fitness": {"en": "Fitness", "he": "כושר"},
    "shopping": {"en": "General Shopping", "he": "קניות כלליות"},
    "vehicle": {"en": "Vehicle & Transportation", "he": "רכב ותחבורה"},
    "subscriptions": {"en": "Digital Subscriptions", "he": "מנויים דיגיטליים"},
    "clothing": {"en": "Clothing & Footwear", "he": "ביגוד והנעלה"},
    "home": {"en": "Home Maintenance", "he": "תחזוקת הבית"},
    "treatments": {"en": "Treatments", "he": "טיפולים"},
    "pharmacy": {"en": "Pharmacy & Medications", "he": "בית מרקחת ותרופות"},
    "beauty": {"en": "Beauty & Cosmetics", "he": "יופי וקוסמטיקה"},
    "furniture": {"en": "Furniture & Moving", "he": "ריהוט והובלות"},
    "education": {"en": "Education", "he": "חינוך"},
    "gifts": {"en": "Gifts", "he": "מתנות"},
    "groceries": {"en": "Groceries & Supermarket", "he": "מכולת וסופר"},
    "pool": {"en": "Wave Pool", "he": "גלי ים"},
    "donations": {"en": "Donations", "he": "תרומות"},
    "vacations": {"en": "Vacations", "he": "חופשות"},
    "dining": {"en": "Dining Out", "he": "אוכל בחוץ"},
    "other": {"en": "Other", "he": "אחר"},
}

# Set of valid category keys
CATEGORY_KEYS = set(CATEGORIES.keys())

# List of category keys for enum
CATEGORY_ENUM = list(CATEGORIES.keys())


def get_category_name(key: str, lang: str = "en") -> str:
    """Get category display name in specified language."""
    cat = CATEGORIES.get(key.lower(), CATEGORIES["other"])
    return cat.get(lang, cat["en"])


def get_all_categories(lang: str = "en") -> dict[str, str]:
    """Get all categories as {key: display_name} for specified language."""
    return {k: v[lang] for k, v in CATEGORIES.items()}


def is_valid_category(key: str) -> bool:
    """Check if category key is valid."""
    return key.lower() in CATEGORY_KEYS


def normalize_category(key: str) -> str:
    """Normalize category key to lowercase, return 'other' if invalid."""
    key_lower = key.lower()
    return key_lower if key_lower in CATEGORY_KEYS else "other"
