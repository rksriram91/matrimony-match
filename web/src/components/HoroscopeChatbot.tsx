import React, { useEffect, useRef, useState } from "react";
import {
  FileText,
  Lock,
  MessageCircle,
  Send,
  Sparkles,
  UserCheck,
  X,
} from "lucide-react";
import { fetchChatStatus, loginAccount, sendChatMessage, setSessionId } from "../api";
import type { BirthInput, ChatQuota } from "../types";

interface Props {
  birth: BirthInput;
  onAccountLinked: (sessionId: string) => void;
}

interface Msg {
  id: string;
  role: "user" | "assistant";
  content: string;
  mode?: "open_model" | "local_grounded";
}

const STARTER_PROMPTS = [
  "What does my current Mahadasha favor?",
  "Explain my D9 Navamsa & marriage",
  "Why does D60 need second-level accuracy?",
  "How does the Blind Test beat the Barnum effect?",
];

export const HoroscopeChatbot: React.FC<Props> = ({ birth, onAccountLinked }) => {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<Msg[]>([
    {
      id: "welcome",
      role: "assistant",
      content:
        "Hi! Ask me anything about your computed Jadhagam (D1–D60, current Dasha, Yogas, Mangal Dosha) or how any feature of Jadhagam Lab works.",
    },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [quota, setQuota] = useState<ChatQuota | null>(null);
  const [modelLabel, setModelLabel] = useState("Open Model");
  const [llmConfigured, setLlmConfigured] = useState(false);
  const [showLoginForm, setShowLoginForm] = useState(false);
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [authLoading, setAuthLoading] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [lastContext, setLastContext] = useState<string | null>(null);
  const [showContext, setShowContext] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    fetchChatStatus()
      .then((res) => {
        setQuota(res.quota);
        setModelLabel(res.model);
        setLlmConfigured(res.llm_configured);
        if (res.quota.requires_login) setShowLoginForm(true);
      })
      .catch(() => {});
  }, [open]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, open, showLoginForm]);

  const ask = async (text: string) => {
    const q = text.trim();
    if (!q || sending) return;
    if (quota?.requires_login) {
      setShowLoginForm(true);
      return;
    }

    const userMsg: Msg = { id: `u_${Date.now()}`, role: "user", content: q };
    const nextHistory = [...messages.slice(-6), userMsg].map((m) => ({
      role: m.role,
      content: m.content,
    }));
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setSending(true);

    try {
      const res = await sendChatMessage(birth, q, nextHistory.slice(0, -1));
      setQuota(res.quota);
      if (res.context_preview) setLastContext(res.context_preview);
      setMessages((prev) => [
        ...prev,
        {
          id: `a_${Date.now()}`,
          role: "assistant",
          content: res.reply,
          mode: res.mode,
        },
      ]);
      if (res.quota.requires_login) {
        setShowLoginForm(true);
      }
    } catch (err) {
      const e = err as Error & { code?: string; quota?: ChatQuota };
      if (e.quota) setQuota(e.quota);
      if (e.code === "LOGIN_REQUIRED") {
        setShowLoginForm(true);
      } else {
        setMessages((prev) => [
          ...prev,
          { id: `e_${Date.now()}`, role: "assistant", content: e.message || "Something went wrong." },
        ]);
      }
    } finally {
      setSending(false);
    }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthLoading(true);
    setAuthError(null);
    try {
      const res = await loginAccount(email.trim(), displayName.trim());
      setSessionId(res.session_id);
      setQuota(res.quota);
      setShowLoginForm(false);
      onAccountLinked(res.session_id);
      setMessages((prev) => [
        ...prev,
        {
          id: `auth_${Date.now()}`,
          role: "assistant",
          content: `Signed in as ${res.user.display_name}! Your session (${res.sync_code}) is linked and you have ${res.quota.remaining} questions available.`,
        },
      ]);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Could not sign in.");
    } finally {
      setAuthLoading(false);
    }
  };

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="fixed bottom-20 md:bottom-6 right-4 sm:right-6 z-40 inline-flex items-center gap-2 px-4 py-3 rounded-full bg-[#312E81] hover:bg-[#242164] text-white text-xs sm:text-sm font-semibold shadow-lg transition cursor-pointer"
      >
        <MessageCircle className="w-4 h-4" />
        <span>Ask Jadhagam AI</span>
        <span className="text-[10px] font-mono-num px-1.5 py-0.5 rounded-full bg-white/15">
          Beta
        </span>
      </button>
    );
  }

  return (
    <div className="fixed bottom-20 md:bottom-6 right-3 sm:right-6 z-50 w-[calc(100vw-1.5rem)] max-w-md bg-white border border-[#DFD8CA] rounded-2xl shadow-2xl flex flex-col overflow-hidden max-h-[76vh]">
      {/* Header */}
      <div className="px-4 py-3 bg-[#312E81] text-white flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <div className="w-7 h-7 rounded-lg bg-white/15 flex items-center justify-center shrink-0">
            <Sparkles className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <div className="text-sm font-semibold leading-tight truncate">Jadhagam Lab Copilot</div>
            <div className="text-[10px] text-indigo-200 truncate font-mono-num">
              {llmConfigured ? modelLabel : "Grounded Mode · Ready for Groq/Vertex LLM"}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-1.5 shrink-0">
          {lastContext && (
            <button
              type="button"
              onClick={() => setShowContext((v) => !v)}
              title="Inspect the exact chart & rule facts sent to the LLM"
              className={`inline-flex items-center gap-1 text-[10px] font-mono-num px-2 py-0.5 rounded-full transition cursor-pointer ${
                showContext ? "bg-white text-[#312E81] font-bold" : "bg-white/15 hover:bg-white/25 text-white"
              }`}
            >
              <FileText className="w-3 h-3" />
              Context
            </button>
          )}
          {quota && (
            <span className="text-[10px] font-mono-num px-2 py-0.5 rounded-full bg-white/15">
              {quota.remaining}/{quota.limit} left
            </span>
          )}
          <button
            type="button"
            onClick={() => setOpen(false)}
            className="p-1 rounded-lg hover:bg-white/15 cursor-pointer"
            aria-label="Close chat"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Messages or Context Inspector */}
      {showContext && lastContext ? (
        <div className="flex-1 overflow-y-auto p-3.5 bg-[#171614] text-[#EAE4D9] font-mono-num text-[10.5px] leading-relaxed whitespace-pre-wrap">
          <div className="text-[10px] uppercase tracking-wider text-indigo-300 font-semibold mb-2">
            Exact Deterministic Bundle Sent to LLM ({lastContext.length.toLocaleString()} chars ≈ {Math.round(lastContext.length / 4).toLocaleString()} tokens)
          </div>
          {lastContext}
        </div>
      ) : (
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-4 space-y-3 bg-[#FAF8F4]">
        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
          >
            <div
              className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-xs sm:text-sm leading-relaxed whitespace-pre-wrap ${
                m.role === "user"
                  ? "bg-[#312E81] text-white rounded-br-sm"
                  : "bg-white border border-[#E6DFD3] text-[#171614] rounded-bl-sm"
              }`}
            >
              {m.content}
            </div>
          </div>
        ))}

        {sending && (
          <div className="flex justify-start">
            <div className="bg-white border border-[#E6DFD3] rounded-2xl px-3.5 py-2 text-xs text-[#78716C]">
              Reading your computed chart...
            </div>
          </div>
        )}

        {/* Starter chips on fresh conversation */}
        {messages.length <= 1 && !showLoginForm && (
          <div className="pt-1 flex flex-wrap gap-1.5">
            {STARTER_PROMPTS.map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => ask(p)}
                className="text-left text-[11px] px-2.5 py-1.5 rounded-xl bg-white border border-[#E2DBD0] hover:border-[#312E81] hover:text-[#312E81] text-[#57534E] transition cursor-pointer"
              >
                {p}
              </button>
            ))}
          </div>
        )}

        {/* Login Gate Card (triggers automatically when REQUIRE_CHAT_LOGIN=true after 3 Qs, or optional) */}
        {showLoginForm && (
          <form
            onSubmit={handleLogin}
            className="bg-white border border-indigo-200 rounded-2xl p-4 space-y-2.5 shadow-xs"
          >
            <div className="flex items-center gap-1.5 text-xs font-semibold text-[#312E81]">
              <Lock className="w-3.5 h-3.5" />
              {quota?.requires_login
                ? "Sign in to unlock 20 questions"
                : "Sign in to save & sync your session"}
            </div>
            <p className="text-[11px] text-[#6B655D]">
              Links your Sync Code across devices and unlocks 20 chat questions. Your birth data still stays out of analytics.
            </p>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="w-full px-3 py-2 rounded-lg border border-[#E2DBD0] text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500/25"
            />
            <input
              type="text"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              placeholder="First name or handle (optional)"
              className="w-full px-3 py-2 rounded-lg border border-[#E2DBD0] text-xs focus:outline-none focus:ring-2 focus:ring-indigo-500/25"
            />
            {authError && <p className="text-[11px] text-rose-600">{authError}</p>}
            <div className="flex gap-2">
              <button
                type="submit"
                disabled={authLoading}
                className="flex-1 py-2 rounded-lg bg-[#312E81] hover:bg-[#242164] text-white text-xs font-semibold inline-flex items-center justify-center gap-1.5 cursor-pointer disabled:opacity-60"
              >
                <UserCheck className="w-3.5 h-3.5" />
                {authLoading ? "Signing in..." : "Continue"}
              </button>
              {!quota?.requires_login && (
                <button
                  type="button"
                  onClick={() => setShowLoginForm(false)}
                  className="px-3 py-2 rounded-lg border border-[#E2DBD0] text-xs text-[#57534E] cursor-pointer"
                >
                  Later
                </button>
              )}
            </div>
          </form>
        )}
      </div>
      )}

      {/* Input Footer */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          ask(input);
        }}
        className="p-3 bg-white border-t border-[#E6DFD3] flex items-center gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={sending || Boolean(quota?.requires_login)}
          maxLength={450}
          placeholder={
            quota?.requires_login
              ? "Sign in above to continue chatting..."
              : "Ask about your chart or app features..."
          }
          className="flex-1 px-3 py-2 rounded-xl bg-[#FAF8F4] border border-[#E2DBD0] text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/25 disabled:opacity-60"
        />
        <button
          type="submit"
          disabled={sending || !input.trim() || Boolean(quota?.requires_login)}
          className="p-2.5 rounded-xl bg-[#312E81] hover:bg-[#242164] text-white transition cursor-pointer disabled:opacity-50"
          aria-label="Send message"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
};
