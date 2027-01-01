import React, { useEffect, useRef, useState } from "react";
import { MapPin, X } from "lucide-react";
import { searchPlaces } from "../api";
import type { PlaceOption } from "../types";

interface Props {
  value: string;
  onChange: (label: string, option?: PlaceOption) => void;
  placeholder?: string;
  compact?: boolean;
}

export const PlaceAutocomplete: React.FC<Props> = ({
  value,
  onChange,
  placeholder = "Birth city (e.g. Chennai, London)",
  compact = false,
}) => {
  const [query, setQuery] = useState(value);
  const [options, setOptions] = useState<PlaceOption[]>([]);
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setQuery(value);
  }, [value]);

  useEffect(() => {
    if (!open) return;
    let active = true;
    const timer = setTimeout(() => {
      searchPlaces(query)
        .then((res) => {
          if (active) setOptions(res);
        })
        .catch(() => {});
    }, 120);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [query, open]);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  return (
    <div ref={containerRef} className="relative w-full">
      <div className="relative flex items-center">
        <MapPin className="w-4 h-4 text-[#8C857B] absolute left-3 pointer-events-none" />
        <input
          type="text"
          value={query}
          onFocus={(e) => {
            setOpen(true);
            e.target.select();
          }}
          onChange={(e) => {
            setQuery(e.target.value);
            onChange(e.target.value);
            setOpen(true);
          }}
          placeholder={placeholder}
          className={`w-full pl-9 pr-8 bg-white border border-[#E2DBD0] rounded-lg text-sm text-[#171614] placeholder:text-[#9C9489] focus:outline-none focus:ring-2 focus:ring-indigo-500/25 focus:border-indigo-700 transition ${
            compact ? "py-1.5" : "py-2"
          }`}
        />
        {query && (
          <button
            type="button"
            onClick={() => {
              setQuery("");
              onChange("");
              setOpen(true);
            }}
            aria-label="Clear city"
            className="absolute right-2 p-0.5 rounded text-[#9C9489] hover:text-[#171614] cursor-pointer"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        )}
      </div>
      {open && options.length > 0 && (
        <div className="absolute z-40 mt-1 w-full bg-white border border-[#E2DBD0] rounded-xl shadow-lg max-h-56 overflow-y-auto py-1">
          {options.map((opt) => (
            <button
              key={opt.key}
              type="button"
              onClick={() => {
                setQuery(opt.name);
                onChange(opt.name, opt);
                setOpen(false);
              }}
              className="w-full text-left px-3 py-2 text-sm hover:bg-[#F5F1E9] flex items-center justify-between gap-2 transition"
            >
              <span className="font-medium text-[#171614]">{opt.label}</span>
              <span className="text-[11px] font-mono-num text-[#8C857B]">
                UTC{opt.tz >= 0 ? `+${opt.tz}` : opt.tz}
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
};
