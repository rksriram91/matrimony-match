import React, { useCallback, useEffect, useState } from "react";
import {
  BarChart3,
  Compass,
  FlaskConical,
  HeartHandshake,
  KeyRound,
  LogIn,
  Shuffle,
} from "lucide-react";
import {
  clearAuthToken,
  createFreshSessionId,
  fetchAuthMe,
  fetchChart,
  fetchEvidence,
  fetchSessionHistory,
  restoreSessionByCode,
  setSessionId,
  updateSessionHandle,
} from "./api";
import { AuthModal } from "./components/AuthModal";
import { BirthBar } from "./components/BirthBar";
import { BlindTestView } from "./components/BlindTestView";
import { EvidenceView } from "./components/EvidenceView";
import { GUIDE_ARTICLES, GuidesView } from "./components/GuidesView";
import { HoroscopeChatbot } from "./components/HoroscopeChatbot";
import { LegalView } from "./components/LegalView";
import { MatchView } from "./components/MatchView";
import { MyChartView } from "./components/MyChartView";
import { SessionDrawer } from "./components/SessionDrawer";
import { WhatIfView } from "./components/WhatIfView";
import type {
  AuthUser,
  BirthInput,
  ChartResponse,
  EvidenceResponse,
  SavedProfile,
  SessionHistoryResponse,
} from "./types";

type TabId = "chart" | "whatif" | "blind" | "match" | "evidence";

interface RouteState {
  kind: "tab" | "guide" | "privacy" | "terms";
  tab: TabId;
  guideSlug?: string;
}

const TAB_TO_PATH: Record<TabId, string> = {
  chart: "/",
  whatif: "/what-if",
  blind: "/blind-test",
  match: "/matchmaking",
  evidence: "/evidence",
};

const ROUTE_TITLES: Record<string, string> = {
  "/": "Jadhagam Lab — Free Sidereal Vedic Birth Chart & All 16 Shodashavarga Charts",
  "/what-if": "What If Birth Chart Simulator | Jadhagam Lab",
  "/blind-test": "60-Second Barnum-Proof Vedic Astrology Blind Test | Jadhagam Lab",
  "/matchmaking": "Free 10-Porutham & 36-Guna Ashtakoota Calculator | Jadhagam Lab",
  "/evidence": "Evidence Lab — Does Vedic Astrology Work? | Jadhagam Lab",
  "/privacy": "Privacy Policy | Jadhagam Lab",
  "/terms": "Terms of Use | Jadhagam Lab",
};

function parseRoute(pathname: string, search: string): RouteState {
  const clean = "/" + pathname.replace(/^\/+|\/+$/g, "");
  if (clean.startsWith("/guides/")) {
    return { kind: "guide", tab: "chart", guideSlug: clean.replace("/guides/", "") };
  }
  if (clean === "/privacy") return { kind: "privacy", tab: "chart" };
  if (clean === "/terms") return { kind: "terms", tab: "chart" };
  if (clean === "/what-if") return { kind: "tab", tab: "whatif" };
  if (clean === "/blind-test") return { kind: "tab", tab: "blind" };
  if (clean === "/matchmaking") return { kind: "tab", tab: "match" };
  if (clean === "/evidence") return { kind: "tab", tab: "evidence" };

  // Legacy query-param fallback (?mode=blind)
  const params = new URLSearchParams(search);
  const mode = params.get("mode") || params.get("tab");
  if (mode === "blind") return { kind: "tab", tab: "blind" };
  if (mode === "whatif") return { kind: "tab", tab: "whatif" };
  if (mode === "match") return { kind: "tab", tab: "match" };
  if (mode === "evidence") return { kind: "tab", tab: "evidence" };

  return { kind: "tab", tab: "chart" };
}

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

const TABS: { id: TabId; label: string; shortLabel: string; path: string; icon: React.FC<{ className?: string }> }[] = [
  { id: "chart", label: "My Chart", shortLabel: "Chart", path: "/", icon: Compass },
  { id: "whatif", label: "What If?", shortLabel: "What If", path: "/what-if", icon: Shuffle },
  { id: "blind", label: "Blind Test", shortLabel: "Blind Test", path: "/blind-test", icon: FlaskConical },
  { id: "match", label: "Matchmaking", shortLabel: "Match", path: "/matchmaking", icon: HeartHandshake },
  { id: "evidence", label: "Evidence Lab", shortLabel: "Evidence", path: "/evidence", icon: BarChart3 },
];

export default function App() {
  const [route, setRoute] = useState<RouteState>(() =>
    parseRoute(window.location.pathname, window.location.search)
  );
  const [birth, setBirth] = useState<BirthInput>(loadSavedBirth);
  const [chartData, setChartData] = useState<ChartResponse | null>(null);
  const [chartLoading, setChartLoading] = useState(false);
  const [chartError, setChartError] = useState<string | null>(null);
  const [evidence, setEvidence] = useState<EvidenceResponse | null>(null);
  const [evidenceLoading, setEvidenceLoading] = useState(false);
  const [session, setSession] = useState<SessionHistoryResponse | null>(null);
  const [authUser, setAuthUser] = useState<AuthUser | null>(null);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [authReason, setAuthReason] = useState<string | undefined>(undefined);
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

  const navigate = useCallback(
    (path: string) => {
      const cleanPath = "/" + path.replace(/^\/+|\/+$/g, "");
      if (window.location.pathname !== cleanPath) {
        window.history.pushState({}, "", cleanPath);
      }
      const next = parseRoute(cleanPath, "");
      setRoute(next);
      window.scrollTo({ top: 0, behavior: "smooth" });
      if (next.kind === "tab" && next.tab === "evidence") {
        refreshEvidence();
      }
      const guide = next.guideSlug ? GUIDE_ARTICLES.find((g) => g.slug === next.guideSlug) : null;
      document.title = guide ? `${guide.title} | Jadhagam Lab` : ROUTE_TITLES[cleanPath] || ROUTE_TITLES["/"];
    },
    [refreshEvidence]
  );

  // Sync browser Back/Forward buttons
  useEffect(() => {
    const onPop = () => {
      setRoute(parseRoute(window.location.pathname, window.location.search));
    };
    window.addEventListener("popstate", onPop);
    return () => window.removeEventListener("popstate", onPop);
  }, []);

  const openAuthModal = useCallback((reason?: string) => {
    setAuthReason(reason);
    setAuthModalOpen(true);
  }, []);

  // Initial load: verify existing auth token + handle ?session= restore link + compute chart
  useEffect(() => {
    const init = async () => {
      try {
        const me = await fetchAuthMe();
        if (me?.authenticated) {
          setAuthUser(me.user);
          setSessionId(me.session_id);
        }
      } catch {
        clearAuthToken();
      }
      const params = new URLSearchParams(window.location.search);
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

  const handleSignOut = async () => {
    clearAuthToken();
    setAuthUser(null);
    const freshId = createFreshSessionId();
    await refreshSession(freshId);
    await computeChart(birth);
  };

  const tab = route.tab;

  return (
    <div className="min-h-screen flex flex-col bg-[#FAF8F4] pb-20 md:pb-6">
      {/* Top Navigation */}
      <header className="sticky top-0 z-30 bg-[#FAF8F4]/90 backdrop-blur-md border-b border-[#E8E2D6]">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
          <a
            href="/"
            onClick={(e) => {
              e.preventDefault();
              navigate("/");
            }}
            className="flex items-center gap-2.5 shrink-0"
          >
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
          </a>

          <nav className="hidden md:flex items-center gap-1 bg-white border border-[#E6DFD3] rounded-xl p-1" aria-label="Main Navigation">
            {TABS.map((t) => {
              const Icon = t.icon;
              const active = route.kind === "tab" && tab === t.id;
              return (
                <a
                  key={t.id}
                  href={t.path}
                  onClick={(e) => {
                    e.preventDefault();
                    navigate(t.path);
                  }}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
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
                </a>
              );
            })}
          </nav>

          {/* Account / Sign In Button */}
          {authUser ? (
            <button
              type="button"
              onClick={() => {
                refreshSession();
                setSessionDrawerOpen(true);
              }}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white border border-[#E6DFD3] hover:border-[#312E81] text-xs font-semibold text-[#171614] transition cursor-pointer shrink-0 shadow-2xs"
            >
              <KeyRound className="w-3.5 h-3.5 text-[#312E81]" />
              <span className="hidden sm:inline truncate max-w-[130px]">
                {authUser.display_name || authUser.email.split("@")[0]}
              </span>
              <span className="sm:hidden">Account</span>
              <span className="w-2 h-2 rounded-full bg-emerald-500" />
            </button>
          ) : (
            <div className="flex items-center gap-1.5 shrink-0">
              <button
                type="button"
                onClick={() => openAuthModal()}
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-[#312E81] hover:bg-[#242164] text-white text-xs font-semibold transition cursor-pointer shadow-xs"
              >
                <LogIn className="w-3.5 h-3.5" />
                <span>Sign In</span>
              </button>
            </div>
          )}
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 pt-5 space-y-6">
        {restoredBanner && (
          <div className="px-4 py-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs font-semibold text-emerald-900">
            {restoredBanner} — your past ratings &amp; Blind Tests are ready.
          </div>
        )}

        {route.kind === "tab" && (tab === "chart" || tab === "whatif" || tab === "blind") && (
          <BirthBar
            birth={birth}
            onChange={setBirth}
            onCompute={() => computeChart(birth)}
            loading={chartLoading}
          />
        )}

        {chartError && route.kind === "tab" && (
          <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-sm text-rose-800">
            {chartError}
          </div>
        )}

        {route.kind === "tab" && tab === "chart" && chartData && (
          <MyChartView
            birth={birth}
            data={chartData}
            authUser={authUser}
            savedVotes={session?.voted_claims}
            onRequireAuth={openAuthModal}
            onStartBlindTest={() => navigate(TAB_TO_PATH.blind)}
            onVoteRecorded={handleVoteOrTestUpdate}
          />
        )}

        {route.kind === "tab" && tab === "whatif" && (
          <WhatIfView birth={birth} onVoteRecorded={handleVoteOrTestUpdate} />
        )}

        {route.kind === "tab" && tab === "blind" && (
          <BlindTestView
            birth={birth}
            authUser={authUser}
            onRequireAuth={openAuthModal}
            onTestCompleted={handleVoteOrTestUpdate}
            onExploreChart={() => navigate(TAB_TO_PATH.chart)}
          />
        )}

        {route.kind === "tab" && tab === "match" && (
          <MatchView
            userBirth={birth}
            authUser={authUser}
            onRequireAuth={openAuthModal}
            onFeedbackRecorded={handleVoteOrTestUpdate}
          />
        )}

        {route.kind === "tab" && tab === "evidence" && (
          <EvidenceView
            data={evidence}
            loading={evidenceLoading}
            onRefresh={refreshEvidence}
            onTakeBlindTest={() => navigate(TAB_TO_PATH.blind)}
          />
        )}

        {route.kind === "guide" && route.guideSlug && (
          <GuidesView slug={route.guideSlug} onNavigate={navigate} />
        )}

        {(route.kind === "privacy" || route.kind === "terms") && (
          <LegalView page={route.kind} onNavigate={navigate} />
        )}
      </main>

      {/* SEO Internal-Linking Footer */}
      <footer className="max-w-6xl w-full mx-auto px-4 sm:px-6 pt-12 pb-6 mt-8 border-t border-[#E8E2D6] text-xs text-[#78716C]">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="space-y-1.5">
            <div className="font-editorial text-lg font-semibold text-[#171614]">Jadhagam Lab</div>
            <p className="leading-relaxed">
              Deterministic Lahiri sidereal Vedic astrology built for honest reflection, counterfactual exploration, and empirical testing.
            </p>
          </div>
          <div className="space-y-1.5">
            <div className="font-semibold uppercase tracking-wider text-[10px] text-[#57534E]">
              Research &amp; Guides
            </div>
            <ul className="space-y-1">
              {GUIDE_ARTICLES.map((g) => (
                <li key={g.slug}>
                  <a
                    href={g.path}
                    onClick={(e) => {
                      e.preventDefault();
                      navigate(g.path);
                    }}
                    className="hover:text-[#312E81] hover:underline"
                  >
                    {g.title}
                  </a>
                </li>
              ))}
            </ul>
          </div>
          <div className="space-y-1.5">
            <div className="font-semibold uppercase tracking-wider text-[10px] text-[#57534E]">
              Tools &amp; Trust
            </div>
            <ul className="space-y-1">
              <li>
                <a href="/blind-test" onClick={(e) => { e.preventDefault(); navigate("/blind-test"); }} className="hover:text-[#312E81] hover:underline">
                  60-Second Barnum-Proof Blind Test
                </a>
              </li>
              <li>
                <a href="/matchmaking" onClick={(e) => { e.preventDefault(); navigate("/matchmaking"); }} className="hover:text-[#312E81] hover:underline">
                  10-Porutham &amp; 36-Guna Calculator
                </a>
              </li>
              <li>
                <a href="/privacy" onClick={(e) => { e.preventDefault(); navigate("/privacy"); }} className="hover:text-[#312E81] hover:underline">
                  Privacy Policy (Zero-PII Analytics)
                </a>
              </li>
              <li>
                <a href="/terms" onClick={(e) => { e.preventDefault(); navigate("/terms"); }} className="hover:text-[#312E81] hover:underline">
                  Terms of Use &amp; Disclaimer
                </a>
              </li>
            </ul>
          </div>
        </div>
      </footer>

      {/* Slide-over Session & Saved Profiles Drawer */}
      <SessionDrawer
        open={sessionDrawerOpen}
        onClose={() => setSessionDrawerOpen(false)}
        authUser={authUser}
        session={session}
        currentBirth={birth}
        savedProfiles={savedProfiles}
        onOpenAuth={openAuthModal}
        onSignOut={handleSignOut}
        onSaveCurrentProfile={handleSaveCurrentProfile}
        onLoadProfile={(p) => {
          setBirth(p.birth);
          computeChart(p.birth);
        }}
        onDeleteProfile={handleDeleteProfile}
        onUpdateHandle={handleUpdateHandle}
        onRestoreCode={handleRestoreCode}
      />

      {/* Unified Email + Password Auth Modal */}
      <AuthModal
        open={authModalOpen}
        reason={authReason}
        onClose={() => setAuthModalOpen(false)}
        onAuthenticated={({ user, session_id }) => {
          setAuthUser(user);
          refreshSession(session_id);
          computeChart(birth);
        }}
      />

      {/* Frontpage Open-Model Horoscope & App-Guide Chatbot */}
      <HoroscopeChatbot
        birth={birth}
        authUser={authUser}
        onRequireAuth={openAuthModal}
      />

      {/* Mobile / Android Bottom Tab Bar */}
      <nav className="md:hidden fixed bottom-0 inset-x-0 z-40 bg-white/95 backdrop-blur-md border-t border-[#E6DFD3] px-2 py-1.5 flex justify-around">
        {TABS.map((t) => {
          const Icon = t.icon;
          const active = route.kind === "tab" && tab === t.id;
          return (
            <a
              key={t.id}
              href={t.path}
              onClick={(e) => {
                e.preventDefault();
                navigate(t.path);
              }}
              className={`flex flex-col items-center gap-0.5 px-2.5 py-1 rounded-xl text-[10px] font-semibold transition ${
                active ? "text-[#312E81]" : "text-[#8C857B]"
              }`}
            >
              <Icon className="w-5 h-5" />
              <span>{t.shortLabel}</span>
            </a>
          );
        })}
      </nav>
    </div>
  );
}
