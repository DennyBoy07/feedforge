"""Renderer tests (offline).

Covers original features:
- C2  custom designs (brand kit + design applied at render time)
- C8  large catalogs (one design across many products; render_all_sizes)
- C14 one design reused across channels (same design, multiple sizes)
- C17 price / promo / badge overlays on the image

All renders use an unreachable image_link (127.0.0.1:1) so the
placeholder tile is exercised and no network is ever touched.
"""

import os

from PIL import Image

from feedforge.brandkit import DEFAULT_KIT, BrandKit
from feedforge.renderer import SIZES, render_all_sizes, render_creative
from feedforge.templates import get_template

from helpers import make_product


def _distinct_colours(image):
    """Number of distinct colours in a downscaled copy (non-blank check)."""
    small = image.convert("RGB").resize((54, 54))
    return len(set(small.getdata()))


def test_render_square_exact_dimensions(tmp_path):
    out = tmp_path / "square.png"
    image = render_creative(make_product(), get_template("generic"),
                            size=(1080, 1080), output_path=str(out))
    assert isinstance(image, Image.Image)
    assert image.size == (1080, 1080)
    assert out.exists()
    with Image.open(out) as saved:
        assert saved.size == (1080, 1080)
        assert saved.format == "PNG"


def test_render_landscape_exact_dimensions():
    image = render_creative(make_product(), get_template("electronics"),
                            size=(1200, 628))
    assert image.size == (1200, 628)


def test_render_all_sizes(tmp_path):
    paths = render_all_sizes(make_product(), get_template("fashion"),
                             brand_kit=DEFAULT_KIT, out_dir=str(tmp_path))
    assert len(paths) == len(SIZES) == 5
    for path in paths:
        assert os.path.exists(path)
        with Image.open(path) as image:
            name = os.path.basename(path).replace("SKU-1_", "").replace(".png", "")
            assert image.size == SIZES[name], f"{name} has wrong size"


def test_placeholder_works_with_unreachable_image():
    # image_link points at 127.0.0.1:1 (connection refused instantly);
    # rendering must still succeed and produce a non-blank image.
    product = make_product(image_link="http://127.0.0.1:1/nope.jpg")
    image = render_creative(product, get_template("generic"))
    assert image.size == (1080, 1080)
    assert _distinct_colours(image) > 5


def test_render_is_non_blank_and_varies():
    image = render_creative(make_product(), get_template("generic"))
    assert _distinct_colours(image) > 5


def test_sale_badge_and_price_change_the_image():
    on_sale = render_creative(make_product(), get_template("generic"))
    not_on_sale = render_creative(make_product(sale_price=None),
                                  get_template("generic"))
    # The badge element is hidden when there is no sale_price, and the
    # price element draws the sale price + struck-through old price.
    assert on_sale.tobytes() != not_on_sale.tobytes()


def test_different_templates_render_differently():
    a = render_creative(make_product(), get_template("generic"))
    b = render_creative(make_product(), get_template("electronics"))
    assert a.tobytes() != b.tobytes()


def test_brand_kit_background_is_applied():
    # The design's own background wins when set, so use a design with no
    # background key: then the brand kit's background must show through.
    design = get_template("generic")
    del design["background"]
    kit = BrandKit(name="Dark", background_color="#000000",
                   text_color="#FFFFFF", accent_color="#FF0000")
    image = render_creative(make_product(), design, brand_kit=kit)
    assert image.getpixel((0, 0)) == (0, 0, 0)


def test_render_without_product_image_element_still_works():
    design = {"name": "minimal", "category": "generic", "size": [1080, 1080],
              "background": "#FFFFFF", "accent": "#2563EB",
              "text_color": "#111827",
              "elements": [{"type": "title", "field": "title", "x": 90, "y": 90,
                            "w": 900, "h": 100, "font_size": 44,
                            "color": "#111827"}]}
    image = render_creative(make_product(), design)
    assert image.size == (1080, 1080)
    assert _distinct_colours(image) > 1


def test_render_empty_product_does_not_crash():
    image = render_creative({}, get_template("generic"))
    assert image.size == (1080, 1080)


def test_render_scales_design_to_output_size():
    # Same design rendered at story size keeps its layout proportions.
    image = render_creative(make_product(), get_template("generic"),
                            size=SIZES["story"])
    assert image.size == (1080, 1920)
    assert _distinct_colours(image) > 5
