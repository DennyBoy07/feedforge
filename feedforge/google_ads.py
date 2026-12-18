"""FeedForge — free clean-room clone of the Google Ads side of G-MOS Creatives.

This module implements the deterministic parts of the Google Ads module:
search-ad (RSA) generation from a product feed, keyword generation,
campaign assembly and feed/ad error detection.

It never talks to Google. Everything here is local, deterministic and
offline; the BYOK API slot lives in :mod:`feedforge.byok`.

Product dicts use the Google Shopping field names::

    {
        "id": "sku-1", "title": "Running Shoes", "description": "...",
        "price": 59.99, "sale_price": 49.99, "currency": "USD",
        "brand": "Acme", "category": "Footwear > Running",
        "availability": "in_stock", "stock": 12,
        "link": "https://example.com/p/1",
        "image_link": "https://example.com/i/1.jpg",
    }
"""

from __future__ import annotations

import re

__all__ = [
    "HEADLINE_MAX",
    "DESCRIPTION_MAX",
    "generate_keywords",
    "generate_rsa",
    "generate_campaign",
    "detect_errors",
    "fix_suggestion",
]

HEADLINE_MAX = 30
DESCRIPTION_MAX = 90

# Words that carry no keyword value on their own.
_STOPWORDS = frozenset(
    {
        "a", "an", "the", "and", "or", "of", "for", "with", "in", "on", "to",
        "by", "at", "from", "is", "are", "was", "were", "it", "its", "this",
        "that", "these", "those", "new", "best", "top", "free", "buy", "shop",
        "online", "sale", "cheap", "only", "now", "get", "all", "more",
    }
)

_WORD_RE = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)?")


def _words(text):
    """Lowercase alphanumeric tokens from *text*."""
    if not text:
        return []
    return _WORD_RE.findall(str(text).lower())


def _truncate(text, limit):
    """Truncate *text* to *limit* chars, keeping whole words where possible."""
    text = str(text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].strip()
    return cut or text[:limit]


def _price_text(product):
    """Human-readable price, preferring the sale price when present."""
    price = product.get("sale_price") or product.get("price")
    if price is None:
        return ""
    currency = product.get("currency") or ""
    try:
        amount = float(price)
    except (TypeError, ValueError):
        return str(price)
    if amount == int(amount):
        amount = int(amount)
    return f"{currency} {amount}".strip()


def _as_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def generate_keywords(product, max_keywords=12):
    """Build a semantic keyword core for one product.

    Keywords come from the title words, brand, category and the
    description's meaningful words. Returned lowercase, deduplicated,
    in priority order, and never stopwords-only.
    """
    seen = []
    seen_set = set()

    def _add(keyword):
        keyword = " ".join(keyword.split()).strip().lower()
        if not keyword or keyword in seen_set:
            return
        if all(word in _STOPWORDS for word in keyword.split()):
            return
        seen_set.add(keyword)
        seen.append(keyword)

    title = product.get("title") or ""
    brand = product.get("brand") or ""
    category = product.get("category") or ""

    # Single meaningful words from the title (highest value).
    for word in _words(title):
        if word not in _STOPWORDS and len(word) > 1:
            _add(word)

    # The full title and brand+title phrases (skip the brand prefix
    # when the title already starts with the brand).
    if title.strip():
        _add(title)
    if brand and title.strip() and not title.lower().startswith(brand.lower()):
        _add(f"{brand} {title}")
    if brand:
        _add(brand)
    if category:
        # "Footwear > Running" -> "footwear", "running", full path.
        parts = [p.strip() for p in str(category).replace(">", "/").split("/") if p.strip()]
        for part in parts:
            _add(part)
        _add(category.replace(">", " ").strip())

    # Attribute words from the description.
    for word in _words(product.get("description") or ""):
        if word not in _STOPWORDS and len(word) > 2:
            _add(word)

    # Brand + category combinations.
    if brand and category:
        leaf = str(category).replace(">", "/").split("/")[-1].strip()
        if leaf:
            _add(f"{brand} {leaf}")

    return seen[:max(max_keywords, 0)]


def generate_rsa(product):
    """Generate one Responsive Search Ad for a product.

    Returns ``{"headlines": [...<=15, each <=30 chars],
    "descriptions": [...<=4, each <=90 chars], "final_url": link,
    "path": [...]}``.
    """
    title = (product.get("title") or "").strip()
    brand = (product.get("brand") or "").strip()
    price = _price_text(product)
    sale_price = product.get("sale_price")
    regular_price = product.get("price")

    headline_templates = []
    if title:
        headline_templates.append(title)
    if brand and title and not title.lower().startswith(brand.lower()):
        headline_templates.append(f"{brand} {title}")
    if brand:
        headline_templates.append(brand)
    if price:
        headline_templates.append(f"From {price}")
        if title:
            headline_templates.append(f"{title} - {price}")
    if sale_price and regular_price:
        try:
            pct = round((1 - float(sale_price) / float(regular_price)) * 100)
            if pct > 0:
                headline_templates.append(f"Save {pct}% Today")
                headline_templates.append("On Sale Now")
        except (TypeError, ValueError, ZeroDivisionError):
            pass
    headline_templates.extend(
        [
            "Shop Now",
            "Free Delivery Available",
            "Quality You Can Trust",
            "Order Online Today",
            "Limited Stock Available",
        ]
    )

    headlines = []
    for candidate in headline_templates:
        headline = _truncate(candidate, HEADLINE_MAX)
        if headline and headline not in headlines:
            headlines.append(headline)
        if len(headlines) >= 15:
            break

    description = (product.get("description") or "").strip()
    description_templates = []
    if description:
        description_templates.append(description)
    if title and price:
        description_templates.append(f"Shop {title} from {price}. Order online today.")
    if brand and title and not title.lower().startswith(brand.lower()):
        description_templates.append(
            f"Discover {brand} {title} — quality, value and fast delivery."
        )
    if title:
        description_templates.append(f"Shop {title} online. Great quality at a great price.")
    description_templates.append("Shop online now — quality products, great prices, fast delivery.")

    descriptions = []
    for candidate in description_templates:
        text = _truncate(candidate, DESCRIPTION_MAX)
        if text and text not in descriptions:
            descriptions.append(text)
        if len(descriptions) >= 4:
            break

    link = product.get("link") or ""
    path = []
    if brand:
        path.append(re.sub(r"[^A-Za-z0-9-]", "", brand.lower())[:15])
    if title:
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        if slug:
            path.append(slug[:15])

    return {
        "headlines": headlines,
        "descriptions": descriptions,
        "final_url": link,
        "path": path,
    }


def generate_campaign(products):
    """Generate one campaign per product: keywords + RSA ad copy."""
    campaigns = []
    for product in products:
        campaigns.append(
            {
                "product_id": product.get("id"),
                "keywords": generate_keywords(product),
                "rsa": generate_rsa(product),
            }
        )
    return {"campaigns": campaigns}


def _error(error_type, product_id, message, severity="warning"):
    return {
        "type": error_type,
        "product_id": product_id,
        "message": message,
        "severity": severity,
    }


def detect_errors(products, ads=None):
    """Detect feed and ad errors.

    Covers: duplicate titles, duplicate ids, missing title / price /
    link / image_link, headline > 30 chars, description > 90 chars,
    price <= 0, out-of-stock product carrying a sale_price, and titles
    too short to be useful (< 3 characters).
    """
    errors = []
    seen_ids = {}
    seen_titles = {}

    for product in products:
        pid = product.get("id")
        title = (product.get("title") or "").strip()

        if pid in seen_ids:
            errors.append(
                _error(
                    "duplicate_id",
                    pid,
                    f"Duplicate product id '{pid}' (first seen at index "
                    f"{seen_ids[pid]}).",
                    "error",
                )
            )
        else:
            seen_ids[pid] = len(seen_ids)

        if title:
            key = title.lower()
            if key in seen_titles:
                errors.append(
                    _error(
                        "duplicate_title",
                        pid,
                        f"Duplicate title '{title}' (also used by "
                        f"product '{seen_titles[key]}').",
                        "error",
                    )
                )
            else:
                seen_titles[key] = pid

        if not title:
            errors.append(
                _error("missing_title", pid, "Product has no title.", "error")
            )
        elif len(title) < 3:
            errors.append(
                _error(
                    "title_too_short",
                    pid,
                    f"Title '{title}' is too short ({len(title)} characters).",
                    "warning",
                )
            )

        price = _as_float(product.get("price"))
        if product.get("price") in (None, ""):
            errors.append(
                _error("missing_price", pid, "Product has no price.", "error")
            )
        elif price is not None and price <= 0:
            errors.append(
                _error(
                    "invalid_price",
                    pid,
                    f"Price {product.get('price')} is not greater than zero.",
                    "error",
                )
            )

        if not (product.get("link") or "").strip():
            errors.append(
                _error("missing_link", pid, "Product has no link.", "error")
            )
        if not (product.get("image_link") or "").strip():
            errors.append(
                _error(
                    "missing_image_link",
                    pid,
                    "Product has no image_link.",
                    "warning",
                )
            )

        availability = str(product.get("availability") or "").lower()
        stock = product.get("stock")
        out_of_stock = availability == "out_of_stock" or (
            stock is not None and _as_float(stock) == 0
        )
        if out_of_stock and product.get("sale_price") not in (None, ""):
            errors.append(
                _error(
                    "out_of_stock_on_sale",
                    pid,
                    "Out-of-stock product still carries a sale_price.",
                    "warning",
                )
            )

    # Ad-copy limit checks, if ads were supplied.
    if ads:
        for ad in ads:
            pid = ad.get("product_id") or ad.get("id")
            rsa = ad.get("rsa") or ad
            for headline in rsa.get("headlines", []):
                if len(headline) > HEADLINE_MAX:
                    errors.append(
                        _error(
                            "headline_too_long",
                            pid,
                            f"Headline '{headline}' is {len(headline)} chars "
                            f"(limit {HEADLINE_MAX}).",
                            "error",
                        )
                    )
            for description in rsa.get("descriptions", []):
                if len(description) > DESCRIPTION_MAX:
                    errors.append(
                        _error(
                            "description_too_long",
                            pid,
                            f"Description is {len(description)} chars "
                            f"(limit {DESCRIPTION_MAX}).",
                            "error",
                        )
                    )
            if not (rsa.get("final_url") or "").strip():
                errors.append(
                    _error(
                        "missing_final_url",
                        pid,
                        "Ad has no final_url.",
                        "error",
                    )
                )

    return errors


_SUGGESTIONS = {
    "duplicate_id": "Give each product a unique id.",
    "duplicate_title": "Make the title unique — add a variant, colour or size.",
    "missing_title": "Add a descriptive title (at least 3 characters).",
    "title_too_short": "Expand the title so it describes the product.",
    "missing_price": "Add a price greater than zero.",
    "invalid_price": "Set the price to a value greater than zero.",
    "missing_link": "Add the product page URL in 'link'.",
    "missing_image_link": "Add an 'image_link' so creatives can be rendered.",
    "out_of_stock_on_sale": "Remove the sale_price or restock the product.",
    "headline_too_long": "Shorten the headline to 30 characters or fewer.",
    "description_too_long": "Shorten the description to 90 characters or fewer.",
    "missing_final_url": "Set the ad's final_url to the product link.",
}


def fix_suggestion(error):
    """Return a one-line human-readable fix suggestion for an error dict."""
    error_type = error.get("type") if isinstance(error, dict) else None
    return _SUGGESTIONS.get(
        error_type, "Review the product data and correct the reported issue."
    )
