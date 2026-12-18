"""Creative renderer: draw a product creative on a Pillow canvas.

Works fully offline: if the product image cannot be downloaded, a clean
placeholder tile (coloured rounded rect + product initial / category text)
is drawn instead. Missing logos and fonts also fall back gracefully.
"""

import io
import os
import urllib.request
import urllib.error

from PIL import Image, ImageDraw, ImageFont

from .brandkit import DEFAULT_KIT
from .discount import discount_pct, is_on_sale
from .formatting import format_price
from .rules import should_show

SIZES = {
    "square": (1080, 1080),
    "landscape": (1200, 628),
    "story": (1080, 1920),
    "feed": (1200, 1200),
    "portrait": (1080, 1350),
}

_DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_DEJAVU_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _font(size, bold=False):
    """Best available font at ``size``; falls back to PIL's default font."""
    size = max(8, int(size))
    path = _DEJAVU_BOLD if bold else _DEJAVU
    try:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    except (OSError, IOError):
        pass
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except (OSError, IOError):
        return ImageFont.load_default()


def _hex_to_rgb(value, default=(255, 255, 255)):
    """Parse '#RRGGBB' (or '#RGB') to an (r, g, b) tuple."""
    if not value:
        return default
    text = str(value).strip().lstrip("#")
    try:
        if len(text) == 3:
            text = "".join(ch * 2 for ch in text)
        return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))
    except (ValueError, IndexError):
        return default


def _wrap_text(draw, text, font, max_width):
    """Wrap text into lines that fit ``max_width`` pixels."""
    words = str(text).split()
    lines, current = [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def _fetch_image_bytes(url, timeout=10):
    """Download image bytes, or return None on any failure (offline-safe)."""
    if not url:
        return None
    try:
        request = urllib.request.Request(
            url, headers={"User-Agent": "FeedForge/1.0"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except Exception:
        return None


def _draw_placeholder(draw, box, product, accent_rgb):
    """Clean placeholder tile: coloured rounded rect + initial/category."""
    x, y, w, h = box
    draw.rounded_rectangle([x, y, x + w, y + h], radius=24, fill=accent_rgb)
    title = (product.get("title") or "?").strip()
    initial = title[:1].upper() if title else "?"
    big = _font(min(h // 3, 160), bold=True)
    bbox = draw.textbbox((0, 0), initial, font=big)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((x + (w - tw) / 2, y + (h - th) / 2 - 20), initial,
              font=big, fill=(255, 255, 255))
    category = (product.get("category") or "product").strip()
    small = _font(28)
    cbbox = draw.textbbox((0, 0), category, font=small)
    cw = cbbox[2] - cbbox[0]
    draw.text((x + (w - cw) / 2, y + h - 60), category,
              font=small, fill=(255, 255, 255))


def _draw_product_image(canvas, box, product, accent_rgb, image_bytes=None):
    """Paste the product image into ``box``, or draw the placeholder tile."""
    x, y, w, h = box
    raw = image_bytes
    if raw is None:
        raw = _fetch_image_bytes(product.get("image_link"))
    if raw:
        try:
            img = Image.open(io.BytesIO(raw)).convert("RGB")
            img.thumbnail((w, h), Image.LANCZOS)
            paste_x = x + (w - img.width) // 2
            paste_y = y + (h - img.height) // 2
            canvas.paste(img, (paste_x, paste_y))
            return
        except Exception:
            pass  # fall through to the placeholder
    draw = ImageDraw.Draw(canvas)
    _draw_placeholder(draw, box, product, accent_rgb)


def render_creative(product, design, brand_kit=None, size=(1080, 1080),
                    output_path=None, image_bytes=None):
    """Render one creative and return the PIL Image.

    ``design`` is a template/design dict; coordinates are scaled from the
    design's own size to ``size``. Saves to ``output_path`` when given.
    Never crashes on a missing image, logo or font.
    """
    product = product or {}
    design = design or {}
    kit = brand_kit or DEFAULT_KIT
    width, height = size

    bg = _hex_to_rgb(design.get("background") or kit.background_color)
    accent = _hex_to_rgb(design.get("accent") or kit.accent_color)
    text_rgb = _hex_to_rgb(design.get("text_color") or kit.text_color)

    canvas = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(canvas)

    design_w, design_h = design.get("size") or (1080, 1080)
    sx = width / float(design_w or 1080)
    sy = height / float(design_h or 1080)

    def scale(x, y, w, h):
        return (int(x * sx), int(y * sy), int(w * sx), int(h * sy))

    currency = product.get("currency") or "USD"
    pct = discount_pct(product.get("price"), product.get("sale_price"))

    for element in design.get("elements", []):
        if not should_show(element, product):
            continue
        etype = element.get("type")
        x, y, w, h = scale(element.get("x", 0), element.get("y", 0),
                          element.get("w", 100), element.get("h", 50))
        color = _hex_to_rgb(element.get("color"), text_rgb)
        font_size = max(10, int(element.get("font_size", 32) * min(sx, sy)))

        if etype == "product_image":
            _draw_product_image(canvas, (x, y, w, h), product, accent,
                                image_bytes=image_bytes)
        elif etype == "title":
            text = element.get("value") or product.get("title") or ""
            font = _font(font_size, bold=True)
            lines = _wrap_text(draw, text, font, w)[:3]
            line_h = int(font_size * 1.25)
            for i, line in enumerate(lines):
                draw.text((x, y + i * line_h), line, font=font, fill=color)
        elif etype == "price":
            if is_on_sale(product):
                sale = format_price(product.get("sale_price"), currency)
                old = format_price(product.get("price"), currency)
                font = _font(font_size, bold=True)
                draw.text((x, y), sale, font=font, fill=color)
                old_font = _font(max(12, font_size // 2))
                old_w = draw.textlength(old, font=old_font)
                draw.text((x + draw.textlength(sale, font=font) + 16, y + font_size // 3),
                          old, font=old_font, fill=(150, 150, 150))
                draw.line([(x + draw.textlength(sale, font=font) + 16,
                            y + font_size // 2),
                           (x + draw.textlength(sale, font=font) + 16 + old_w,
                            y + font_size // 2)], fill=(150, 150, 150), width=2)
            else:
                font = _font(font_size, bold=True)
                draw.text((x, y), format_price(product.get("price"), currency),
                          font=font, fill=color)
        elif etype == "badge":
            # Discount badge ("-25%") when on sale, else "SALE".
            label = f"−{pct:g}%" if pct is not None else "SALE"
            draw.rounded_rectangle([x, y, x + w, y + h], radius=int(h * 0.25),
                                   fill=color)
            font = _font(max(14, int(font_size * 0.9)), bold=True)
            bbox = draw.textbbox((0, 0), label, font=font)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            draw.text((x + (w - tw) / 2, y + (h - th) / 2),
                      label, font=font, fill=(255, 255, 255))
        elif etype == "brand":
            text = element.get("value") or product.get("brand") or kit.name or ""
            font = _font(font_size, bold=True)
            draw.text((x, y), str(text).upper(), font=font, fill=color)
        elif etype == "delivery":
            text = element.get("value") or product.get("delivery_info") or ""
            if text:
                font = _font(font_size)
                draw.text((x, y), str(text), font=font, fill=color)

    # Brand name footer when the design has no brand element.
    if not any(el.get("type") == "brand" for el in design.get("elements", [])):
        brand = product.get("brand") or kit.name
        if brand:
            font = _font(28, bold=True)
            draw.text((int(width * 0.05), height - 50), str(brand).upper(),
                      font=font, fill=text_rgb)

    # Logo overlay, if the kit points at a readable image file.
    if kit.logo_path and os.path.exists(kit.logo_path):
        try:
            logo = Image.open(kit.logo_path).convert("RGBA")
            logo.thumbnail((int(width * 0.18), int(height * 0.08)), Image.LANCZOS)
            canvas.paste(logo, (int(width * 0.05), int(height * 0.04)), logo)
        except Exception:
            pass

    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        canvas.save(output_path)
    return canvas


def render_all_sizes(product, design, brand_kit=None, out_dir="output"):
    """Render the product in every size in SIZES. Returns a list of paths."""
    os.makedirs(out_dir, exist_ok=True)
    product_id = (product.get("id") or "product").replace("/", "_")
    paths = []
    for name, size in SIZES.items():
        path = os.path.join(out_dir, f"{product_id}_{name}.png")
        render_creative(product, design, brand_kit=brand_kit, size=size,
                        output_path=path)
        paths.append(path)
    return paths
