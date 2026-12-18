"use client";

import type { Business } from "@/lib/discover/types";
import { categoryName } from "@/lib/discover/taxonomy";
import { PhotoCarousel } from "./PhotoCarousel";
import { BookmarkIcon, ClockIcon } from "./icons";

export const priceLabel = (level: number) => "₹".repeat(level);

type Props = {
  business: Business;
  saved: boolean;
  onToggleSave: () => void;
  onOpen: () => void;
  onContact: () => void;
  onShop: () => void;
};

export function FeedCard({ business: b, saved, onToggleSave, onOpen, onContact, onShop }: Props) {
  return (
    <article className="overflow-hidden rounded-[28px] bg-white shadow-[0_1px_2px_rgba(0,0,0,0.04),0_8px_24px_rgba(0,0,0,0.04)]">
      <PhotoCarousel photos={b.photos} alt={b.name}>
        <span className="absolute left-4 top-4 rounded-full bg-white/75 px-3 py-1 text-xs font-medium text-neutral-900 backdrop-blur-md">
          {categoryName(b.category)}
        </span>
        <button
          type="button"
          onClick={onToggleSave}
          aria-pressed={saved}
          aria-label={saved ? `Remove ${b.name} from saved` : `Save ${b.name}`}
          className="absolute right-4 top-4 flex h-9 w-9 items-center justify-center rounded-full bg-white/75 text-neutral-900 backdrop-blur-md transition active:scale-90"
        >
          <BookmarkIcon className="h-[18px] w-[18px]" filled={saved} />
        </button>
      </PhotoCarousel>

      <div className="px-5 pb-5 pt-4">
        <button type="button" onClick={onOpen} className="block w-full text-left">
          <h2 className="text-[21px] font-semibold leading-tight tracking-tight text-neutral-900">{b.name}</h2>
          <p className="mt-1 text-[15px] text-neutral-500">
            {b.areaShort} · {priceLabel(b.priceLevel)}
          </p>
          <p className="mt-3 text-[15px] leading-snug text-neutral-700">{b.summary}</p>
        </button>

        <div className="mt-3 flex flex-wrap gap-1.5">
          {b.tags.map((t) => (
            <span key={t} className="rounded-full bg-neutral-100 px-2.5 py-1 text-xs text-neutral-600">
              {t}
            </span>
          ))}
        </div>

        <p className="mt-3 flex items-center gap-1.5 text-[13px] text-emerald-700">
          <ClockIcon className="h-4 w-4" />
          {b.hours}
        </p>

        <div className="mt-4 flex gap-2">
          <button
            type="button"
            onClick={onContact}
            className="flex-1 rounded-full bg-neutral-900 py-2.5 text-[15px] font-medium text-white transition active:scale-[0.98]"
          >
            Contact
          </button>
          {b.shopUrl ? (
            <button
              type="button"
              onClick={onShop}
              className="flex-1 rounded-full bg-[#0066CC] py-2.5 text-[15px] font-medium text-white transition active:scale-[0.98]"
            >
              Shop online
            </button>
          ) : (
            <button
              type="button"
              onClick={onOpen}
              className="flex-1 rounded-full bg-neutral-100 py-2.5 text-[15px] font-medium text-neutral-900 transition active:scale-[0.98]"
            >
              View place
            </button>
          )}
        </div>
      </div>
    </article>
  );
}
