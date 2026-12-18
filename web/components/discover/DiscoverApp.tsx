"use client";

import { useMemo, useRef, useState } from "react";
import type { Business, ContactKind } from "@/lib/discover/types";
import { parentOf } from "@/lib/discover/taxonomy";
import { CategoryBar } from "./CategoryBar";
import { FeedCard } from "./FeedCard";
import { SearchView } from "./SearchView";
import { BusinessView } from "./BusinessView";
import { ContactSheet } from "./ContactSheet";
import { BookmarkIcon, HomeIcon, SearchIcon } from "./icons";

type Tab = "discover" | "search" | "saved";

export function DiscoverApp({ businesses }: { businesses: Business[] }) {
  const [tab, setTab] = useState<Tab>("discover");
  const [openId, setOpenId] = useState<string | null>(null);
  const [top, setTop] = useState<string | null>(null);
  const [sub, setSub] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [saved, setSaved] = useState<string[]>([]);
  const [contactFor, setContactFor] = useState<Business | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const toastTimer = useRef<ReturnType<typeof setTimeout>>(undefined);

  const byId = useMemo(() => new Map(businesses.map((b) => [b.id, b])), [businesses]);
  const open = openId ? byId.get(openId) : undefined;

  const feed = useMemo(
    () =>
      businesses.filter((b) => {
        if (sub) return b.category === sub;
        if (top) return parentOf(b.category) === top;
        return true;
      }),
    [businesses, top, sub],
  );

  const say = (message: string) => {
    setToast(message);
    clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToast(null), 2400);
  };

  const scrollTop = () => window.scrollTo({ top: 0 });

  const toggleSave = (b: Business) => {
    const isSaved = saved.includes(b.id);
    setSaved(isSaved ? saved.filter((id) => id !== b.id) : [...saved, b.id]);
    say(isSaved ? `Removed ${b.name}` : `Saved ${b.name}`);
  };

  const openBusiness = (id: string) => {
    setOpenId(id);
    scrollTop();
  };

  const goTab = (next: Tab) => {
    setOpenId(null);
    setTab(next);
    scrollTop();
  };

  // Sample data has no real links yet, so actions explain themselves instead of navigating.
  const sample = "This is a sample business, so the link isn't live yet.";
  const onShop = (b: Business) => say(`${b.name}'s shop opens on their site. ${sample}`);
  const onPickContact = (kind: ContactKind) => {
    setContactFor(null);
    say(kind === "phone" ? `Calling opens your phone app. ${sample}` : sample);
  };

  return (
    <div className="min-h-dvh bg-[#f5f5f7] text-neutral-900 antialiased">
      <main className="mx-auto w-full max-w-[480px] px-5 pb-32 pt-4">
        {open ? (
          <BusinessView
            business={open}
            saved={saved.includes(open.id)}
            onBack={() => setOpenId(null)}
            onToggleSave={() => toggleSave(open)}
            onContact={() => setContactFor(open)}
            onShop={() => onShop(open)}
            onShare={() => say(`Link to ${open.name} copied. ${sample}`)}
            onClaim={() => say("Claiming a business is coming soon.")}
          />
        ) : tab === "discover" ? (
          <>
            <header className="flex items-end justify-between pt-[env(safe-area-inset-top)]">
              <div>
                <p className="text-[13px] font-semibold uppercase tracking-wide text-neutral-500">Delhi NCR</p>
                <h1 className="text-[34px] font-bold tracking-tight">Discover</h1>
              </div>
              <button
                type="button"
                onClick={() => goTab("search")}
                aria-label="Search"
                className="mb-1 flex h-10 w-10 items-center justify-center rounded-full bg-white shadow-[0_1px_2px_rgba(0,0,0,0.06)]"
              >
                <SearchIcon className="h-5 w-5" />
              </button>
            </header>

            <div className="mt-5">
              <CategoryBar
                top={top}
                sub={sub}
                onTop={(slug) => {
                  setTop(slug);
                  setSub(null);
                }}
                onSub={setSub}
              />
            </div>

            <div className="mt-6 space-y-6">
              {feed.map((b) => (
                <FeedCard
                  key={b.id}
                  business={b}
                  saved={saved.includes(b.id)}
                  onToggleSave={() => toggleSave(b)}
                  onOpen={() => openBusiness(b.id)}
                  onContact={() => setContactFor(b)}
                  onShop={() => onShop(b)}
                />
              ))}
              {feed.length === 0 && (
                <p className="rounded-[28px] bg-white p-8 text-center text-[15px] text-neutral-500">
                  No places here yet. More are on the way.
                </p>
              )}
            </div>
          </>
        ) : tab === "search" ? (
          <SearchView
            businesses={businesses}
            query={query}
            onQuery={setQuery}
            onOpen={openBusiness}
            onBrowse={(slug) => {
              setTop(slug);
              setSub(null);
              goTab("discover");
            }}
          />
        ) : (
          <SavedView businesses={saved.map((id) => byId.get(id)).filter((b): b is Business => !!b)} onOpen={openBusiness} onExplore={() => goTab("discover")} />
        )}

        <footer className="mt-10 text-center text-[12px] leading-relaxed text-neutral-400">
          Sample businesses and stock photos from Unsplash for this preview.
          <br />
          Map data © OpenStreetMap contributors.
        </footer>
      </main>

      <TabBar tab={open ? null : tab} onTab={goTab} savedCount={saved.length} />

      {contactFor && <ContactSheet business={contactFor} onClose={() => setContactFor(null)} onPick={onPickContact} />}

      <div
        role="status"
        aria-live="polite"
        className={`pointer-events-none fixed inset-x-0 bottom-24 z-50 flex justify-center px-6 transition ${toast ? "translate-y-0 opacity-100" : "translate-y-2 opacity-0"}`}
      >
        {toast && <span className="max-w-[440px] rounded-2xl bg-neutral-900/90 px-4 py-2.5 text-center text-[14px] text-white backdrop-blur">{toast}</span>}
      </div>
    </div>
  );
}

function SavedView({ businesses, onOpen, onExplore }: { businesses: Business[]; onOpen: (id: string) => void; onExplore: () => void }) {
  return (
    <div>
      <h1 className="text-[34px] font-bold tracking-tight">Saved</h1>
      {businesses.length === 0 ? (
        <div className="mt-6 rounded-[28px] bg-white p-8 text-center">
          <BookmarkIcon className="mx-auto h-8 w-8 text-neutral-300" />
          <p className="mt-3 text-[17px] font-semibold">Nothing saved yet</p>
          <p className="mt-1 text-[15px] text-neutral-500">Tap the bookmark on any place to keep it here.</p>
          <button type="button" onClick={onExplore} className="mt-5 rounded-full bg-neutral-900 px-5 py-2.5 text-[15px] font-medium text-white">
            Start exploring
          </button>
        </div>
      ) : (
        <div className="mt-5 grid grid-cols-2 gap-3">
          {businesses.map((b) => (
            <button key={b.id} type="button" onClick={() => onOpen(b.id)} className="overflow-hidden rounded-[22px] bg-white text-left shadow-[0_1px_2px_rgba(0,0,0,0.05)]">
              {/* eslint-disable-next-line @next/next/no-img-element -- remote sample photo */}
              <img src={b.photos[0]} alt="" className="aspect-[4/5] w-full object-cover" />
              <span className="block px-3 pb-3 pt-2">
                <span className="block truncate text-[15px] font-semibold">{b.name}</span>
                <span className="block truncate text-[13px] text-neutral-500">{b.areaShort}</span>
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function TabBar({ tab, onTab, savedCount }: { tab: Tab | null; onTab: (t: Tab) => void; savedCount: number }) {
  const items: { id: Tab; label: string; icon: (active: boolean) => React.ReactNode }[] = [
    { id: "discover", label: "Discover", icon: (a) => <HomeIcon className="h-6 w-6" filled={a} /> },
    { id: "search", label: "Search", icon: () => <SearchIcon className="h-6 w-6" /> },
    { id: "saved", label: "Saved", icon: (a) => <BookmarkIcon className="h-6 w-6" filled={a} /> },
  ];
  return (
    <nav className="fixed inset-x-0 bottom-0 z-40 border-t border-black/5 bg-white/75 pb-[env(safe-area-inset-bottom)] backdrop-blur-xl">
      <ul className="mx-auto flex max-w-[480px] justify-around px-4 pt-2 pb-2">
        {items.map((item) => {
          const active = tab === item.id;
          return (
            <li key={item.id}>
              <button
                type="button"
                onClick={() => onTab(item.id)}
                aria-current={active ? "page" : undefined}
                className={`relative flex w-20 flex-col items-center gap-0.5 text-[11px] ${active ? "text-[#0066CC]" : "text-neutral-500"}`}
              >
                {item.icon(active)}
                {item.label}
                {item.id === "saved" && savedCount > 0 && (
                  <span className="absolute right-5 -top-1 min-w-[18px] rounded-full bg-[#0066CC] px-1 text-[10px] font-semibold leading-[18px] text-white">
                    {savedCount}
                  </span>
                )}
              </button>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
