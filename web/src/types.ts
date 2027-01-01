export type Gender = "M" | "F" | "O";
export type Verdict = "spot_on" | "partial" | "bullshit" | "too_early";
export type BlindVerdict = "spot_on" | "partial" | "bullshit";

export interface BirthInput {
  name: string;
  gender: Gender;
  dob: string;
  time: string;
  place: string;
  lat?: number;
  lon?: number;
  tz?: number;
  time_uncertain?: boolean;
}

export interface PlaceOption {
  key: string;
  name: string;
  country: string;
  label: string;
  lat: number;
  lon: number;
  tz: number;
}

export interface PlanetDetail {
  lon?: number;
  rasi: number;
  rasi_name: string;
  degree?: string;
  nakshatra?: string;
  pada?: number;
  house: number;
  retrograde?: boolean;
  dignity: string;
  nature?: string;
}

export interface VargaChart {
  lagna: number;
  lagna_name: string;
  planets: Record<string, PlanetDetail>;
  vargottama?: string[];
}

export interface HouseInfo {
  house: number;
  sign: number;
  sign_name: string;
  type: string;
  significations: string;
  lord: string;
  lord_house: number;
  lord_dignity: string;
  occupants: string[];
  aspected_by: { planet: string; aspect: string }[];
}

export interface DashaPeriod {
  lord: string;
  start: string;
  end: string;
  is_current?: boolean;
}

export interface Factsheet {
  version: number;
  meta: {
    name: string;
    gender: string;
    dob: string;
    time: string;
    place: string;
    lat: number;
    lon: number;
    tz: number;
  };
  computation: {
    ayanamsa: string;
    ayanamsa_value: number;
    node: string;
    house_system: string;
    ephemeris: string;
    zodiac: string;
  };
  summary: {
    janma_rasi: string;
    nakshatra: string;
    pada: number;
    lagna: string;
    current_mahadasha: string | null;
    mangal_dosha_present: boolean;
    mangal_dosha_effective: boolean;
    papa_total: number;
  };
  d1: {
    lagna: {
      rasi: number;
      rasi_name: string;
      degree: string;
      nakshatra: string;
      pada: number;
    };
    planets: Record<string, PlanetDetail>;
  };
  houses: HouseInfo[];
  d2_hora: VargaChart & { sun_hora_count: number; moon_hora_count: number };
  d3_drekkana: VargaChart;
  d4_chaturthamsa: VargaChart;
  d7_saptamsa: VargaChart;
  d9_navamsa: VargaChart;
  d10_dasamsa: VargaChart;
  d12_dwadasamsa: VargaChart;
  d16_shodasamsa: VargaChart;
  d20_vimsamsa: VargaChart;
  d24_chaturvimsamsa: VargaChart;
  d27_saptavimsamsa: VargaChart;
  d30_trimsamsa: VargaChart;
  d40_khavedamsa: VargaChart;
  d45_akshavedamsa: VargaChart;
  d60_shashtiamsa: VargaChart;
  dashas: {
    system: string;
    balance_years_at_birth: number;
    sequence: DashaPeriod[];
    current_mahadasha: DashaPeriod | null;
    current_antardasha: DashaPeriod | null;
  };
  dosha: {
    mangal: {
      present: boolean;
      effective: boolean;
      hits: Record<string, number>;
      mars_house_from_lagna: number;
      cancellation: { factors: string[]; level: string };
    };
    papa: {
      total: number;
      breakdown: Record<string, { points: number; details: [string, number, number][] }>;
    };
  };
  yogas: { name: string; description: string }[];
}

export interface ClaimCard {
  id: string;
  title: string;
  claim: string;
  blind_text: string;
  domain: string;
  domains: string[];
  source: string;
  tradition: string;
  weight: number;
  triggered_by: string[];
  minute_sensitive: boolean;
  claim_type: string;
}

export type VargaKey =
  | "d1" | "d2" | "d3" | "d4" | "d7" | "d9" | "d10" | "d12"
  | "d16" | "d20" | "d24" | "d27" | "d30" | "d40" | "d45" | "d60";

export interface VargaPrecision {
  slice_degrees: number;
  full_window_seconds: number;
  full_window_human: string;
  decent_accuracy_seconds: number;
  decent_accuracy_human: string;
  flip_earlier_seconds: number;
  flip_earlier_human: string;
  flip_later_seconds: number;
  flip_later_human: string;
  nearest_flip_seconds: number;
  nearest_flip_human: string;
  borderline: boolean;
  tier: "relaxed" | "moderate" | "high" | "critical";
  verdict: string;
}

export interface VargaSummary {
  key: VargaKey;
  code: string;
  name: string;
  short_focus: string;
  used_for: string;
  domain: string;
  lagna_name: string;
  lagna_lord: {
    planet: string;
    house: number;
    rasi_name: string;
    dignity: string;
  };
  headline: string;
  highlights: string[];
  strong_planets: string[];
  watch_planets: string[];
  vargottama: string[];
  precision: VargaPrecision;
}

export interface ChartResponse {
  session_id: string;
  sync_code?: string;
  time_uncertain?: boolean;
  factsheet: Factsheet;
  claims: ClaimCard[];
  varga_summaries?: Record<VargaKey, VargaSummary>;
  current_antardashas: DashaPeriod[];
}

export interface SavedProfile {
  id: string;
  label: string;
  birth: BirthInput;
  savedAt: string;
}

export interface SessionHistoryResponse {
  session_id: string;
  sync_code: string;
  display_handle: string;
  voted_claims: Record<string, Verdict>;
  blind_tests: {
    test_id: string;
    real_score_pct: number;
    decoy_score_pct: number;
    lift_pct: number;
    decoy_shift_desc: string;
    created_at: string;
  }[];
  stats: {
    total_votes: number;
    real_accuracy_pct: number | null;
    decoy_accuracy_pct: number | null;
    blind_tests_count: number;
    what_if_count: number;
  };
}

export interface AuthUser {
  email: string;
  display_name: string;
  auth_provider?: string;
}

export interface ChatQuota {
  used: number;
  limit: number;
  remaining: number;
  is_authenticated: boolean;
  login_gate_enabled: boolean;
  requires_login: boolean;
  user: AuthUser | null;
}

export interface ChatStatusResponse {
  quota: ChatQuota;
  llm_configured: boolean;
  model: string;
}

export interface ChatReplyResponse {
  reply: string;
  mode: "open_model" | "local_grounded";
  model: string;
  context_chars?: number;
  context_preview?: string;
  quota: ChatQuota;
}

export interface WhatIfResponse {
  shift: {
    description: string;
    type: string;
    time_delta_minutes: number;
    date_delta_days: number;
    real_dob: string;
    real_time: string;
    real_place: string;
    alt_dob: string;
    alt_time: string;
    alt_place: string;
  };
  flips: {
    key: string;
    label: string;
    before: string;
    after: string;
    changed: boolean;
    impact: string;
  }[];
  lagna_changed: boolean;
  yogas: {
    gained: { name: string; description: string }[];
    lost: { name: string; description: string }[];
    kept: { name: string; description: string }[];
  };
  claims: {
    gained: ClaimCard[];
    lost: ClaimCard[];
    kept_count: number;
  };
  real_chart: {
    summary: Factsheet["summary"];
    d1: Factsheet["d1"];
    d9_navamsa: VargaChart;
  };
  alt_chart: {
    summary: Factsheet["summary"];
    d1: Factsheet["d1"];
    d9_navamsa: VargaChart;
  };
}

export interface BlindTestStartResponse {
  test_id: string;
  session_id: string;
  time_uncertain?: boolean;
  total_cards: number;
  cards: { card_id: string; domain: string; text: string }[];
}

export interface BlindTestResultResponse {
  test_id: string;
  headline: string;
  real_score_pct: number;
  decoy_score_pct: number;
  lift_pct: number;
  real_count: number;
  decoy_count: number;
  decoy_shift_desc: string;
  revealed_cards: {
    card_id: string;
    domain: string;
    text: string;
    verdict: BlindVerdict;
    is_real_chart: boolean;
    rule_id: string;
    rule_title: string;
    rule_source: string;
    triggered_by: string[];
    minute_sensitive: boolean;
  }[];
}

export interface MatchResponse {
  groom: { name: string; summary: Factsheet["summary"]; mangal: Factsheet["dosha"]["mangal"]; d1: Factsheet["d1"] };
  bride: { name: string; summary: Factsheet["summary"]; mangal: Factsheet["dosha"]["mangal"]; d1: Factsheet["d1"] };
  ashtakoota: {
    score: number;
    total: number;
    percentage: number;
    kootas: { name: string; got: number; max: number; detail: string }[];
  };
  porutham: {
    matched: number;
    total: number;
    rows: { name: string; status: string; ok: boolean; detail: string; critical: boolean }[];
  };
  dosha: {
    status: string;
    text: string;
    groom_cancellation: { factors: string[]; level: string };
    bride_cancellation: { factors: string[]; level: string };
  };
  papa_samyam: { status: string; text: string; groom: number; bride: number };
  verdict: string;
}

export interface EvidenceResponse {
  storage_backend: string;
  privacy_notice: string;
  overview: {
    total_sessions: number;
    total_votes: number;
    real_chart_votes: number;
    decoy_chart_votes: number;
    overall_real_accuracy_pct: number | null;
    overall_decoy_accuracy_pct: number | null;
    overall_lift_pct: number | null;
    blind_tests_completed: number;
    what_if_explorations: number;
    match_ratings: number;
  };
  blind_test: {
    completed: number;
    avg_real_accuracy_pct: number | null;
    avg_decoy_accuracy_pct: number | null;
    net_lift_pct: number | null;
    real_beat_decoy_pct: number | null;
  };
  by_domain: {
    domain: string;
    real_accuracy_pct: number | null;
    decoy_accuracy_pct: number | null;
    lift_pct: number | null;
    real_votes: number;
    decoy_votes: number;
    spot_on: number;
    partial: number;
    bullshit: number;
  }[];
  rule_leaderboard: {
    rule_id: string;
    rule_title: string;
    rule_source: string;
    domain: string;
    real_accuracy_pct: number | null;
    decoy_accuracy_pct: number | null;
    real_votes: number;
    decoy_votes: number;
    spot_on: number;
    bullshit: number;
  }[];
  what_if: {
    total_explorations: number;
    lagna_flip_rate_pct: number | null;
    poll_responses: number;
    preferred_real_pct: number | null;
    preferred_alternate_pct: number | null;
    preferred_neither_pct: number | null;
  };
  matchmaking: {
    total_ratings: number;
    by_predicted_verdict: Record<string, { thriving: number; mixed: number; strained: number; ended: number; total: number }>;
  };
}
