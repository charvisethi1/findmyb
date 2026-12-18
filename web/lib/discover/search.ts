// "Smart" search: works out which categories and area a query is about.
// This is a small word list for now. The plan in docs/DECISIONS.md (D-002) is
// embedding similarity against category descriptions; swap `understand` for an
// API call when that lands.

import type { Business } from "./types";

const WORDS: Record<string, string[]> = {
  cafe: ["coffee", "cafe", "café", "latte", "cappuccino", "espresso", "chai", "tea", "brunch", "work from", "laptop", "wifi", "quiet"],
  restaurant: ["food", "lunch", "dinner", "thali", "restaurant", "eat", "meal", "veg", "dal", "roti", "north indian", "hungry"],
  bakery: ["cake", "bakery", "eggless", "bread", "pastry", "cookie", "birthday", "sweet", "dessert", "nankhatai", "cupcake", "pav"],
  books: ["book", "novel", "poetry", "read", "comic", "story", "stationery"],
  clothing: ["kurta", "cloth", "fashion", "dress", "saree", "ethnic", "stole", "dupatta", "outfit", "wedding", "block print", "shirt"],
  electronics: ["charger", "cable", "phone case", "earphone", "gadget"],
  repair: ["repair", "fix", "screen", "battery", "broken", "cracked", "mobile", "phone"],
  salon: ["haircut", "hair", "salon", "threading", "bridal", "makeup", "facial", "beauty", "wax", "grooming"],
  spa: ["spa", "massage"],
  gym: ["gym", "workout", "fitness", "weights", "strength", "trainer", "exercise", "lift"],
  yoga: ["yoga", "dance", "zumba", "stretch"],
  coworking: ["coworking", "desk", "office space"],
};

const AREAS: [string, string[]][] = [
  ["Hauz Khas", ["hauz khas", "hkv"]],
  ["Khan Market", ["khan market", "khan"]],
  ["Connaught Place", ["connaught", " cp "]],
  ["Lajpat Nagar", ["lajpat"]],
  ["Rajouri Garden", ["rajouri"]],
  ["Noida", ["noida"]],
  ["Gurugram", ["gurugram", "gurgaon", "dlf"]],
];

export type Understood = { categories: string[]; area: string | null };

export function understand(raw: string): Understood {
  const q = ` ${raw.toLowerCase().replace(/[^a-z0-9é ]+/g, " ")} `;
  const tokens = q.trim().split(/\s+/);
  // While someone is still typing, let the last word match as a prefix ("coff" → coffee).
  const last = /\s$/.test(raw) ? "" : (tokens.at(-1) ?? "");
  const categories = Object.keys(WORDS).filter((slug) =>
    WORDS[slug].some((w) => q.includes(` ${w}`) || (last.length >= 3 && w.startsWith(last))),
  );
  const area = AREAS.find(([, keys]) => keys.some((k) => q.includes(k)))?.[0] ?? null;
  return { categories, area };
}

export function search(businesses: Business[], raw: string): { results: Business[]; understood: Understood } {
  const query = raw.trim();
  const understood = understand(query);
  if (!query) return { results: [], understood };
  const lower = query.toLowerCase();
  const results = businesses.filter((b) => {
    const inArea = !understood.area || b.area.includes(understood.area);
    if (understood.categories.length) return understood.categories.includes(b.category) && inArea;
    if (understood.area) return inArea;
    return [b.name, b.area, b.summary, ...b.tags].join(" ").toLowerCase().includes(lower);
  });
  return { results, understood };
}

export const SEARCH_IDEAS = [
  "Eggless birthday cake",
  "Quiet café to work from",
  "Fix a cracked phone screen",
  "Haircut in Gurugram",
  "Kurtas for a wedding",
  "Thali for lunch",
];
