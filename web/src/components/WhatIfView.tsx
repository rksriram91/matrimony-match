import React, { useEffect, useState } from "react";
import {
  ArrowRight,
  Clock,
  Globe2,
  RotateCcw,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  Check,
  Calendar,
} from "lucide-react";
import { fetchWhatIf, submitClaimFeedback, submitWhatIfFeedback } from "../api";
import type { BirthInput, ClaimCard, PlaceOption, Verdict, WhatIfResponse } from "../types";
import { PlaceAutocomplete } from "./PlaceAutocomplete";
import { VedicChartSVG } from "./VedicChartSVG";

interface Props {
  birth: BirthInput;
  onVoteRecorded: () => void;
}

const QUICK_CITIES = [
  { name: "London", label: "London, UK" },
  { name: "New York", label: "New York, USA" },
  { name: "San Francisco", label: "San Francisco, USA" },
  { name: "Tokyo", label: "Tokyo, Japan" },
  { name: "Sydney", label: "Sydney, Australia" },
  { name: "Dubai", label: "Dubai, UAE" },
  { name: "Chennai", label: "Chennai, India" },
];

function formatMinutes(m: number): string {
  if (m === 0) return "0m (Original)";
  const sign = m > 0 ? "+" : "-";
  const abs = Math.abs(m);
  const h = Math.floor(abs / 60);
  const r = abs % 60;
  if (h && r) return `${sign}${h}h ${r}m`;
  return h ? `${sign}${h}h` : `${sign}${r}m`;
}

export const WhatIfView: React.FC<Props> = ({ birth, onVoteRecorded }) => {
  const [timeDelta, setTimeDelta] = useState<number>(120);
  const [dateDelta, setDateDelta] = useState<number>(0);
  const [altPlace, setAltPlace] = useState<string>("");
  const [altCoords, setAltCoords] = useState<{ lat?: number; lon?: number; tz?: number }>({});
  const [diff, setDiff] = useState<WhatIfResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [pollChoice, setPollChoice] = useState<"real" | "alternate" | "neither" | null>(null);
  const [altVotes, setAltVotes] = useState<Record<string, Verdict>>({});

  useEffect(() => {
    let active = true;
    const timer = setTimeout(() => {
      setLoading(true);
      setPollChoice(null);
      fetchWhatIf(birth, {
        time_delta_minutes: timeDelta,
        date_delta_days: dateDelta,
        alt_place: altPlace || undefined,
        alt_lat: altCoords.lat,
        alt_lon: altCoords.lon,
        alt_tz: altCoords.tz,
      })
        .then((res) => {
          if (active) setDiff(res);
        })
        .catch(() => {})
        .finally(() => {
          if (active) setLoading(false);
        });
    }, 180);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [birth, timeDelta, dateDelta, altPlace, altCoords.lat, altCoords.lon, altCoords.tz]);

  const handlePoll = async (choice: "real" | "alternate" | "neither") => {
    if (!diff) return;
    setPollChoice(choice);
    try {
      await submitWhatIfFeedback({
        shift_type: diff.shift.type,
        time_delta_mins: diff.shift.time_delta_minutes,
        date_delta_days: diff.shift.date_delta_days,
        place_from: diff.shift.real_place,
        place_to: diff.shift.alt_place,
        lagna_changed: diff.lagna_changed,
        yogas_changed: diff.yogas.gained.length + diff.yogas.lost.length,
        claims_changed: diff.claims.gained.length + diff.claims.lost.length,
        preferred_alternate: choice,
      });
      onVoteRecorded();
    } catch {
      // keep optimistic
    }
  };

  const handleAltClaimVote = async (claim: ClaimCard, verdict: Verdict) => {
    setAltVotes((prev) => ({ ...prev, [claim.id]: verdict }));
    try {
      await submitClaimFeedback(claim, verdict, {
        is_real_chart: false,
        source_mode: "what_if",
      });
      onVoteRecorded();
    } catch {
      // ignore
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <span className="text-[11px] font-semibold uppercase tracking-wider text-[#C2410C]">
            Counterfactual Simulator
          </span>
          <h2 className="text-2xl sm:text-3xl font-medium text-[#171614]">
            What if you were born at a different time or place?
          </h2>
          <p className="text-sm text-[#6B655D] mt-0.5 max-w-2xl">
            Scrub your birth time, shift the date, or drop yourself in another city. See how drastically astrology says your life would change — and test whether the alternate version sounds more or less like you.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setTimeDelta(0);
            setDateDelta(0);
            setAltPlace("");
            setAltCoords({});
          }}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-[#E2DBD0] bg-white text-xs font-semibold text-[#57534E] hover:text-[#171614] cursor-pointer"
        >
          <RotateCcw className="w-3.5 h-3.5" /> Reset shift
        </button>
      </div>

      {/* Controls Card */}
      <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4 sm:p-5 grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Time Scrubber */}
        <div className="space-y-2.5">
          <div className="flex items-center justify-between">
            <label className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[#57534E]">
              <Clock className="w-3.5 h-3.5 text-[#312E81]" /> Shift Birth Time
            </label>
            <span className="text-xs font-mono-num font-semibold text-[#312E81]">
              {formatMinutes(timeDelta)}
            </span>
          </div>
          <input
            type="range"
            min={-720}
            max={720}
            step={15}
            value={timeDelta}
            onChange={(e) => setTimeDelta(Number(e.target.value))}
            className="w-full lab-slider"
          />
          <div className="flex flex-wrap gap-1.5">
            {[-240, -60, -15, 0, 15, 45, 120, 360].map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setTimeDelta(m)}
                className={`px-2 py-1 rounded-md text-[11px] font-mono-num font-medium transition cursor-pointer ${
                  timeDelta === m
                    ? "bg-[#312E81] text-white"
                    : "bg-[#F5F1E9] text-[#57534E] hover:bg-indigo-50"
                }`}
              >
                {m === 0 ? "0" : m > 0 ? `+${m >= 60 ? `${m / 60}h` : `${m}m`}` : `${m <= -60 ? `${m / 60}h` : `${m}m`}`}
              </button>
            ))}
          </div>
        </div>

        {/* Place Switcher */}
        <div className="space-y-2.5">
          <label className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[#57534E]">
            <Globe2 className="w-3.5 h-3.5 text-[#C2410C]" /> Shift Birthplace
          </label>
          <PlaceAutocomplete
            value={altPlace}
            placeholder={`Currently: ${birth.place || "Original"} — pick another city`}
            compact
            onChange={(label, opt?: PlaceOption) => {
              setAltPlace(label);
              setAltCoords(opt ? { lat: opt.lat, lon: opt.lon, tz: opt.tz } : {});
            }}
          />
          <div className="flex flex-wrap gap-1.5">
            {QUICK_CITIES.map((c) => (
              <button
                key={c.name}
                type="button"
                onClick={() => {
                  setAltPlace(c.name);
                  setAltCoords({});
                }}
                className={`px-2 py-1 rounded-md text-[11px] font-medium transition cursor-pointer ${
                  altPlace.toLowerCase() === c.name.toLowerCase()
                    ? "bg-[#C2410C] text-white"
                    : "bg-[#F5F1E9] text-[#57534E] hover:bg-orange-50"
                }`}
              >
                {c.name}
              </button>
            ))}
          </div>
        </div>

        {/* Date Shifter */}
        <div className="space-y-2.5">
          <div className="flex items-center justify-between">
            <label className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[#57534E]">
              <Calendar className="w-3.5 h-3.5 text-emerald-700" /> Shift Birth Date
            </label>
            <span className="text-xs font-mono-num font-semibold text-emerald-800">
              {dateDelta === 0 ? "Same day" : `${dateDelta > 0 ? "+" : ""}${dateDelta} days`}
            </span>
          </div>
          <div className="flex flex-wrap gap-1.5 pt-1">
            {[
              { d: -365, l: "-1 yr" },
              { d: -30, l: "-1 mo" },
              { d: -7, l: "-1 wk" },
              { d: -1, l: "-1d" },
              { d: 0, l: "Same" },
              { d: 1, l: "+1d" },
              { d: 7, l: "+1 wk" },
              { d: 30, l: "+1 mo" },
              { d: 365, l: "+1 yr" },
            ].map((item) => (
              <button
                key={item.d}
                type="button"
                onClick={() => setDateDelta(item.d)}
                className={`px-2.5 py-1.5 rounded-md text-[11px] font-mono-num font-medium transition cursor-pointer ${
                  dateDelta === item.d
                    ? "bg-emerald-700 text-white"
                    : "bg-[#F5F1E9] text-[#57534E] hover:bg-emerald-50"
                }`}
              >
                {item.l}
              </button>
            ))}
          </div>
          {diff && (
            <p className="text-[11px] font-mono-num text-[#78716C] pt-1">
              Alternate: {diff.shift.alt_dob} at {diff.shift.alt_time} · {diff.shift.alt_place}
            </p>
          )}
        </div>
      </div>

      {/* Results Area */}
      {diff && (
        <div className={`space-y-6 transition-opacity ${loading ? "opacity-60" : "opacity-100"}`}>
          {/* Counterfactual Poll Banner */}
          <div className="bg-[#FAF5EB] border border-[#E7DAC3] rounded-2xl p-4 sm:p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-[#9A3412]">
                Empirical Check · {diff.shift.description}
              </div>
              <p className="text-sm font-semibold text-[#171614] mt-0.5">
                Looking at the alternate predictions below — does this alternate life actually sound MORE like you?
              </p>
            </div>
            <div className="flex flex-wrap gap-2 shrink-0">
              {(
                [
                  { id: "real", label: "My Real Chart fits better" },
                  { id: "alternate", label: "Alternate fits better!" },
                  { id: "neither", label: "Neither fits" },
                ] as const
              ).map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => handlePoll(opt.id)}
                  className={`px-3.5 py-2 rounded-xl text-xs font-semibold border transition cursor-pointer inline-flex items-center gap-1.5 ${
                    pollChoice === opt.id
                      ? "bg-[#171614] text-white border-[#171614]"
                      : "bg-white text-[#171614] border-[#DDD2BE] hover:border-[#171614]"
                  }`}
                >
                  {pollChoice === opt.id && <Check className="w-3.5 h-3.5" />}
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {/* What Flipped Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {diff.flips.map((f) => (
              <div
                key={f.key}
                className={`rounded-xl p-4 border ${
                  f.changed
                    ? "bg-white border-orange-300 shadow-xs"
                    : "bg-[#FAF8F4] border-[#E8E2D6] opacity-75"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-[#78716C]">
                    {f.label}
                  </span>
                  <span
                    className={`text-[10px] font-semibold uppercase px-2 py-0.5 rounded-full ${
                      f.changed ? "bg-orange-100 text-orange-800" : "bg-[#EFEAE0] text-[#78716C]"
                    }`}
                  >
                    {f.changed ? "Flipped" : "Unchanged"}
                  </span>
                </div>
                <div className="mt-2 flex items-center gap-2 text-sm font-semibold">
                  <span className="text-[#57534E]">{f.before}</span>
                  <ArrowRight className="w-3.5 h-3.5 text-[#9C9489] shrink-0" />
                  <span className={f.changed ? "text-[#C2410C]" : "text-[#171614]"}>{f.after}</span>
                </div>
                <p className="text-[11px] text-[#78716C] mt-1.5 leading-snug">{f.impact}</p>
              </div>
            ))}
          </div>

          {/* Side-by-Side Visual Charts + Yogas Diff */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-7 bg-white border border-[#E6DFD3] rounded-2xl p-4 sm:p-5">
              <h3 className="text-base font-semibold text-[#171614] mb-4">Side-by-Side Rasi (D1) Comparison</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <div className="text-center text-xs font-semibold text-[#57534E] mb-2">
                    Real Birth ({diff.shift.real_time} · {diff.shift.real_place.split(",")[0]})
                  </div>
                  <VedicChartSVG
                    title="Real D1"
                    subtitle={diff.real_chart.summary.lagna}
                    lagnaRasi={diff.real_chart.d1.lagna.rasi}
                    planets={diff.real_chart.d1.planets}
                    compact
                  />
                </div>
                <div>
                  <div className="text-center text-xs font-semibold text-[#C2410C] mb-2">
                    Alternate ({diff.shift.alt_time} · {diff.shift.alt_place.split(",")[0]})
                  </div>
                  <VedicChartSVG
                    title="Alternate D1"
                    subtitle={diff.alt_chart.summary.lagna}
                    lagnaRasi={diff.alt_chart.d1.lagna.rasi}
                    planets={diff.alt_chart.d1.planets}
                    compact
                  />
                </div>
              </div>
            </div>

            <div className="lg:col-span-5 bg-white border border-[#E6DFD3] rounded-2xl p-4 sm:p-5 space-y-4">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-[#312E81]" />
                <h3 className="text-base font-semibold text-[#171614]">Yogas Gained vs. Lost</h3>
              </div>

              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wider text-emerald-700 mb-1.5">
                  Gained in Alternate Life ({diff.yogas.gained.length})
                </div>
                {diff.yogas.gained.length === 0 ? (
                  <p className="text-xs text-[#8C857B]">No new yogas gained with this shift.</p>
                ) : (
                  <ul className="space-y-1.5">
                    {diff.yogas.gained.map((y) => (
                      <li key={y.name} className="text-xs bg-emerald-50 border border-emerald-200 rounded-lg p-2.5">
                        <strong className="text-emerald-900">{y.name}:</strong>{" "}
                        <span className="text-emerald-800">{y.description}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wider text-rose-700 mb-1.5">
                  Lost from Your Real Chart ({diff.yogas.lost.length})
                </div>
                {diff.yogas.lost.length === 0 ? (
                  <p className="text-xs text-[#8C857B]">All your original yogas survived this shift.</p>
                ) : (
                  <ul className="space-y-1.5">
                    {diff.yogas.lost.map((y) => (
                      <li key={y.name} className="text-xs bg-rose-50 border border-rose-200 rounded-lg p-2.5">
                        <strong className="text-rose-900">{y.name}:</strong>{" "}
                        <span className="text-rose-800">{y.description}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </div>

          {/* Alternate Claims Diff — Rate them to build control data! */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4 sm:p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-semibold text-[#171614]">
                  New Predictions in Alternate Life ({diff.claims.gained.length})
                </h3>
                <span className="text-[11px] text-[#78716C]">Rate to test false-positive rate</span>
              </div>
              {diff.claims.gained.length === 0 ? (
                <p className="text-sm text-[#8C857B]">Try shifting time by +2h or choosing a different city to see predictions change.</p>
              ) : (
                diff.claims.gained.slice(0, 8).map((c) => {
                  const v = altVotes[c.id];
                  return (
                    <div key={c.id} className="p-3.5 rounded-xl bg-[#FAF8F4] border border-[#E8E2D6] space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-[#171614]">{c.title}</span>
                        <span className="text-[10px] font-mono-num text-[#8C857B]">{c.domain}</span>
                      </div>
                      <p className="text-xs text-[#44403C] leading-relaxed">{c.claim}</p>
                      <div className="flex items-center justify-between pt-1">
                        <span className="text-[10px] text-[#8C857B]">Actually sounds like you?</span>
                        <div className="flex gap-1.5">
                          <button
                            type="button"
                            onClick={() => handleAltClaimVote(c, "spot_on")}
                            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold border cursor-pointer ${
                              v === "spot_on"
                                ? "bg-emerald-600 text-white border-emerald-600"
                                : "bg-white border-[#DDD4C5] text-[#57534E]"
                            }`}
                          >
                            <ThumbsUp className="w-3 h-3" /> Yes
                          </button>
                          <button
                            type="button"
                            onClick={() => handleAltClaimVote(c, "bullshit")}
                            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-semibold border cursor-pointer ${
                              v === "bullshit"
                                ? "bg-rose-600 text-white border-rose-600"
                                : "bg-white border-[#DDD4C5] text-[#57534E]"
                            }`}
                          >
                            <ThumbsDown className="w-3 h-3" /> Nope
                          </button>
                        </div>
                      </div>
                    </div>
                  );
                })
              )}
            </div>

            <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4 sm:p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-semibold text-[#171614]">
                  Claims That Disappeared ({diff.claims.lost.length})
                </h3>
                <span className="text-[11px] font-mono-num text-[#8C857B]">
                  {diff.claims.kept_count} unchanged
                </span>
              </div>
              {diff.claims.lost.length === 0 ? (
                <p className="text-sm text-[#8C857B]">No original claims disappeared under this shift.</p>
              ) : (
                diff.claims.lost.slice(0, 8).map((c) => (
                  <div key={c.id} className="p-3.5 rounded-xl bg-rose-50/40 border border-rose-100 space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-rose-950 line-through decoration-rose-400">
                        {c.title}
                      </span>
                      <span className="text-[10px] font-mono-num text-rose-700">{c.domain}</span>
                    </div>
                    <p className="text-xs text-[#57534E] leading-relaxed">{c.claim}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
