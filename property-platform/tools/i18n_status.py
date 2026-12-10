#!/usr/bin/env python3
"""Report translation coverage per locale for extracted Django messages."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from i18n_extract import extract_project, read_po  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def status(locale):
    po = ROOT / "locale" / locale / "LC_MESSAGES" / "django.po"
    msgids = extract_project(ROOT)
    existing, _header = read_po(po)
    translated = [m for m in msgids if existing.get(m, "").strip()]
    missing = [m for m in msgids if not existing.get(m, "").strip()]
    pct = (len(translated) / len(msgids) * 100) if msgids else 0
    return {
        "locale": locale,
        "extracted": len(msgids),
        "translated": len(translated),
        "missing": len(missing),
        "percent": round(pct, 1),
        "missing_sample": missing[:30],
    }


def main():
    locales = sys.argv[1:] or ["en", "ar", "fr"]
    for locale in locales:
        info = status(locale)
        print(f"{info['locale']}: {info['translated']}/{info['extracted']} ({info['percent']}%), missing {info['missing']}")
        for m in info["missing_sample"]:
            print("  -", m[:90])
    return 0


if __name__ == "__main__":
    sys.exit(main())
