import React, { useState } from "react";
import { Eye, EyeOff, Lock, ShieldCheck, UserPlus, X } from "lucide-react";
import { loginWithPassword, registerAccount, setAuthToken, setSessionId } from "../api";
import type { AuthUser } from "../types";

interface Props {
  open: boolean;
  reason?: string;
  onClose: () => void;
  onAuthenticated: (payload: { user: AuthUser; session_id: string; sync_code: string }) => void;
}

export const AuthModal: React.FC<Props> = ({ open, reason, onClose, onAuthenticated }) => {
  const [mode, setMode] = useState<"register" | "login">("register");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res =
        mode === "register"
          ? await registerAccount(email.trim(), password, displayName.trim())
          : await loginWithPassword(email.trim(), password);
      setAuthToken(res.token);
      setSessionId(res.session_id);
      onAuthenticated({
        user: res.user,
        session_id: res.session_id,
        sync_code: res.sync_code,
      });
      setPassword("");
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-black/45 backdrop-blur-[2px]" onClick={onClose} />
      <div className="relative z-10 w-full max-w-md bg-white border border-[#E6DFD3] rounded-3xl shadow-2xl overflow-hidden">
        <div className="px-6 pt-6 pb-4 bg-[#FAF8F4] border-b border-[#EFEAE0] flex items-start justify-between gap-3">
          <div>
            <div className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#312E81]">
              <Lock className="w-3.5 h-3.5" /> Free Jadhagam Lab Account
            </div>
            <h2 className="text-2xl font-medium text-[#171614] mt-1">
              {mode === "register" ? "Create your free account" : "Welcome back"}
            </h2>
            {reason && <p className="text-xs text-[#C2410C] font-medium mt-1">{reason}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg text-[#78716C] hover:bg-white cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-4">
          {/* Mode Toggle */}
          <div className="grid grid-cols-2 bg-[#F5F1E9] p-1 rounded-xl text-xs font-semibold">
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError(null);
              }}
              className={`py-2 rounded-lg transition cursor-pointer ${
                mode === "register" ? "bg-white text-[#312E81] shadow-xs" : "text-[#6B655D]"
              }`}
            >
              Create Account
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError(null);
              }}
              className={`py-2 rounded-lg transition cursor-pointer ${
                mode === "login" ? "bg-white text-[#312E81] shadow-xs" : "text-[#6B655D]"
              }`}
            >
              Sign In
            </button>
          </div>

          {/* Value Props */}
          <div className="text-[11px] text-[#57534E] bg-[#FAF8F4] border border-[#EFEAE0] rounded-xl p-3 space-y-1">
            <div>✓ Download printable <strong>Full Jadhagam &amp; Matchmaking Reports</strong></div>
            <div>✓ Keep &amp; sync your <strong>Session History &amp; Blind Tests</strong> across devices</div>
            <div>✓ Unlock <strong>20 AI Copilot questions</strong> per session</div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-3">
            {mode === "register" && (
              <div>
                <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#78716C] mb-1">
                  Display Name (optional)
                </label>
                <input
                  type="text"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  placeholder="e.g. Sriram"
                  maxLength={40}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-[#E2DBD0] text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/25 focus:border-indigo-700"
                />
              </div>
            )}

            <div>
              <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#78716C] mb-1">
                Email Address
              </label>
              <input
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full px-3.5 py-2.5 rounded-xl border border-[#E2DBD0] text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/25 focus:border-indigo-700"
              />
            </div>

            <div>
              <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#78716C] mb-1">
                Password {mode === "register" && <span className="font-normal text-[#8C857B]">(min 8 characters)</span>}
              </label>
              <div className="relative">
                <input
                  type={showPw ? "text" : "password"}
                  required
                  minLength={mode === "register" ? 8 : 1}
                  autoComplete={mode === "register" ? "new-password" : "current-password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-3.5 pr-10 py-2.5 rounded-xl border border-[#E2DBD0] text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/25 focus:border-indigo-700"
                />
                <button
                  type="button"
                  onClick={() => setShowPw((v) => !v)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-[#8C857B] hover:text-[#171614] cursor-pointer"
                  aria-label="Toggle password visibility"
                >
                  {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {error && (
              <div className="p-2.5 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 rounded-xl bg-[#312E81] hover:bg-[#242164] text-white text-sm font-semibold inline-flex items-center justify-center gap-2 shadow-sm transition cursor-pointer disabled:opacity-60"
            >
              <UserPlus className="w-4 h-4" />
              {loading
                ? "Please wait..."
                : mode === "register"
                ? "Create Free Account"
                : "Sign In"}
            </button>
          </form>

          <div className="flex items-center justify-center gap-1.5 text-[11px] text-[#8C857B]">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-700" />
            Passwords hashed with scrypt · Your birth details stay out of analytics
          </div>
        </div>
      </div>
    </div>
  );
};
