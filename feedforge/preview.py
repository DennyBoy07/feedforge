"""Local preview gallery — a self-contained HTML page of creatives.

``build_gallery`` takes rendered creative images (paths, or
``(path, caption)`` tuples) and writes a small standalone HTML file
that shows them in a grid with a title and a size caption per image.
Images are referenced by relative filename: files that live elsewhere
are copied next to the HTML file so the gallery works when moved.
"""

from __future__ import annotations

import html
import os
import shutil

__all__ = ["build_gallery"]


def _normalise_images(images):
    """Yield ``(path, caption)`` pairs from paths or ``(path, caption)`` tuples."""
    for item in images:
        if isinstance(item, (tuple, list)):
            path, caption = item[0], item[1] if len(item) > 1 else ""
        else:
            path, caption = item, ""
        yield str(path), str(caption or "")


def _image_size(path):
    """Return ``(width, height)`` for an image, or ``None`` when unreadable."""
    try:
        from PIL import Image

        with Image.open(path) as image:
            return image.size
    except Exception:
        return None


def build_gallery(images, output_path, title="FeedForge preview"):
    """Write an HTML gallery of *images* to *output_path*; returns the path.

    Images are referenced by relative filename. An image that does not
    already sit next to the HTML file is copied there first.
    """
    output_path = str(output_path)
    out_dir = os.path.dirname(os.path.abspath(output_path))
    os.makedirs(out_dir, exist_ok=True)

    cards = []
    for path, caption in _normalise_images(images):
        filename = os.path.basename(path)
        dest = os.path.join(out_dir, filename)
        if os.path.abspath(path) != os.path.abspath(dest):
            if os.path.exists(path):
                shutil.copyfile(path, dest)
        size = _image_size(path)
        size_text = f"{size[0]} x {size[1]} px" if size else ""
        label = caption or filename
        cards.append(
            "<figure>"
            f"<img src=\"{html.escape(filename, quote=True)}\" "
            f"alt=\"{html.escape(label, quote=True)}\" loading=\"lazy\">"
            f"<figcaption>{html.escape(label)}"
            + (f"<br><span>{html.escape(size_text)}</span>" if size_text else "")
            + "</figcaption></figure>"
        )

    page = (
        "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{html.escape(title)}</title>\n"
        "<style>\n"
        "body{font-family:system-ui,sans-serif;margin:0;padding:24px;"
        "background:#111827;color:#f9fafb}\n"
        "h1{font-size:20px;margin:0 0 16px}\n"
        ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));"
        "gap:16px}\n"
        "figure{margin:0;background:#1f2937;border-radius:8px;overflow:hidden}\n"
        "img{display:block;width:100%;height:auto}\n"
        "figcaption{padding:10px 12px;font-size:14px}\n"
        "figcaption span{color:#9ca3af;font-size:12px}\n"
        "</style>\n</head>\n<body>\n"
        f"<h1>{html.escape(title)}</h1>\n"
        "<div class=\"grid\">\n" + "\n".join(cards) + "\n</div>\n"
        "</body>\n</html>\n"
    )

    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(page)
    return output_path
