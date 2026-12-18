"use client";

import type { Business } from "@/lib/discover/types";
import { categoryName } from "@/lib/discover/taxonomy";
import { PhotoCarousel } from "./PhotoCarousel";
import { priceLabel } from "./FeedCard";
import { BookmarkIcon, ChevronLeftIcon, ClockIcon, PinIcon, ShareIcon } from "./icons";

type Props = {
  business: Business;
  saved: boolean;
  onBack: () => void;
  onToggleSave: () => void;
  onContact: () => void;
  onShop: () => void;
  onShare: () => void;
  onClaim: () => void;
};

export function BusinessView({ business: b, saved, onBack, onToggleSave, onContact, onShop, onShare, onClaim }: Props) {
  return (
    <div className="-mx-5 -mt-4">
      <PhotoCarousel photos={b.photos} alt={b.name} aspect="aspect-[4/4.4]">
        <div className="absolute inset-x-4 top-[max(env(safe-area-inset-top),16px)] flex justify-between">
          <RoundButton label="Back" onClick={onBack}>
            <ChevronLeftIcon className="h-5 w-5" />
          </RoundButton>
          <div className="flex gap-2">
            <RoundButton label="Share" onClick={onShare}>
              <ShareIcon className="h-[18px] w-[18px]" />
            </RoundButton>
            <RoundButton label={saved ? "Remove from saved" : "Save"} onClick={onToggleSave} pressed={saved}>
              <BookmarkIcon className="h-[18px] w-[18px]" filled={saved} />
            </RoundButton>
          </div>
        </div>
      </PhotoCarousel>

      <div className="relative -mt-6 rounded-t-[28px] bg-[#f5f5f7] px-5 pt-6">
        <p className="text-[13px] font-medium uppercase tracking-wide text-[#0066CC]">{categoryName(b.category)}</p>
        <h1 className="mt-1 text-[30px] font-bold leading-tight tracking-tight text-neutral-900">{b.name}</h1>
        <p className="mt-2 text-[17px] leading-snug text-neutral-600">{b.summary}</p>

        <div className="mt-5 flex gap-2">
          <button type="button" onClick={onContact} className="flex-1 rounded-full bg-neutral-900 py-3 text-[16px] font-medium text-white active:scale-[0.98]">
            Contact
          </button>
          {b.shopUrl && (
            <button type="button" onClick={onShop} className="flex-1 rounded-full bg-[#0066CC] py-3 text-[16px] font-medium text-white active:scale-[0.98]">
              Shop online
            </button>
          )}
        </div>

        {b.products.length > 0 && (
          <section className="mt-8">
            <h2 className="text-[22px] font-semibold tracking-tight text-neutral-900">Shop online</h2>
            <div className="-mx-5 mt-3 flex gap-3 overflow-x-auto px-5 pb-1 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
              {b.products.map((p) => (
                <button key={p.name} type="button" onClick={onShop} className="w-[150px] shrink-0 overflow-hidden rounded-[20px] bg-white text-left shadow-[0_1px_2px_rgba(0,0,0,0.05)]">
                  {p.imageUrl && (
                    // eslint-disable-next-line @next/next/no-img-element -- remote sample photo
                    <img src={p.imageUrl} alt="" className="aspect-square w-full object-cover" />
                  )}
                  <span className="block px-3 pb-3 pt-2">
                    <span className="block text-[14px] leading-snug text-neutral-900">{p.name}</span>
                    <span className="mt-1 block text-[14px] font-semibold text-neutral-900">{p.price}</span>
                  </span>
                </button>
              ))}
            </div>
          </section>
        )}

        <section className="mt-8">
          <h2 className="text-[22px] font-semibold tracking-tight text-neutral-900">Details</h2>
          <ul className="mt-3 divide-y divide-neutral-100 overflow-hidden rounded-[20px] bg-white">
            <Row icon={<PinIcon className="h-5 w-5" />} label={b.area} />
            <Row icon={<ClockIcon className="h-5 w-5" />} label={b.hours} />
            <Row icon={<span className="w-5 text-center text-[15px] font-semibold">₹</span>} label={`Price level ${priceLabel(b.priceLevel)} of ₹₹₹₹`} />
          </ul>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {b.tags.map((t) => (
              <span key={t} className="rounded-full bg-white px-3 py-1.5 text-[13px] text-neutral-700">
                {t}
              </span>
            ))}
          </div>
        </section>

        <div className="mt-8 rounded-[20px] bg-white p-4 text-[14px] text-neutral-600">
          Own this business?{" "}
          <button type="button" onClick={onClaim} className="font-medium text-[#0066CC]">
            Claim it
          </button>{" "}
          to add photos, products and hours.
        </div>
      </div>
    </div>
  );
}

function RoundButton({ label, onClick, pressed, children }: { label: string; onClick: () => void; pressed?: boolean; children: React.ReactNode }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      aria-pressed={pressed}
      className="flex h-10 w-10 items-center justify-center rounded-full bg-white/80 text-neutral-900 shadow-sm backdrop-blur-md active:scale-90"
    >
      {children}
    </button>
  );
}

function Row({ icon, label }: { icon: React.ReactNode; label: string }) {
  return (
    <li className="flex items-center gap-3 px-4 py-3.5 text-[15px] text-neutral-800">
      <span className="text-neutral-400">{icon}</span>
      {label}
    </li>
  );
}
