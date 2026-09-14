#!/usr/bin/env python3
"""Phase 2 prototype — the interpretation layer.

Takes one or two fact sheets (+ a match computation) and a question, builds the
LLM prompt, and either calls an OpenAI-compatible endpoint or prints the prompt
so you can paste it into any free LLM.

    # single person
    python3 interpret_llm.py --person sri --question "career direction?" --print-prompt

    # a match (loads both fact sheets + computes porutham/ashtakoota/papa)
    python3 interpret_llm.py --person sri --person lavanya --match \
            --question "Are they a good match for marriage?" --print-prompt

To actually call a model, set env vars and drop --print-prompt:
    LLM_API_KEY=...  [LLM_BASE_URL=https://api.groq.com/openai/v1]  [LLM_MODEL=llama-3.3-70b-versatile]
"""
import argparse
import json
import os
import sys
import urllib.request

import dosha as D
import matching as M

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FS_DIR = os.path.join(ROOT, "factsheets")
DATA_DIR = os.path.join(ROOT, "data")

SYSTEM_PROMPT = """You are an expert Vedic (Jyotish) astrologer interpreting a birth chart.

CRITICAL RULES:
1. All astronomical positions have ALREADY been computed for you in the fact sheet
   (sidereal / Lahiri ayanamsa). NEVER recompute, second-guess, or invent a position,
   degree, nakshatra, dasha date, or house. Use only what the fact sheet gives you.
2. INTERPRET BY SYNTHESIS, not recitation. Weigh aggravating and mitigating factors
   together (e.g. a malefic in a bad house BUT in its own sign AND aspected by Jupiter).
   Reconcile the whole chart — do not list contradictory one-liners.
3. Ground every claim in specific facts you name (e.g. "7th lord Venus in the 12th",
   "Ruchaka yoga", "Saturn-Venus dasha 2027-31"). Cite the fact you used.
4. Be honest about confidence. Say when classical logic is mixed or when a claim
   depends on birth-time accuracy (Lagna/divisionals/dasha windows).
5. Astrology gives PROPENSITY and TIMING, not certainty or factual life events.

STRUCTURE YOUR ANSWER:
- **Direct answer** (2-3 sentences).
- **Why** — the chart reasoning, each point tied to named placements.
- **Timing** if relevant (use the dasha data).
- **Caveats / confidence**.
For a match question, weigh BOTH fact sheets AND the match computation, and give an
actionable verdict."""


def load_fs(slug):
    p = os.path.join(FS_DIR, f"{slug}.json")
    if not os.path.exists(p):
        sys.exit(f"ERROR: no fact sheet for '{slug}'. Run make_factsheet.py first.")
    return json.load(open(p))


def load_data(slug):
    p = os.path.join(DATA_DIR, f"{slug}.json")
    return json.load(open(p)) if os.path.exists(p) else None


def match_summary(g, b):
    ak, gg, gt = M.ashtakoota(g, b)
    po, pm, pt = M.porutham(g, b)
    ds, dt = M.dosham_compat(g["mangal_dosha"], b["mangal_dosha"])
    papa = D.papa_samyam(g.get("papa", {}).get("total", 0), b.get("papa", {}).get("total", 0))
    return {
        "groom": g["name"], "bride": b["name"],
        "ashtakoota": {"points": gg, "max": gt,
                       "kootas": [{"koota": r[0], "got": r[1], "max": r[2], "detail": r[3]} for r in ak]},
        "porutham": {"matched": pm, "of": pt,
                     "rows": [{"name": r[0], "status": r[1], "detail": r[3]} for r in po]},
        "dosham": {"status": ds, "text": dt},
        "papa_samyam": papa,
        "verdict": M.verdict(gg, gt, pm, ds),
    }


def build_user_prompt(fact_sheets, question, match=None):
    parts = []
    for fs in fact_sheets:
        g = "Male" if fs["meta"]["gender"] == "M" else "Female"
        parts.append(f"## Fact sheet — {fs['meta']['name']} ({g})\n"
                     f"```json\n{json.dumps(fs, indent=2)}\n```")
    if match:
        parts.append(f"## Match computation (Porutham + Ashtakoota + Dosha + Papa Samyam)\n"
                     f"```json\n{json.dumps(match, indent=2)}\n```")
    parts.append(f"## Question\n{question}")
    return "\n\n".join(parts)


def call_llm(system, user):
    key = os.environ.get("LLM_API_KEY")
    if not key:
        sys.exit("No LLM_API_KEY set. Re-run with --print-prompt and paste into any free LLM, "
                 "or set LLM_API_KEY (+ optional LLM_BASE_URL, LLM_MODEL).")
    base = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    body = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "temperature": 0.7,
    }).encode()
    req = urllib.request.Request(base + "/chat/completions", data=body,
                                 headers={"Authorization": f"Bearer {key}",
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--person", action="append", required=True, help="fact-sheet slug (repeatable)")
    ap.add_argument("--question", required=True)
    ap.add_argument("--match", action="store_true", help="compute + include match (needs 2 persons)")
    ap.add_argument("--print-prompt", action="store_true", help="print the prompt instead of calling an LLM")
    args = ap.parse_args()

    fact_sheets = [load_fs(s) for s in args.person]
    match = None
    if args.match:
        if len(args.person) != 2:
            sys.exit("--match needs exactly two --person (groom then bride).")
        g, b = load_data(args.person[0]), load_data(args.person[1])
        if g and b:
            match = match_summary(g, b)
    user = build_user_prompt(fact_sheets, args.question, match)

    if args.print_prompt:
        print("=" * 70 + "\nSYSTEM PROMPT\n" + "=" * 70)
        print(SYSTEM_PROMPT)
        print("\n" + "=" * 70 + "\nUSER PROMPT\n" + "=" * 70)
        print(user)
        est = (len(SYSTEM_PROMPT) + len(user)) // 4
        print("\n" + "=" * 70)
        print(f"[≈{est} tokens total — paste both into any free LLM]")
    else:
        print(call_llm(SYSTEM_PROMPT, user))


if __name__ == "__main__":
    main()
