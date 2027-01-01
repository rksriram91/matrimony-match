import React, { useState } from "react";
import {
  BookmarkPlus,
  Check,
  Copy,
  FlaskConical,
  KeyRound,
  Link2,
  LogOut,
  ShieldCheck,
  Trash2,
  UserCheck,
  X,
} from "lucide-react";
import type { BirthInput, SavedProfile, SessionHistoryResponse } from "../types";

interface Props {
  open: boolean;
  onClose: () => void;
  session: SessionHistoryResponse | null;
  currentBirth: BirthInput;
  savedProfiles: SavedProfile[];
  onSaveCurrentProfile: () => void;
  onLoadProfile: (profile: SavedProfile) => void;
  onDeleteProfile: (id: string) => void;
  onUpdateHandle: (handle: string) => Promise<void>;
  onRestoreCode: (code: string) => Promise<void>;
  onStartFreshSession: () => Promise<void>;
}

export const SessionDrawer: React.FC<Props> = ({
  open,
  onClose,
  session,
  currentBirth,
  savedProfiles,
  onSaveCurrentProfile,
  onLoadProfile,
  onDeleteProfile,
  onUpdateHandle,
  onRestoreCode,
  onStartFreshSession,
}) => {
  const [handleInput, setHandleInput] = useState(session?.display_handle || "");
  const [handleSaved, setHandleSaved] = useState(false);
  const [restoreInput, setRestoreInput] = useState("");
  const [restoreError, setRestoreError] = useState<string | null>(null);
  const [restoreOk, setRestoreOk] = useState(false);
  const [restoring, setRestoring] = useState(false);
  const [copiedCode, setCopiedCode] = useState(false);
  const [copiedLink, setCopiedLink] = useState(false);

  if (!open) return null;

  const syncCode = session?.sync_code || "Generating...";
  const magicLink =
    typeof window !== "undefined" && session?.sync_code
      ? `${window.location.origin}/?session=${encodeURIComponent(session.sync_code)}`
      : "";

  const handleSaveNickname = async (e: React.FormEvent) => {
    e.preventDefault();
    await onUpdateHandle(handleInput);
    setHandleSaved(true);
    setTimeout(() => setHandleSaved(false), 1800);
  };

  const handleRestore = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!restoreInput.trim()) return;
    setRestoring(true);
    setRestoreError(null);
    setRestoreOk(false);
    try {
      await onRestoreCode(restoreInput.trim());
      setRestoreInput("");
      setRestoreOk(true);
      setTimeout(() => setRestoreOk(false), 2500);
    } catch (err) {
      setRestoreError(err instanceof Error ? err.message : "Could not find that sync code.");
    } finally {
      setRestoring(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/35 backdrop-blur-[2px]"
        onClick={onClose}
      />

      {/* Drawer Panel */}
      <aside className="relative z-10 w-full max-w-md bg-[#FAF8F4] h-full shadow-2xl border-l border-[#E6DFD3] flex flex-col overflow-hidden">
        <div className="px-5 py-4 bg-white border-b border-[#E6DFD3] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-xl bg-indigo-50 text-[#312E81] flex items-center justify-center">
              <KeyRound className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-[#171614] leading-tight">
                Your Session &amp; History
              </h2>
              <p className="text-[11px] text-[#78716C]">
                No password required · Sync across devices
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-[#78716C] hover:bg-[#F5F1E9] hover:text-[#171614] cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5 space-y-5">
          {/* Sync Code & Magic Link Card */}
          <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-[#312E81]">
                Session Sync Code
              </span>
              <span className="inline-flex items-center gap-1 text-[10px] font-medium text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full">
                <ShieldCheck className="w-3 h-3" /> Zero PII stored
              </span>
            </div>

            <div className="flex items-center justify-between bg-[#FAF8F4] border border-[#E6DFD3] rounded-xl px-3.5 py-2.5">
              <span className="font-mono-num text-base font-bold tracking-wider text-[#171614]">
                {syncCode}
              </span>
              <button
                type="button"
                onClick={() => {
                  navigator.clipboard?.writeText(syncCode);
                  setCopiedCode(true);
                  setTimeout(() => setCopiedCode(false), 1800);
                }}
                className="inline-flex items-center gap-1 text-xs font-semibold text-[#312E81] hover:underline cursor-pointer"
              >
                {copiedCode ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                {copiedCode ? "Copied" : "Copy"}
              </button>
            </div>

            <button
              type="button"
              onClick={() => {
                if (!magicLink) return;
                navigator.clipboard?.writeText(magicLink);
                setCopiedLink(true);
                setTimeout(() => setCopiedLink(false), 2000);
              }}
              className="w-full py-2 px-3 rounded-xl bg-[#312E81] hover:bg-[#252269] text-white text-xs font-semibold flex items-center justify-center gap-1.5 transition cursor-pointer"
            >
              {copiedLink ? <Check className="w-3.5 h-3.5" /> : <Link2 className="w-3.5 h-3.5" />}
              {copiedLink ? "Magic Restore Link Copied!" : "Copy Magic Restore Link (Open on Phone)"}
            </button>

            <p className="text-[11px] text-[#78716C] leading-snug">
              Open that link on your Android phone or any browser to immediately restore your past Blind Test scores and claim ratings.
            </p>

            {/* Optional Nickname */}
            <form onSubmit={handleSaveNickname} className="pt-2 border-t border-[#F2ECE2] flex gap-2">
              <input
                type="text"
                value={handleInput}
                onChange={(e) => setHandleInput(e.target.value)}
                placeholder="Optional label (e.g. @sriram)"
                maxLength={40}
                className="flex-1 px-3 py-1.5 rounded-lg border border-[#E2DBD0] text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500/25"
              />
              <button
                type="submit"
                className="px-3 py-1.5 rounded-lg bg-[#F5F1E9] hover:bg-[#EAE3D5] text-[#171614] text-xs font-semibold cursor-pointer inline-flex items-center gap-1"
              >
                {handleSaved ? <Check className="w-3.5 h-3.5 text-emerald-700" /> : <UserCheck className="w-3.5 h-3.5" />}
                {handleSaved ? "Saved" : "Save"}
              </button>
            </form>
          </div>

          {/* Personal Experiment Summary */}
          {session && (
            <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4 space-y-3">
              <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[#57534E]">
                <FlaskConical className="w-3.5 h-3.5 text-[#312E81]" />
                Your Experiment Stats
              </div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="p-2.5 rounded-xl bg-[#FAF8F4]">
                  <div className="text-lg font-bold font-mono-num text-[#171614]">
                    {session.stats.total_votes}
                  </div>
                  <div className="text-[10px] text-[#78716C]">Claims Rated</div>
                </div>
                <div className="p-2.5 rounded-xl bg-indigo-50/70">
                  <div className="text-lg font-bold font-mono-num text-[#312E81]">
                    {session.stats.real_accuracy_pct !== null ? `${session.stats.real_accuracy_pct}%` : "—"}
                  </div>
                  <div className="text-[10px] text-indigo-900">Real Chart %</div>
                </div>
                <div className="p-2.5 rounded-xl bg-[#FAF8F4]">
                  <div className="text-lg font-bold font-mono-num text-[#57534E]">
                    {session.stats.decoy_accuracy_pct !== null ? `${session.stats.decoy_accuracy_pct}%` : "—"}
                  </div>
                  <div className="text-[10px] text-[#78716C]">Decoy %</div>
                </div>
              </div>

              {session.blind_tests.length > 0 && (
                <div className="space-y-1.5 pt-1">
                  <div className="text-[11px] font-semibold text-[#78716C]">
                    Past Blind Tests ({session.blind_tests.length})
                  </div>
                  {session.blind_tests.slice(0, 5).map((bt) => (
                    <div
                      key={bt.test_id}
                      className="flex items-center justify-between text-xs px-3 py-2 rounded-lg bg-[#FAF8F4] border border-[#EFEAE0]"
                    >
                      <div>
                        <span className="font-mono-num font-semibold text-[#312E81]">
                          {bt.real_score_pct}%
                        </span>{" "}
                        <span className="text-[#8C857B]">vs</span>{" "}
                        <span className="font-mono-num text-[#57534E]">{bt.decoy_score_pct}%</span>
                        <div className="text-[10px] text-[#8C857B] truncate max-w-[180px]">
                          {bt.decoy_shift_desc || bt.created_at.slice(0, 10)}
                        </div>
                      </div>
                      <span
                        className={`text-xs font-mono-num font-bold px-2 py-0.5 rounded-md ${
                          bt.lift_pct > 0
                            ? "bg-emerald-100 text-emerald-800"
                            : bt.lift_pct < 0
                            ? "bg-rose-100 text-rose-800"
                            : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {bt.lift_pct >= 0 ? `+${bt.lift_pct}%` : `${bt.lift_pct}%`}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Saved Birth Profiles (Local Device Only) */}
          <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-xs font-semibold uppercase tracking-wider text-[#57534E]">
                  Saved Charts (On This Device)
                </div>
                <p className="text-[10px] text-[#8C857B]">
                  Stored only in your browser — never uploaded to our DB
                </p>
              </div>
              <button
                type="button"
                onClick={onSaveCurrentProfile}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-[#171614] hover:bg-[#2F2D2A] text-white text-[11px] font-semibold cursor-pointer"
              >
                <BookmarkPlus className="w-3.5 h-3.5" /> Save Current
              </button>
            </div>

            {savedProfiles.length === 0 ? (
              <p className="text-xs text-[#8C857B] bg-[#FAF8F4] rounded-xl p-3">
                Save charts for yourself, family, or friends to switch between them in 1 click (currently loaded: <strong>{currentBirth.name || "Explorer"}</strong>).
              </p>
            ) : (
              <div className="space-y-1.5">
                {savedProfiles.map((p) => (
                  <div
                    key={p.id}
                    className="flex items-center justify-between gap-2 px-3 py-2 rounded-xl bg-[#FAF8F4] border border-[#EFEAE0]"
                  >
                    <button
                      type="button"
                      onClick={() => {
                        onLoadProfile(p);
                        onClose();
                      }}
                      className="text-left flex-1 cursor-pointer group"
                    >
                      <div className="text-xs font-semibold text-[#171614] group-hover:text-[#312E81]">
                        {p.label}
                      </div>
                      <div className="text-[10px] font-mono-num text-[#78716C]">
                        {p.birth.dob} · {p.birth.time} · {p.birth.place}
                      </div>
                    </button>
                    <button
                      type="button"
                      onClick={() => onDeleteProfile(p.id)}
                      className="p-1.5 rounded-lg text-[#9C9489] hover:text-rose-600 hover:bg-rose-50 cursor-pointer"
                      title="Remove saved profile"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Restore Existing Session */}
          <div className="bg-white border border-[#E6DFD3] rounded-2xl p-4 space-y-3">
            <div className="text-xs font-semibold uppercase tracking-wider text-[#57534E]">
              Resume a Previous Session
            </div>
            <form onSubmit={handleRestore} className="flex gap-2">
              <input
                type="text"
                value={restoreInput}
                onChange={(e) => setRestoreInput(e.target.value)}
                placeholder="Enter code (JLAB-XXXX-XXXX)"
                className="flex-1 px-3 py-2 rounded-lg border border-[#E2DBD0] text-xs font-mono-num uppercase focus:outline-none focus:ring-2 focus:ring-indigo-500/25"
              />
              <button
                type="submit"
                disabled={restoring}
                className="px-3.5 py-2 rounded-lg bg-[#312E81] hover:bg-[#252269] text-white text-xs font-semibold cursor-pointer disabled:opacity-60"
              >
                {restoring ? "..." : "Restore"}
              </button>
            </form>
            {restoreError && <p className="text-xs text-rose-600">{restoreError}</p>}
            {restoreOk && (
              <p className="text-xs text-emerald-700 font-medium">
                Session restored! Your past ratings and Blind Tests are loaded.
              </p>
            )}

            <div className="pt-2 border-t border-[#F2ECE2]">
              <button
                type="button"
                onClick={onStartFreshSession}
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#78716C] hover:text-rose-700 cursor-pointer"
              >
                <LogOut className="w-3.5 h-3.5" /> Start a fresh anonymous session
              </button>
            </div>
          </div>
        </div>
      </aside>
    </div>
  );
};
