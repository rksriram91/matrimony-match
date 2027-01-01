import React, { useState } from "react";
import { Check, CheckCircle2, Download, HeartHandshake, Lock, ShieldAlert, XCircle } from "lucide-react";
import { downloadMatchReport, fetchMatch, submitMatchFeedback } from "../api";
import type { AuthUser, BirthInput, MatchResponse } from "../types";
import { PlaceAutocomplete } from "./PlaceAutocomplete";

interface Props {
  userBirth: BirthInput;
  authUser: AuthUser | null;
  onRequireAuth: (reason: string) => void;
  onFeedbackRecorded: () => void;
}

export const MatchView: React.FC<Props> = ({ userBirth, authUser, onRequireAuth, onFeedbackRecorded }) => {
  const [groom, setGroom] = useState<BirthInput>({
    name: "Arjun",
    gender: "M",
    dob: "1993-11-08",
    time: "14:15",
    place: "Chennai",
  });
  const [bride, setBride] = useState<BirthInput>({
    name: "Priya",
    gender: "F",
    dob: "1995-06-14",
    time: "09:25",
    place: "Madurai",
  });
  const [result, setResult] = useState<MatchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [outcome, setOutcome] = useState<string | null>(null);
  const [downloading, setDownloading] = useState(false);

  const handleDownloadMatch = async () => {
    if (!authUser) {
      onRequireAuth("Create a free account or sign in to download your full Compatibility Report.");
      return;
    }
    setDownloading(true);
    try {
      await downloadMatchReport(groom, bride);
    } catch (err) {
      if (err instanceof Error && err.message === "AUTH_REQUIRED") {
        onRequireAuth("Please sign in again to download your Compatibility Report.");
      }
    } finally {
      setDownloading(false);
    }
  };

  const handleCompute = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setOutcome(null);
    try {
      const res = await fetchMatch(groom, bride);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to compute match.");
    } finally {
      setLoading(false);
    }
  };

  const handleOutcome = async (val: "thriving" | "mixed" | "strained" | "ended" | "just_exploring") => {
    if (!result) return;
    setOutcome(val);
    try {
      await submitMatchFeedback({
        guna_score: result.ashtakoota.score,
        porutham_score: result.porutham.matched,
        dosha_status: result.dosha.status,
        verdict_predicted: result.verdict,
        actual_outcome: val,
      });
      onFeedbackRecorded();
    } catch {
      // ignore
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <span className="text-[11px] font-semibold uppercase tracking-wider text-[#312E81]">
          Transparent Compatibility Lab
        </span>
        <h2 className="text-2xl sm:text-3xl font-medium text-[#171614]">
          10-Porutham &amp; 36-Guna Ashtakoota
        </h2>
        <p className="text-sm text-[#6B655D] mt-0.5 max-w-2xl">
          Computes both Tamil 10-Porutham and North Indian 36-Guna scoring plus effective Mangal Dosha cancellation (Parihara) and Papa Samyam — without fearmongering.
        </p>
      </div>

      <form onSubmit={handleCompute} className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {[
          { label: "Groom / Person A", state: groom, set: setGroom },
          { label: "Bride / Person B", state: bride, set: setBride },
        ].map((person) => (
          <div key={person.label} className="bg-white border border-[#E6DFD3] rounded-2xl p-4 sm:p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-[#171614]">{person.label}</h3>
              <button
                type="button"
                onClick={() => person.set({ ...userBirth, gender: person.state.gender })}
                className="text-[11px] font-semibold text-[#312E81] hover:underline cursor-pointer"
              >
                Use my chart
              </button>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              <input
                type="text"
                value={person.state.name}
                onChange={(e) => person.set({ ...person.state, name: e.target.value })}
                placeholder="Name"
                className="px-3 py-2 border border-[#E2DBD0] rounded-lg text-sm"
              />
              <input
                type="date"
                required
                value={person.state.dob}
                onChange={(e) => person.set({ ...person.state, dob: e.target.value })}
                className="px-3 py-2 border border-[#E2DBD0] rounded-lg text-sm font-mono-num"
              />
              <input
                type="time"
                required
                value={person.state.time}
                onChange={(e) => person.set({ ...person.state, time: e.target.value })}
                className="px-3 py-2 border border-[#E2DBD0] rounded-lg text-sm font-mono-num"
              />
            </div>
            <PlaceAutocomplete
              value={person.state.place}
              compact
              onChange={(label, opt) =>
                person.set({ ...person.state, place: label, lat: opt?.lat, lon: opt?.lon, tz: opt?.tz })
              }
            />
          </div>
        ))}

        <div className="lg:col-span-2 flex items-center justify-between gap-4">
          {error ? <p className="text-sm text-rose-600">{error}</p> : <div />}
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-2.5 rounded-xl bg-[#312E81] hover:bg-[#242164] text-white text-sm font-semibold inline-flex items-center gap-2 shadow-sm cursor-pointer disabled:opacity-60"
          >
            <HeartHandshake className="w-4 h-4" />
            {loading ? "Evaluating..." : "Compute Compatibility"}
          </button>
        </div>
      </form>

      {result && (
        <div className="space-y-5">
          <div className="flex justify-end">
            <button
              type="button"
              onClick={handleDownloadMatch}
              disabled={downloading}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-white border border-[#DFD8CA] hover:border-[#312E81] text-xs font-semibold text-[#171614] cursor-pointer disabled:opacity-60"
            >
              {authUser ? <Download className="w-3.5 h-3.5 text-[#312E81]" /> : <Lock className="w-3.5 h-3.5 text-[#312E81]" />}
              {downloading ? "Preparing Report..." : "Download Compatibility Report"}
            </button>
          </div>
          {/* Headline Scorecards */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4">
              <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">Overall Verdict</div>
              <div className="text-2xl font-bold text-[#312E81] mt-1">{result.verdict}</div>
              <div className="text-xs text-[#78716C]">Classical synthesis</div>
            </div>
            <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4">
              <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">Ashtakoota (Guna)</div>
              <div className="text-2xl font-bold font-mono-num text-[#171614] mt-1">
                {result.ashtakoota.score} <span className="text-sm text-[#8C857B]">/ {result.ashtakoota.total}</span>
              </div>
              <div className="text-xs text-[#78716C]">≥ 18 traditional minimum</div>
            </div>
            <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4">
              <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">Tamil 10-Porutham</div>
              <div className="text-2xl font-bold font-mono-num text-[#171614] mt-1">
                {result.porutham.matched} <span className="text-sm text-[#8C857B]">/ 10</span>
              </div>
              <div className="text-xs text-[#78716C]">Rajju &amp; Vedha weighted highest</div>
            </div>
            <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4">
              <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">Mangal / Papa</div>
              <div className="text-2xl font-bold text-[#171614] mt-1">{result.dosha.status}</div>
              <div className="text-xs text-[#78716C]">Papa Samyam: {result.papa_samyam.status}</div>
            </div>
          </div>

          {/* Dosha & Papa Honesty Box */}
          <div className="bg-white border border-[#E6DFD3] rounded-2xl p-5 grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-1.5">
              <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[#C2410C]">
                <ShieldAlert className="w-4 h-4" /> Effective Mangal Dosha (Post-Cancellation)
              </div>
              <p className="text-sm text-[#3F3B36]">{result.dosha.text}</p>
              {result.dosha.groom_cancellation.factors.length > 0 && (
                <p className="text-xs text-emerald-800 bg-emerald-50 px-2.5 py-1.5 rounded-lg">
                  <strong>{result.groom.name} Parihara:</strong> {result.dosha.groom_cancellation.factors[0]}
                </p>
              )}
              {result.dosha.bride_cancellation.factors.length > 0 && (
                <p className="text-xs text-emerald-800 bg-emerald-50 px-2.5 py-1.5 rounded-lg">
                  <strong>{result.bride.name} Parihara:</strong> {result.dosha.bride_cancellation.factors[0]}
                </p>
              )}
            </div>
            <div className="space-y-1.5">
              <div className="text-xs font-semibold uppercase tracking-wider text-[#57534E]">
                Papa Samyam Balance
              </div>
              <p className="text-sm text-[#3F3B36]">{result.papa_samyam.text}</p>
              <div className="text-xs font-mono-num text-[#78716C]">
                {result.groom.name}: {result.papa_samyam.groom} pts · {result.bride.name}: {result.papa_samyam.bride} pts
              </div>
            </div>
          </div>

          {/* Two-Column Breakdown */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* Ashtakoota Bars */}
            <div className="bg-white border border-[#E6DFD3] rounded-2xl p-5 space-y-3">
              <h3 className="text-base font-semibold text-[#171614]">36-Guna Ashtakoota Breakdown</h3>
              <div className="space-y-2.5">
                {result.ashtakoota.kootas.map((k) => {
                  const pct = (k.got / k.max) * 100;
                  return (
                    <div key={k.name} className="space-y-1">
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-semibold text-[#171614]">{k.name}</span>
                        <span className="font-mono-num text-[#57534E]">
                          {k.got} / {k.max} <span className="text-[#8C857B]">({k.detail})</span>
                        </span>
                      </div>
                      <div className="w-full h-2 bg-[#F2ECE2] rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full ${pct >= 70 ? "bg-emerald-600" : pct >= 40 ? "bg-amber-500" : "bg-rose-500"}`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* 10 Porutham Grid */}
            <div className="bg-white border border-[#E6DFD3] rounded-2xl p-5 space-y-3">
              <h3 className="text-base font-semibold text-[#171614]">Tamil 10-Porutham Matrix</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {result.porutham.rows.map((p) => (
                  <div
                    key={p.name}
                    className={`p-3 rounded-xl border flex items-start justify-between gap-2 ${
                      p.ok ? "bg-emerald-50/50 border-emerald-200/80" : "bg-rose-50/60 border-rose-200/80"
                    }`}
                  >
                    <div>
                      <div className="flex items-center gap-1.5">
                        <span className="text-xs font-semibold text-[#171614]">{p.name}</span>
                        {p.critical && (
                          <span className="text-[9px] font-bold uppercase px-1.5 py-0.2 rounded bg-[#171614] text-white">
                            Key
                          </span>
                        )}
                      </div>
                      <div className="text-[11px] text-[#6B655D] mt-0.5">{p.detail}</div>
                    </div>
                    {p.ok ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                    ) : (
                      <XCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Empirical Match Reality Check */}
          <div className="bg-[#FAF5EB] border border-[#E7DAC3] rounded-2xl p-4 sm:p-5 flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-[#9A3412]">
                Validate Matchmaking Claims
              </div>
              <p className="text-sm text-[#171614] font-medium">
                Testing a real-life couple or past relationship? Log how it actually turned out (anonymously):
              </p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {(
                [
                  { id: "thriving", label: "Thriving" },
                  { id: "mixed", label: "Mixed" },
                  { id: "strained", label: "Strained" },
                  { id: "ended", label: "Ended" },
                  { id: "just_exploring", label: "Just exploring" },
                ] as const
              ).map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => handleOutcome(opt.id)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold border cursor-pointer inline-flex items-center gap-1 ${
                    outcome === opt.id
                      ? "bg-[#171614] text-white border-[#171614]"
                      : "bg-white border-[#DDD2BE] text-[#3F3B36] hover:border-[#171614]"
                  }`}
                >
                  {outcome === opt.id && <Check className="w-3 h-3" />}
                  {opt.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
