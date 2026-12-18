"""Feed parsing: CSV / XML (Google Shopping RSS 2.0) / JSON, file or URL.

Every product is normalised to a dict with Google Shopping fields so the
rest of the package never has to care about the input format.
"""

import csv
import io
import json
import re
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET

SUPPORTED_FORMATS = ("csv", "xml", "json")

# Google Shopping field names we normalise to.
FIELDS = (
    "id", "title", "description", "price", "sale_price", "currency",
    "link", "image_link", "brand", "category", "availability", "stock",
    "condition", "gtin", "mpn",
    "custom_label_0", "custom_label_1", "custom_label_2",
    "custom_label_3", "custom_label_4",
    "sale_start", "sale_end", "delivery_info",
)

# Common alternative header/field spellings -> canonical field.
ALIASES = {
    "product_type": "category",
    "producttype": "category",
    "product_category": "category",
    "image": "image_link",
    "image_url": "image_link",
    "url": "link",
    "product_url": "link",
    "name": "title",
    "product_name": "title",
    "desc": "description",
    "saleprice": "sale_price",
    "sale price": "sale_price",
    "sale_price_effective_date": "sale_start",
    "in_stock": "availability",
    "quantity": "stock",
    "inventory": "stock",
}

_PRICE_RE = re.compile(r"[-+]?\d[\d,]*\.?\d*")


def _parse_price(value):
    """Parse a loose price string ('$19.99', '19.99 USD', '1,299.00').

    Returns (price_float_or_None, currency_code_or_None).
    """
    if value is None:
        return None, None
    if isinstance(value, (int, float)):
        return float(value), None
    text = str(value).strip()
    if not text:
        return None, None
    currency = None
    for code in ("USD", "EUR", "GBP", "INR", "AUD", "CAD", "JPY"):
        if code in text.upper():
            currency = code
            break
    if currency is None:
        for symbol, code in (("$", "USD"), ("€", "EUR"), ("£", "GBP"), ("₹", "INR")):
            if symbol in text:
                currency = code
                break
    match = _PRICE_RE.search(text.replace(",", ""))
    if not match:
        return None, currency
    try:
        return float(match.group(0)), currency
    except ValueError:
        return None, currency


def _parse_int(value):
    if value is None or str(value).strip() == "":
        return None
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return None


def _clean(value):
    """Strip whitespace; blank strings become None."""
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def normalise(raw):
    """Normalise one raw product mapping to the canonical field set."""
    item = {}
    for key, value in dict(raw).items():
        norm_key = ALIASES.get(str(key).strip().lower(), str(key).strip().lower())
        item[norm_key] = value

    price, price_currency = _parse_price(item.get("price"))
    sale_price, sale_currency = _parse_price(item.get("sale_price"))
    currency = _clean(item.get("currency")) or price_currency or sale_currency or "USD"

    product = {field: None for field in FIELDS}
    product["id"] = _clean(item.get("id"))
    product["title"] = _clean(item.get("title"))
    product["description"] = _clean(item.get("description"))
    product["price"] = price
    product["sale_price"] = sale_price
    product["currency"] = currency
    product["link"] = _clean(item.get("link"))
    product["image_link"] = _clean(item.get("image_link"))
    product["brand"] = _clean(item.get("brand"))
    product["category"] = _clean(item.get("category"))
    product["availability"] = _clean(item.get("availability")) or "in stock"
    product["stock"] = _parse_int(item.get("stock"))
    product["condition"] = _clean(item.get("condition")) or "new"
    product["gtin"] = _clean(item.get("gtin"))
    product["mpn"] = _clean(item.get("mpn"))
    for i in range(5):
        product[f"custom_label_{i}"] = _clean(item.get(f"custom_label_{i}"))
    product["sale_start"] = _clean(item.get("sale_start"))
    product["sale_end"] = _clean(item.get("sale_end"))
    product["delivery_info"] = _clean(item.get("delivery_info"))
    return product


def _detect_format(source_text, hint=None):
    if hint:
        hint = hint.lower().lstrip(".")
        if hint in SUPPORTED_FORMATS:
            return hint
    stripped = source_text.lstrip()
    if stripped.startswith("{") or stripped.startswith("["):
        return "json"
    if stripped.startswith("<"):
        return "xml"
    return "csv"


def parse_feed_text(text, fmt=None):
    """Parse feed text in CSV, XML or JSON format. Returns a list of products."""
    fmt = _detect_format(text, fmt)
    if fmt == "json":
        return _parse_json(text)
    if fmt == "xml":
        return _parse_xml(text)
    return _parse_csv(text)


def _parse_csv(text):
    reader = csv.DictReader(io.StringIO(text))
    products = []
    for row in reader:
        if row is None:
            continue
        clean = {k.strip(): v for k, v in row.items() if k is not None}
        if not any(v for v in clean.values()):
            continue
        products.append(normalise(clean))
    return products


def _parse_json(text):
    data = json.loads(text)
    if isinstance(data, dict):
        for key in ("products", "items", "feed"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
        else:
            data = [data]
    return [normalise(item) for item in data if isinstance(item, dict)]


def _strip_ns(tag):
    return tag.rsplit("}", 1)[-1]


def _parse_xml(text):
    root = ET.fromstring(text)
    products = []
    for item in root.iter():
        if _strip_ns(item.tag) != "item":
            continue
        raw = {}
        for child in item:
            key = _strip_ns(child.tag)
            raw[key] = (child.text or "").strip()
        products.append(normalise(raw))
    return products


def fetch_url(url, timeout=15):
    """Fetch a URL and return its text. Raises URLError on failure."""
    request = urllib.request.Request(url, headers={"User-Agent": "FeedForge/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def parse_feed(source):
    """Parse a feed from a local path or an http(s) URL.

    Auto-detects CSV / XML / JSON from content (and file extension as a hint).
    """
    if isinstance(source, str) and source.startswith(("http://", "https://")):
        text = fetch_url(source)
        return parse_feed_text(text)
    with open(source, "r", encoding="utf-8-sig") as handle:
        text = handle.read()
    hint = None
    if isinstance(source, str) and "." in source:
        hint = source.rsplit(".", 1)[-1].lower()
    return parse_feed_text(text, fmt=hint)
