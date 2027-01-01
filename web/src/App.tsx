import React, { useCallback, useEffect, useState } from "react";
import {
  BarChart3,
  Compass,
  FlaskConical,
  HeartHandshake,
  KeyRound,
  Shuffle,
} from "lucide-react";
import {
  createFreshSessionId,
  fetchChart,
  fetchEvidence,
  fetchSessionHistory,
  restoreSessionByCode,
  setSessionId,
  updateSessionHandle,
} from "./api";
import { BirthBar } from "./components/BirthBar";
import { BlindTestView } from "./components/BlindTestView";
import { EvidenceView } from "./components/EvidenceView";
import { HoroscopeChatbot } from "./components/HoroscopeChatbot";
import { MatchView } from "./components/MatchView";
import { MyChartView } from "./components/MyChartView";
import { SessionDrawer } from "./components/SessionDrawer";
import { WhatIfView } from "./components/WhatIfView";
import type {
  BirthInput,
  ChartResponse,
  EvidenceResponse,
  SavedProfile,
  SessionHistoryResponse,
} from "./types";

type TabId = "chart" | "whatif" | "blind" | "match" | "evidence";

const DEFAULT_BIRTH: BirthInput = {
  name: "Priya",
  gender: "F",
  dob: "1995-06-14",
  time: "09:25",
  place: "Madurai",
};

function loadSavedBirth(): BirthInput {
  try {
    const raw = localStorage.getItem("jadhagam_lab_birth");
    if (raw) return { ...DEFAULT_BIRTH, ...JSON.parse(raw) };
  } catch {
    // ignore
  }
  return DEFAULT_BIRTH;
}

function loadSavedProfiles(): SavedProfile[] {
  try {
    const raw = localStorage.getItem("jadhagam_lab_profiles");
    if (raw) return JSON.parse(raw);
  } catch {
    // ignore
  }
  return [];
}

const TABS: { id: TabId; label: string; shortLabel: string; icon: React.FC<{ className?: string }> }[] = [
  { id: "chart", label: "My Chart", shortLabel: "Chart", icon: Compass },
  { id: "whatif", label: "What If?", shortLabel: "What If", icon: Shuffle },
  { id: "blind", label: "Blind Test", shortLabel: "Blind Test", icon: FlaskConical },
  { id: "match", label: "Matchmaking", shortLabel: "Match", icon: HeartHandshake },
  { id: "evidence", label: "Evidence Lab", shortLabel: "Evidence", icon: BarChart3 },
];

export default function App() {
  const [tab, setTab] = useState<TabId>("chart");
  const [birth, setBirth] = useState<BirthInput>(loadSavedBirth);
  const [chartData, setChartData] = useState<ChartResponse | null>(null);
  const [chartLoading, setChartLoading] = useState(false);
  const [chartError, setChartError] = useState<string | null>(null);
  const [evidence, setEvidence] = useState<EvidenceResponse | null>(null);
  const [evidenceLoading, setEvidenceLoading] = useState(false);
  const [session, setSession] = useState<SessionHistoryResponse | null>(null);
  const [sessionDrawerOpen, setSessionDrawerOpen] = useState(false);
  const [savedProfiles, setSavedProfiles] = useState<SavedProfile[]>(loadSavedProfiles);
  const [restoredBanner, setRestoredBanner] = useState<string | null>(null);

  const refreshSession = useCallback(async (sid?: string) => {
    try {
      const res = await fetchSessionHistory(sid);
      setSession(res);
    } catch {
      // ignore
    }
  }, []);

  const refreshEvidence = useCallback(async () => {
    setEvidenceLoading(true);
    try {
      const res = await fetchEvidence();
      setEvidence(res);
    } catch {
      // ignore
    } finally {
      setEvidenceLoading(false);
    }
  }, []);

  const computeChart = useCallback(
    async (input: BirthInput) => {
      setChartLoading(true);
      setChartError(null);
      try {
        localStorage.setItem("jadhagam_lab_birth", JSON.stringify(input));
        const res = await fetchChart(input);
        setChartData(res);
        refreshSession(res.session_id);
      } catch (e) {
        setChartError(e instanceof Error ? e.message : "Failed to compute chart.");
      } finally {
        setChartLoading(false);
      }
    },
    [refreshSession]
  );

  // Initial load: support ?mode=blind direct entry link + ?session=JLAB-XXXX-XXXX restore link
  useEffect(() => {
    const init = async () => {
      const params = new URLSearchParams(window.location.search);
      const mode = params.get("mode") || params.get("tab");
      if (mode === "blind" || mode === "whatif" || mode === "match" || mode === "evidence" || mode === "chart") {
        setTab(mode);
      }
      const code = params.get("session");
      if (code) {
        try {
          const restored = await restoreSessionByCode(code);
          setSessionId(restored.session_id);
          setSession(restored);
          setRestoredBanner(`Restored session ${restored.sync_code}`);
          setTimeout(() => setRestoredBanner(null), 4000);
          window.history.replaceState({}, "", window.location.pathname);
        } catch {
          // ignore invalid link
        }
      }
      await Promise.all([computeChart(birth), refreshEvidence()]);
    };
    init();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleVoteOrTestUpdate = useCallback(() => {
    refreshEvidence();
    refreshSession();
  }, [refreshEvidence, refreshSession]);

  const handleTabChange = (next: TabId) => {
    setTab(next);
    if (next === "evidence") {
      refreshEvidence();
    }
  };

  const handleSaveCurrentProfile = () => {
    const label = `${birth.name?.trim() || "Chart"} (${birth.place.split(",")[0]})`;
    const next: SavedProfile[] = [
      {
        id: `${Date.now()}`,
        label,
        birth: { ...birth },
        savedAt: new Date().toISOString(),
      },
      ...savedProfiles.filter(
        (p) => !(p.birth.dob === birth.dob && p.birth.time === birth.time && p.birth.place === birth.place)
      ),
    ].slice(0, 15);
    setSavedProfiles(next);
    localStorage.setItem("jadhagam_lab_profiles", JSON.stringify(next));
  };

  const handleDeleteProfile = (id: string) => {
    const next = savedProfiles.filter((p) => p.id !== id);
    setSavedProfiles(next);
    localStorage.setItem("jadhagam_lab_profiles", JSON.stringify(next));
  };

  const handleUpdateHandle = async (handle: string) => {
    await updateSessionHandle(handle);
    await refreshSession();
  };

  const handleRestoreCode = async (code: string) => {
    const restored = await restoreSessionByCode(code);
    setSessionId(restored.session_id);
    setSession(restored);
    await computeChart(birth);
  };

  const handleStartFreshSession = async () => {
    const freshId = createFreshSessionId();
    await refreshSession(freshId);
    await computeChart(birth);
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#FAF8F4] pb-20 md:pb-10">
      {/* Top Navigation */}
      <header className="sticky top-0 z-30 bg-[#FAF8F4]/90 backdrop-blur-md border-b border-[#E8E2D6]">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 shrink-0">
            <div className="w-8 h-8 rounded-xl bg-[#312E81] text-white flex items-center justify-center font-editorial text-lg font-semibold shadow-xs">
              J
            </div>
            <div>
              <div className="font-editorial text-xl font-semibold leading-none text-[#171614]">
                Jadhagam Lab
              </div>
              <div className="text-[10px] font-mono-num uppercase tracking-widest text-[#8C857B]">
                Testable Vedic Astrology
              </div>
            </div>
          </div>

          <nav className="hidden md:flex items-center gap-1 bg-white border border-[#E6DFD3] rounded-xl p-1">
            {TABS.map((t) => {
              const Icon = t.icon;
              const active = tab === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => handleTabChange(t.id)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                    active
                      ? "bg-[#312E81] text-white shadow-xs"
                      : "text-[#57534E] hover:text-[#171614] hover:bg-[#FAF8F4]"
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  {t.label}
                  {t.id === "evidence" && evidence && evidence.overview.total_votes > 0 && (
                    <span
                      className={`text-[10px] font-mono-num px-1.5 py-0.2 rounded-full ${
                        active ? "bg-indigo-400/40 text-white" : "bg-[#F2ECE2] text-[#57534E]"
                      }`}
                    >
                      {evidence.overview.total_votes}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* Session / Keep Progress Button */}
          <button
            type="button"
            onClick={() => {
              refreshSession();
              setSessionDrawerOpen(true);
            }}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white border border-[#E6DFD3] hover:border-[#312E81] text-xs font-semibold text-[#171614] transition cursor-pointer shrink-0 shadow-2xs"
          >
            <KeyRound className="w-3.5 h-3.5 text-[#312E81]" />
            <span className="hidden sm:inline font-mono-num">
              {session?.display_handle || session?.sync_code || "Session"}
            </span>
            <span className="sm:hidden">Session</span>
            {session && session.stats.total_votes > 0 && (
              <span className="w-2 h-2 rounded-full bg-emerald-500" />
            )}
          </button>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 pt-5 space-y-6">
        {restoredBanner && (
          <div className="px-4 py-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs font-semibold text-emerald-900">
            {restoredBanner} — your past ratings &amp; Blind Tests are ready.
          </div>
        )}

        {(tab === "chart" || tab === "whatif" || tab === "blind") && (
          <BirthBar
            birth={birth}
            onChange={setBirth}
            onCompute={() => computeChart(birth)}
            loading={chartLoading}
          />
        )}

        {chartError && (
          <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-800">
            {chartError}
          </div>
        )}

        {tab === "chart" && chartData && (
          <MyChartView
            birth={birth}
            data={chartData}
            savedVotes={session?.voted_claims}
            onStartBlindTest={() => handleTabChange("blind")}
            onVoteRecorded={handleVoteOrTestUpdate}
          />
        )}

        {tab === "whatif" && (
          <WhatIfView birth={birth} onVoteRecorded={handleVoteOrTestUpdate} />
        )}

        {tab === "blind" && (
          <BlindTestView
            birth={birth}
            onTestCompleted={handleVoteOrTestUpdate}
            onExploreChart={() => handleTabChange("chart")}
          />
        )}

        {tab === "match" && (
          <MatchView userBirth={birth} onFeedbackRecorded={handleVoteOrTestUpdate} />
        )}

        {tab === "evidence" && (
          <EvidenceView
            data={evidence}
            loading={evidenceLoading}
            onRefresh={refreshEvidence}
            onTakeBlindTest={() => handleTabChange("blind")}
          />
        )}
      </main>

      {/* Slide-over Session & Saved Profiles Drawer */}
      <SessionDrawer
        open={sessionDrawerOpen}
        onClose={() => setSessionDrawerOpen(false)}
        session={session}
        currentBirth={birth}
        savedProfiles={savedProfiles}
        onSaveCurrentProfile={handleSaveCurrentProfile}
        onLoadProfile={(p) => {
          setBirth(p.birth);
          computeChart(p.birth);
        }}
        onDeleteProfile={handleDeleteProfile}
        onUpdateHandle={handleUpdateHandle}
        onRestoreCode={handleRestoreCode}
        onStartFreshSession={handleStartFreshSession}
      />

      {/* Frontpage Open-Model Horoscope & App-Guide Chatbot */}
      <HoroscopeChatbot
        birth={birth}
        onAccountLinked={(sid) => {
          refreshSession(sid);
          computeChart(birth);
        }}
      />

      {/* Mobile / Android Bottom Tab Bar */}
      <nav className="md:hidden fixed bottom-0 inset-x-0 z-40 bg-white/95 backdrop-blur-md border-t border-[#E6DFD3] px-2 py-1.5 flex justify-around">
        {TABS.map((t) => {
          const Icon = t.icon;
          const active = tab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => handleTabChange(t.id)}
              className={`flex flex-col items-center gap-0.5 px-2.5 py-1 rounded-xl text-[10px] font-semibold transition cursor-pointer ${
                active ? "text-[#312E81]" : "text-[#8C857B]"
              }`}
            >
              <Icon className="w-5 h-5" />
              <span>{t.shortLabel}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}
