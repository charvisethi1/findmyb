"use client";

import { TAXONOMY } from "@/lib/discover/taxonomy";
import { SparkleIcon } from "./icons";

type Props = {
  top: string | null;
  sub: string | null;
  onTop: (slug: string | null) => void;
  onSub: (slug: string | null) => void;
};

// Category filter: app-icon style tiles for the top level, pills for the second level.
export function CategoryBar({ top, sub, onTop, onSub }: Props) {
  const current = TAXONOMY.find((c) => c.slug === top);

  return (
    <div>
      <div className="-mx-5 flex gap-4 overflow-x-auto px-5 pb-1 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
        <Tile label="For you" active={top === null} onClick={() => onTop(null)}>
          <span className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#0066CC] to-[#5E5CE6] text-white">
            <SparkleIcon className="h-6 w-6" />
          </span>
        </Tile>
        {TAXONOMY.map((c) => (
          <Tile key={c.slug} label={c.name} active={top === c.slug} onClick={() => onTop(top === c.slug ? null : c.slug)}>
            {/* eslint-disable-next-line @next/next/no-img-element -- remote sample photo */}
            <img src={c.image} alt="" className="h-full w-full object-cover" />
          </Tile>
        ))}
      </div>

      {current && (
        <div className="-mx-5 mt-4 flex gap-2 overflow-x-auto px-5 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
          <Pill active={sub === null} onClick={() => onSub(null)}>
            All {current.name.toLowerCase()}
          </Pill>
          {current.subs.map((s) => (
            <Pill key={s.slug} active={sub === s.slug} onClick={() => onSub(sub === s.slug ? null : s.slug)}>
              {s.name}
            </Pill>
          ))}
        </div>
      )}
    </div>
  );
}

function Tile({ label, active, onClick, children }: { label: string; active: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button type="button" onClick={onClick} aria-pressed={active} className="flex w-[68px] shrink-0 flex-col items-center gap-1.5">
      <span
        className={`h-[64px] w-[64px] overflow-hidden rounded-[18px] transition ${
          active ? "ring-2 ring-[#0066CC] ring-offset-2 ring-offset-[#f5f5f7]" : "opacity-95"
        }`}
      >
        {children}
      </span>
      <span className={`text-center text-[12px] leading-tight ${active ? "font-semibold text-neutral-900" : "text-neutral-600"}`}>
        {label}
      </span>
    </button>
  );
}

function Pill({ active, onClick, children }: { active: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      className={`shrink-0 rounded-full px-4 py-2 text-[14px] transition ${
        active ? "bg-neutral-900 text-white" : "bg-white text-neutral-700 shadow-[0_1px_2px_rgba(0,0,0,0.06)]"
      }`}
    >
      {children}
    </button>
  );
}
