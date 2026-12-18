"use client";

import { useMemo } from "react";
import type { Business } from "@/lib/discover/types";
import { SEARCH_IDEAS, search } from "@/lib/discover/search";
import { TAXONOMY, categoryName } from "@/lib/discover/taxonomy";
import { CloseIcon, PinIcon, SearchIcon, SparkleIcon } from "./icons";
import { priceLabel } from "./FeedCard";

type Props = {
  businesses: Business[];
  query: string;
  onQuery: (q: string) => void;
  onOpen: (id: string) => void;
  onBrowse: (topSlug: string) => void;
};

export function SearchView({ businesses, query, onQuery, onOpen, onBrowse }: Props) {
  const { results, understood } = useMemo(() => search(businesses, query), [businesses, query]);
  const hasQuery = query.trim().length > 0;

  return (
    <div>
      <h1 className="text-[34px] font-bold tracking-tight text-neutral-900">Search</h1>

      <label className="mt-4 flex items-center gap-2 rounded-2xl bg-white px-4 py-3 shadow-[0_1px_2px_rgba(0,0,0,0.06)] focus-within:ring-2 focus-within:ring-[#0066CC]/40">
        <SearchIcon className="h-5 w-5 text-neutral-400" />
        <input
          autoFocus
          value={query}
          onChange={(e) => onQuery(e.target.value)}
          placeholder="What are you looking for?"
          className="min-w-0 flex-1 bg-transparent text-[17px] text-neutral-900 outline-none placeholder:text-neutral-400"
          aria-label="Search businesses"
        />
        {hasQuery && (
          <button type="button" onClick={() => onQuery("")} aria-label="Clear search" className="flex h-6 w-6 items-center justify-center rounded-full bg-neutral-200 text-neutral-600">
            <CloseIcon className="h-3.5 w-3.5" />
          </button>
        )}
      </label>

      {!hasQuery ? (
        <>
          <h2 className="mt-8 text-[13px] font-semibold uppercase tracking-wide text-neutral-500">Try asking</h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {SEARCH_IDEAS.map((idea) => (
              <button
                key={idea}
                type="button"
                onClick={() => onQuery(idea)}
                className="flex items-center gap-1.5 rounded-full bg-white px-3.5 py-2 text-[14px] text-neutral-800 shadow-[0_1px_2px_rgba(0,0,0,0.06)]"
              >
                <SparkleIcon className="h-3.5 w-3.5 text-[#0066CC]" />
                {idea}
              </button>
            ))}
          </div>

          <h2 className="mt-8 text-[13px] font-semibold uppercase tracking-wide text-neutral-500">Browse</h2>
          <div className="mt-3 grid grid-cols-2 gap-3">
            {TAXONOMY.map((c) => (
              <button key={c.slug} type="button" onClick={() => onBrowse(c.slug)} className="relative aspect-[4/3] overflow-hidden rounded-[22px] text-left">
                {/* eslint-disable-next-line @next/next/no-img-element -- remote sample photo */}
                <img src={c.image} alt="" className="absolute inset-0 h-full w-full object-cover" />
                <span className="absolute inset-0 bg-gradient-to-t from-black/60 via-black/10 to-transparent" />
                <span className="absolute bottom-3 left-3.5 text-[17px] font-semibold text-white">{c.name}</span>
              </button>
            ))}
          </div>
        </>
      ) : (
        <>
          {(understood.categories.length > 0 || understood.area) && (
            <div className="mt-4 flex flex-wrap items-center gap-1.5">
              <span className="text-[13px] text-neutral-500">Looking in</span>
              {understood.categories.map((slug) => (
                <span key={slug} className="rounded-full bg-[#0066CC]/10 px-2.5 py-1 text-[13px] font-medium text-[#0066CC]">
                  {categoryName(slug)}
                </span>
              ))}
              {understood.area && (
                <span className="flex items-center gap-1 rounded-full bg-neutral-900/5 px-2.5 py-1 text-[13px] font-medium text-neutral-700">
                  <PinIcon className="h-3.5 w-3.5" />
                  In {understood.area}
                </span>
              )}
            </div>
          )}

          <p className="mt-5 text-[13px] text-neutral-500">
            {results.length === 0 ? "No places match yet." : `${results.length} ${results.length === 1 ? "place" : "places"}`}
          </p>
          <ul className="mt-2 space-y-2">
            {results.map((b) => (
              <li key={b.id}>
                <button type="button" onClick={() => onOpen(b.id)} className="flex w-full items-center gap-3 rounded-2xl bg-white p-2.5 text-left shadow-[0_1px_2px_rgba(0,0,0,0.05)]">
                  {/* eslint-disable-next-line @next/next/no-img-element -- remote sample photo */}
                  <img src={b.photos[0]} alt="" className="h-16 w-16 shrink-0 rounded-xl object-cover" />
                  <span className="min-w-0">
                    <span className="block truncate text-[16px] font-semibold text-neutral-900">{b.name}</span>
                    <span className="block truncate text-[13px] text-neutral-500">
                      {categoryName(b.category)} · {b.areaShort} · {priceLabel(b.priceLevel)}
                    </span>
                    <span className="block truncate text-[13px] text-neutral-600">{b.summary}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
