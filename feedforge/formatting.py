"""Data formatting: price/currency display and text capitalisation."""

CURRENCY_SYMBOLS = {
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "INR": "₹",
    "AUD": "A$",
    "CAD": "C$",
    "JPY": "¥",
}

# Currencies whose symbol traditionally goes after the amount.
_SUFFIX_CURRENCIES = {"EUR"}


def format_price(value, currency="USD"):
    """Format a number as a price, e.g. format_price(19.99, "USD") -> "$19.99".

    Returns an empty string for None / unparseable values.
    """
    if value is None:
        return ""
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return ""
    code = (currency or "USD").upper()
    symbol = CURRENCY_SYMBOLS.get(code, code + " ")
    if code == "JPY":
        rendered = f"{symbol}{amount:,.0f}"
    else:
        rendered = f"{symbol}{amount:,.2f}"
    if code in _SUFFIX_CURRENCIES:
        rendered = f"{amount:,.2f} {symbol}"
    return rendered


def capitalise(text, mode="title"):
    """Capitalise text in one of the supported modes.

    Modes: "title" (Title Case), "upper" (ALL CAPS), "lower" (all lower),
    "sentence" (First letter of each sentence capitalised),
    "first" (only the very first letter capitalised).
    """
    if text is None:
        return ""
    text = str(text)
    if mode == "upper":
        return text.upper()
    if mode == "lower":
        return text.lower()
    if mode == "first":
        return text[:1].upper() + text[1:] if text else ""
    if mode == "sentence":
        import re

        def _cap(match):
            return match.group(1) + match.group(2).upper()

        lowered = text.lower()
        # Capitalise the start of the string and after ". ", "! ", "? ".
        return re.sub(r"(^|[.!?]\s+)([a-z])", _cap, lowered)
    # Default: "title"
    return text.title()


def format_field(value, kind):
    """Format a raw feed value by kind: "price", "currency", "capitalisation".

    ``kind`` may also be a capitalisation mode ("title", "upper", ...).
    """
    kind = (kind or "").lower()
    if kind == "price":
        return format_price(value)
    if kind == "currency":
        return format_price(value, currency=str(value) if value else "USD")
    if kind in ("title", "upper", "lower", "sentence", "first", "capitalisation"):
        mode = "title" if kind == "capitalisation" else kind
        return capitalise(value, mode)
    return "" if value is None else str(value)
