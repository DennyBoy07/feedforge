"""Shared helpers for the FeedForge test-suite (offline only).

Nothing here touches the network. Sample products are built inline;
the bundled examples feed is used when present, otherwise inline data.
"""

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES_CSV = os.path.join(ROOT, "examples", "sample_feed.csv")
EXAMPLES_XML = os.path.join(ROOT, "examples", "sample_feed.xml")
EXAMPLES_DESIGN = os.path.join(ROOT, "examples", "sample_design.json")
EXAMPLES_KIT = os.path.join(ROOT, "examples", "sample_brand_kit.json")


def make_product(**overrides):
    """One canonical product dict (Google Shopping fields)."""
    product = {
        "id": "SKU-1",
        "title": "Wireless Noise-Cancelling Headphones",
        "description": "Over-ear Bluetooth headphones with 40-hour battery.",
        "price": 129.99,
        "sale_price": 89.99,
        "currency": "USD",
        "link": "https://example.com/products/headphones",
        "image_link": "http://127.0.0.1:1/images/sku-1.jpg",  # unreachable on purpose
        "brand": "SoundWave",
        "category": "Electronics > Audio",
        "availability": "in stock",
        "stock": 42,
        "condition": "new",
        "gtin": "850012345678",
        "delivery_info": "Free delivery in 2 days",
    }
    product.update(overrides)
    return product


SAMPLE_CSV = (
    "id,title,description,price,sale_price,currency,link,image_link,brand,"
    "category,availability,stock,condition,gtin,delivery_info\n"
    "SKU-1,Wireless Headphones,Over-ear Bluetooth headphones,$129.99,89.99,USD,"
    "https://example.com/p/1,https://example.com/i/1.jpg,SoundWave,"
    "Electronics > Audio,in stock,42,new,850012345678,Free delivery\n"
    "SKU-2,Denim Jacket,Relaxed-fit denim jacket,89.50,,USD,"
    "https://example.com/p/2,https://example.com/i/2.jpg,UrbanThread,"
    "Fashion > Jackets,in stock,35,new,850012345679,Free returns\n"
)

SAMPLE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:g="http://base.google.com/ns/1.0">
 <channel>
  <title>Sample feed</title>
  <link>https://example.com</link>
  <description>Sample Google Shopping feed.</description>
  <item>
   <g:id>SKU-1</g:id>
   <g:title>Wireless Headphones</g:title>
   <g:description>Over-ear Bluetooth headphones.</g:description>
   <g:link>https://example.com/p/1</g:link>
   <g:image_link>https://example.com/i/1.jpg</g:image_link>
   <g:brand>SoundWave</g:brand>
   <g:product_type>Electronics &gt; Audio</g:product_type>
   <g:availability>in stock</g:availability>
   <g:condition>new</g:condition>
   <g:gtin>850012345678</g:gtin>
   <g:price>129.99 USD</g:price>
   <g:sale_price>89.99 USD</g:sale_price>
  </item>
  <item>
   <g:id>SKU-2</g:id>
   <g:title>Denim Jacket</g:title>
   <g:description>Relaxed-fit denim jacket.</g:description>
   <g:link>https://example.com/p/2</g:link>
   <g:image_link>https://example.com/i/2.jpg</g:image_link>
   <g:brand>UrbanThread</g:brand>
   <g:product_type>Fashion &gt; Jackets</g:product_type>
   <g:availability>in stock</g:availability>
   <g:condition>new</g:condition>
   <g:price>89.50 USD</g:price>
  </item>
 </channel>
</rss>
"""

SAMPLE_JSON = (
    '{"products": ['
    '{"id": "SKU-1", "title": "Wireless Headphones", "price": 129.99,'
    ' "sale_price": 89.99, "currency": "USD", "brand": "SoundWave",'
    ' "category": "Electronics > Audio",'
    ' "link": "https://example.com/p/1",'
    ' "image_link": "https://example.com/i/1.jpg"},'
    '{"id": "SKU-2", "title": "Denim Jacket", "price": 89.50,'
    ' "currency": "USD", "brand": "UrbanThread",'
    ' "category": "Fashion > Jackets",'
    ' "link": "https://example.com/p/2",'
    ' "image_link": "https://example.com/i/2.jpg"}]}'
)
