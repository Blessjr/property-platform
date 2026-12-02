# API

Property search is performed by the homepage search form using keyword, city/region, price, category, listing type, bedroom count, and sort filters.

## `GET /assistant/search/?q=<text>`
Turns a sentence into filters such as `{"filters": {"category": "HOUSE", "type": "RENT", "city": "Yaoundé", "max_price": 300000}, "engine": "rules|claude"}`.

## `POST /assistant/describe/` (PropertyHub owner, CSRF)
Form fields (title, category, city, bedrooms…) → `{"description": "..."}`.
