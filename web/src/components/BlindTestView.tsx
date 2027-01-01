import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  Compass,
  Download,
  FlaskConical,
  Link2,
  Lock,
  RefreshCw,
  Share2,
  ShieldCheck,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { startBlindTest, submitBlindTest } from "../api";
import type {
  AuthUser,
  BirthInput,
  BlindTestResultResponse,
  BlindTestStartResponse,
  BlindVerdict,
} from "../types";

interface Props {
  birth: BirthInput;
  authUser: AuthUser | null;
  onRequireAuth: (reason: string) => void;
  onTestCompleted: () => void;
  onExploreChart: () => void;
}

export const BlindTestView: React.FC<Props> = ({
  birth,
  authUser,
  onRequireAuth,
  onTestCompleted,
  onExploreChart,
}) => {
  const [phase, setPhase] = useState<"intro" | "active" | "result">("intro");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [session, setSession] = useState<BlindTestStartResponse | null>(null);
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, BlindVerdict>>({});
  const [result, setResult] = useState<BlindTestResultResponse | null>(null);
  const [copiedShare, setCopiedShare] = useState(false);
  const [copiedInvite, setCopiedInvite] = useState(false);

  const blindInviteUrl =
    typeof window !== "undefined" ? `${window.location.origin}/blind-test` : "/blind-test";

  const downloadShareCard = (res: BlindTestResultResponse) => {
    const canvas = document.createElement("canvas");
    canvas.width = 1080;
    canvas.height = 1080;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Editorial warm-ivory background
    ctx.fillStyle = "#FAF8F4";
    ctx.fillRect(0, 0, 1080, 1080);

    // Inner crisp card
    ctx.fillStyle = "#FFFFFF";
    ctx.strokeStyle = "#E2DBD0";
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.roundRect(64, 64, 952, 952, 40);
    ctx.fill();
    ctx.stroke();

    // Brand badge
    ctx.fillStyle = "#312E81";
    ctx.beginPath();
    ctx.roundRect(120, 120, 64, 64, 16);
    ctx.fill();
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "bold 38px Georgia, serif";
    ctx.fillText("J", 142, 165);

    ctx.fillStyle = "#171614";
    ctx.font = "600 34px Georgia, serif";
    ctx.fillText("Jadhagam Lab", 204, 154);
    ctx.fillStyle = "#78716C";
    ctx.font = "600 18px sans-serif";
    ctx.fillText("BARNUM-PROOF VEDIC ASTROLOGY BLIND TEST", 204, 182);

    // Headline
    ctx.fillStyle = "#171614";
    ctx.font = "500 46px Georgia, serif";
    ctx.fillText("Can you tell your real chart", 120, 290);
    ctx.fillStyle = "#312E81";
    ctx.fillText("from a shifted decoy?", 120, 348);

    // Metric boxes
    const boxes = [
      { x: 120, label: "MY REAL CHART", val: `${res.real_score_pct}%`, bg: "#EEF2FF", fg: "#312E81" },
      { x: 410, label: "DECOY CONTROL", val: `${res.decoy_score_pct}%`, bg: "#F5F1E9", fg: "#57534E" },
      {
        x: 700,
        label: "NET SIGNAL LIFT",
        val: `${res.lift_pct >= 0 ? "+" : ""}${res.lift_pct}%`,
        bg: res.lift_pct > 0 ? "#ECFDF5" : "#FEF2F2",
        fg: res.lift_pct > 0 ? "#047857" : "#BE123C",
      },
    ];
    boxes.forEach((b) => {
      ctx.fillStyle = b.bg;
      ctx.beginPath();
      ctx.roundRect(b.x, 420, 260, 210, 24);
      ctx.fill();
      ctx.fillStyle = "#57534E";
      ctx.font = "bold 17px sans-serif";
      ctx.fillText(b.label, b.x + 26, 470);
      ctx.fillStyle = b.fg;
      ctx.font = "bold 62px monospace";
      ctx.fillText(b.val, b.x + 26, 565);
    });

    // Verdict & decoy note
    ctx.fillStyle = "#171614";
    ctx.font = "600 28px sans-serif";
    ctx.fillText(res.headline.slice(0, 56), 120, 725);
    ctx.fillStyle = "#78716C";
    ctx.font = "22px sans-serif";
    ctx.fillText(`Control used: ${res.decoy_shift_desc}`, 120, 772);

    // Footer domain pill
    ctx.fillStyle = "#171614";
    ctx.beginPath();
    ctx.roundRect(120, 860, 840, 84, 22);
    ctx.fill();
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "600 24px monospace";
    const host = typeof window !== "undefined" ? window.location.host : "jadhagamlab.com";
    ctx.fillText(`Take the 60s Blind Test: ${host}/blind-test`, 155, 910);

    const a = document.createElement("a");
    a.href = canvas.toDataURL("image/png");
    a.download = "jadhagam-lab-blind-test.png";
    a.click();
  };

  const handleStart = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await startBlindTest(birth);
      setSession(res);
      setIndex(0);
      setAnswers({});
      setResult(null);
      setPhase("active");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to start blind test.");
    } finally {
      setLoading(false);
    }
  };

  const handleAnswer = async (verdict: BlindVerdict) => {
    if (!session) return;
    const card = session.cards[index];
    const nextAnswers = { ...answers, [card.card_id]: verdict };
    setAnswers(nextAnswers);

    if (index + 1 < session.cards.length) {
      setIndex(index + 1);
    } else {
      setLoading(true);
      try {
        const payload = Object.entries(nextAnswers).map(([card_id, v]) => ({
          card_id,
          verdict: v,
        }));
        const res = await submitBlindTest(session.test_id, payload);
        setResult(res);
        setPhase("result");
        onTestCompleted();
      } catch (e) {
        setError(e instanceof Error ? e.message : "Could not score test.");
      } finally {
        setLoading(false);
      }
    }
  };

  // Keyboard shortcuts 1 / 2 / 3 during active test
  useEffect(() => {
    if (phase !== "active" || loading) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "1") handleAnswer("spot_on");
      if (e.key === "2") handleAnswer("partial");
      if (e.key === "3") handleAnswer("bullshit");
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (phase === "intro") {
    return (
      <div className="max-w-2xl mx-auto bg-white border border-[#E6DFD3] rounded-3xl p-6 sm:p-10 text-center space-y-6 shadow-xs">
        <div className="w-12 h-12 rounded-2xl bg-indigo-50 text-[#312E81] flex items-center justify-center mx-auto">
          <FlaskConical className="w-6 h-6" />
        </div>
        <div className="space-y-2">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-[#312E81]">
            60-Second Controlled Experiment
          </span>
          <h2 className="text-3xl sm:text-4xl font-medium text-[#171614]">
            Can you tell your real Jadhagam from a decoy?
          </h2>
          <p className="text-sm sm:text-base text-[#57534E] leading-relaxed">
            Anyone can nod along to a horoscope — psychologists call it the{" "}
            <strong className="text-[#171614]">Barnum Effect</strong>. To find out if Vedic astrology carries real signal, we shuffle{" "}
            <strong className="text-[#171614]">5 claims from your real chart</strong> with{" "}
            <strong className="text-[#171614]">5 claims from a shifted decoy chart</strong>, hide all astrological labels, and keep the answer key on the server until you finish.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-left text-xs">
          <div className="p-3.5 rounded-xl bg-[#FAF8F4] border border-[#ECE6DA]">
            <div className="font-semibold text-[#171614]">1. Rate 10 cards blind</div>
            <p className="text-[#6B655D] mt-1">Tap Spot on, Somewhat, or Total BS based on your real life.</p>
          </div>
          <div className="p-3.5 rounded-xl bg-[#FAF8F4] border border-[#ECE6DA]">
            <div className="font-semibold text-[#171614]">2. See the reveal</div>
            <p className="text-[#6B655D] mt-1">Compare your real-chart score vs. the random decoy score.</p>
          </div>
          <div className="p-3.5 rounded-xl bg-[#FAF8F4] border border-[#ECE6DA]">
            <div className="font-semibold text-[#171614]">3. Contribute evidence</div>
            <p className="text-[#6B655D] mt-1">Anonymous rule-level verdicts feed the live Evidence Lab.</p>
          </div>
        </div>

        {error && <p className="text-sm text-rose-600">{error}</p>}

        <div className="flex flex-wrap items-center justify-center gap-2.5">
          <button
            type="button"
            onClick={handleStart}
            disabled={loading}
            className="px-7 py-3.5 rounded-xl bg-[#312E81] hover:bg-[#242164] text-white font-semibold text-sm shadow-sm transition cursor-pointer disabled:opacity-60"
          >
            {loading ? "Preparing blind cards..." : "Start Blind Test"}
          </button>
          <button
            type="button"
            onClick={() => {
              navigator.clipboard?.writeText(blindInviteUrl);
              setCopiedInvite(true);
              setTimeout(() => setCopiedInvite(false), 2000);
            }}
            className="px-4 py-3.5 rounded-xl bg-white border border-[#E2DBD0] hover:border-[#312E81] text-[#171614] font-semibold text-xs inline-flex items-center gap-1.5 transition cursor-pointer"
          >
            <Link2 className="w-3.5 h-3.5 text-[#312E81]" />
            {copiedInvite ? "Blind Test Link Copied!" : "Copy Unbiased Invite Link"}
          </button>
        </div>

        <div className="flex items-center justify-center gap-1.5 text-[11px] text-[#8C857B]">
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-700" />
          {birth.time_uncertain
            ? `Time-stable mode for ${birth.dob} · ${birth.place} (testing Moon, Nakshatra & planetary signs only)`
            : `Testing chart for ${birth.dob} · ${birth.time} · ${birth.place} (never saved to analytics)`}
        </div>
      </div>
    );
  }

  if (phase === "active" && session) {
    const card = session.cards[index];
    const progress = ((index + 1) / session.cards.length) * 100;

    return (
      <div className="max-w-2xl mx-auto space-y-5">
        <div className="flex items-center justify-between text-xs font-mono-num text-[#6B655D]">
          <span>
            Statement {index + 1} of {session.cards.length}
          </span>
          <span className="uppercase tracking-wider font-semibold text-[#312E81]">{card.domain}</span>
        </div>
        <div className="w-full h-2 bg-[#EAE4D9] rounded-full overflow-hidden">
          <div
            className="h-full bg-[#312E81] transition-all duration-300"
            style={{ width: `${progress}%` }}
          />
        </div>

        <div className="bg-white border border-[#E6DFD3] rounded-3xl p-6 sm:p-10 shadow-xs space-y-8">
          <div className="min-h-[110px] flex items-center justify-center text-center">
            <p className="font-editorial text-2xl sm:text-3xl text-[#171614] leading-snug">
              “{card.text}”
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <button
              type="button"
              disabled={loading}
              onClick={() => handleAnswer("spot_on")}
              className="py-3.5 px-4 rounded-xl border-2 border-emerald-200 bg-emerald-50/70 hover:bg-emerald-600 hover:text-white hover:border-emerald-600 text-emerald-900 font-semibold text-sm flex items-center justify-center gap-2 transition cursor-pointer"
            >
              <ThumbsUp className="w-4 h-4" /> Spot on <span className="text-[10px] opacity-60 font-mono-num">[1]</span>
            </button>
            <button
              type="button"
              disabled={loading}
              onClick={() => handleAnswer("partial")}
              className="py-3.5 px-4 rounded-xl border-2 border-amber-200 bg-amber-50/70 hover:bg-amber-500 hover:text-white hover:border-amber-500 text-amber-900 font-semibold text-sm flex items-center justify-center gap-2 transition cursor-pointer"
            >
              <CheckCircle2 className="w-4 h-4" /> Somewhat <span className="text-[10px] opacity-60 font-mono-num">[2]</span>
            </button>
            <button
              type="button"
              disabled={loading}
              onClick={() => handleAnswer("bullshit")}
              className="py-3.5 px-4 rounded-xl border-2 border-rose-200 bg-rose-50/70 hover:bg-rose-600 hover:text-white hover:border-rose-600 text-rose-900 font-semibold text-sm flex items-center justify-center gap-2 transition cursor-pointer"
            >
              <ThumbsDown className="w-4 h-4" /> Total BS <span className="text-[10px] opacity-60 font-mono-num">[3]</span>
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (phase === "result" && result) {
    const positive = result.lift_pct > 0;
    const shareText = `I just took the Jadhagam Lab Blind Test (real Vedic chart vs. shifted decoy): Real Chart ${result.real_score_pct}% vs. Decoy ${result.decoy_score_pct}% (${result.lift_pct >= 0 ? "+" : ""}${result.lift_pct}% signal above random).`;

    return (
      <div className="max-w-3xl mx-auto space-y-6">
        <div className="bg-white border border-[#E6DFD3] rounded-3xl p-6 sm:p-8 shadow-xs space-y-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <span className="text-[11px] font-semibold uppercase tracking-wider text-[#312E81]">
                Blind Test Reveal
              </span>
              <h2 className="text-2xl sm:text-3xl font-medium text-[#171614] mt-1">{result.headline}</h2>
              <p className="text-xs text-[#78716C] mt-1">
                Control decoy used: <strong className="text-[#171614]">{result.decoy_shift_desc}</strong>
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={onExploreChart}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#312E81] hover:bg-[#252269] text-white text-xs font-semibold cursor-pointer"
              >
                <Compass className="w-3.5 h-3.5" /> Explore My Full Chart →
              </button>
              <button
                type="button"
                onClick={() => {
                  if (!authUser) {
                    onRequireAuth("Sign in or create a free account to download your Blind Test PNG result card.");
                    return;
                  }
                  downloadShareCard(result);
                }}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-semibold cursor-pointer"
              >
                {authUser ? <Download className="w-3.5 h-3.5" /> : <Lock className="w-3.5 h-3.5" />}
                Save PNG Card
              </button>
              <button
                type="button"
                onClick={() => {
                  navigator.clipboard?.writeText(`${shareText}\nTry it blind: ${blindInviteUrl}`);
                  setCopiedShare(true);
                  setTimeout(() => setCopiedShare(false), 2000);
                }}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#171614] text-white text-xs font-semibold cursor-pointer"
              >
                <Share2 className="w-3.5 h-3.5" />
                {copiedShare ? "Copied!" : "Share Result"}
              </button>
              <button
                type="button"
                onClick={handleStart}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-[#E2DBD0] bg-white text-xs font-semibold text-[#57534E] cursor-pointer"
              >
                <RefreshCw className="w-3.5 h-3.5" /> Retake
              </button>
            </div>
          </div>

          {/* Real vs Decoy Bars */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
            <div className="p-4 rounded-2xl bg-indigo-50/70 border border-indigo-200">
              <div className="text-xs font-semibold text-indigo-900">Your Real Chart ({result.real_count} cards)</div>
              <div className="text-3xl font-bold font-mono-num text-[#312E81] mt-1">{result.real_score_pct}%</div>
              <div className="w-full h-2 bg-indigo-200/70 rounded-full mt-2 overflow-hidden">
                <div className="h-full bg-[#312E81]" style={{ width: `${result.real_score_pct}%` }} />
              </div>
            </div>

            <div className="p-4 rounded-2xl bg-[#FAF8F4] border border-[#E6DFD3]">
              <div className="text-xs font-semibold text-[#57534E]">Decoy Control ({result.decoy_count} cards)</div>
              <div className="text-3xl font-bold font-mono-num text-[#57534E] mt-1">{result.decoy_score_pct}%</div>
              <div className="w-full h-2 bg-[#E6DFD3] rounded-full mt-2 overflow-hidden">
                <div className="h-full bg-[#78716C]" style={{ width: `${result.decoy_score_pct}%` }} />
              </div>
            </div>

            <div
              className={`p-4 rounded-2xl border ${
                positive
                  ? "bg-emerald-50 border-emerald-200"
                  : result.lift_pct < 0
                  ? "bg-rose-50 border-rose-200"
                  : "bg-slate-50 border-slate-200"
              }`}
            >
              <div className="text-xs font-semibold text-[#171614]">Net Signal Above Decoy</div>
              <div
                className={`text-3xl font-bold font-mono-num mt-1 ${
                  positive ? "text-emerald-700" : result.lift_pct < 0 ? "text-rose-700" : "text-slate-700"
                }`}
              >
                {result.lift_pct >= 0 ? `+${result.lift_pct}%` : `${result.lift_pct}%`}
              </div>
              <div className="text-[11px] text-[#6B655D] mt-1">
                Logged anonymously to Evidence Lab
              </div>
            </div>
          </div>
        </div>

        {/* Card-by-Card Reveal */}
        <div className="bg-white border border-[#E6DFD3] rounded-2xl p-5 space-y-3">
          <h3 className="text-base font-semibold text-[#171614]">Card-by-Card Breakdown</h3>
          {result.revealed_cards.map((c) => (
            <div
              key={c.card_id}
              className={`p-4 rounded-xl border ${
                c.is_real_chart ? "bg-indigo-50/30 border-indigo-200/80" : "bg-[#FAF8F4] border-[#E8E2D6]"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                <div className="flex items-center gap-2">
                  <span
                    className={`text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full ${
                      c.is_real_chart
                        ? "bg-[#312E81] text-white"
                        : "bg-[#D6CFC2] text-[#3F3B36]"
                    }`}
                  >
                    {c.is_real_chart ? "YOUR REAL CHART" : "DECOY CONTROL"}
                  </span>
                  <span className="text-xs font-semibold text-[#171614]">{c.rule_title}</span>
                </div>
                <span
                  className={`text-[11px] font-semibold px-2 py-0.5 rounded-md ${
                    c.verdict === "spot_on"
                      ? "bg-emerald-100 text-emerald-800"
                      : c.verdict === "partial"
                      ? "bg-amber-100 text-amber-800"
                      : "bg-rose-100 text-rose-800"
                  }`}
                >
                  You rated: {c.verdict.replace("_", " ")}
                </span>
              </div>
              <p className="text-sm text-[#3F3B36]">{c.text}</p>
              <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] font-mono-num text-[#78716C]">
                <span>{c.rule_source}</span>
                {c.triggered_by.length > 0 && <span>· {c.triggered_by.join(", ")}</span>}
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  return null;
};
