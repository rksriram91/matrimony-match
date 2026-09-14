from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import os
import sys

# Add engine to path
sys.path.append(os.path.join(os.path.dirname(__file__), "engine"))

import factsheet
import matching
import dosha

app = FastAPI(title="Matrimony Match API")

class BirthDetails(BaseModel):
    name: str
    gender: str
    dob: str  # YYYY-MM-DD
    time: str # HH:MM
    place: Optional[str] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    tz: Optional[float] = 5.5

class MatchRequest(BaseModel):
    groom_factsheet: dict
    bride_factsheet: dict

@app.get("/")
def read_root():
    return {"status": "healthy", "service": "Matrimony Match Engine"}

@app.post("/factsheet")
def generate_factsheet(details: BirthDetails):
    try:
        # Simplified resolver logic for demo
        lat = details.lat or 13.08
        lon = details.lon or 80.27
        tz = details.tz or 5.5
        label = details.place or f"{lat},{lon}"
        
        fs = factsheet.build_factsheet(
            details.name, details.gender, details.dob, 
            details.time, lat, lon, tz, label
        )
        return fs
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/match")
def match_profiles(req: MatchRequest):
    try:
        # In production, we'd load these from Firestore
        groom = req.groom_factsheet
        bride = req.bride_factsheet
        
        ak_rows, guna_got, guna_total = matching.ashtakoota(groom, bride)
        po_rows, po_matched, po_total = matching.porutham(groom, bride)
        dosha_status, dosha_text = matching.dosham_compat(
            groom["summary"]["mangal_dosha_present"], 
            bride["summary"]["mangal_dosha_present"]
        )
        
        return {
            "guna": {"score": guna_got, "total": guna_total},
            "porutham": {"score": po_matched, "total": po_total},
            "verdict": matching.verdict(guna_got, guna_total, po_matched, dosha_status)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
