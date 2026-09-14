# Vision & Architecture — AI Astrology Platform

*(Working doc. The `matrimony match` engine is the first vertical; the platform generalises it.)*

---

## Vision statement

**Turn astrology from vague fate-talk into reconciled, sourced, time-bound guidance you can act on.**

Every reading is built on a deterministic astronomical core (never guessed), interpreted by
language models that *synthesise the whole chart* rather than reciting isolated rules, cross-checked
across multiple readings so agreement and disagreement are both visible, and delivered with
**timing** ("the next 18 months favour X") so the user has a decision, not a horoscope.

Honest where the tradition is uncertain. Specific where the math is certain.

---

## Gap in the market

Today's astrology software splits into two unsatisfying camps:

**1. Template engines (AstroSage, Clickastro, GaneshaSpeaks, most report sites).**
A Swiss-Ephemeris backend computes the chart correctly, then *thousands of hand-written canned
paragraphs* are stitched together by rules (`if Mars in 7th → paragraph_487`).

- ✅ Accurate math, cheap, fast, consistent.
- ❌ **Generic** — everyone with the same placement gets byte-identical text.
- ❌ **Contradiction-blind** — the "Mars in 7th" paragraph and the "Venus exalted" paragraph sit
  side by side flatly contradicting each other; nothing *reconciles* the chart as a whole.
- ❌ **Not actionable** — descriptive, rarely tied to a time window or a decision.

**2. LLM chatbots ("ask AI about your sign").**
- ❌ Often let the model do the *math* → hallucinated degrees, wrong charts.
- ❌ No sourcing, no reproducibility, no consensus — confident prose with no backing.

**The gap:** nobody combines a *rigorous deterministic core* with *whole-chart LLM synthesis*,
*multi-reading consensus*, *classical-text sourcing*, and *dasha/transit timing* into one
actionable, honest product.

**The moat = synthesis + timing.** A model can weigh "Mars in 7th (harsh) **but** in own sign
(mitigates) **and** aspected by Jupiter (protects) **and** native is in Venus dasha to 2031
(favourable)" — and land it on *when*. Template sites structurally cannot. That reconciliation is
the product.

---

## Core architectural principle

> **The engine computes. The LLM interprets. They never swap jobs.**

- Positions, dignities, aspects, yogas, dashas, divisionals → **deterministic Python** (Swiss
  Ephemeris). Reproducible, testable, auditable.
- Meaning, synthesis, language, reconciliation → **LLM**, fed *only* structured facts.
- If a number can be computed, it is never left to a model.

---

## The pipeline

```
                          ┌───────────────────────────────────────────────┐
  birth data              │              DETERMINISTIC CORE                │
  (dob, time, place) ───► │  ephemeris → sidereal chart (Lahiri)           │
                          │  positions · dignities · aspects · houses      │
                          │  yogas · Vimshottari dasha · divisionals (D9…)  │
                          └───────────────────────┬───────────────────────┘
                                                  │
                                                  ▼
                          ┌───────────────────────────────────────────────┐
                          │        CHART FACT SHEET  (structured JSON)      │
                          │  every computed fact, machine-readable          │
                          │  "the single source of truth" for the LLM       │
                          └───────────────────────┬───────────────────────┘
                                                  │
                    ┌─────────────────────────────┼─────────────────────────────┐
                    ▼                             ▼                             ▼
        ┌───────────────────┐        ┌───────────────────────┐      ┌────────────────────┐
        │  KNOWLEDGE LAYER  │        │   INTERPRETATION       │      │   TIMING ENGINE    │
        │ classical rules   │◄──────►│   COUNCIL              │      │ dashas + transits  │
        │ as structured     │  cited │ N models × prompts     │      │ → windows of       │
        │ condition→effect  │  rules │ each reads whole chart │      │   opportunity/risk │
        │ (+source, +weight)│        └───────────┬───────────┘      └─────────┬──────────┘
        └───────────────────┘                    │                            │
                                                  ▼                            │
                                    ┌───────────────────────────┐             │
                                    │  SYNTHESIS / JUDGE          │◄───────────┘
                                    │  • consensus reading        │
                                    │  • "where readings disagree"│
                                    │  • confidence per claim     │
                                    └─────────────┬──────────────┘
                                                  ▼
                                    ┌───────────────────────────┐
                                    │   ACTIONABLE OUTPUT         │
                                    │  what · why · when · caveat │
                                    │  (report / chat / match)    │
                                    └───────────────────────────┘
```

### Stage notes

| Stage | Job | Key decision |
|-------|-----|--------------|
| **Deterministic core** | All astronomy & classical math | Ayanamsa (Lahiri default), node (mean/true), house system — explicit, switchable |
| **Chart fact sheet** | One JSON with *every* fact | The richer/more structured this is, the better every downstream reading. This is the contract. |
| **Knowledge layer** | Classical rules as `condition → effect → source → weight` | Structured extraction **>** raw RAG. Keeps attribution; lets the model reason about *which* tradition. Use public-domain translations (copyright!). |
| **Interpretation council** | N independent whole-chart readings | Diversity by model *and* by prompt-lens (career / relationships / health…) |
| **Synthesis / judge** | Reconcile into consensus + disagreement + confidence | **Don't average prose** — synthesise. Disagreement is a *feature*, shown honestly. |
| **Timing engine** | Map claims onto dasha/transit windows | This is what makes it a decision, not a description |
| **Actionable output** | what · why · when · caveat | Every claim traceable back to a computed fact + a cited rule |

---

## What we've built so far (Phase 0 ✅ + Phase 1 ✅)

- Accurate sidereal engine (Swiss Ephemeris, Lahiri): planets, Lagna, nakshatra/pada, dignities, aspects
- Per-person profile: planetary table + general + **house-by-house (Bhava)** + marriage predictions
- **Divisionals: D9 (Navamsa) + D4 (Chaturthamsa)** with vargottama
- Vimshottari mahadasha **+ antardasha**
- **Dosha: Mangal cancellation (parihara) + Papa Samyam**
- **Yogas: Pancha Mahapurusha, Gajakesari, Budha-Aditya, Chandra-Mangala, Raja (kendra-trikona)**
- Matching: 10 Porutham + Ashtakoota (36 Guna) + effective-dosham + papa samyam + ranking
- **✅ Phase 1 — Chart Fact Sheet (`make_factsheet.py` → `factsheets/<slug>.json`):** the single
  structured contract packaging all of the above, with an `indicators` block making marriage /
  settlement / temperament questions *derivable*. Validated: it reproduces every by-hand reading.

**Next: Phase 2 (yogas depth + transit timing) and the interpretation council on top of the fact sheet.**

---

## Phased build plan

| Phase | Deliverable | Why now |
|-------|-------------|---------|
| **1. Fact sheet** | Emit the full chart as structured JSON (positions, dignities, aspects, yogas, dasha tree) | The contract everything else depends on; we already compute most of it |
| **2. Yogas + timing** | Detect key yogas (Raja, Gajakesari, Neecha Bhanga, Kemadruma…) + antardasha + basic transits | Turns static chart into time-bound signal |
| **3. Divisionals** | D9 (Navamsa) first, then D10/D7 — with D9-based marriage matching | D9 is essential for real marriage analysis |
| **4. Knowledge layer** | Extract classical rules into structured, sourced form | Grounds the LLM; removes hallucination |
| **5. Council + synthesis** | Multi-model interpretation → judge → consensus/disagreement/confidence | The differentiating layer |
| **6. Actionable delivery** | Report + Q&A chat, every claim traced to fact + rule + time window | The product |

---

## Non-negotiables (honesty layer)

- Never let the model compute positions.
- Show sources for interpretive claims; show confidence.
- Surface disagreement instead of hiding it.
- State input limits plainly (esp. **birth-time accuracy** — divisionals are minute-sensitive).
- Guidance and reflection, not deterministic prophecy.
