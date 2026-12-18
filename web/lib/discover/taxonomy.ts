// A two-level category list for browsing and filtering.
// Grounded in the OpenStreetMap tags the ingestion pipeline already keeps
// (amenity=cafe/restaurant, shop=bakery/books/clothes/mobile_phone,
// leisure=fitness_centre/dance, craft, office=coworking...).
// It is a proposal until the Category table is seeded.

export type SubCategory = { slug: string; name: string };
export type TopCategory = { slug: string; name: string; image: string; subs: SubCategory[] };

const photo = (id: string) =>
  `https://images.unsplash.com/${id}?w=400&h=400&fit=crop&q=70&auto=format`;

export const TAXONOMY: TopCategory[] = [
  {
    slug: "food",
    name: "Food & drink",
    image: photo("photo-1794468507547-1c193172d3c2"),
    subs: [
      { slug: "cafe", name: "Cafés" },
      { slug: "restaurant", name: "Restaurants" },
      { slug: "bakery", name: "Bakeries & sweets" },
    ],
  },
  {
    slug: "shopping",
    name: "Shopping",
    image: photo("photo-1766994063823-ed214f883548"),
    subs: [
      { slug: "clothing", name: "Clothing" },
      { slug: "books", name: "Books" },
      { slug: "electronics", name: "Electronics" },
    ],
  },
  {
    slug: "beauty",
    name: "Beauty",
    image: photo("photo-1774660810725-fb04e002003d"),
    subs: [
      { slug: "salon", name: "Salons" },
      { slug: "spa", name: "Spas" },
    ],
  },
  {
    slug: "fitness",
    name: "Fitness",
    image: photo("photo-1722925541142-5db2668ca492"),
    subs: [
      { slug: "gym", name: "Gyms" },
      { slug: "yoga", name: "Yoga & dance" },
    ],
  },
  {
    slug: "services",
    name: "Services",
    image: photo("photo-1550041473-d296a3a8a18a"),
    subs: [
      { slug: "repair", name: "Repairs" },
      { slug: "coworking", name: "Coworking" },
    ],
  },
];

export const SUBCATEGORIES: Record<string, SubCategory & { parent: string }> = Object.fromEntries(
  TAXONOMY.flatMap((top) => top.subs.map((sub) => [sub.slug, { ...sub, parent: top.slug }])),
);

export function parentOf(categorySlug: string): string | undefined {
  return SUBCATEGORIES[categorySlug]?.parent;
}

export function categoryName(categorySlug: string): string {
  return SUBCATEGORIES[categorySlug]?.name ?? categorySlug;
}
