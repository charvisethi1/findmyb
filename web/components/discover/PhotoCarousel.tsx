"use client";

import { useRef, useState } from "react";
import { ChevronLeftIcon, ChevronRightIcon } from "./icons";

type Props = {
  photos: string[];
  alt: string;
  aspect?: string;
  rounded?: string;
  children?: React.ReactNode;
};

// Swipeable photo strip built on native scroll snapping, with arrows for mouse users.
export function PhotoCarousel({ photos, alt, aspect = "aspect-[4/5]", rounded = "", children }: Props) {
  const track = useRef<HTMLDivElement>(null);
  const [index, setIndex] = useState(0);

  const goTo = (i: number) => {
    const el = track.current;
    if (!el) return;
    el.scrollTo({ left: i * el.clientWidth, behavior: "smooth" });
  };

  return (
    <div className={`group relative overflow-hidden bg-neutral-200 ${aspect} ${rounded}`}>
      <div
        ref={track}
        onScroll={(e) => {
          const el = e.currentTarget;
          setIndex(Math.round(el.scrollLeft / Math.max(el.clientWidth, 1)));
        }}
        className="flex h-full w-full snap-x snap-mandatory overflow-x-auto [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
      >
        {photos.map((src, i) => (
          // eslint-disable-next-line @next/next/no-img-element -- remote sample photos; next/image needs remotePatterns config
          <img
            key={src}
            src={src}
            alt={`${alt}, photo ${i + 1} of ${photos.length}`}
            loading={i === 0 ? "eager" : "lazy"}
            draggable={false}
            className="h-full w-full shrink-0 snap-center object-cover"
          />
        ))}
      </div>

      {children}

      {photos.length > 1 && (
        <>
          {index > 0 && (
            <button
              type="button"
              aria-label="Previous photo"
              onClick={() => goTo(index - 1)}
              className="absolute left-3 top-1/2 hidden h-8 w-8 -translate-y-1/2 items-center justify-center rounded-full bg-white/80 text-neutral-900 shadow-sm backdrop-blur group-hover:flex"
            >
              <ChevronLeftIcon className="h-4 w-4" />
            </button>
          )}
          {index < photos.length - 1 && (
            <button
              type="button"
              aria-label="Next photo"
              onClick={() => goTo(index + 1)}
              className="absolute right-3 top-1/2 hidden h-8 w-8 -translate-y-1/2 items-center justify-center rounded-full bg-white/80 text-neutral-900 shadow-sm backdrop-blur group-hover:flex"
            >
              <ChevronRightIcon className="h-4 w-4" />
            </button>
          )}
          <div className="pointer-events-none absolute inset-x-0 bottom-3 flex justify-center gap-1.5">
            {photos.map((src, i) => (
              <span
                key={src}
                className={`h-1.5 rounded-full transition-all ${i === index ? "w-4 bg-white" : "w-1.5 bg-white/60"}`}
              />
            ))}
          </div>
        </>
      )}
    </div>
  );
}
