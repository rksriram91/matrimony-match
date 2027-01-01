"""Standalone print-ready HTML report generator for Jadhagam & Matchmaking.

Downloads cleanly as an .html file that opens offline on any phone or desktop
and prints cleanly to PDF via browser Print -> Save as PDF.
"""
import datetime
import html
from typing import Any, Dict, List


def _e(v: Any) -> str:
    return html.escape(str(v or ""))


_BASE_CSS = """
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; color: #171614; background: #FAF8F4; margin: 0; padding: 32px 16px; line-height: 1.55; }
  .sheet { max-width: 860px; margin: 0 auto; background: #fff; border: 1px solid #E6DFD3; border-radius: 18px; padding: 36px; }
  h1, h2, h3 { font-family: Georgia, Cambria, serif; color: #171614; margin-top: 0; }
  h1 { font-size: 28px; margin-bottom: 4px; }
  h2 { font-size: 20px; border-bottom: 1px solid #EFEAE0; padding-bottom: 6px; margin-top: 28px; }
  .meta { color: #6B655D; font-size: 13px; margin-bottom: 20px; }
  .badge { display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 11px; font-weight: 600; background: #EEF2FF; color: #312E81; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin: 16px 0; }
  .kpi { background: #FAF8F4; border: 1px solid #E8E2D6; border-radius: 12px; padding: 12px 14px; }
  .kpi-label { font-size: 10px; text-transform: uppercase; letter-spacing: 0.08em; color: #8C857B; font-weight: 700; }
  .kpi-val { font-size: 17px; font-weight: 700; margin-top: 4px; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 10px; }
  th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid #EFEAE0; }
  th { font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: #78716C; background: #FAF8F4; }
  .card { background: #FAF8F4; border: 1px solid #E8E2D6; border-radius: 12px; padding: 14px 16px; margin: 10px 0; }
  .src { font-size: 11px; color: #78716C; font-family: ui-monospace, Menlo, monospace; }
  .footer { margin-top: 32px; padding-top: 14px; border-top: 1px solid #EFEAE0; font-size: 11px; color: #8C857B; }
  @media print { body { background: #fff; padding: 0; } .sheet { border: none; padding: 0; } .no-print { display: none; } }
"""


def render_chart_report_html(
    fs: Dict[str, Any],
    claims: List[Dict[str, Any]],
    varga_summaries: Dict[str, Any],
    antardashas: List[Dict[str, Any]],
    user_email: str,
) -> str:
    m = fs["meta"]
    s = fs["summary"]
    d1 = fs["d1"]
    maha = fs["dashas"].get("current_mahadasha")
    antar = fs["dashas"].get("current_antardasha")
    today = datetime.date.today().isoformat()

    planet_rows = "".join(
        f"<tr><td><strong>{_e(p)}</strong>{' (R)' if d.get('retrograde') else ''}</td>"
        f"<td>{_e(d['rasi_name'])}</td><td>{_e(d['degree'])}</td><td>H{d['house']}</td>"
        f"<td>{_e(d['nakshatra'])} P{d['pada']}</td><td>{_e(d.get('dignity') or '—')}</td></tr>"
        for p, d in d1["planets"].items()
    )

    varga_rows = ""
    for vk in ("d1", "d9", "d10", "d4", "d12", "d24", "d30", "d60"):
        vs = varga_summaries.get(vk)
        if not vs:
            continue
        pr = vs["precision"]
        varga_rows += (
            f"<tr><td><strong>{_e(vs['name'])}</strong><br/><span class='src'>{_e(vs['short_focus'])}</span></td>"
            f"<td>{_e(vs['lagna_name'])}</td>"
            f"<td>±{pr['decent_accuracy_seconds']}s ({_e(pr['decent_accuracy_human'])})<br/>"
            f"<span class='src'>flips -{pr['flip_earlier_seconds']}s / +{pr['flip_later_seconds']}s</span></td>"
            f"<td>{_e(vs['headline'])}</td></tr>"
        )

    claim_cards = "".join(
        f"<div class='card'><div class='src'>[{_e(c['domain'].upper())}] {_e(c['source'])}</div>"
        f"<strong>{_e(c['title'])}</strong><p style='margin:6px 0 0'>{_e(c['claim'])}</p></div>"
        for c in claims
    )

    dasha_rows = "".join(
        f"<tr><td><strong>{_e(d['lord'])} Mahadasha</strong></td><td>{_e(d['start'])}</td><td>{_e(d['end'])}</td></tr>"
        for d in fs["dashas"]["sequence"][:9]
    )

    yoga_html = (
        "".join(f"<div class='card'><strong>{_e(y['name'])}</strong>: {_e(y['description'])}</div>" for y in fs.get("yogas", []))
        or "<p>No major textbook conjunction/Mahapurusha yogas triggered in D1.</p>"
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Jadhagam Report — {_e(m['name'])} | Jadhagam Lab</title>
  <style>{_BASE_CSS}</style>
</head>
<body>
  <div class="sheet">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
      <div>
        <span class="badge">Jadhagam Lab · Sidereal Lahiri Report</span>
        <h1 style="margin-top:8px">{_e(m['name'])} — Complete Vedic Chart Report</h1>
        <div class="meta">DOB: {_e(m['dob'])} · Time: {_e(m['time'])} · Place: {_e(m['place'])} · Generated: {today}</div>
      </div>
      <button class="no-print" onclick="window.print()" style="padding:8px 16px;border-radius:10px;border:none;background:#312E81;color:#fff;font-weight:600;cursor:pointer">Print / Save PDF</button>
    </div>

    <div class="grid">
      <div class="kpi"><div class="kpi-label">Lagna (Ascendant)</div><div class="kpi-val">{_e(s['lagna'])}</div><div class="src">{_e(d1['lagna']['degree'])}</div></div>
      <div class="kpi"><div class="kpi-label">Moon · Nakshatra</div><div class="kpi-val">{_e(s['janma_rasi'])}</div><div class="src">{_e(s['nakshatra'])} · Pada {s['pada']}</div></div>
      <div class="kpi"><div class="kpi-label">Active Chapter</div><div class="kpi-val">{_e(maha['lord'] if maha else '—')}{(' / ' + _e(antar['lord'])) if antar else ''}</div><div class="src">{_e(maha['start'][:4] + '–' + maha['end'][:4]) if maha else ''}</div></div>
      <div class="kpi"><div class="kpi-label">Mangal Dosha / Papa</div><div class="kpi-val">{'Effective' if s['mangal_dosha_effective'] else ('Cancelled' if s['mangal_dosha_present'] else 'None')}</div><div class="src">Papa points: {s['papa_total']}</div></div>
    </div>

    <h2>1. D1 Sidereal Planetary Positions</h2>
    <table>
      <thead><tr><th>Planet</th><th>Sign (Rasi)</th><th>Degree</th><th>House</th><th>Nakshatra</th><th>Dignity</th></tr></thead>
      <tbody>{planet_rows}</tbody>
    </table>

    <h2>2. Divisional Charts (D1–D60) &amp; Exact Birth-Time Accuracy</h2>
    <table>
      <thead><tr><th>Division</th><th>Lagna</th><th>Accuracy Needed</th><th>Key Takeaway</th></tr></thead>
      <tbody>{varga_rows}</tbody>
    </table>

    <h2>3. Detected Yogas</h2>
    {yoga_html}

    <h2>4. Triggered Classical Rules &amp; Life Claims</h2>
    {claim_cards}

    <h2>5. Vimshottari Mahadasha Timeline</h2>
    <table>
      <thead><tr><th>Period</th><th>Start</th><th>End</th></tr></thead>
      <tbody>{dasha_rows}</tbody>
    </table>

    <div class="footer">
      Prepared for {_e(user_email)} via Jadhagam Lab (Swiss Ephemeris · Lahiri Ayanamsa · Whole-Sign Houses).
      Astrology provides propensity and timing for personal reflection, not deterministic prophecy or professional advice.
    </div>
  </div>
</body>
</html>"""


def render_match_report_html(match: Dict[str, Any], user_email: str) -> str:
    today = datetime.date.today().isoformat()
    ak_rows = "".join(
        f"<tr><td><strong>{_e(k['name'])}</strong></td><td>{k['got']} / {k['max']}</td><td>{_e(k['detail'])}</td></tr>"
        for k in match["ashtakoota"]["kootas"]
    )
    po_rows = "".join(
        f"<tr><td><strong>{_e(p['name'])}</strong>{' (Critical)' if p.get('critical') else ''}</td>"
        f"<td>{_e(p['status'])} ({'Match' if p['ok'] else 'No'})</td><td>{_e(p['detail'])}</td></tr>"
        for p in match["porutham"]["rows"]
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Compatibility Report — {_e(match['groom']['name'])} × {_e(match['bride']['name'])} | Jadhagam Lab</title>
  <style>{_BASE_CSS}</style>
</head>
<body>
  <div class="sheet">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap">
      <div>
        <span class="badge">Jadhagam Lab · Compatibility Report</span>
        <h1 style="margin-top:8px">{_e(match['groom']['name'])} × {_e(match['bride']['name'])}</h1>
        <div class="meta">10-Porutham + 36-Guna Ashtakoota + Effective Mangal Dosha (Parihara) · Generated: {today}</div>
      </div>
      <button class="no-print" onclick="window.print()" style="padding:8px 16px;border-radius:10px;border:none;background:#312E81;color:#fff;font-weight:600;cursor:pointer">Print / Save PDF</button>
    </div>

    <div class="grid">
      <div class="kpi"><div class="kpi-label">Overall Verdict</div><div class="kpi-val">{_e(match['verdict'])}</div></div>
      <div class="kpi"><div class="kpi-label">Ashtakoota (Guna)</div><div class="kpi-val">{match['ashtakoota']['score']} / {match['ashtakoota']['total']}</div></div>
      <div class="kpi"><div class="kpi-label">Tamil 10-Porutham</div><div class="kpi-val">{match['porutham']['matched']} / 10</div></div>
      <div class="kpi"><div class="kpi-label">Mangal / Papa</div><div class="kpi-val">{_e(match['dosha']['status'])}</div><div class="src">Papa: {_e(match['papa_samyam']['status'])}</div></div>
    </div>

    <div class="card">
      <strong>Effective Mangal Dosha (Post-Cancellation):</strong> {_e(match['dosha']['text'])}<br/>
      <strong>Papa Samyam:</strong> {_e(match['papa_samyam']['text'])}
    </div>

    <h2>1. 36-Guna Ashtakoota Breakdown</h2>
    <table>
      <thead><tr><th>Koota</th><th>Score</th><th>Detail</th></tr></thead>
      <tbody>{ak_rows}</tbody>
    </table>

    <h2>2. Tamil 10-Porutham Matrix</h2>
    <table>
      <thead><tr><th>Porutham</th><th>Status</th><th>Detail</th></tr></thead>
      <tbody>{po_rows}</tbody>
    </table>

    <div class="footer">
      Prepared for {_e(user_email)} via Jadhagam Lab. Scores follow classical rules for decision support and reflection.
    </div>
  </div>
</body>
</html>"""
