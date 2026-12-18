# G-MOS — original research (for the free clean-room clone "FeedForge")

Researched 18 Dec 2026 from public sources only. No original code, assets or branding used.
Original: G-MOS by Promodo Inc. — https://g-mos.com
- Product Hunt #1 Product of the Day, 16 Dec 2026 (373 points, 112 comments per hunted.space history).
- Two modules, sold separately or bundled: Google Ads (from $69/mo) and Creatives (from $79/mo on homepage; pricing calculator $269/mo at the 10,000-SKU tier; G2 lists Starter $249/mo). No free plan — 2-week trial only, 3-month minimum, billed quarterly, 10% off annual.
- Trusted by 50+ companies (Leroy Merlin, Comfy.ua, Veliki.com.ua, MauDau, Ultra.md, Infoshina, Shiny-diski).
- No self-hosted or open-source version exists (Innovium guide, 16 Dec 2026). No free clone found on GitHub (searched 18 Dec 2026).

## Scope decision (Denny's rules)
The clone targets the **Creatives module in full** (the Product Hunt #1 launch) plus the
deterministic parts of the **Google Ads module** (feed → search ads + keywords + error
detection + editor + labels). Google's Smart Bidding / bid-and-budget control is Google's
closed system: implemented as a bring-your-own-key Google Ads API slot, not core.
That matches the 17 Dec 2026 research scope note in `~/workspace/research/trending-free-wanted.md`.

## TOTAL feature list — 24 features (counted BEFORE building)

### Creatives module (17)
| # | Feature | Source |
|---|---------|--------|
| C1 | Connect a product feed (CSV / XML / JSON, file or URL; Google Shopping fields) | g-mos.com homepage step 1; product-feed-image-editor step 1 |
| C2 | Custom designs — brand fonts, colours, logos, images + dynamic data from ANY feed field | g-mos.com/product-feed-image-editor "Custom designs" |
| C3 | Data formatting controls — capitalisation, price display / currency formatting | same, "Custom designs" |
| C4 | Ready-made template library (electronics, fashion, food, beauty, tools, fashion-brand templates shown) | same, template images |
| C5 | Flexible conditions / rules — element appears only when product data or dates match (e.g. promo badge only during a sale) | same, "Flexible conditions" |
| C6 | Automatic discount calculation from price fields, displayed on the image | same, "Keeps visuals up to date"; Innovium guide |
| C7 | Product groups — assign different designs by promotion, category or other criteria | same, step 2 |
| C8 | Large catalogs — one design across thousands of products; demo page mentions 1M+ products, sync up to 12x/day | Innovium guide; same, "Supports large product catalogs" |
| C9 | Auto-regeneration on feed change — only affected images redrawn, prices/promos stay current | same FAQ: "G-MOS regenerates the relevant images" |
| C10 | XML image feed output — enriched feed with finished images | same, step 3 |
| C11 | Multi-channel publish — Meta, TikTok, Pinterest, Snapchat, Reddit, ChatGPT, Bing Ads, Klaviyo, email | same, "One workflow. Multiple destinations."; homepage |
| C12 | Variations for seasonal campaigns, promotions and A/B tests | same, "Makes creative testing easier" |
| C13 | Funnel-wide use — PPC, paid social, retargeting, email, retention presets | same, "Product visuals for every stage of the marketing funnel" |
| C14 | One design reused across channels (same design → multiple sizes/formats) | same, "Ready-made templates ... reuse the same design across multiple channels" |
| C15 | Brand kit management (fonts, colours, logos, images stored per brand) | same, "Custom designs"; FAQ "Can I use my own branding" |
| C16 | Feed-field mapping — map any feed field to a design element | same, step 1; FAQ |
| C17 | Price / promo / badge overlays on the image (price tag, -% badge, sale badge, delivery info) | homepage image 16; Calzedonia case study (branding + prices + delivery info) |

### Google Ads module — deterministic parts (7)
| # | Feature | Source |
|---|---------|--------|
| G1 | Search ads generation from feed — campaigns + ad copy (headlines/descriptions) per product | g-mos.com homepage "Automate Search Ads generation" |
| G2 | Keyword generation — semantic core from product names/categories/attributes | homepage "Keyword generation"; G2 media |
| G3 | Error detection — duplicates and mistakes eliminated | homepage "Errors detection"; G2 media |
| G4 | Integrated editor — fix ads mistakenly rejected by Google | homepage "Integrated editor" |
| G5 | Bid & budget management — BYOK Google Ads API slot (Google's closed system; not core) | homepage "Bid and Budget Management"; G2 media |
| G6 | Real-time updates — ads reflect feed changes (price, stock, title) | homepage "Real-time updates"; G2 media |
| G7 | Intelligent product labeling / Zombie SKU detection — label products Google deprioritises | homepage "Intelligent Product Labeling"; promodo.com Zombie SKU blog |

## What is NOT cloned (out of scope, honest)
- G-MOS's hosted service, its exact templates/designs, its brand, its customer data.
- Live Google Ads / Meta API push (needs the user's own ad accounts + keys — BYOK slots).
- The Calzedonia-style performance claims (vendor figures, not a feature).
- Million-SKU scale hosting (the clone renders locally; scale is a machine limit, noted in README).

## Clone plan
- Name: **FeedForge** — free, clean-room, MIT. Repo: DennyBoy07/feedforge.
- Stack: Python 3.11+ stdlib + Pillow (image rendering). CLI + local web preview. No paid keys.
- Feed in: CSV / XML (Google Shopping RSS 2.0) / JSON. Image in: product image URL (downloaded) with offline placeholder fallback.
- Render: Pillow canvas templates (1080x1080, 1200x628, 1080x1920, 1200x1200...), brand kit, rules engine, discount calc, groups, variants, diff-based re-render, XML enriched-feed export per channel preset.
- Google Ads side: keyword generator, RSA ad-copy generator, error detector, editor (JSON), labels/zombie-SKU detector, BYOK slot stub for bids.
- Tests: unit tests for every module + offline demo on a bundled sample feed (no network needed).
