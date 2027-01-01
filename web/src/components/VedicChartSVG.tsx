import React from "react";
import type { PlanetDetail } from "../types";

const SIGN_SHORT = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"];
const PLANET_SHORT: Record<string, string> = {
  Sun: "Su",
  Moon: "Mo",
  Mars: "Ma",
  Mercury: "Me",
  Jupiter: "Ju",
  Venus: "Ve",
  Saturn: "Sa",
  Rahu: "Ra",
  Ketu: "Ke",
};

// South Indian fixed-sign grid coordinates: signIndex (0=Aries..11=Pisces) -> [col, row]
const SOUTH_POS: [number, number][] = [
  [1, 0], // 0 Aries
  [2, 0], // 1 Taurus
  [3, 0], // 2 Gemini
  [3, 1], // 3 Cancer
  [3, 2], // 4 Leo
  [3, 3], // 5 Virgo
  [2, 3], // 6 Libra
  [1, 3], // 7 Scorpio
  [0, 3], // 8 Sagittarius
  [0, 2], // 9 Capricorn
  [0, 1], // 10 Aquarius
  [0, 0], // 11 Pisces
];

// North Indian fixed-house polygon centers (house 1..12) in 400x400 viewBox
const NORTH_CENTERS: [number, number][] = [
  [200, 95],  // H1 top center
  [100, 45],  // H2 top-left upper
  [45, 100],  // H3 left upper
  [100, 200], // H4 left center
  [45, 300],  // H5 left lower
  [100, 355], // H6 bottom-left
  [200, 305], // H7 bottom center
  [300, 355], // H8 bottom-right
  [355, 300], // H9 right lower
  [300, 200], // H10 right center
  [355, 100], // H11 right upper
  [300, 45],  // H12 top-right upper
];

interface Props {
  title: string;
  subtitle?: string;
  lagnaRasi: number;
  planets: Record<string, PlanetDetail>;
  style?: "south" | "north";
  selectedHouse?: number | null;
  onSelectHouse?: (house: number) => void;
  compact?: boolean;
}

function planetColor(dignity?: string): string {
  if (dignity === "exalted" || dignity === "own sign") return "#047857"; // emerald-700
  if (dignity === "debilitated") return "#B91C1C"; // red-700
  return "#1E1B4B"; // indigo-950
}

export const VedicChartSVG: React.FC<Props> = ({
  title,
  subtitle,
  lagnaRasi,
  planets,
  style = "south",
  selectedHouse,
  onSelectHouse,
  compact = false,
}) => {
  // Group planets by rasi (0..11)
  const bySign: Record<number, { name: string; detail: PlanetDetail }[]> = {};
  for (let i = 0; i < 12; i++) bySign[i] = [];
  Object.entries(planets).forEach(([name, detail]) => {
    if (bySign[detail.rasi]) {
      bySign[detail.rasi].push({ name, detail });
    }
  });

  if (style === "north") {
    return (
      <svg
        viewBox="0 0 400 400"
        className={`w-full h-auto select-none ${compact ? "max-w-[260px]" : "max-w-[380px]"} mx-auto`}
      >
        <rect x="4" y="4" width="392" height="392" rx="14" fill="#FFFDF9" stroke="#D7CEBE" strokeWidth="2" />
        {/* North Indian diamond lines */}
        <line x1="4" y1="4" x2="396" y2="396" stroke="#D7CEBE" strokeWidth="1.5" />
        <line x1="396" y1="4" x2="4" y2="396" stroke="#D7CEBE" strokeWidth="1.5" />
        <polygon points="200,4 396,200 200,396 4,200" fill="none" stroke="#C5B9A5" strokeWidth="1.75" />

        {Array.from({ length: 12 }, (_, idx) => {
          const house = idx + 1;
          const sign = (lagnaRasi + idx) % 12;
          const [cx, cy] = NORTH_CENTERS[idx];
          const occ = bySign[sign] || [];
          const isSel = selectedHouse === house;
          return (
            <g
              key={house}
              onClick={() => onSelectHouse?.(house)}
              className={onSelectHouse ? "cursor-pointer" : ""}
            >
              {isSel && (
                <circle cx={cx} cy={cy} r={compact ? 26 : 34} fill="#E0E7FF" opacity="0.65" />
              )}
              <text
                x={cx}
                y={cy - (occ.length > 0 ? 14 : 2)}
                textAnchor="middle"
                className="font-mono-num"
                fontSize={compact ? 10 : 11}
                fill={house === 1 ? "#C2410C" : "#8C857B"}
                fontWeight={house === 1 ? 700 : 500}
              >
                {house === 1 ? `Asc · ${SIGN_SHORT[sign]}` : `${sign + 1} ${SIGN_SHORT[sign]}`}
              </text>
              {occ.map((p, pi) => {
                const colOffset = occ.length > 3 ? (pi % 2 === 0 ? -16 : 16) : 0;
                const rowIdx = occ.length > 3 ? Math.floor(pi / 2) : pi;
                return (
                  <text
                    key={p.name}
                    x={cx + colOffset}
                    y={cy + 4 + rowIdx * 14}
                    textAnchor="middle"
                    fontSize={compact ? 11 : 12.5}
                    fontWeight={600}
                    fill={planetColor(p.detail.dignity)}
                  >
                    {PLANET_SHORT[p.name] || p.name.slice(0, 2)}
                    {p.detail.retrograde ? "ᴿ" : ""}
                  </text>
                );
              })}
            </g>
          );
        })}
      </svg>
    );
  }

  // South Indian Chart (4x4 fixed sign ring)
  const cell = 96;
  const pad = 8;
  return (
    <svg
      viewBox="0 0 400 400"
      className={`w-full h-auto select-none ${compact ? "max-w-[260px]" : "max-w-[380px]"} mx-auto`}
    >
      <rect x={pad} y={pad} width={cell * 4} height={cell * 4} rx="14" fill="#FFFDF9" stroke="#D7CEBE" strokeWidth="2" />

      {/* 12 Sign Cells */}
      {SOUTH_POS.map(([col, row], sign) => {
        const x = pad + col * cell;
        const y = pad + row * cell;
        const house = ((sign - lagnaRasi + 12) % 12) + 1;
        const isLagna = sign === lagnaRasi;
        const isSel = selectedHouse === house;
        const occ = bySign[sign] || [];

        return (
          <g
            key={sign}
            onClick={() => onSelectHouse?.(house)}
            className={onSelectHouse ? "cursor-pointer" : ""}
          >
            <rect
              x={x}
              y={y}
              width={cell}
              height={cell}
              fill={isSel ? "#EEF2FF" : isLagna ? "#FFF7ED" : "#FFFDF9"}
              stroke="#DDD4C5"
              strokeWidth="1.25"
            />
            {/* Traditional Lagna diagonal slash in top-left corner */}
            {isLagna && (
              <>
                <line x1={x} y1={y + 20} x2={x + 20} y2={y} stroke="#C2410C" strokeWidth="1.75" />
                <line x1={x} y1={y + 27} x2={x + 27} y2={y} stroke="#C2410C" strokeWidth="1" opacity="0.6" />
              </>
            )}

            {/* Sign & House micro-labels */}
            <text
              x={x + cell - 6}
              y={y + 15}
              textAnchor="end"
              fontSize="10"
              className="font-mono-num"
              fill={isLagna ? "#C2410C" : "#9C9489"}
              fontWeight={isLagna ? 700 : 500}
            >
              {SIGN_SHORT[sign]}
            </text>
            <text
              x={x + 6}
              y={y + cell - 6}
              textAnchor="start"
              fontSize="9.5"
              className="font-mono-num"
              fill="#B3AA9E"
            >
              H{house}
            </text>
            {isLagna && (
              <text
                x={x + cell - 6}
                y={y + cell - 6}
                textAnchor="end"
                fontSize="9.5"
                fontWeight={700}
                fill="#C2410C"
              >
                ASC
              </text>
            )}

            {/* Planets inside the sign */}
            {occ.map((p, idx) => {
              const px = x + (idx % 2 === 0 ? 28 : 66);
              const py = y + 36 + Math.floor(idx / 2) * 18;
              return (
                <text
                  key={p.name}
                  x={px}
                  y={py}
                  textAnchor="middle"
                  fontSize={compact ? 12 : 13}
                  fontWeight={600}
                  fill={planetColor(p.detail.dignity)}
                >
                  {PLANET_SHORT[p.name] || p.name.slice(0, 2)}
                  {p.detail.retrograde ? "ᴿ" : ""}
                </text>
              );
            })}
          </g>
        );
      })}

      {/* Center 2x2 Panel */}
      <rect
        x={pad + cell}
        y={pad + cell}
        width={cell * 2}
        height={cell * 2}
        fill="#FAF7F1"
        stroke="#DDD4C5"
        strokeWidth="1.25"
      />
      <text
        x="200"
        y="192"
        textAnchor="middle"
        className="font-editorial"
        fontSize={compact ? 17 : 20}
        fontWeight={600}
        fill="#171614"
      >
        {title}
      </text>
      {subtitle && (
        <text
          x="200"
          y="214"
          textAnchor="middle"
          fontSize={compact ? 10.5 : 11.5}
          className="font-mono-num"
          fill="#6B655D"
        >
          {subtitle}
        </text>
      )}
      <text
        x="200"
        y="238"
        textAnchor="middle"
        fontSize="9.5"
        fill="#9C9489"
      >
        Sidereal · Lahiri
      </text>
    </svg>
  );
};
