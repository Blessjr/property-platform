#!/usr/bin/env python
"""Refresh the committed demo photos (scripts/demo_images/) from Unsplash.

Development-only helper. The demo images are committed so `seed_demo_data.py`
works offline; re-run this only when you want fresh photos. Downloads real,
royalty-free (Unsplash-licensed) images from `images.unsplash.com` by photo ID.
"""

import ssl
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "demo_images"

# name -> Unsplash photo id (images.unsplash.com/photo-<id>-...)
PHOTOS = {
    "villa_0": "1641765606160-a1381c652846",
    "villa_1": "1524234599372-a5bd0194758d",
    "apartment_0": "1594873604892-b599f847e859",
    "apartment_1": "1628592102751-ba83b0314276",
    "downtown_0": "1512453979798-5ea266f8880c",
    "marina_0": "1518684079-3c830dcef090",
    "marina_1": "1765801122549-2c11dc9cbd78",
    "living_0": "1583847268964-b28dc8f51f92",
    "kitchen_0": "1600489000022-c2086d79f9d4",
    "commercial_0": "1486406146926-c627a92ad1ab",
    "land_0": "1495107334309-fcf20504a5ab",
    "land_1": "1587745890135-20db8c79b027",
    "home_0": "1480074568708-e7b720bb3f09",
}

CTX = ssl.create_default_context()
UA = {"User-Agent": "PropertyHubDemoSeeder/1.0"}


def download(photo_id, dest, w=1400, h=1000):
    url = f"https://images.unsplash.com/photo-{photo_id}?w={w}&h={h}&fit=crop&crop=entropy&fm=jpg&q=82"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60, context=CTX) as resp:  # noqa: S310
        data = resp.read()
    dest.write_bytes(data)
    return len(data)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    count = 0
    for name, photo_id in PHOTOS.items():
        try:
            size = download(photo_id, OUT / f"{name}.jpg")
            print(f"saved {name}.jpg ({size} bytes)")
            count += 1
        except Exception as exc:  # noqa: BLE001
            print(f"download failed for {name}: {exc}")
    print(f"Done. {count} images in {OUT}")


if __name__ == "__main__":
    main()
