import React from "react";
import { BarChart3, Database, RefreshCw, ShieldCheck } from "lucide-react";
import type { EvidenceResponse } from "../types";

interface Props {
  data: EvidenceResponse | null;
  loading: boolean;
  onRefresh: () => void;
  onTakeBlindTest: () => void;
}

function fmtPct(v: number | null): string {
  return v === null ? "—" : `${v}%`;
}

export const EvidenceView: React.FC<Props> = ({
  data,
  loading,
  onRefresh,
  onTakeBlindTest,
}) => {
  if (!data) {
    return (
      <div className="bg-white border border-[#E6DFD3] rounded-2xl p-10 text-center text-sm text-[#78716C]">
        Loading empirical evidence data...
      </div>
    );
  }

  const ov = data.overview;
  const bt = data.blind_test;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <span className="text-[11px] font-semibold uppercase tracking-wider text-[#312E81]">
            Open Empirical Dataset
          </span>
          <h2 className="text-2xl sm:text-3xl font-medium text-[#171614]">
            The Evidence Lab — Is There Truth to Astrology?
          </h2>
          <p className="text-sm text-[#6B655D] mt-0.5 max-w-2xl">
            Live anonymized accuracy data comparing real birth charts against shifted decoy charts across life domains and individual classical rules.
          </p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-[#E2DBD0] bg-white text-xs font-semibold text-[#57534E] hover:text-[#171614] cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh live stats
        </button>
      </div>

      {/* Privacy & Storage Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 rounded-xl bg-emerald-50/70 border border-emerald-200/80 text-xs text-emerald-950">
        <span className="inline-flex items-center gap-1.5">
          <ShieldCheck className="w-4 h-4 text-emerald-700" />
          {data.privacy_notice}
        </span>
        <span className="inline-flex items-center gap-1 font-mono-num text-[11px] text-emerald-800">
          <Database className="w-3.5 h-3.5" /> store: {data.storage_backend}
        </span>
      </div>

      {/* Headline KPIs */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4">
          <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">Total Claim Votes</div>
          <div className="text-3xl font-bold font-mono-num text-[#171614] mt-1">{ov.total_votes}</div>
          <div className="text-xs text-[#78716C]">
            {ov.real_chart_votes} real · {ov.decoy_chart_votes} decoy
          </div>
        </div>
        <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4">
          <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">Blind Tests Run</div>
          <div className="text-3xl font-bold font-mono-num text-[#312E81] mt-1">{bt.completed}</div>
          <div className="text-xs text-[#78716C]">
            Real beat decoy: {fmtPct(bt.real_beat_decoy_pct)}
          </div>
        </div>
        <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4">
          <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">Real vs. Decoy (Blind)</div>
          <div className="text-3xl font-bold font-mono-num text-[#171614] mt-1">
            {fmtPct(bt.avg_real_accuracy_pct)}{" "}
            <span className="text-base text-[#8C857B]">vs {fmtPct(bt.avg_decoy_accuracy_pct)}</span>
          </div>
          <div className="text-xs text-[#78716C]">
            Net lift:{" "}
            <strong className={bt.net_lift_pct !== null && bt.net_lift_pct > 0 ? "text-emerald-700" : "text-rose-700"}>
              {bt.net_lift_pct === null ? "—" : `${bt.net_lift_pct >= 0 ? "+" : ""}${bt.net_lift_pct}%`}
            </strong>
          </div>
        </div>
        <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4">
          <div className="text-[11px] uppercase tracking-wider text-[#8C857B] font-semibold">What-If Polls</div>
          <div className="text-3xl font-bold font-mono-num text-[#171614] mt-1">{data.what_if.poll_responses}</div>
          <div className="text-xs text-[#78716C]">
            Preferred real chart: {fmtPct(data.what_if.preferred_real_pct)}
          </div>
        </div>
      </div>

      {ov.total_votes === 0 ? (
        <div className="bg-white border border-[#E6DFD3] rounded-2xl p-8 text-center space-y-3">
          <BarChart3 className="w-8 h-8 text-[#8C857B] mx-auto" />
          <h3 className="text-lg font-semibold text-[#171614]">No votes recorded yet</h3>
          <p className="text-sm text-[#6B655D] max-w-md mx-auto">
            Rate claims on your chart or complete the 60-second Blind Test to start building the empirical accuracy dataset!
          </p>
          <button
            type="button"
            onClick={onTakeBlindTest}
            className="px-5 py-2.5 rounded-xl bg-[#312E81] text-white text-xs font-semibold cursor-pointer"
          >
            Take the First Blind Test →
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {/* Domain Breakdown */}
          <div className="lg:col-span-5 bg-white border border-[#E6DFD3] rounded-2xl p-5 space-y-4">
            <div>
              <h3 className="text-base font-semibold text-[#171614]">Accuracy by Life Domain</h3>
              <p className="text-xs text-[#78716C]">Real chart accuracy (indigo) vs. Decoy baseline (stone)</p>
            </div>
            <div className="space-y-4">
              {data.by_domain.map((d) => (
                <div key={d.domain} className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold capitalize text-[#171614]">{d.domain}</span>
                    <span className="font-mono-num text-[#57534E]">
                      Real {fmtPct(d.real_accuracy_pct)} (n={d.real_votes}) · Decoy {fmtPct(d.decoy_accuracy_pct)} (n={d.decoy_votes})
                    </span>
                  </div>
                  <div className="space-y-1">
                    <div className="w-full h-2.5 bg-[#F2ECE2] rounded-full overflow-hidden">
                      <div
                        className="h-full bg-[#312E81] rounded-full"
                        style={{ width: `${d.real_accuracy_pct ?? 0}%` }}
                      />
                    </div>
                    {d.decoy_accuracy_pct !== null && (
                      <div className="w-full h-2 bg-[#F2ECE2] rounded-full overflow-hidden">
                        <div
                          className="h-full bg-[#A8A29E] rounded-full"
                          style={{ width: `${d.decoy_accuracy_pct}%` }}
                        />
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Classical Rule Leaderboard */}
          <div className="lg:col-span-7 bg-white border border-[#E6DFD3] rounded-2xl p-5 space-y-3 overflow-x-auto">
            <div>
              <h3 className="text-base font-semibold text-[#171614]">Classical Rule &amp; Yoga Leaderboard</h3>
              <p className="text-xs text-[#78716C]">Which specific rules from BPHS / Phaladeepika hold up vs. fail</p>
            </div>
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#EFEAE0] text-[#8C857B] uppercase tracking-wider text-[10px]">
                  <th className="py-2 pr-3">Rule / Hypothesis</th>
                  <th className="py-2 px-2">Domain</th>
                  <th className="py-2 px-2 text-right">Real %</th>
                  <th className="py-2 px-2 text-right">Decoy %</th>
                  <th className="py-2 pl-2 text-right">n</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F4EFE6]">
                {data.rule_leaderboard.map((r) => (
                  <tr key={r.rule_id} className="hover:bg-[#FAF8F4]">
                    <td className="py-2.5 pr-3">
                      <div className="font-semibold text-[#171614]">{r.rule_title}</div>
                      <div className="text-[10px] font-mono-num text-[#8C857B]">{r.rule_source}</div>
                    </td>
                    <td className="py-2.5 px-2 capitalize text-[#57534E]">{r.domain}</td>
                    <td className="py-2.5 px-2 text-right font-mono-num font-semibold text-[#312E81]">
                      {fmtPct(r.real_accuracy_pct)}
                    </td>
                    <td className="py-2.5 px-2 text-right font-mono-num text-[#78716C]">
                      {fmtPct(r.decoy_accuracy_pct)}
                    </td>
                    <td className="py-2.5 pl-2 text-right font-mono-num text-[#57534E]">
                      {r.real_votes + r.decoy_votes}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
