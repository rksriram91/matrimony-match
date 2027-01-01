import React from "react";
import { ArrowLeft, ArrowRight, BookOpen } from "lucide-react";

export interface GuideArticle {
  slug: string;
  path: string;
  tag: string;
  title: string;
  subtitle: string;
  ctaLabel: string;
  ctaPath: string;
  sections: { heading: string; body: string[] }[];
}

export const GUIDE_ARTICLES: GuideArticle[] = [
  {
    slug: "d60-shashtiamsa-time-accuracy",
    path: "/guides/d60-shashtiamsa-time-accuracy",
    tag: "Time Precision",
    title: "D60 Shashtiamsa Chart & Why Seconds of Birth-Time Accuracy Matter",
    subtitle:
      "Classical Parashari astrology treats D60 as the ultimate tie-breaker — yet its Ascendant flips roughly every 2 minutes. Here is the exact math.",
    ctaLabel: "Check Your Exact D60 Flip Margin in Seconds →",
    ctaPath: "/",
    sections: [
      {
        heading: "How D60 (Shashtiamsa) Divides the Sky",
        body: [
          "Each zodiac sign spans 30 degrees. The D60 (Shashtiamsa) chart divides every 30° sign into 60 equal slices of 0.5° (30 arcminutes) each.",
          "Because the Ascendant (Lagna) takes roughly 2 hours (~7,200 seconds) on average to traverse a single 30° sign, each 0.5° D60 slice lasts only ~120 seconds (2 minutes) — and even less for fast-rising signs at higher latitudes.",
        ],
      },
      {
        heading: "Why Hospital Memory (±5 Minutes) Breaks D60",
        body: [
          "If a family remembers a birth time rounded to the nearest 5 or 10 minutes ('around 9:30 AM'), a D60 Lagna can be off by 3 to 5 full signs — completely scrambling every house in the D60 chart.",
          "That is why Jadhagam Lab computes your exact local Lagna rising speed via Swiss Ephemeris at your birth latitude and shows your exact flip margins (-Xs earlier / +Ys later) in seconds on every divisional chart.",
        ],
      },
      {
        heading: "How to Use D60 Honestly",
        body: [
          "First verify whether your birth time comes from an accurate hospital record. Next, inspect your D60 Birth-Time Accuracy card on My Chart, and use the What If? simulator to test ±15 minute shifts to see which placements remain stable.",
        ],
      },
    ],
  },
  {
    slug: "shodashavarga-16-divisional-charts",
    path: "/guides/shodashavarga-16-divisional-charts",
    tag: "Vargas Guide",
    title: "Complete Guide to All 16 Shodashavarga Divisional Charts (D1 to D60)",
    subtitle:
      "Every Parashari divisional chart explained in plain English — what life domain it governs and how sensitive it is to birth-time error.",
    ctaLabel: "Explore All 16 Divisions Free on Your Chart →",
    ctaPath: "/",
    sections: [
      {
        heading: "The Core 4 Charts Most People Start With",
        body: [
          "D1 (Rasi) maps your overall life canvas and physical baseline (~2 hr Lagna window). D9 (Navamsa) evaluates marriage, partnership maturity, inner dharma, and true planetary strength (~13 min window).",
          "D10 (Dasamsa) magnifies career trajectory and public standing (~12 min window), while D12 (Dwadasamsa) focuses on parents, upbringing, and ancestral lineage (~10 min window).",
        ],
      },
      {
        heading: "The Full 16 Shodashavarga System",
        body: [
          "D2 (Hora) tracks wealth style; D3 (Drekkana) initiative & siblings; D4 (Chaturthamsa) home, property & foreign relocation; D7 (Saptamsa) children & creative legacy; D16 (Shodasamsa) comforts & vehicles; D20 (Vimsamsa) spirituality.",
          "D24 (Siddhamsa) covers formal education; D27 (Bhamsa) physical stamina; D30 (Trimsamsa) stress patterns & resilience; D40 (Khavedamsa) & D45 (Akshavedamsa) subtle maternal/paternal themes; and D60 (Shashtiamsa) fine karmic emphasis.",
        ],
      },
      {
        heading: "Why All 16 Are Free on Jadhagam Lab",
        body: [
          "Divisional math is deterministic astronomy, not a secret trade. Every user can inspect all 16 charts, read plain-English personalized takeaways, and rate whether each reading rings true.",
        ],
      },
    ],
  },
  {
    slug: "mangal-dosha-cancellation-parihara",
    path: "/guides/mangal-dosha-cancellation-parihara",
    tag: "Matchmaking",
    title: "Chevvai / Mangal Dosha Cancellation (Parihara) Rules Explained",
    subtitle:
      "Raw Mars-in-house checks falsely flag nearly half of all charts. Classical texts include clear cancellation rules that many automated websites ignore.",
    ctaLabel: "Run a Transparent Compatibility Check →",
    ctaPath: "/matchmaking",
    sections: [
      {
        heading: "What Triggers Raw Mangal / Kuja Dosha",
        body: [
          "Classically, Mars placed in the 1st, 2nd, 4th, 7th, 8th, or 12th house counted from Lagna, Moon, or Venus flags Chevvai/Mangal Dosha — traditionally associated with passion, assertiveness, or friction in partnership.",
        ],
      },
      {
        heading: "Primary Cancellation (Parihara) Conditions",
        body: [
          "According to Phaladeepika and classical Parashari commentary, Mangal Dosha is strongly cancelled or softened when Mars sits in its own sign (Aries/Scorpio), is exalted (Capricorn), acts as the Ascendant lord (Aries/Scorpio Lagna), sits in house-specific cancelling signs, or receives a benefic conjunction/aspect from Jupiter.",
          "Additionally, when both partners carry effective Mangal Dosha, the doshas balance each other out — and Papa Samyam evaluates overall malefic balance across Sun, Mars, Saturn, Rahu, and Ketu rather than fixating on Mars alone.",
        ],
      },
    ],
  },
  {
    slug: "barnum-effect-astrology-blind-test",
    path: "/guides/barnum-effect-astrology-blind-test",
    tag: "Methodology",
    title: "Testing Vedic Astrology Against the Barnum Effect",
    subtitle:
      "Why 'rate your horoscope' surveys prove nothing — and how a real-vs-decoy Blind Test isolates whether classical Jyotish rules actually beat chance.",
    ctaLabel: "Take the 60-Second Blind Test →",
    ctaPath: "/blind-test",
    sections: [
      {
        heading: "The Problem With Normal Horoscope Feedback",
        body: [
          "In 1948, psychologist Bertram Forer showed that people rate generic, flattering personality descriptions ~85% accurate even when everyone receives the exact same paragraph. Without a control group, any astrology app can claim high accuracy.",
        ],
      },
      {
        heading: "How Jadhagam Lab's Blind Test Works",
        body: [
          "When you start a Blind Test, our server computes your real sidereal chart AND a shifted counterfactual 'decoy' chart (different date, time, and city) whose triggered rules do not overlap with yours.",
          "We strip sign/house jargon so you cannot recognize your own Lagna or Rasi, shuffle 5 real claims with 5 decoy claims, and hold the answer key server-side until you finish voting. The headline scientific metric is Net Lift: Real Chart Accuracy % minus Decoy Control %.",
        ],
      },
      {
        heading: "Open, Zero-PII Empirical Evidence",
        body: [
          "Only anonymized rule IDs, domains, real-vs-decoy flags, and verdicts are stored — never your name, birth date, or birth time. Everyone can inspect live results in the Evidence Lab.",
        ],
      },
    ],
  },
];

interface Props {
  slug: string;
  onNavigate: (path: string) => void;
}

export const GuidesView: React.FC<Props> = ({ slug, onNavigate }) => {
  const article = GUIDE_ARTICLES.find((g) => g.slug === slug) || GUIDE_ARTICLES[0];

  return (
    <article className="max-w-3xl mx-auto space-y-6">
      <button
        type="button"
        onClick={() => onNavigate("/")}
        className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#57534E] hover:text-[#312E81] cursor-pointer"
      >
        <ArrowLeft className="w-3.5 h-3.5" /> Back to Jadhagam Lab
      </button>

      <div className="bg-white border border-[#E6DFD3] rounded-3xl p-6 sm:p-10 space-y-6 shadow-xs">
        <div className="space-y-2">
          <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#312E81] bg-indigo-50 px-2.5 py-1 rounded-full">
            <BookOpen className="w-3.5 h-3.5" /> {article.tag}
          </span>
          <h1 className="text-3xl sm:text-4xl font-medium text-[#171614] leading-tight">
            {article.title}
          </h1>
          <p className="text-base text-[#57534E] leading-relaxed">{article.subtitle}</p>
        </div>

        <div className="space-y-6 pt-2 border-t border-[#F0EAE0]">
          {article.sections.map((sec) => (
            <section key={sec.heading} className="space-y-2">
              <h2 className="text-xl font-semibold text-[#171614]">{sec.heading}</h2>
              {sec.body.map((para, i) => (
                <p key={i} className="text-sm sm:text-base text-[#3F3B36] leading-relaxed">
                  {para}
                </p>
              ))}
            </section>
          ))}
        </div>

        <div className="pt-4 border-t border-[#F0EAE0] flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            onClick={() => onNavigate(article.ctaPath)}
            className="px-5 py-2.5 rounded-xl bg-[#312E81] hover:bg-[#242164] text-white text-sm font-semibold inline-flex items-center gap-2 cursor-pointer"
          >
            {article.ctaLabel}
          </button>
        </div>
      </div>

      {/* Related Guides for Internal SEO Linking */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {GUIDE_ARTICLES.filter((g) => g.slug !== article.slug).map((g) => (
          <a
            key={g.slug}
            href={g.path}
            onClick={(e) => {
              e.preventDefault();
              onNavigate(g.path);
            }}
            className="bg-white border border-[#E6DFD3] hover:border-[#312E81] rounded-2xl p-4 transition group block"
          >
            <span className="text-[10px] font-semibold uppercase tracking-wider text-[#8C857B]">
              {g.tag}
            </span>
            <div className="text-sm font-semibold text-[#171614] group-hover:text-[#312E81] mt-1 flex items-center justify-between gap-2">
              <span>{g.title}</span>
              <ArrowRight className="w-4 h-4 shrink-0 opacity-60" />
            </div>
          </a>
        ))}
      </div>
    </article>
  );
};
