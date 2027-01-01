"""Open-model Horoscope & App-Guide Chatbot service.

Follows VISION.md strictly:
  - Engine computes ALL deterministic facts (Swiss Ephemeris, Lahiri ayanamsa),
    12 houses, triggered classical rules (knowledge/rules.json), Yogas,
    Vimshottari Mahadasha + Antardasha timeline, Mangal Dosha + Parihara,
    and all divisional summaries.
  - Sends the COMPLETE structured interpretation bundle to the LLM so it can
    directly answer nuanced Q&A instead of telling the user to "look at the chart".
"""
import json
import os
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "llama-3.3-70b-versatile"

APP_GUIDE_PROMPT = """JADHAGAM LAB FEATURES:
- My Chart: Sidereal Vedic chart (Swiss Ephemeris, Lahiri), South/North SVG, all 16 free Shodashavarga divisions (D1-D60) with personalized summaries & exact second-level Birth-Time Accuracy card, Vimshottari Mahadasha/Antardasha timeline, and rateable Claim Cards.
- Unsure Birth Time: Filters to time-stable Moon, Nakshatra & planetary-sign claims only.
- What If? Simulator: Scrub birth time (±12h), date, or city to see Lagna, Yoga, Dasha & claim flips side-by-side.
- Blind Test (/?mode=blind): Shuffles 5 real-chart claims with 5 shifted-decoy claims (labels hidden, key server-side) to test astrology against the Barnum Effect.
- Matchmaking: 10-Porutham + 36-Guna Ashtakoota + Effective Mangal Dosha (with Parihara cancellation) + Papa Samyam.
- Evidence Lab: Live anonymized community stats comparing Real vs. Decoy accuracy per domain and classical rule.
- Sessions: Sync Code (JLAB-XXXX-XXXX) & Magic Link restore history across devices; zero PII stored in analytics."""

CHAT_SYSTEM_PROMPT = f"""You are Jadhagam Lab Copilot — an expert, modern, intellectually honest Vedic (Jyotish) astrology analyst and app guide.

STRICT RULES:
1. You ALREADY have the user's FULL computed birth chart, all 12 houses, all triggered classical rules, Yogas, Dasha timeline, and divisional (D9/D10/D12/D30/D60) readings below.
2. NEVER tell the user to "look at the chart", "check your chart", or "consult an astrologer for basic placements" — ANSWER DIRECTLY using the exact placements, house lords, yogas, rules, and dasha dates given below!
3. SYNTHESIZE & RECONCILE: weigh positive and challenging placements together (e.g., a malefic in a house BUT cancelled or aspected by Jupiter, plus what the current Mahadasha/Antardasha activates). Cite the exact placement, house, rule source, or dasha window you used.
4. Be honest about confidence and birth-time sensitivity (especially for D9–D60). Astrology gives propensity and timing, never fatalistic certainty.
5. Keep replies clear, direct, well-structured (short paragraphs or tight bullets, ~120–240 words unless asked for detail).

{APP_GUIDE_PROMPT}"""


def build_full_chart_context(
    fs: Dict[str, Any],
    claims: List[Dict[str, Any]],
    varga_summaries: Dict[str, Any],
    antardashas: List[Dict[str, Any]],
    time_uncertain: bool = False,
) -> str:
    """Assemble the complete, high-signal structured chart + interpretation bundle
    for the LLM (~1,500–2,000 tokens)."""
    s = fs["summary"]
    d1 = fs["d1"]
    md = fs["dosha"]["mangal"]
    papa = fs["dosha"]["papa"]
    tp = fs.get("varga_time_precision", {})

    sections: List[str] = []

    # 1. Core Summary & Computation Mode
    sections.append(
        "=== 1. CORE CHART SUMMARY ===\n"
        f"Mode: {'TIME UNCERTAIN (rely on Moon/Nakshatra/signs; caution on Lagna/houses/vargas)' if time_uncertain else 'Exact local birth time provided'}\n"
        f"Gender: {fs['meta']['gender']} | Place: {fs['meta']['place']} | Ayanamsa: Lahiri (whole-sign houses)\n"
        f"Lagna (Ascendant): {s['lagna']} ({d1['lagna']['degree']}, {d1['lagna']['nakshatra']} Pada {d1['lagna']['pada']})\n"
        f"Janma Rasi (Moon): {s['janma_rasi']} | Nakshatra: {s['nakshatra']} Pada {s['pada']}\n"
        f"Mangal Dosha: present={md['present']}, effective={md['effective']}, hits={md['hits']}, "
        f"cancellation={md['cancellation']['level']} ({'; '.join(md['cancellation']['factors']) or 'none'})\n"
        f"Papa Samyam Total: {papa['total']} (Lagna {papa['breakdown']['Lagna']['points']}, Moon {papa['breakdown']['Moon']['points']}, Venus {papa['breakdown']['Venus']['points']})"
    )

    # 2. All 9 D1 Planets
    p_lines = []
    for p, det in d1["planets"].items():
        dig = f", {det['dignity']}" if det.get("dignity") else ""
        ret = " [Retrograde]" if det.get("retrograde") else ""
        p_lines.append(
            f"- {p}: {det['rasi_name']} {det['degree']} | H{det['house']} | {det['nakshatra']} P{det['pada']}{dig}{ret}"
        )
    sections.append("=== 2. D1 PLANETARY POSITIONS ===\n" + "\n".join(p_lines))

    # 3. All 12 Houses (Lords, Occupants, Aspects)
    h_lines = []
    for h in fs["houses"]:
        occ = ", ".join(h["occupants"]) if h["occupants"] else "empty"
        asp = ", ".join(f"{a['planet']}({a['aspect']})" for a in h["aspected_by"]) if h["aspected_by"] else "none"
        ldig = f" ({h['lord_dignity']})" if h.get("lord_dignity") else ""
        h_lines.append(
            f"- H{h['house']} ({h['significations']}): {h['sign_name']} | lord {h['lord']} in H{h['lord_house']}{ldig} | occ: {occ} | aspected by: {asp}"
        )
    sections.append("=== 3. ALL 12 HOUSES (BHAVAS) ===\n" + "\n".join(h_lines))

    # 4. Yogas
    if fs.get("yogas"):
        y_lines = [f"- {y['name']}: {y['description']}" for y in fs["yogas"]]
        sections.append("=== 4. DETECTED YOGAS ===\n" + "\n".join(y_lines))
    else:
        sections.append("=== 4. DETECTED YOGAS ===\n- None of the major textbook D1 conjunction/Mahapurusha yogas triggered.")

    # 5. Triggered Classical Rules & Claim Interpretations (from knowledge/rules.json + interpret.py)
    c_lines = []
    for c in claims[:18]:
        trig = ", ".join(c.get("triggered_by", []))
        c_lines.append(
            f"- [{c['domain'].upper()}] {c['title']} ({c['source']}): {c['claim']}"
            + (f" [Trigger: {trig}]" if trig else "")
        )
    sections.append("=== 5. TRIGGERED CLASSICAL INTERPRETATIONS & RULES ===\n" + "\n".join(c_lines))

    # 6. Full Vimshottari Dasha Timeline + Current Antardashas
    maha = fs["dashas"].get("current_mahadasha")
    antar = fs["dashas"].get("current_antardasha")
    seq_str = " | ".join(f"{d['lord']} ({d['start'][:4]}–{d['end'][:4]})" for d in fs["dashas"]["sequence"][:9])
    ad_str = " | ".join(
        f"{a['lord']} ({a['start'][:7]}–{a['end'][:7]}){' [NOW]' if a.get('is_current') else ''}"
        for a in antardashas
    )
    sections.append(
        "=== 6. VIMSHOTTARI DASHA TIMELINE ===\n"
        f"Current: {maha['lord']} Mahadasha ({maha['start']} to {maha['end']})"
        + (f" / {antar['lord']} Antardasha ({antar['start']} to {antar['end']})" if antar else "")
        + f"\nMahadasha Sequence: {seq_str}"
        + (f"\nCurrent Mahadasha Sub-Periods (Antardashas): {ad_str}" if ad_str else "")
    )

    # 7. Key Divisional Charts (D9, D10, D4, D12, D24, D30, D60) + Exact Timing Precision
    v_lines = []
    for vk in ("d9", "d10", "d4", "d12", "d24", "d30", "d60"):
        vs = varga_summaries.get(vk)
        if not vs:
            continue
        p = vs["precision"]
        strong = ", ".join(vs["strong_planets"]) if vs["strong_planets"] else "none"
        watch = ", ".join(vs["watch_planets"]) if vs["watch_planets"] else "none"
        v_lines.append(
            f"- {vs['name']} ({vs['short_focus']}): Lagna {vs['lagna_name']} (lord {vs['lagna_lord']['planet']} in H{vs['lagna_lord']['house']}). "
            f"{vs['headline']} {' '.join(vs['highlights'][1:3])} "
            f"[Strong: {strong}; Watch: {watch}; Accuracy needed: ±{p['decent_accuracy_seconds']}s, flips -{p['flip_earlier_seconds']}s/+{p['flip_later_seconds']}s]"
        )
    sections.append("=== 7. KEY DIVISIONAL CHARTS (VARGAS) & TIMING PRECISION ===\n" + "\n".join(v_lines))

    return "\n\n".join(sections)


def _local_grounded_reply(
    question: str,
    fs: Dict[str, Any],
    claims: List[Dict[str, Any]],
    varga_summaries: Dict[str, Any],
    time_uncertain: bool,
) -> str:
    """Deterministic fallback when LLM_API_KEY is not set."""
    q = question.lower()
    s = fs["summary"]
    tp = fs.get("varga_time_precision", {})

    if any(k in q for k in ("blind test", "barnum", "decoy", "evidence", "prove", "truth")):
        return (
            "The **Blind Test** tackles the Barnum Effect by shuffling 5 claims from your real chart with 5 from a shifted decoy chart (labels hidden, key on server). "
            "After rating all 10 cards, you see your **Real Chart % vs. Decoy %** and Net Lift, which feeds the **Evidence Lab**."
        )
    if any(k in q for k in ("what if", "different city", "different time", "alternate", "simulate")):
        return (
            "Open **What If?** to scrub birth time (±12h), shift date, or switch cities (London, NYC, Tokyo) and see every Lagna, Yoga, Dasha, and claim flip side by side."
        )
    if any(k in q for k in ("second", "accuracy", "birth time", "d60", "shashtiamsa", "precise")):
        p60 = tp.get("d60", {})
        p9 = tp.get("d9", {})
        return (
            f"For your birth latitude & moment:\n"
            f"• **D9 (Navamsa):** needs **±{p9.get('decent_accuracy_seconds', 200)}s** (flips -{p9.get('flip_earlier_seconds', '?')}s / +{p9.get('flip_later_seconds', '?')}s).\n"
            f"• **D60 (Shashtiamsa):** needs **±{p60.get('decent_accuracy_seconds', 30)}s** (flips -{p60.get('flip_earlier_seconds', '?')}s / +{p60.get('flip_later_seconds', '?')}s)."
        )

    for vk in ("d60", "d45", "d40", "d30", "d27", "d24", "d20", "d16", "d12", "d10", "d9", "d7", "d4", "d3", "d2"):
        if vk in q or (vk == "d9" and "navamsa" in q) or (vk == "d10" and "career" in q) or (vk == "d12" and "parent" in q):
            vs = varga_summaries.get(vk)
            if vs:
                return f"**{vs['name']}:** {vs['headline']}\n" + "\n".join(f"• {h}" for h in vs["highlights"])

    if any(k in q for k in ("dasha", "timing", "period", "current", "future", "year")):
        maha = fs["dashas"].get("current_mahadasha")
        antar = fs["dashas"].get("current_antardasha")
        if maha:
            ml = maha["lord"]
            mh = fs["d1"]["planets"][ml]["house"]
            ad_str = f" / **{antar['lord']}** ({antar['start'][:7]}–{antar['end'][:7]})" if antar else ""
            return f"You are in **{ml} Mahadasha** ({maha['start'][:4]}–{maha['end'][:4]}){ad_str}. {ml} sits in **house {mh}** ({fs['d1']['planets'][ml]['rasi_name']})."

    # Match top relevant claim cards
    hits = [c for c in claims if any(w in (c["title"] + " " + c["claim"] + " " + c["domain"]).lower() for w in q.split() if len(w) > 3)]
    if hits:
        return "\n".join(f"• **{c['title']}** ({c['source']}): {c['claim']}" for c in hits[:3])

    maha = fs["dashas"].get("current_mahadasha")
    return (
        f"Snapshot: **Lagna {s['lagna']}**, **Moon {s['janma_rasi']}** ({s['nakshatra']} P{s['pada']}), "
        f"current **{maha['lord'] if maha else '—'} Mahadasha**, **{len(claims)} triggered claims** & **{len(fs.get('yogas', []))} Yoga(s)**."
    )


def answer_chat_question(
    question: str,
    history: List[Dict[str, str]],
    fs: Dict[str, Any],
    claims: List[Dict[str, Any]],
    varga_summaries: Dict[str, Any],
    antardashas: List[Dict[str, Any]],
    time_uncertain: bool = False,
) -> Tuple[str, str, str, str]:
    """Return (reply_text, mode, model_name, context_bundle)."""
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    if api_key.lower() in ("", "unset", "none"):
        api_key = ""
    base_url = os.environ.get("LLM_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    model = os.environ.get("LLM_MODEL", DEFAULT_MODEL)

    context_bundle = build_full_chart_context(
        fs, claims, varga_summaries, antardashas, time_uncertain
    )

    if not api_key:
        reply = _local_grounded_reply(question, fs, claims, varga_summaries, time_uncertain)
        return reply, "local_grounded", "Deterministic Grounded Engine (no LLM_API_KEY set)", context_bundle

    messages: List[Dict[str, str]] = [
        {"role": "system", "content": f"{CHAT_SYSTEM_PROMPT}\n\n{context_bundle}"}
    ]
    for turn in (history or [])[-6:]:
        role = turn.get("role")
        content = (turn.get("content") or "")[:600]
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": question[:500]})

    payload_dict: Dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.45,
        "max_tokens": 500,
    }
    # Ensure local Ollama allocates enough context window for the full chart bundle (8192 tokens)
    if "11434" in base_url or "ollama" in api_key.lower():
        payload_dict["options"] = {"num_ctx": 8192}

    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload_dict).encode(),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode())
            text = data["choices"][0]["message"]["content"].strip()
            return text, "open_model", model, context_bundle
    except Exception:
        fallback = _local_grounded_reply(question, fs, claims, varga_summaries, time_uncertain)
        return (
            f"{fallback}\n\n*(LLM endpoint temporarily unreachable — answered directly from your deterministic chart.)*",
            "local_grounded",
            model,
            context_bundle,
        )
