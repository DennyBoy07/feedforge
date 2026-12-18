"""Rules engine: decide whether a design element should be shown.

Conditions are dicts, e.g. {"field": "price", "op": "gt", "value": 50},
{"date_range": {"start": "2026-12-01", "end": "2026-12-31"}},
{"and": [...]}, {"or": [...]}.
"""

from datetime import date, datetime

SALE_ACTIVE = "sale_active"  # sentinel field name for the sale-window check


def _parse_date(value):
    """Parse an ISO date/datetime string (or date) to a date, else None."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S",
                "%Y/%m/%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(text[:19] if "T" in text else text, fmt).date()
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text).date()
    except ValueError:
        return None


def _is_sale_active(product, now=None):
    """True when today (or ``now``) falls inside the product's sale window."""
    today = _parse_date(now) or date.today()
    start = _parse_date(product.get("sale_start"))
    end = _parse_date(product.get("sale_end"))
    if start and today < start:
        return False
    if end and today > end:
        return False
    # A sale window exists only if at least one bound is set, or the
    # product actually has a sale price.
    if start is None and end is None:
        return product.get("sale_price") is not None
    return True


def _compare(op, actual, expected):
    if op == "eq":
        return actual == expected
    if op == "ne":
        return actual != expected
    if op == "contains":
        if actual is None:
            return False
        return str(expected).lower() in str(actual).lower()
    if op in ("gt", "lt", "gte", "lte"):
        try:
            a, b = float(actual), float(expected)
        except (TypeError, ValueError):
            return False
        if op == "gt":
            return a > b
        if op == "lt":
            return a < b
        if op == "gte":
            return a >= b
        return a <= b
    if op == "exists":
        return actual is not None and str(actual).strip() != ""
    if op == "is_empty":
        return actual is None or str(actual).strip() == ""
    return False


def evaluate_condition(product, cond, now=None):
    """Evaluate a condition dict against a product. Unknown shapes -> False."""
    if not cond:
        return True
    if not isinstance(cond, dict):
        return False
    product = product or {}
    if "and" in cond:
        return all(evaluate_condition(product, sub, now) for sub in cond["and"])
    if "or" in cond:
        return any(evaluate_condition(product, sub, now) for sub in cond["or"])
    if "date_range" in cond:
        today = _parse_date(now) or date.today()
        range_ = cond["date_range"] or {}
        start = _parse_date(range_.get("start"))
        end = _parse_date(range_.get("end"))
        if start and today < start:
            return False
        if end and today > end:
            return False
        return True
    field = cond.get("field")
    op = cond.get("op", "eq")
    if field == SALE_ACTIVE:
        active = _is_sale_active(product, now)
        return active if op in ("eq", "exists") else not active
    return _compare(op, product.get(field), cond.get("value"))


def should_show(element, product, now=None):
    """True when the element has no condition, or its condition matches."""
    if not element:
        return False
    cond = element.get("condition")
    if cond is None:
        return True
    return evaluate_condition(product, cond, now)
