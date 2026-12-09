"""Contact deep-links for an owner's social channels."""

from urllib.parse import quote

PROFILE_BASES = {
    "FACEBOOK": "https://facebook.com/",
    "INSTAGRAM": "https://instagram.com/",
    "TIKTOK": "https://tiktok.com/@",
    "TELEGRAM": "https://t.me/",
    "X": "https://x.com/",
    "YOUTUBE": "https://youtube.com/@",
    "LINKEDIN": "https://linkedin.com/in/",
}

# Tailwind classes for each platform button
BUTTON_STYLES = {
    "WHATSAPP": "bg-green-600 hover:bg-green-700",
    "FACEBOOK": "bg-blue-600 hover:bg-blue-700",
    "INSTAGRAM": "bg-pink-600 hover:bg-pink-700",
    "TIKTOK": "bg-slate-900 hover:bg-black",
    "TELEGRAM": "bg-sky-500 hover:bg-sky-600",
    "X": "bg-slate-800 hover:bg-slate-900",
    "YOUTUBE": "bg-red-600 hover:bg-red-700",
    "LINKEDIN": "bg-blue-800 hover:bg-blue-900",
    "PHONE": "bg-emerald-600 hover:bg-emerald-700",
    "EMAIL": "bg-slate-600 hover:bg-slate-700",
}


def _digits(value):
    return "".join(ch for ch in value if ch.isdigit())


def build_contact_url(platform, value, listing_title="", listing_url=""):
    """Return the clickable URL for a channel. WhatsApp links are pre-filled with the listing."""
    value = value.strip()
    if platform == "WHATSAPP":
        text = f"Hello, I'm interested in: {listing_title} {listing_url}".strip() if listing_title else "Hello"
        return f"https://wa.me/{_digits(value)}?text={quote(text)}"
    if platform == "PHONE":
        return f"tel:{value}"
    if platform == "EMAIL":
        subject = quote(f"Inquiry: {listing_title}") if listing_title else ""
        return f"mailto:{value}" + (f"?subject={subject}" if subject else "")
    if value.startswith(("http://", "https://")):
        return value
    return PROFILE_BASES[platform] + value.lstrip("@")
