"""Discount calculation from price / sale_price fields."""


def _to_float(value):
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def discount_pct(price, sale_price):
    """Discount percentage, rounded to 1 decimal place, or None.

    E.g. discount_pct(100, 75) -> 25.0. None when there is no valid sale.
    """
    price = _to_float(price)
    sale = _to_float(sale_price)
    if price is None or sale is None or price <= 0 or sale >= price:
        return None
    return round((price - sale) / price * 100, 1)


def discount_amount(price, sale_price):
    """Money saved (price - sale_price), rounded to 2dp, or None."""
    price = _to_float(price)
    sale = _to_float(sale_price)
    if price is None or sale is None or sale >= price:
        return None
    return round(price - sale, 2)


def is_on_sale(product):
    """True when the product has a sale price below its regular price."""
    if not product:
        return False
    return discount_pct(product.get("price"), product.get("sale_price")) is not None
