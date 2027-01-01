import React, { useMemo, useState } from "react";
import {
  CheckCircle2,
  Clock,
  Copy,
  Download,
  FlaskConical,
  HelpCircle,
  Lock,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  AlertTriangle,
} from "lucide-react";
import { downloadChartReport, submitClaimFeedback, synthesizeChart } from "../api";
import type { AuthUser, BirthInput, ChartResponse, ClaimCard, VargaKey, Verdict } from "../types";
import { VedicChartSVG } from "./VedicChartSVG";

interface Props {
  birth: BirthInput;
  data: ChartResponse;
  authUser: AuthUser | null;
  savedVotes?: Record<string, Verdict>;
  onRequireAuth: (reason: string) => void;
  onStartBlindTest: () => void;
  onVoteRecorded: () => void;
}

const DOMAIN_LABELS: Record<string, string> = {
  all: "All Claims",
  temperament: "Temperament",
  career: "Career",
  marriage: "Relationships",
  settlement: "Roots & Relocation",
  timing: "Timing (Dasha)",
  children: "Family",
};

export const MyChartView: React.FC<Props> = ({
  birth,
  data,
  authUser,
  savedVotes,
  onRequireAuth,
  onStartBlindTest,
  onVoteRecorded,
}) => {
  const { factsheet: fs, claims, varga_summaries, current_antardashas, time_uncertain } = data;
  const [chartStyle, setChartStyle] = useState<"south" | "north">("south");
  const [varga, setVarga] = useState<VargaKey>("d1");
  const [showAllVargas, setShowAllVargas] = useState(false);
  const [downloadingReport, setDownloadingReport] = useState(false);
  const [selectedHouse, setSelectedHouse] = useState<number | null>(1);
  const [domainFilter, setDomainFilter] = useState<string>("all");
  const [localVotes, setLocalVotes] = useState<Record<string, Verdict>>({});
  const votes = useMemo(() => ({ ...(savedVotes || {}), ...localVotes }), [savedVotes, localVotes]);
  const [aiQuestion, setAiQuestion] = useState(
    "Synthesize my whole chart: what are my core strengths, blind spots, career direction, and what does my current Dasha period favor?"
  );
  const [aiLoading, setAiLoading] = useState(false);
  const [aiResult, setAiResult] = useState<{
    mode: "live" | "prompt_only";
    answer?: string;
    message?: string;
    system_prompt: string;
    user_prompt?: string;
  } | null>(null);
  const [copiedPrompt, setCopiedPrompt] = useState(false);

  const activeChart = useMemo(() => {
    const map: Record<VargaKey, { title: string; subtitle: string; lagna: number; planets: typeof fs.d1.planets }> = {
      d1:  { title: "D1 · Rasi",           subtitle: `${fs.summary.lagna} Lagna`, lagna: fs.d1.lagna.rasi,           planets: fs.d1.planets },
      d2:  { title: "D2 · Hora",           subtitle: "Wealth & Earning",          lagna: fs.d2_hora.lagna,           planets: fs.d2_hora.planets },
      d3:  { title: "D3 · Drekkana",       subtitle: "Courage & Siblings",        lagna: fs.d3_drekkana.lagna,       planets: fs.d3_drekkana.planets },
      d4:  { title: "D4 · Chaturthamsa",   subtitle: "Home & Relocation",         lagna: fs.d4_chaturthamsa.lagna,   planets: fs.d4_chaturthamsa.planets },
      d7:  { title: "D7 · Saptamsa",       subtitle: "Children & Legacy",         lagna: fs.d7_saptamsa.lagna,       planets: fs.d7_saptamsa.planets },
      d9:  { title: "D9 · Navamsa",        subtitle: "Marriage & Dharma",         lagna: fs.d9_navamsa.lagna,        planets: fs.d9_navamsa.planets },
      d10: { title: "D10 · Dasamsa",       subtitle: "Career & Status",           lagna: fs.d10_dasamsa.lagna,       planets: fs.d10_dasamsa.planets },
      d12: { title: "D12 · Dwadasamsa",    subtitle: "Parents & Lineage",         lagna: fs.d12_dwadasamsa.lagna,    planets: fs.d12_dwadasamsa.planets },
      d16: { title: "D16 · Shodasamsa",    subtitle: "Comforts & Vehicles",       lagna: fs.d16_shodasamsa.lagna,    planets: fs.d16_shodasamsa.planets },
      d20: { title: "D20 · Vimsamsa",      subtitle: "Spirituality & Practice",   lagna: fs.d20_vimsamsa.lagna,      planets: fs.d20_vimsamsa.planets },
      d24: { title: "D24 · Siddhamsa",     subtitle: "Education & Learning",      lagna: fs.d24_chaturvimsamsa.lagna, planets: fs.d24_chaturvimsamsa.planets },
      d27: { title: "D27 · Bhamsa",        subtitle: "Stamina & Blind Spots",     lagna: fs.d27_saptavimsamsa.lagna, planets: fs.d27_saptavimsamsa.planets },
      d30: { title: "D30 · Trimsamsa",     subtitle: "Resilience & Stress",       lagna: fs.d30_trimsamsa.lagna,     planets: fs.d30_trimsamsa.planets },
      d40: { title: "D40 · Khavedamsa",    subtitle: "Maternal Subtle Karma",     lagna: fs.d40_khavedamsa.lagna,    planets: fs.d40_khavedamsa.planets },
      d45: { title: "D45 · Akshavedamsa",  subtitle: "Paternal Line & Ethics",    lagna: fs.d45_akshavedamsa.lagna,  planets: fs.d45_akshavedamsa.planets },
      d60: { title: "D60 · Shashtiamsa",   subtitle: "Karmic Blueprint",          lagna: fs.d60_shashtiamsa.lagna,   planets: fs.d60_shashtiamsa.planets },
    };
    return map[varga];
  }, [varga, fs]);

  const activeSummary = varga_summaries?.[varga] || null;

  const availableDomains = useMemo(() => {
    const s = new Set<string>(["all"]);
    claims.forEach((c) => s.add(c.domain));
    return Array.from(s);
  }, [claims]);

  const filteredClaims = useMemo(
    () => (domainFilter === "all" ? claims : claims.filter((c) => c.domain === domainFilter)),
    [claims, domainFilter]
  );

  const selectedHouseObj = selectedHouse ? fs.houses[selectedHouse - 1] : null;

  const handleVote = async (claim: ClaimCard, verdict: Verdict) => {
    setLocalVotes((prev) => ({ ...prev, [claim.id]: verdict }));
    try {
      await submitClaimFeedback(claim, verdict, { is_real_chart: true, source_mode: "my_chart" });
      onVoteRecorded();
    } catch {
      // Keep UI optimistic
    }
  };

  const handleSynthesize = async () => {
    setAiLoading(true);
    try {
      const res = await synthesizeChart(birth, aiQuestion);
      setAiResult(res);
    } finally {
      setAiLoading(false);
    }
  };

  const handleDownloadReport = async () => {
    if (!authUser) {
      onRequireAuth("Create a free account or sign in to download your full printable Jadhagam Report.");
      return;
    }
    setDownloadingReport(true);
    try {
      await downloadChartReport(birth);
    } catch (err) {
      if (err instanceof Error && err.message === "AUTH_REQUIRED") {
        onRequireAuth("Please sign in again to download your Jadhagam Report.");
      }
    } finally {
      setDownloadingReport(false);
    }
  };

  const votedCount = Object.keys(votes).length;
  const spotOnCount = Object.values(votes).filter((v) => v === "spot_on").length;
  const bsCount = Object.values(votes).filter((v) => v === "bullshit").length;

  return (
    <div className="space-y-6">
      {/* Blind Test Callout Banner */}
      <div className="bg-gradient-to-r from-[#312E81] via-[#3730A3] to-[#4338CA] text-white rounded-2xl p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-sm">
        <div className="space-y-1">
          <div className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-indigo-200">
            <FlaskConical className="w-3.5 h-3.5" />
            Beat the Barnum Effect
          </div>
          <h2 className="text-xl sm:text-2xl font-medium tracking-tight">
            Before reading too closely — want to test if your real chart beats a random decoy?
          </h2>
          <p className="text-xs sm:text-sm text-indigo-100/90 max-w-2xl">
            Take our 60-second Blind Test: we mix 5 claims from your real chart with 5 from an alternate birth time &amp; city without telling you which is which.
          </p>
        </div>
        <button
          type="button"
          onClick={onStartBlindTest}
          className="shrink-0 px-5 py-2.5 rounded-xl bg-white text-[#312E81] hover:bg-indigo-50 font-semibold text-sm shadow-sm transition cursor-pointer"
        >
          Take Blind Test →
        </button>
      </div>

      {/* Key Astrological Snapshot */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="bg-white border border-[#E6DFD3] rounded-xl p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">Lagna (Ascendant)</div>
          <div className="text-lg font-semibold text-[#171614] mt-0.5">{fs.summary.lagna}</div>
          <div className="text-xs font-mono-num text-[#78716C]">{fs.d1.lagna.degree}</div>
        </div>
        <div className="bg-white border border-[#E6DFD3] rounded-xl p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">Moon · Nakshatra</div>
          <div className="text-lg font-semibold text-[#171614] mt-0.5">{fs.summary.janma_rasi}</div>
          <div className="text-xs text-[#78716C]">
            {fs.summary.nakshatra} · Pada {fs.summary.pada}
          </div>
        </div>
        <div className="bg-white border border-[#E6DFD3] rounded-xl p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">Active Chapter</div>
          <div className="text-lg font-semibold text-[#312E81] mt-0.5">
            {fs.dashas.current_mahadasha?.lord || "—"}
            {fs.dashas.current_antardasha ? ` / ${fs.dashas.current_antardasha.lord}` : ""}
          </div>
          <div className="text-xs font-mono-num text-[#78716C]">
            {fs.dashas.current_mahadasha
              ? `${fs.dashas.current_mahadasha.start.slice(0, 4)}–${fs.dashas.current_mahadasha.end.slice(0, 4)}`
              : "Vimshottari"}
          </div>
        </div>
        <div className="bg-white border border-[#E6DFD3] rounded-xl p-3.5">
          <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">Mangal Dosha</div>
          <div className="text-lg font-semibold text-[#171614] mt-0.5">
            {fs.summary.mangal_dosha_effective
              ? "Effective"
              : fs.summary.mangal_dosha_present
              ? "Cancelled"
              : "None"}
          </div>
          <div className="text-xs text-[#78716C]">
            {fs.dosha.mangal.cancellation.level === "strong"
              ? "Parihara applies"
              : `Papa points: ${fs.summary.papa_total}`}
          </div>
        </div>
        <div className="bg-white border border-[#E6DFD3] rounded-xl p-3.5 col-span-2 lg:col-span-1">
          <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">Your Ratings</div>
          <div className="text-lg font-semibold text-[#171614] mt-0.5 font-mono-num">
            {votedCount}/{claims.length} rated
          </div>
          <div className="text-xs text-[#78716C]">
            {votedCount > 0 ? `${spotOnCount} spot on · ${bsCount} BS` : "Vote on claims below"}
          </div>
        </div>
      </div>

      {/* Main Split: Left Chart & Dasha | Right Testable Claim Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column */}
        <div className="lg:col-span-5 space-y-5">
          <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4 sm:p-5">
            <div className="space-y-2.5 mb-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 bg-[#F5F1E9] p-1 rounded-xl text-xs font-semibold font-mono-num">
                  {(
                    [
                      { k: "d1",  hint: "D1 Rasi · Whole Life" },
                      { k: "d9",  hint: "D9 Navamsa · Marriage & Dharma" },
                      { k: "d10", hint: "D10 Dasamsa · Career & Status" },
                      { k: "d12", hint: "D12 Dwadasamsa · Parents & Lineage" },
                    ] as const
                  ).map((item) => (
                    <button
                      key={item.k}
                      type="button"
                      title={item.hint}
                      onClick={() => setVarga(item.k)}
                      className={`px-2.5 py-1 rounded-lg transition cursor-pointer ${
                        varga === item.k
                          ? "bg-[#312E81] text-white shadow-xs"
                          : "text-[#57534E] hover:bg-white/80 hover:text-[#171614]"
                      }`}
                    >
                      {item.k.toUpperCase()}
                    </button>
                  ))}
                  <button
                    type="button"
                    onClick={() => setShowAllVargas((v) => !v)}
                    className={`px-2.5 py-1 rounded-lg text-[11px] font-sans font-semibold transition cursor-pointer ${
                      showAllVargas
                        ? "bg-white text-[#312E81] shadow-xs"
                        : "text-[#312E81] hover:bg-white/80"
                    }`}
                  >
                    {showAllVargas ? "Hide 16 ▴" : "All 16 (Free) ▾"}
                  </button>
                </div>

                <div className="flex bg-[#F5F1E9] p-1 rounded-lg text-xs font-medium shrink-0">
                  <button
                    type="button"
                    onClick={() => setChartStyle("south")}
                    className={`px-2.5 py-0.5 rounded-md transition cursor-pointer ${
                      chartStyle === "south" ? "bg-white text-[#171614] shadow-xs" : "text-[#6B655D]"
                    }`}
                  >
                    South
                  </button>
                  <button
                    type="button"
                    onClick={() => setChartStyle("north")}
                    className={`px-2.5 py-0.5 rounded-md transition cursor-pointer ${
                      chartStyle === "north" ? "bg-white text-[#171614] shadow-xs" : "text-[#6B655D]"
                    }`}
                  >
                    North
                  </button>
                </div>
              </div>

              {showAllVargas && (
                <div className="grid grid-cols-8 gap-1 bg-[#FAF8F4] border border-[#E8E2D6] p-1.5 rounded-xl text-[11px] font-semibold font-mono-num">
                  {(
                    [
                      { k: "d1",  hint: "D1 Rasi · Whole Life" },
                      { k: "d2",  hint: "D2 Hora · Wealth" },
                      { k: "d3",  hint: "D3 Drekkana · Courage & Siblings" },
                      { k: "d4",  hint: "D4 Chaturthamsa · Home & Settlement" },
                      { k: "d7",  hint: "D7 Saptamsa · Children & Legacy" },
                      { k: "d9",  hint: "D9 Navamsa · Marriage & Dharma" },
                      { k: "d10", hint: "D10 Dasamsa · Career & Status" },
                      { k: "d12", hint: "D12 Dwadasamsa · Parents & Lineage" },
                      { k: "d16", hint: "D16 Shodasamsa · Comforts & Vehicles" },
                      { k: "d20", hint: "D20 Vimsamsa · Spirituality" },
                      { k: "d24", hint: "D24 Siddhamsa · Education & Learning" },
                      { k: "d27", hint: "D27 Bhamsa · Stamina & Strengths" },
                      { k: "d30", hint: "D30 Trimsamsa · Resilience & Stress" },
                      { k: "d40", hint: "D40 Khavedamsa · Maternal Subtle Karma" },
                      { k: "d45", hint: "D45 Akshavedamsa · Paternal Ethics" },
                      { k: "d60", hint: "D60 Shashtiamsa · Fine Karmic Blueprint" },
                    ] as const
                  ).map((item) => (
                    <button
                      key={item.k}
                      type="button"
                      title={item.hint}
                      onClick={() => setVarga(item.k)}
                      className={`py-1 rounded-lg transition cursor-pointer text-center ${
                        varga === item.k
                          ? "bg-[#312E81] text-white shadow-xs"
                          : "text-[#57534E] hover:bg-white hover:text-[#171614]"
                      }`}
                    >
                      {item.k.toUpperCase()}
                    </button>
                  ))}
                </div>
              )}

              {time_uncertain && (
                <div className="px-3 py-2 rounded-xl bg-amber-50 border border-amber-200 text-[11px] text-amber-900 flex items-start gap-2">
                  <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                  <span>
                    <strong>Birth time marked unsure:</strong> Lagna and divisional charts (D9–D60) require exact birth time, so your claims on the right are filtered to <strong>time-stable Moon, Nakshatra &amp; planetary-sign placements only</strong>.
                  </span>
                </div>
              )}
            </div>

            <VedicChartSVG
              title={activeChart.title}
              subtitle={activeChart.subtitle}
              lagnaRasi={activeChart.lagna}
              planets={activeChart.planets}
              style={chartStyle}
              selectedHouse={selectedHouse}
              onSelectHouse={setSelectedHouse}
            />

            <div className="mt-3 flex items-center justify-center gap-4 text-[11px] text-[#78716C]">
              <span className="flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-emerald-700" /> Own / Exalted
              </span>
              <span className="flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-red-700" /> Debilitated
              </span>
              <span>ᴿ Retrograde</span>
            </div>

            {/* Divisional Summary Card: What this division is used for + What it says about you */}
            {activeSummary && (
              <div className="mt-4 pt-4 border-t border-[#EFEAE0] space-y-3">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <span className="text-[10px] font-bold uppercase tracking-wider text-[#312E81]">
                      {activeSummary.name} · {activeSummary.short_focus}
                    </span>
                    <p className="text-xs text-[#57534E] mt-1 leading-relaxed">
                      <strong className="text-[#171614]">Typically used for:</strong> {activeSummary.used_for}
                    </p>
                  </div>
                </div>

                {/* Dedicated Birth-Time Accuracy Required (in Seconds) Card */}
                {activeSummary.precision && (
                  <div
                    className={`rounded-xl p-3.5 border space-y-2 ${
                      activeSummary.precision.tier === "critical"
                        ? "bg-rose-50/70 border-rose-200"
                        : activeSummary.precision.tier === "high"
                        ? "bg-amber-50/80 border-amber-200"
                        : activeSummary.precision.tier === "moderate"
                        ? "bg-indigo-50/60 border-indigo-200"
                        : "bg-emerald-50/60 border-emerald-200"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#171614]">
                        <Clock className="w-3.5 h-3.5" />
                        Birth-Time Accuracy Needed ({activeSummary.code})
                      </span>
                      <span className="font-mono-num text-xs font-bold px-2 py-0.5 rounded-md bg-white border border-black/10 text-[#171614]">
                        ±{activeSummary.precision.decent_accuracy_seconds} sec
                      </span>
                    </div>

                    <p className="text-xs text-[#3F3B36] leading-relaxed">
                      {activeSummary.precision.verdict}
                    </p>

                    <div className="grid grid-cols-3 gap-2 pt-1 text-center">
                      <div className="bg-white/80 rounded-lg p-2 border border-black/5">
                        <div className="text-[10px] text-[#78716C]">Slice Width</div>
                        <div className="font-mono-num text-xs font-bold text-[#171614]">
                          {activeSummary.precision.full_window_seconds}s
                        </div>
                        <div className="text-[9px] text-[#8C857B]">{activeSummary.precision.full_window_human}</div>
                      </div>
                      <div className="bg-white/80 rounded-lg p-2 border border-black/5">
                        <div className="text-[10px] text-[#78716C]">Flips Earlier</div>
                        <div className="font-mono-num text-xs font-bold text-[#C2410C]">
                          -{activeSummary.precision.flip_earlier_seconds}s
                        </div>
                        <div className="text-[9px] text-[#8C857B]">{activeSummary.precision.flip_earlier_human}</div>
                      </div>
                      <div className="bg-white/80 rounded-lg p-2 border border-black/5">
                        <div className="text-[10px] text-[#78716C]">Flips Later</div>
                        <div className="font-mono-num text-xs font-bold text-[#312E81]">
                          +{activeSummary.precision.flip_later_seconds}s
                        </div>
                        <div className="text-[9px] text-[#8C857B]">{activeSummary.precision.flip_later_human}</div>
                      </div>
                    </div>

                    {activeSummary.precision.borderline && (
                      <div className="flex items-center gap-1.5 text-[11px] font-semibold text-rose-800 pt-0.5">
                        <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                        Borderline for your chart: your {activeSummary.code} Lagna sits just {activeSummary.precision.nearest_flip_seconds} seconds from a sign flip!
                      </div>
                    )}
                  </div>
                )}

                <div className="rounded-xl bg-[#FAF8F4] border border-[#E8E2D6] p-3.5 space-y-2.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-[#C2410C]">
                    What {activeSummary.code} says about you
                  </div>
                  <p className="text-sm font-semibold text-[#171614] leading-snug">
                    {activeSummary.headline}
                  </p>
                  <ul className="space-y-1.5 text-xs text-[#3F3B36] list-disc pl-4">
                    {activeSummary.highlights.map((line, i) => (
                      <li key={i} className="leading-relaxed">
                        {line}
                      </li>
                    ))}
                  </ul>

                  {(activeSummary.strong_planets.length > 0 || activeSummary.watch_planets.length > 0) && (
                    <div className="pt-2 border-t border-[#ECE6DA] flex flex-wrap gap-1.5">
                      {activeSummary.strong_planets.map((sp) => (
                        <span
                          key={sp}
                          className="text-[10px] font-mono-num px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200/80"
                        >
                          ★ {sp}
                        </span>
                      ))}
                      {activeSummary.watch_planets.map((wp) => (
                        <span
                          key={wp}
                          className="text-[10px] font-mono-num px-2 py-0.5 rounded-full bg-rose-50 text-rose-800 border border-rose-200/80"
                        >
                          ! {wp}
                        </span>
                      ))}
                    </div>
                  )}

                  {/* Quick empirical feedback for this divisional reading */}
                  <div className="pt-2 border-t border-[#ECE6DA] flex flex-wrap items-center justify-between gap-2">
                    <span className="text-[10px] font-semibold text-[#78716C]">
                      Does this {activeSummary.code} reading ring true?
                    </span>
                    <div className="flex gap-1">
                      {(
                        [
                          { id: "spot_on", label: "Spot on" },
                          { id: "partial", label: "Somewhat" },
                          { id: "bullshit", label: "BS" },
                        ] as const
                      ).map((b) => {
                        const vargaRuleId = `varga-${activeSummary.key}-${activeSummary.lagna_name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;
                        const active = votes[vargaRuleId] === b.id;
                        return (
                          <button
                            key={b.id}
                            type="button"
                            onClick={() =>
                              handleVote(
                                {
                                  id: vargaRuleId,
                                  title: `${activeSummary.name} Reading (${activeSummary.lagna_name})`,
                                  claim: activeSummary.headline,
                                  blind_text: activeSummary.headline,
                                  domain: activeSummary.domain,
                                  domains: [activeSummary.domain],
                                  source: `BPHS · ${activeSummary.name}`,
                                  tradition: "Parashari",
                                  weight: 0.75,
                                  triggered_by: [`${activeSummary.code} Lagna ${activeSummary.lagna_name}`],
                                  minute_sensitive: activeSummary.key !== "d1",
                                  claim_type: "varga",
                                },
                                b.id
                              )
                            }
                            className={`px-2 py-0.5 rounded text-[10px] font-semibold border transition cursor-pointer ${
                              active
                                ? "bg-[#312E81] text-white border-[#312E81]"
                                : "bg-white border-[#DFD8CA] text-[#57534E] hover:border-[#312E81]"
                            }`}
                          >
                            {b.label}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Interactive House Inspector (D1) */}
            {varga === "d1" && selectedHouseObj && (
              <div className="mt-4 pt-4 border-t border-[#EFEAE0]">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-[#312E81]">
                    House {selectedHouseObj.house} · {selectedHouseObj.sign_name}
                  </span>
                  <span className="text-[11px] font-mono-num text-[#8C857B]">{selectedHouseObj.type}</span>
                </div>
                <p className="text-sm font-medium text-[#171614] mt-1">{selectedHouseObj.significations}</p>
                <div className="mt-2 grid grid-cols-2 gap-2 text-xs text-[#57534E]">
                  <div>
                    <span className="text-[#8C857B]">Lord: </span>
                    <strong className="text-[#171614]">{selectedHouseObj.lord}</strong> (in H{selectedHouseObj.lord_house}
                    {selectedHouseObj.lord_dignity ? `, ${selectedHouseObj.lord_dignity}` : ""})
                  </div>
                  <div>
                    <span className="text-[#8C857B]">Planets: </span>
                    <strong className="text-[#171614]">
                      {selectedHouseObj.occupants.length ? selectedHouseObj.occupants.join(", ") : "Empty"}
                    </strong>
                  </div>
                </div>
                {selectedHouseObj.aspected_by.length > 0 && (
                  <div className="mt-1.5 text-xs text-[#57534E]">
                    <span className="text-[#8C857B]">Aspected by: </span>
                    {selectedHouseObj.aspected_by.map((a) => `${a.planet} (${a.aspect})`).join(", ")}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Vimshottari Dasha Timeline */}
          <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4 sm:p-5">
            <div className="flex items-center justify-between mb-3">
              <div>
                <h3 className="text-base font-semibold text-[#171614]">Vimshottari Dasha Timeline</h3>
                <p className="text-xs text-[#78716C]">Check if major past/present life shifts align with period changes</p>
              </div>
              <Clock className="w-4 h-4 text-[#8C857B]" />
            </div>

            <div className="space-y-1.5">
              {fs.dashas.sequence.slice(0, 9).map((d) => {
                const isCur = fs.dashas.current_mahadasha?.lord === d.lord && fs.dashas.current_mahadasha?.start === d.start;
                return (
                  <div
                    key={`${d.lord}-${d.start}`}
                    className={`flex items-center justify-between px-3 py-2 rounded-lg text-xs border ${
                      isCur
                        ? "bg-indigo-50/80 border-indigo-300 text-indigo-950 font-semibold"
                        : "bg-[#FAF8F4] border-transparent text-[#57534E]"
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <span className={`w-2 h-2 rounded-full ${isCur ? "bg-indigo-600" : "bg-[#C7BFB3]"}`} />
                      <span>{d.lord} Mahadasha</span>
                      {isCur && (
                        <span className="text-[10px] uppercase tracking-wider px-1.5 py-0.5 rounded bg-indigo-600 text-white">
                          Now
                        </span>
                      )}
                    </div>
                    <span className="font-mono-num text-[11px]">
                      {d.start.slice(0, 4)} – {d.end.slice(0, 4)}
                    </span>
                  </div>
                );
              })}
            </div>

            {current_antardashas.length > 0 && (
              <div className="mt-4 pt-3 border-t border-[#EFEAE0]">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#8C857B] mb-2">
                  Sub-periods in current {fs.dashas.current_mahadasha?.lord} Mahadasha
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {current_antardashas.map((ad) => (
                    <span
                      key={`${ad.lord}-${ad.start}`}
                      className={`text-[11px] px-2 py-1 rounded-md font-mono-num border ${
                        ad.is_current
                          ? "bg-[#312E81] text-white border-[#312E81] font-semibold"
                          : "bg-[#FAF8F4] text-[#57534E] border-[#E8E2D6]"
                      }`}
                    >
                      {ad.lord} ({ad.start.slice(0, 7)})
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Testable Claim Cards */}
        <div className="lg:col-span-7 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-2xl font-medium text-[#171614]">Chart Claims — Rate Each One</h2>
              <p className="text-xs text-[#78716C]">
                Every card below comes from deterministic Swiss Ephemeris positions + classical rules. Your anonymous votes feed the Evidence Lab.
              </p>
            </div>
            <button
              type="button"
              onClick={handleDownloadReport}
              disabled={downloadingReport}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-[#DFD8CA] hover:border-[#312E81] text-xs font-semibold text-[#171614] shadow-2xs transition cursor-pointer disabled:opacity-60"
            >
              {authUser ? <Download className="w-3.5 h-3.5 text-[#312E81]" /> : <Lock className="w-3.5 h-3.5 text-[#312E81]" />}
              {downloadingReport ? "Preparing..." : "Download Full Report"}
            </button>
          </div>

          {/* Domain Pills */}
          <div className="flex flex-wrap gap-1.5">
            {availableDomains.map((dom) => (
              <button
                key={dom}
                type="button"
                onClick={() => setDomainFilter(dom)}
                className={`px-3 py-1.5 rounded-full text-xs font-semibold transition cursor-pointer ${
                  domainFilter === dom
                    ? "bg-[#171614] text-white"
                    : "bg-white border border-[#E6DFD3] text-[#57534E] hover:border-[#171614]"
                }`}
              >
                {DOMAIN_LABELS[dom] || dom}
              </button>
            ))}
          </div>

          {/* Claims List */}
          <div className="space-y-3">
            {filteredClaims.map((claim) => {
              const chosen = votes[claim.id];
              return (
                <article
                  key={claim.id}
                  className="bg-white border border-[#E6DFD3] rounded-2xl p-4 sm:p-5 transition hover:border-[#D5CCB9]"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-[11px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-800">
                        {DOMAIN_LABELS[claim.domain] || claim.domain}
                      </span>
                      {claim.minute_sensitive && (
                        <span
                          title="Depends on Lagna/houses/divisionals — a 15–60 min birth time error can change this claim"
                          className="inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded-full bg-amber-50 text-amber-800"
                        >
                          <AlertTriangle className="w-3 h-3" /> Time-sensitive
                        </span>
                      )}
                    </div>
                    <span className="text-[11px] font-mono-num text-[#8C857B]">{claim.source}</span>
                  </div>

                  <h3 className="text-base font-semibold text-[#171614]">{claim.title}</h3>
                  <p className="text-sm text-[#3F3B36] mt-1 leading-relaxed">{claim.claim}</p>

                  {claim.triggered_by.length > 0 && (
                    <div className="mt-2.5 flex flex-wrap gap-1.5">
                      {claim.triggered_by.map((t, i) => (
                        <span
                          key={i}
                          className="text-[11px] font-mono-num px-2 py-0.5 rounded bg-[#FAF8F4] border border-[#ECE6DA] text-[#6B655D]"
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  )}

                  {/* Inline Verdict Survey Bar */}
                  <div className="mt-4 pt-3 border-t border-[#F2ECE2] flex flex-wrap items-center justify-between gap-2">
                    <span className="text-[11px] font-semibold text-[#78716C]">
                      {chosen ? "Logged to Evidence Lab:" : "Does this actually fit your life?"}
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {(
                        [
                          { id: "spot_on", label: "Spot on", icon: ThumbsUp, active: "bg-emerald-600 text-white border-emerald-600", idle: "hover:bg-emerald-50 hover:text-emerald-800 hover:border-emerald-300" },
                          { id: "partial", label: "Somewhat", icon: CheckCircle2, active: "bg-amber-500 text-white border-amber-500", idle: "hover:bg-amber-50 hover:text-amber-800 hover:border-amber-300" },
                          { id: "bullshit", label: "Bullshit", icon: ThumbsDown, active: "bg-rose-600 text-white border-rose-600", idle: "hover:bg-rose-50 hover:text-rose-800 hover:border-rose-300" },
                          { id: "too_early", label: "Too early / N/A", icon: HelpCircle, active: "bg-slate-700 text-white border-slate-700", idle: "hover:bg-slate-100" },
                        ] as const
                      ).map((btn) => {
                        const Icon = btn.icon;
                        const isSelected = chosen === btn.id;
                        return (
                          <button
                            key={btn.id}
                            type="button"
                            onClick={() => handleVote(claim, btn.id)}
                            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold border transition cursor-pointer ${
                              isSelected ? btn.active : `bg-white border-[#E6DFD3] text-[#57534E] ${btn.idle}`
                            }`}
                          >
                            <Icon className="w-3.5 h-3.5" />
                            {btn.label}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                </article>
              );
            })}
          </div>

          {/* Grounded AI Synthesis Panel (VISION.md) */}
          <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4 sm:p-5">
            <div className="flex items-center gap-2 mb-1">
              <Sparkles className="w-4 h-4 text-[#312E81]" />
              <h3 className="text-base font-semibold text-[#171614]">Whole-Chart AI Synthesis</h3>
            </div>
            <p className="text-xs text-[#78716C] mb-3">
              Engine computes, LLM reconciles. Ask a question to weigh conflicting placements &amp; timing together.
            </p>
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                type="text"
                value={aiQuestion}
                onChange={(e) => setAiQuestion(e.target.value)}
                className="flex-1 px-3 py-2 rounded-lg border border-[#E2DBD0] text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/25"
              />
              <button
                type="button"
                onClick={handleSynthesize}
                disabled={aiLoading}
                className="px-4 py-2 rounded-lg bg-[#171614] hover:bg-[#2F2D2A] text-white text-xs font-semibold transition cursor-pointer disabled:opacity-60"
              >
                {aiLoading ? "Building..." : "Synthesize"}
              </button>
            </div>

            {aiResult && (
              <div className="mt-4 p-4 rounded-xl bg-[#FAF8F4] border border-[#E6DFD3] text-sm">
                {aiResult.mode === "live" && aiResult.answer ? (
                  <div className="whitespace-pre-wrap leading-relaxed text-[#171614]">{aiResult.answer}</div>
                ) : (
                  <div className="space-y-3">
                    <p className="text-xs text-[#57534E]">{aiResult.message}</p>
                    <button
                      type="button"
                      onClick={() => {
                        const full = `SYSTEM:\n${aiResult.system_prompt}\n\nUSER:\n${aiResult.user_prompt || ""}`;
                        navigator.clipboard?.writeText(full);
                        setCopiedPrompt(true);
                        setTimeout(() => setCopiedPrompt(false), 2000);
                      }}
                      className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-700 text-white text-xs font-semibold cursor-pointer"
                    >
                      <Copy className="w-3.5 h-3.5" />
                      {copiedPrompt ? "Copied grounded prompt!" : "Copy Grounded Fact-Sheet Prompt"}
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
