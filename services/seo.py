"""Production SEO metadata, JSON-LD structured data, sitemap.xml, robots.txt, and OG card.

Injects route-specific <title>, <meta name="description">, canonical URL,
OpenGraph/Twitter tags, JSON-LD schema, and crawlable semantic summary into
index.html for every page so Googlebot and social previews work seamlessly on
a React SPA without full-page reloads for human users.
"""
import datetime
import html
import json
from typing import Dict

ROUTES_META: Dict[str, Dict[str, str]] = {
    "/": {
        "title": "Jadhagam Lab — Free Sidereal Vedic Birth Chart & All 16 Shodashavarga Charts",
        "description": "Compute your deterministic Lahiri sidereal Jadhagam (D1–D60), inspect exact second-level birth-time accuracy, simulate alternate birth times/cities, and test astrology blindly against the Barnum effect.",
        "priority": "1.0",
        "changefreq": "daily",
        "type": "WebApplication",
        "noscript": "<h1>Jadhagam Lab — Modern, Testable Vedic Astrology</h1><p>Generate your deterministic sidereal Vedic birth chart (Swiss Ephemeris, Lahiri ayanamsa), explore all 16 free Shodashavarga divisional charts (D1, D2, D3, D4, D7, D9 Navamsa, D10 Dasamsa, D12 Dwadasamsa, D16, D20, D24, D27, D30 Trimsamsa, D40, D45, D60 Shashtiamsa), see exact second-level birth-time accuracy margins, and rate classical rules.</p>",
    },
    "/what-if": {
        "title": "What If Birth Chart Simulator — Alternate Birth Time & City Explorer | Jadhagam Lab",
        "description": "Explore what your Vedic horoscope would look like if you were born 30 minutes later, a week earlier, or in London, New York, or Tokyo. Side-by-side Rasi charts, Lagna flips, and Yoga diffs.",
        "priority": "0.9",
        "changefreq": "weekly",
        "type": "WebApplication",
        "noscript": "<h1>What If? Counterfactual Birth Chart Simulator</h1><p>Scrub birth time by ±12 hours, shift dates, or switch birth cities to see how your Lagna, D9 Navamsa, Vimshottari Dasha, Yogas, and life claims change side by side.</p>",
    },
    "/blind-test": {
        "title": "Is Astrology Real? 60-Second Barnum-Proof Vedic Astrology Blind Test | Jadhagam Lab",
        "description": "Take a controlled blind test mixing 5 claims from your real sidereal Vedic chart with 5 claims from a shifted decoy chart — labels hidden. Measure whether astrology beats the Barnum effect.",
        "priority": "0.95",
        "changefreq": "daily",
        "type": "WebApplication",
        "noscript": "<h1>60-Second Barnum-Proof Astrology Blind Test</h1><p>Rate 10 shuffled life statements blindly without knowing which come from your real Vedic chart and which come from a shifted decoy control chart, then view your Real vs. Decoy lift.</p>",
    },
    "/matchmaking": {
        "title": "Free 10-Porutham & 36-Guna Ashtakoota Calculator + Mangal Dosha Cancellation | Jadhagam Lab",
        "description": "Compute Tamil 10-Porutham (including Rajju & Vedha), North Indian 36-Guna Ashtakoota, Effective Mangal/Chevvai Dosha with Parihara cancellation rules, and Papa Samyam transparently.",
        "priority": "0.9",
        "changefreq": "weekly",
        "type": "WebApplication",
        "noscript": "<h1>Transparent Vedic Matchmaking — 10-Porutham & 36-Guna Ashtakoota</h1><p>Modern matrimony compatibility combining Tamil 10-Porutham, 36-Guna Ashtakoota, post-cancellation Mangal Dosha (Parihara), and Papa Samyam balance.</p>",
    },
    "/evidence": {
        "title": "Does Vedic Astrology Work? Live Empirical Accuracy Dataset | Jadhagam Lab",
        "description": "Inspect live anonymized crowd-sourced accuracy statistics comparing real Vedic birth charts against shifted decoy charts across temperament, career, marriage, timing, and individual BPHS rules.",
        "priority": "0.9",
        "changefreq": "daily",
        "type": "Dataset",
        "noscript": "<h1>The Evidence Lab — Live Empirical Astrology Dataset</h1><p>Open anonymized accuracy statistics from blind tests and claim ratings measuring real-chart hit rates vs. decoy control baselines across classical Vedic astrology rules.</p>",
    },
    "/guides/d60-shashtiamsa-time-accuracy": {
        "title": "D60 Shashtiamsa Chart & Birth-Time Accuracy in Seconds Explained | Jadhagam Lab",
        "description": "Learn how the Parashari D60 Shashtiamsa divides each sign into 60 half-degree slices, why its Lagna flips roughly every 2 minutes, and how to measure your exact second-level flip margin.",
        "priority": "0.85",
        "changefreq": "monthly",
        "type": "Article",
        "noscript": "<h1>D60 Shashtiamsa Chart & Exact Birth-Time Accuracy in Seconds</h1><p>Why Shashtiamsa (D60) requires sub-minute birth-time accuracy, how local latitude affects Lagna rising speed, and how to calculate your exact flip margin in seconds.</p>",
    },
    "/guides/shodashavarga-16-divisional-charts": {
        "title": "All 16 Shodashavarga Divisional Charts (D1 to D60) Free Guide & Calculator | Jadhagam Lab",
        "description": "Plain-English guide to all 16 Parashari Shodashavarga vargas — D1 Rasi, D2 Hora, D3, D4, D7, D9 Navamsa, D10 Dasamsa, D12 Dwadasamsa, D16, D20, D24, D27, D30 Trimsamsa, D40, D45, and D60.",
        "priority": "0.85",
        "changefreq": "monthly",
        "type": "Article",
        "noscript": "<h1>Complete Guide to the 16 Shodashavarga Divisional Charts</h1><p>What each Parashari divisional chart from D1 Rasi through D60 Shashtiamsa governs and how sensitive each division is to birth-time uncertainty.</p>",
    },
    "/guides/mangal-dosha-cancellation-parihara": {
        "title": "Chevvai / Mangal Dosha Cancellation (Parihara) Rules Explained | Jadhagam Lab",
        "description": "Stop rejecting good matches over raw Mars placements. Understand classical Phaladeepika & BPHS Mangal/Kuja Dosha cancellation (Parihara) conditions and Papa Samyam balance.",
        "priority": "0.85",
        "changefreq": "monthly",
        "type": "Article",
        "noscript": "<h1>Mangal / Chevvai Dosha Cancellation (Parihara) Explained</h1><p>How classical Vedic rules cancel Kuja Dosha when Mars sits in own/exalted sign, rules the Lagna, or receives Jupiter's aspect, plus how Papa Samyam balances charts.</p>",
    },
    "/guides/barnum-effect-astrology-blind-test": {
        "title": "Testing Vedic Astrology Against the Barnum Effect — Methodology | Jadhagam Lab",
        "description": "Why simple horoscope accuracy polls fail due to the Forer/Barnum effect, and how Jadhagam Lab uses server-held shuffled real vs. decoy charts to measure genuine signal above random.",
        "priority": "0.8",
        "changefreq": "monthly",
        "type": "Article",
        "noscript": "<h1>Beating the Barnum Effect in Astrology Research</h1><p>How controlled real-vs-decoy blind testing with stripped astrological jargon isolates whether classical Jyotish rules beat baseline human gullibility.</p>",
    },
    "/privacy": {
        "title": "Privacy Policy — Zero-PII Astrology Analytics | Jadhagam Lab",
        "description": "How Jadhagam Lab keeps your name, exact birth date, and birth time out of analytics tables while powering anonymized empirical research.",
        "priority": "0.4",
        "changefreq": "yearly",
        "type": "WebPage",
        "noscript": "<h1>Privacy Policy</h1><p>Jadhagam Lab stores zero PII in analytics tables. Saved birth profiles stay locally on your device.</p>",
    },
    "/terms": {
        "title": "Terms of Use & Honesty Disclaimer | Jadhagam Lab",
        "description": "Terms of use for Jadhagam Lab — reflective, empirical astrology exploration, not deterministic prophecy or medical/financial/legal advice.",
        "priority": "0.4",
        "changefreq": "yearly",
        "type": "WebPage",
        "noscript": "<h1>Terms of Use</h1><p>Jadhagam Lab provides astronomical calculations and classical Jyotish interpretations for personal reflection and empirical research.</p>",
    },
}


def normalize_route(path: str) -> str:
    clean = "/" + (path or "").strip("/")
    return clean if clean in ROUTES_META else "/"


def inject_seo_html(index_html: str, path: str, base_url: str) -> str:
    route = normalize_route(path)
    meta = ROUTES_META[route]
    base = base_url.rstrip("/")
    canonical = f"{base}{'' if route == '/' else route}"
    og_image = f"{base}/og-image.svg"

    title_esc = html.escape(meta["title"], quote=True)
    desc_esc = html.escape(meta["description"], quote=True)

    json_ld = {
        "@context": "https://schema.org",
        "@type": meta["type"],
        "name": meta["title"],
        "description": meta["description"],
        "url": canonical,
        "applicationCategory": "LifestyleApplication",
        "operatingSystem": "Web, Android",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    }

    head_tags = (
        f'<link rel="canonical" href="{html.escape(canonical, quote=True)}" />\n'
        f'    <meta property="og:type" content="website" />\n'
        f'    <meta property="og:site_name" content="Jadhagam Lab" />\n'
        f'    <meta property="og:title" content="{title_esc}" />\n'
        f'    <meta property="og:description" content="{desc_esc}" />\n'
        f'    <meta property="og:url" content="{html.escape(canonical, quote=True)}" />\n'
        f'    <meta property="og:image" content="{html.escape(og_image, quote=True)}" />\n'
        f'    <meta name="twitter:card" content="summary_large_image" />\n'
        f'    <meta name="twitter:title" content="{title_esc}" />\n'
        f'    <meta name="twitter:description" content="{desc_esc}" />\n'
        f'    <meta name="twitter:image" content="{html.escape(og_image, quote=True)}" />\n'
        f'    <script type="application/ld+json">{json.dumps(json_ld)}</script>'
    )

    out = index_html
    # Replace <title>...</title>
    t_start = out.find("<title>")
    t_end = out.find("</title>")
    if t_start != -1 and t_end != -1:
        out = out[:t_start] + f"<title>{title_esc}</title>" + out[t_end + len("</title>"):]

    # Replace meta description
    d_marker = 'name="description"'
    if d_marker in out:
        idx = out.find(d_marker)
        tag_start = out.rfind("<meta", 0, idx)
        tag_end = out.find("/>", idx)
        if tag_start != -1 and tag_end != -1:
            out = out[:tag_start] + f'<meta name="description" content="{desc_esc}" />' + out[tag_end + 2:]

    out = out.replace("</head>", f"    {head_tags}\n  </head>", 1)
    out = out.replace(
        '<div id="root"></div>',
        f'<div id="root"></div>\n    <noscript><main style="max-width:720px;margin:40px auto;padding:20px;font-family:sans-serif">{meta["noscript"]}</main></noscript>',
        1,
    )
    return out


def build_sitemap_xml(base_url: str) -> str:
    base = base_url.rstrip("/")
    today = datetime.date.today().isoformat()
    urls = []
    for route, meta in ROUTES_META.items():
        loc = f"{base}{'' if route == '/' else route}"
        urls.append(
            f"  <url>\n"
            f"    <loc>{html.escape(loc)}</loc>\n"
            f"    <lastmod>{today}</lastmod>\n"
            f"    <changefreq>{meta['changefreq']}</changefreq>\n"
            f"    <priority>{meta['priority']}</priority>\n"
            f"  </url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )


def build_robots_txt(base_url: str) -> str:
    base = base_url.rstrip("/")
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /api/\n\n"
        f"Sitemap: {base}/sitemap.xml\n"
    )


OG_IMAGE_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <rect width="1200" height="630" fill="#FAF8F4"/>
  <rect x="44" y="44" width="1112" height="542" rx="32" fill="#FFFFFF" stroke="#E6DFD3" stroke-width="2"/>
  <g transform="translate(820,135)">
    <rect width="280" height="280" rx="16" fill="#FFFDF9" stroke="#C5B9A5" stroke-width="2.5"/>
    <line x1="70" y1="0" x2="70" y2="280" stroke="#E2DBD0" stroke-width="1.5"/>
    <line x1="140" y1="0" x2="140" y2="70" stroke="#E2DBD0" stroke-width="1.5"/>
    <line x1="140" y1="210" x2="140" y2="280" stroke="#E2DBD0" stroke-width="1.5"/>
    <line x1="210" y1="0" x2="210" y2="280" stroke="#E2DBD0" stroke-width="1.5"/>
    <line x1="0" y1="70" x2="280" y2="70" stroke="#E2DBD0" stroke-width="1.5"/>
    <line x1="0" y1="140" x2="70" y2="140" stroke="#E2DBD0" stroke-width="1.5"/>
    <line x1="210" y1="140" x2="280" y2="140" stroke="#E2DBD0" stroke-width="1.5"/>
    <line x1="0" y1="210" x2="280" y2="210" stroke="#E2DBD0" stroke-width="1.5"/>
    <rect x="70" y="70" width="140" height="140" fill="#FAF7F1" stroke="#D7CEBE" stroke-width="1.5"/>
    <text x="140" y="138" text-anchor="middle" font-family="Georgia,serif" font-size="22" font-weight="600" fill="#171614">D1 · D9 · D60</text>
    <text x="140" y="164" text-anchor="middle" font-family="monospace" font-size="13" fill="#6B655D">Sidereal · Lahiri</text>
  </g>
  <rect x="100" y="120" width="56" height="56" rx="14" fill="#312E81"/>
  <text x="128" y="159" text-anchor="middle" font-family="Georgia,serif" font-size="32" font-weight="600" fill="#FFFFFF">J</text>
  <text x="174" y="154" font-family="Georgia,serif" font-size="34" font-weight="600" fill="#171614">Jadhagam Lab</text>
  <text x="100" y="255" font-family="Georgia,serif" font-size="54" font-weight="500" fill="#171614">Test Vedic Astrology</text>
  <text x="100" y="320" font-family="Georgia,serif" font-size="54" font-weight="500" fill="#312E81">Like a Scientist.</text>
  <text x="100" y="388" font-family="sans-serif" font-size="22" fill="#57534E">All 16 Shodashavarga Charts · Second-Level Time Precision</text>
  <text x="100" y="422" font-family="sans-serif" font-size="22" fill="#57534E">What-If Simulator · 60s Barnum-Proof Blind Test · Open Evidence</text>
  <rect x="100" y="472" width="290" height="44" rx="22" fill="#312E81"/>
  <text x="245" y="500" text-anchor="middle" font-family="sans-serif" font-size="16" font-weight="600" fill="#FFFFFF">Free · Deterministic · Zero PII</text>
</svg>"""
