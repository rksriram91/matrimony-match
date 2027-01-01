"""Jadhagam Lab — Deterministic Vedic Astrology + Empirical Validation API.

Server-side Swiss Ephemeris computation + privacy-first analytics tables.
Serves both the REST API (/api/*) and the built React PWA (web/dist) in a
single autoscalable GCP Cloud Run container.
"""
import datetime
import os
import sys
import uuid
from typing import Any, Dict, List, Literal, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = os.path.dirname(os.path.abspath(__file__))
ENGINE_DIR = os.path.join(ROOT, "engine")
if ENGINE_DIR not in sys.path:
    sys.path.insert(0, ENGINE_DIR)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import astro
import dosha
import factsheet
import interpret_llm
import matching
import tables as T
from services.auth import create_token, hash_password, verify_password, verify_token
from services.chatbot import DEFAULT_MODEL, answer_chat_question
from services.claims import build_claims, generate_blind_test_cards
from services.places_ext import resolve_place, search_places
from services.ratelimit import limiter
from services.reports import render_chart_report_html, render_match_report_html
from services.seo import OG_IMAGE_SVG, build_robots_txt, build_sitemap_xml, inject_seo_html
from services.varga_summary import build_varga_summaries
from services.whatif import build_what_if_diff
from storage.db import VERDICT_SCORES, birth_decade_from_dob, get_store

app = FastAPI(
    title="Jadhagam Lab API",
    description="Deterministic Vedic astrology engine with counterfactual What-If exploration and empirical Blind Test analytics.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------
class BirthDetails(BaseModel):
    name: Optional[str] = "Explorer"
    gender: Literal["M", "F", "O"] = "M"
    dob: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$", description="YYYY-MM-DD")
    time: str = Field(..., pattern=r"^\d{2}:\d{2}$", description="HH:MM (24-hour local)")
    place: Optional[str] = "Chennai"
    lat: Optional[float] = None
    lon: Optional[float] = None
    tz: Optional[float] = None
    time_uncertain: bool = False
    session_id: Optional[str] = None


class WhatIfRequest(BirthDetails):
    time_delta_minutes: int = Field(0, ge=-1440, le=1440)
    date_delta_days: int = Field(0, ge=-3650, le=3650)
    alt_place: Optional[str] = None
    alt_lat: Optional[float] = None
    alt_lon: Optional[float] = None
    alt_tz: Optional[float] = None


class ClaimFeedbackRequest(BaseModel):
    session_id: str
    rule_id: str
    rule_title: str
    rule_source: str = "Classical Jyotish"
    domain: str = "temperament"
    claim_type: str = "rule"
    is_real_chart: bool = True
    source_mode: Literal["my_chart", "what_if", "blind_test"] = "my_chart"
    verdict: Literal["spot_on", "partial", "bullshit", "too_early"]
    weight: float = 0.7
    minute_sensitive: bool = False


class WhatIfFeedbackRequest(BaseModel):
    session_id: str
    shift_type: str = "combined"
    time_delta_mins: int = 0
    date_delta_days: int = 0
    place_from: str = ""
    place_to: str = ""
    lagna_changed: bool = False
    yogas_changed: int = 0
    claims_changed: int = 0
    preferred_alternate: Literal["real", "alternate", "neither"]


class BlindTestAnswer(BaseModel):
    card_id: str
    verdict: Literal["spot_on", "partial", "bullshit"]


class BlindTestSubmitRequest(BaseModel):
    test_id: str
    session_id: str
    answers: List[BlindTestAnswer]


class MatchByBirthRequest(BaseModel):
    groom: BirthDetails
    bride: BirthDetails
    session_id: Optional[str] = None


class MatchFeedbackRequest(BaseModel):
    session_id: str
    guna_score: float
    porutham_score: int
    dosha_status: str
    verdict_predicted: str
    actual_outcome: Literal["thriving", "mixed", "strained", "ended", "just_exploring"]


class SynthesizeRequest(BirthDetails):
    question: str = "Give me a grounded, whole-chart synthesis of my personality, career trajectory, relationships, and current timing window."


class SessionHandleRequest(BaseModel):
    session_id: str
    display_handle: str = Field("", max_length=40)


class SessionRestoreRequest(BaseModel):
    sync_code: str = Field(..., min_length=4, max_length=32)


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., max_length=800)


class ChatRequest(BirthDetails):
    question: str = Field(..., min_length=1, max_length=500)
    history: List[ChatTurn] = Field(default_factory=list)


class AccountRegisterRequest(BaseModel):
    session_id: str
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(..., min_length=8, max_length=128)
    display_name: str = Field("", max_length=40)


class AccountLoginRequest(BaseModel):
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(..., min_length=1, max_length=128)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _compute_antardashas(fs: Dict[str, Any]) -> List[Dict[str, str]]:
    """Compute sub-periods (Antardashas) for the current Mahadasha."""
    maha = fs["dashas"].get("current_mahadasha")
    if not maha:
        return []
    import swisseph as swe

    y, m, d = map(int, maha["start"].split("-"))
    start_jd = swe.julday(y, m, d, 0.0, swe.GREG_CAL)
    ad_seq = astro.antardasha_seq(maha["lord"], start_jd)
    today = datetime.date.today().isoformat()
    out = []
    for lord, s_jd, e_jd in ad_seq:
        sy, sm, sd = astro.jd_to_ymd(s_jd)
        ey, em, ed = astro.jd_to_ymd(e_jd)
        s_str = f"{sy}-{sm:02d}-{sd:02d}"
        e_str = f"{ey}-{em:02d}-{ed:02d}"
        out.append({
            "lord": lord,
            "start": s_str,
            "end": e_str,
            "is_current": s_str <= today < e_str,
        })
    return out


def _moon_match_dict(fs: Dict[str, Any]) -> Dict[str, Any]:
    moon = fs["d1"]["planets"]["Moon"]
    nak_idx = T.NAKSHATRAS.index(moon["nakshatra"])
    return {
        "name": fs["meta"]["name"],
        "rasi": moon["rasi"],
        "nakshatra": nak_idx,
        "mangal_dosha": fs["dosha"]["mangal"],
        "papa": fs["dosha"]["papa"],
    }


def _build_match_payload(g_fs: Dict[str, Any], b_fs: Dict[str, Any]) -> Dict[str, Any]:
    g = _moon_match_dict(g_fs)
    b = _moon_match_dict(b_fs)
    ak_rows, guna_got, guna_total = matching.ashtakoota(g, b)
    po_rows, po_matched, po_total = matching.porutham(g, b)
    dosha_status, dosha_text = matching.dosham_compat(g["mangal_dosha"], b["mangal_dosha"])
    papa = dosha.papa_samyam(g["papa"]["total"], b["papa"]["total"])
    verdict = matching.verdict(guna_got, guna_total, po_matched, dosha_status)
    return {
        "groom": {
            "name": g_fs["meta"]["name"],
            "summary": g_fs["summary"],
            "mangal": g_fs["dosha"]["mangal"],
            "d1": g_fs["d1"],
        },
        "bride": {
            "name": b_fs["meta"]["name"],
            "summary": b_fs["summary"],
            "mangal": b_fs["dosha"]["mangal"],
            "d1": b_fs["d1"],
        },
        "ashtakoota": {
            "score": round(guna_got, 1),
            "total": guna_total,
            "percentage": round((guna_got / guna_total) * 100, 1),
            "kootas": [
                {"name": r[0], "got": r[1], "max": r[2], "detail": r[3]} for r in ak_rows
            ],
        },
        "porutham": {
            "matched": po_matched,
            "total": po_total,
            "rows": [
                {
                    "name": r[0],
                    "status": r[1],
                    "ok": r[2],
                    "detail": r[3],
                    "critical": r[0] in ("Rajju", "Vedha"),
                }
                for r in po_rows
            ],
        },
        "dosha": {
            "status": dosha_status,
            "text": dosha_text,
            "groom_cancellation": g_fs["dosha"]["mangal"]["cancellation"],
            "bride_cancellation": b_fs["dosha"]["mangal"]["cancellation"],
        },
        "papa_samyam": papa,
        "verdict": verdict,
    }


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------
def _llm_key_configured() -> bool:
    val = os.environ.get("LLM_API_KEY", "").strip().lower()
    return bool(val) and val not in ("unset", "none")


@app.get("/api/health")
def health():
    store = get_store()
    return {
        "status": "healthy",
        "service": "Jadhagam Lab API",
        "storage_backend": store.__class__.__name__,
        "llm_configured": _llm_key_configured(),
    }


@app.get("/api/places")
def list_places(q: str = Query("", max_length=80), limit: int = Query(15, ge=1, le=50)):
    return {"places": search_places(q, limit=limit)}


@app.post("/api/chart")
def compute_chart_endpoint(details: BirthDetails):
    try:
        lat, lon, tz, label, country = resolve_place(
            details.place, details.lat, details.lon, details.tz
        )
        time_val = "12:00" if details.time_uncertain else details.time
        fs = factsheet.build_factsheet(
            details.name or "Explorer",
            details.gender,
            details.dob,
            time_val,
            lat,
            lon,
            tz,
            label,
        )
        claims = build_claims(fs, time_uncertain=details.time_uncertain)
        antardashas = _compute_antardashas(fs)
        varga_summaries = build_varga_summaries(fs)
        session_id = details.session_id or str(uuid.uuid4())

        store = get_store()
        store.upsert_session(
            session_id=session_id,
            birth_decade=birth_decade_from_dob(details.dob),
            birth_region=country,
            lagna_rasi=fs["summary"]["lagna"],
            moon_rasi=fs["summary"]["janma_rasi"],
            moon_nakshatra=fs["summary"]["nakshatra"],
        )
        session_meta = store.ensure_session_code(session_id)

        return {
            "session_id": session_id,
            "sync_code": session_meta["sync_code"],
            "time_uncertain": details.time_uncertain,
            "factsheet": fs,
            "claims": claims,
            "varga_summaries": varga_summaries,
            "current_antardashas": antardashas,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid birth date/time: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/what-if")
def what_if_endpoint(req: WhatIfRequest):
    try:
        diff = build_what_if_diff(
            name=req.name or "Explorer",
            gender=req.gender,
            dob=req.dob,
            time_str=req.time,
            place=req.place,
            lat=req.lat,
            lon=req.lon,
            tz=req.tz,
            time_delta_minutes=req.time_delta_minutes,
            date_delta_days=req.date_delta_days,
            alt_place=req.alt_place,
            alt_lat=req.alt_lat,
            alt_lon=req.alt_lon,
            alt_tz=req.alt_tz,
        )
        return diff
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid shift input: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _public_base_url(request: Request) -> str:
    env_url = os.environ.get("PUBLIC_BASE_URL", "").strip()
    if env_url:
        return env_url.rstrip("/")
    proto = request.headers.get("x-forwarded-proto", request.url.scheme)
    host = request.headers.get("host", request.url.netloc)
    return f"{proto}://{host}".rstrip("/")


@app.get("/robots.txt", include_in_schema=False)
def robots_txt(request: Request):
    return PlainTextResponse(build_robots_txt(_public_base_url(request)))


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap_xml(request: Request):
    return Response(
        content=build_sitemap_xml(_public_base_url(request)),
        media_type="application/xml",
    )


@app.get("/og-image.svg", include_in_schema=False)
def og_image():
    return Response(
        content=OG_IMAGE_SVG,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.post("/api/blind-test/start")
def start_blind_test(details: BirthDetails, request: Request):
    if not limiter.allow(f"bt:{_client_ip(request)}", max_requests=20, window_seconds=3600):
        raise HTTPException(status_code=429, detail="Too many blind tests from this IP. Please try again later.")
    try:
        lat, lon, tz, label, country = resolve_place(
            details.place, details.lat, details.lon, details.tz
        )
        time_val = "12:00" if details.time_uncertain else details.time
        real_fs = factsheet.build_factsheet(
            details.name or "Explorer",
            details.gender,
            details.dob,
            time_val,
            lat,
            lon,
            tz,
            label,
        )
        real_claims = build_claims(real_fs, time_uncertain=details.time_uncertain)
        cards, shift_desc = generate_blind_test_cards(
            real_fs,
            real_claims,
            details.dob,
            time_val,
            lat,
            lon,
            tz,
            details.gender,
            per_side=5,
            time_uncertain=details.time_uncertain,
        )
        session_id = details.session_id or str(uuid.uuid4())
        test_id = str(uuid.uuid4())

        store = get_store()
        store.upsert_session(
            session_id=session_id,
            birth_decade=birth_decade_from_dob(details.dob),
            birth_region=country,
            lagna_rasi=real_fs["summary"]["lagna"],
            moon_rasi=real_fs["summary"]["janma_rasi"],
            moon_nakshatra=real_fs["summary"]["nakshatra"],
        )
        store.save_pending_blind_test(
            test_id=test_id,
            session_id=session_id,
            payload={"cards": cards, "decoy_shift_desc": shift_desc},
        )

        # Strip ground truth before returning to client
        public_cards = [
            {"card_id": c["card_id"], "domain": c["domain"], "text": c["blind_text"]}
            for c in cards
        ]
        return {
            "test_id": test_id,
            "session_id": session_id,
            "time_uncertain": details.time_uncertain,
            "total_cards": len(public_cards),
            "cards": public_cards,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/blind-test/submit")
def submit_blind_test(req: BlindTestSubmitRequest):
    store = get_store()
    pending = store.pop_pending_blind_test(req.test_id)
    if not pending:
        raise HTTPException(status_code=404, detail="Blind test session not found or already submitted.")

    answer_map = {a.card_id: a.verdict for a in req.answers}
    real_scores = []
    decoy_scores = []
    revealed = []

    for card in pending["cards"]:
        verdict = answer_map.get(card["card_id"])
        if not verdict:
            continue
        score = VERDICT_SCORES[verdict]
        if card["is_real_chart"]:
            real_scores.append(score)
        else:
            decoy_scores.append(score)

        store.record_claim_feedback({
            "session_id": req.session_id,
            "rule_id": card["rule_id"],
            "rule_title": card["rule_title"],
            "rule_source": card["rule_source"],
            "domain": card["domain"],
            "claim_type": card["claim_type"],
            "is_real_chart": card["is_real_chart"],
            "source_mode": "blind_test",
            "verdict": verdict,
            "weight": card["weight"],
            "minute_sensitive": card["minute_sensitive"],
        })

        revealed.append({
            "card_id": card["card_id"],
            "domain": card["domain"],
            "text": card["blind_text"],
            "verdict": verdict,
            "is_real_chart": card["is_real_chart"],
            "rule_id": card["rule_id"],
            "rule_title": card["rule_title"],
            "rule_source": card["rule_source"],
            "triggered_by": card["triggered_by"],
            "minute_sensitive": card["minute_sensitive"],
        })

    real_pct = round((sum(real_scores) / len(real_scores)) * 100.0, 1) if real_scores else 0.0
    decoy_pct = round((sum(decoy_scores) / len(decoy_scores)) * 100.0, 1) if decoy_scores else 0.0
    lift_pct = round(real_pct - decoy_pct, 1)

    store.record_blind_test_run({
        "test_id": req.test_id,
        "session_id": req.session_id,
        "real_score_pct": real_pct,
        "decoy_score_pct": decoy_pct,
        "lift_pct": lift_pct,
        "real_count": len(real_scores),
        "decoy_count": len(decoy_scores),
        "decoy_shift_desc": pending["decoy_shift_desc"],
    })

    if lift_pct >= 15:
        headline = "Your real chart outperformed the decoy control."
    elif lift_pct <= -10:
        headline = "The decoy chart actually resonated more than your real chart."
    else:
        headline = "Roughly a tie — Barnum effect and real chart were neck and neck."

    return {
        "test_id": req.test_id,
        "headline": headline,
        "real_score_pct": real_pct,
        "decoy_score_pct": decoy_pct,
        "lift_pct": lift_pct,
        "real_count": len(real_scores),
        "decoy_count": len(decoy_scores),
        "decoy_shift_desc": pending["decoy_shift_desc"],
        "revealed_cards": revealed,
    }


@app.post("/api/feedback/claim")
def submit_claim_feedback(req: ClaimFeedbackRequest, request: Request):
    if not limiter.allow(f"fb:{_client_ip(request)}", max_requests=150, window_seconds=3600):
        raise HTTPException(status_code=429, detail="Rate limit reached for feedback submissions.")
    fid = get_store().record_claim_feedback(req.model_dump())
    return {"status": "recorded", "id": fid}


@app.post("/api/feedback/what-if")
def submit_what_if_feedback(req: WhatIfFeedbackRequest):
    eid = get_store().record_what_if_event(req.model_dump())
    return {"status": "recorded", "id": eid}


@app.post("/api/feedback/match")
def submit_match_feedback(req: MatchFeedbackRequest):
    mid = get_store().record_match_feedback(req.model_dump())
    return {"status": "recorded", "id": mid}


@app.get("/api/evidence")
def evidence_dashboard():
    return get_store().get_evidence_summary()


@app.get("/api/session/{session_id}")
def get_session(session_id: str):
    return get_store().get_session_history(session_id)


@app.post("/api/session/handle")
def update_session_handle(req: SessionHandleRequest):
    meta = get_store().ensure_session_code(req.session_id, display_handle=req.display_handle)
    return meta


@app.post("/api/session/restore")
def restore_session(req: SessionRestoreRequest):
    found = get_store().resolve_sync_code(req.sync_code)
    if not found:
        raise HTTPException(
            status_code=404,
            detail="Sync code not found. Double-check the code (format: JLAB-XXXX-XXXX).",
        )
    return get_store().get_session_history(found["session_id"])


def _require_auth_user(request: Request) -> Dict[str, Any]:
    auth_hdr = request.headers.get("authorization", "")
    if not auth_hdr.lower().startswith("bearer "):
        raise HTTPException(
            status_code=401,
            detail={"code": "AUTH_REQUIRED", "message": "Please sign in to access this feature."},
        )
    token = auth_hdr.split(" ", 1)[1].strip()
    secret = get_store().get_or_create_signing_secret()
    payload = verify_token(token, secret)
    if not payload:
        raise HTTPException(
            status_code=401,
            detail={"code": "AUTH_REQUIRED", "message": "Session expired or invalid. Please sign in again."},
        )
    return payload


@app.post("/api/auth/register")
def account_register(req: AccountRegisterRequest, request: Request):
    if not limiter.allow(f"auth:{_client_ip(request)}", max_requests=20, window_seconds=3600):
        raise HTTPException(status_code=429, detail="Too many signup attempts. Try again later.")
    store = get_store()
    pw_hash = hash_password(req.password)
    res = store.register_account(
        session_id=req.session_id,
        email=req.email,
        password_hash=pw_hash,
        display_name=req.display_name,
    )
    if res is None:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists. Please sign in instead.",
        )
    secret = store.get_or_create_signing_secret()
    token = create_token(
        email=res["user"]["email"],
        session_id=res["session_id"],
        display_name=res["user"]["display_name"],
        secret=secret,
    )
    return {**res, "token": token}


@app.post("/api/auth/login")
def account_login(req: AccountLoginRequest, request: Request):
    if not limiter.allow(f"auth:{_client_ip(request)}", max_requests=30, window_seconds=3600):
        raise HTTPException(status_code=429, detail="Too many login attempts. Try again later.")
    store = get_store()
    acc = store.get_account_by_email(req.email)
    if not acc or not acc.get("password_hash") or not verify_password(req.password, acc["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    sid = acc["session_id"]
    meta = store.ensure_session_code(sid)
    quota = store.get_chat_quota(sid)
    secret = store.get_or_create_signing_secret()
    token = create_token(
        email=acc["email"],
        session_id=sid,
        display_name=acc.get("display_name") or acc["email"].split("@")[0],
        secret=secret,
    )
    return {
        "token": token,
        "session_id": sid,
        "sync_code": meta["sync_code"],
        "user": {
            "email": acc["email"],
            "display_name": acc.get("display_name") or acc["email"].split("@")[0],
            "auth_provider": acc.get("auth_provider", "password"),
        },
        "quota": quota,
    }


@app.get("/api/auth/me")
def account_me(request: Request):
    payload = _require_auth_user(request)
    store = get_store()
    sid = payload["sid"]
    meta = store.ensure_session_code(sid)
    quota = store.get_chat_quota(sid)
    return {
        "authenticated": True,
        "session_id": sid,
        "sync_code": meta["sync_code"],
        "user": {"email": payload["sub"], "display_name": payload.get("name", "")},
        "quota": quota,
    }


@app.post("/api/report/chart")
def download_chart_report(details: BirthDetails, request: Request):
    """Login-gated complete printable HTML Jadhagam Report."""
    user = _require_auth_user(request)
    lat, lon, tz, label, _ = resolve_place(details.place, details.lat, details.lon, details.tz)
    time_val = "12:00" if details.time_uncertain else details.time
    fs = factsheet.build_factsheet(
        details.name or "Explorer", details.gender, details.dob, time_val, lat, lon, tz, label
    )
    claims = build_claims(fs, time_uncertain=details.time_uncertain)
    varga_summaries = build_varga_summaries(fs)
    antardashas = _compute_antardashas(fs)
    report_html = render_chart_report_html(fs, claims, varga_summaries, antardashas, user["sub"])
    slug = "".join(c if c.isalnum() else "-" for c in (details.name or "chart").lower()).strip("-") or "chart"
    return Response(
        content=report_html,
        media_type="text/html; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{slug}-jadhagam-report.html"'},
    )


@app.post("/api/report/match")
def download_match_report(req: MatchByBirthRequest, request: Request):
    """Login-gated complete printable HTML Matchmaking Report."""
    user = _require_auth_user(request)
    glat, glon, gtz, glabel, _ = resolve_place(req.groom.place, req.groom.lat, req.groom.lon, req.groom.tz)
    blat, blon, btz, blabel, _ = resolve_place(req.bride.place, req.bride.lat, req.bride.lon, req.bride.tz)
    g_fs = factsheet.build_factsheet(req.groom.name or "Person A", req.groom.gender, req.groom.dob, req.groom.time, glat, glon, gtz, glabel)
    b_fs = factsheet.build_factsheet(req.bride.name or "Person B", req.bride.gender, req.bride.dob, req.bride.time, blat, blon, btz, blabel)
    match_data = _build_match_payload(g_fs, b_fs)
    report_html = render_match_report_html(match_data, user["sub"])
    return Response(
        content=report_html,
        media_type="text/html; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="jadhagam-lab-match-report.html"'},
    )


@app.get("/api/chat/status")
def chat_status(session_id: str = Query(..., min_length=3)):
    quota = get_store().get_chat_quota(session_id)
    return {
        "quota": quota,
        "llm_configured": _llm_key_configured(),
        "model": os.environ.get("LLM_MODEL", DEFAULT_MODEL),
    }


@app.post("/api/chat")
def chat_endpoint(req: ChatRequest, request: Request):
    if not limiter.allow(f"chat:{_client_ip(request)}", max_requests=30, window_seconds=3600):
        raise HTTPException(
            status_code=429,
            detail={"code": "IP_RATE_LIMIT", "message": "Hourly chat rate limit reached. Please try again shortly."},
        )
    store = get_store()
    session_id = req.session_id or str(uuid.uuid4())
    quota = store.get_chat_quota(session_id)

    if quota["requires_login"]:
        raise HTTPException(
            status_code=401,
            detail={
                "code": "LOGIN_REQUIRED",
                "message": "You've used your 3 free guest questions. Sign in with your email to unlock 20 questions and keep your session synced.",
                "quota": quota,
            },
        )
    if quota["remaining"] <= 0:
        raise HTTPException(
            status_code=429,
            detail={
                "code": "QUOTA_EXCEEDED",
                "message": "You've reached the 20-question limit for this session.",
                "quota": quota,
            },
        )

    try:
        lat, lon, tz, label, _ = resolve_place(req.place, req.lat, req.lon, req.tz)
        time_val = "12:00" if req.time_uncertain else req.time
        fs = factsheet.build_factsheet(
            req.name or "Explorer",
            req.gender,
            req.dob,
            time_val,
            lat,
            lon,
            tz,
            label,
        )
        claims = build_claims(fs, time_uncertain=req.time_uncertain)
        varga_summaries = build_varga_summaries(fs)
        antardashas = _compute_antardashas(fs)
        reply, mode, model_used, context_bundle = answer_chat_question(
            question=req.question,
            history=[h.model_dump() for h in req.history],
            fs=fs,
            claims=claims,
            varga_summaries=varga_summaries,
            antardashas=antardashas,
            time_uncertain=req.time_uncertain,
        )
        store.increment_chat_usage(session_id)
        updated_quota = store.get_chat_quota(session_id)
        return {
            "reply": reply,
            "mode": mode,
            "model": model_used,
            "context_chars": len(context_bundle),
            "context_preview": context_bundle,
            "quota": updated_quota,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/match")
def match_by_birth(req: MatchByBirthRequest):
    try:
        glat, glon, gtz, glabel, _ = resolve_place(
            req.groom.place, req.groom.lat, req.groom.lon, req.groom.tz
        )
        blat, blon, btz, blabel, _ = resolve_place(
            req.bride.place, req.bride.lat, req.bride.lon, req.bride.tz
        )
        g_fs = factsheet.build_factsheet(
            req.groom.name or "Person A",
            req.groom.gender,
            req.groom.dob,
            req.groom.time,
            glat,
            glon,
            gtz,
            glabel,
        )
        b_fs = factsheet.build_factsheet(
            req.bride.name or "Person B",
            req.bride.gender,
            req.bride.dob,
            req.bride.time,
            blat,
            blon,
            btz,
            blabel,
        )
        return _build_match_payload(g_fs, b_fs)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/synthesize")
def synthesize_reading(req: SynthesizeRequest):
    try:
        lat, lon, tz, label, _ = resolve_place(req.place, req.lat, req.lon, req.tz)
        fs = factsheet.build_factsheet(
            req.name or "Explorer", req.gender, req.dob, req.time, lat, lon, tz, label
        )
        user_prompt = interpret_llm.build_user_prompt([fs], req.question)
        if _llm_key_configured():
            answer = interpret_llm.call_llm(interpret_llm.SYSTEM_PROMPT, user_prompt)
            return {"mode": "live", "answer": answer, "system_prompt": interpret_llm.SYSTEM_PROMPT}
        return {
            "mode": "prompt_only",
            "message": "No LLM_API_KEY configured on server. Copy this deterministic grounded prompt into Gemini, Claude, or ChatGPT.",
            "system_prompt": interpret_llm.SYSTEM_PROMPT,
            "user_prompt": user_prompt,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Serve built React PWA (web/dist) in production single-container mode
# ---------------------------------------------------------------------------
WEB_DIST = os.path.join(ROOT, "web", "dist")
if os.path.isdir(WEB_DIST):
    assets_dir = os.path.join(WEB_DIST, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    _INDEX_HTML_PATH = os.path.join(WEB_DIST, "index.html")
    with open(_INDEX_HTML_PATH, "r", encoding="utf-8") as _f:
        _INDEX_HTML_TEMPLATE = _f.read()

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str, request: Request):
        candidate = os.path.join(WEB_DIST, full_path)
        if full_path and os.path.isfile(candidate):
            return FileResponse(candidate)
        rendered = inject_seo_html(
            _INDEX_HTML_TEMPLATE,
            path="/" + full_path.strip("/"),
            base_url=_public_base_url(request),
        )
        return HTMLResponse(
            content=rendered,
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )
else:
    @app.get("/")
    def root_status():
        return {"status": "healthy", "service": "Jadhagam Lab API", "docs": "/docs"}
