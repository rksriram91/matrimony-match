import React from "react";
import { Sparkles, Lock } from "lucide-react";
import type { BirthInput, Gender } from "../types";
import { PlaceAutocomplete } from "./PlaceAutocomplete";

interface Props {
  birth: BirthInput;
  onChange: (next: BirthInput) => void;
  onCompute: () => void;
  loading: boolean;
}

const DEMO_PRESETS: { label: string; data: BirthInput }[] = [
  {
    label: "Demo: Madurai '95",
    data: { name: "Priya", gender: "F", dob: "1995-06-14", time: "09:25", place: "Madurai" },
  },
  {
    label: "Demo: Chennai '93",
    data: { name: "Arjun", gender: "M", dob: "1993-11-08", time: "14:15", place: "Chennai" },
  },
  {
    label: "Demo: NYC '98",
    data: { name: "Maya", gender: "F", dob: "1998-03-22", time: "21:40", place: "New York" },
  },
];

export const BirthBar: React.FC<Props> = ({ birth, onChange, onCompute, loading }) => {
  return (
    <section className="bg-white border border-[#E6DFD3] rounded-2xl p-4 sm:p-5 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div className="flex items-center gap-2 text-xs text-[#6B655D]">
          <Lock className="w-3.5 h-3.5 text-emerald-700" />
          <span>
            <strong className="text-[#171614] font-semibold">Privacy-first:</strong> Your name, exact birth date &amp; time are used only to compute your chart — never stored in analytics.
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {DEMO_PRESETS.map((p) => (
            <button
              key={p.label}
              type="button"
              onClick={() => onChange(p.data)}
              className="text-[11px] font-medium px-2.5 py-1 rounded-full bg-[#F5F1E9] hover:bg-indigo-50 hover:text-indigo-900 text-[#57534E] transition cursor-pointer"
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          onCompute();
        }}
        className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-12 gap-3 items-end"
      >
        <div className="lg:col-span-2">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#78716C] mb-1">
            Label (optional)
          </label>
          <input
            type="text"
            value={birth.name}
            onChange={(e) => onChange({ ...birth, name: e.target.value })}
            placeholder="Your name"
            className="w-full px-3 py-2 bg-white border border-[#E2DBD0] rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/25 focus:border-indigo-700"
          />
        </div>

        <div className="lg:col-span-2">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#78716C] mb-1">
            Birth Date
          </label>
          <input
            type="date"
            required
            value={birth.dob}
            onChange={(e) => onChange({ ...birth, dob: e.target.value })}
            className="w-full px-3 py-2 bg-white border border-[#E2DBD0] rounded-lg text-sm font-mono-num focus:outline-none focus:ring-2 focus:ring-indigo-500/25 focus:border-indigo-700"
          />
        </div>

        <div className="lg:col-span-2">
          <div className="flex items-center justify-between mb-1">
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#78716C]">
              Birth Time
            </label>
            <label className="inline-flex items-center gap-1 text-[10px] font-medium text-[#57534E] cursor-pointer select-none">
              <input
                type="checkbox"
                checked={Boolean(birth.time_uncertain)}
                onChange={(e) =>
                  onChange({
                    ...birth,
                    time_uncertain: e.target.checked,
                    time: e.target.checked ? "12:00" : birth.time || "09:25",
                  })
                }
                className="rounded border-[#C9C1B4] text-[#312E81] focus:ring-indigo-500"
              />
              Unsure
            </label>
          </div>
          <input
            type="time"
            required={!birth.time_uncertain}
            disabled={Boolean(birth.time_uncertain)}
            value={birth.time_uncertain ? "12:00" : birth.time}
            onChange={(e) => onChange({ ...birth, time: e.target.value })}
            className="w-full px-3 py-2 bg-white border border-[#E2DBD0] rounded-lg text-sm font-mono-num focus:outline-none focus:ring-2 focus:ring-indigo-500/25 focus:border-indigo-700 disabled:bg-[#F5F1E9] disabled:text-[#9C9489]"
          />
        </div>

        <div className="lg:col-span-3">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#78716C] mb-1">
            Birthplace
          </label>
          <PlaceAutocomplete
            value={birth.place}
            onChange={(label, opt) =>
              onChange({
                ...birth,
                place: label,
                lat: opt?.lat,
                lon: opt?.lon,
                tz: opt?.tz,
              })
            }
          />
        </div>

        <div className="lg:col-span-1">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-[#78716C] mb-1">
            Gender
          </label>
          <select
            value={birth.gender}
            onChange={(e) => onChange({ ...birth, gender: e.target.value as Gender })}
            className="w-full px-2.5 py-2 bg-white border border-[#E2DBD0] rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/25 focus:border-indigo-700"
          >
            <option value="F">F</option>
            <option value="M">M</option>
            <option value="O">Other</option>
          </select>
        </div>

        <div className="lg:col-span-2">
          <button
            type="submit"
            disabled={loading}
            className="w-full py-2 px-4 rounded-lg bg-[#312E81] hover:bg-[#252269] text-white text-sm font-semibold flex items-center justify-center gap-2 shadow-sm transition cursor-pointer disabled:opacity-60"
          >
            <Sparkles className="w-4 h-4" />
            {loading ? "Computing..." : "Generate Chart"}
          </button>
        </div>
      </form>
    </section>
  );
};
