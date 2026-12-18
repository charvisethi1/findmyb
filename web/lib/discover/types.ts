// Shapes for the discover UI. They mirror the backend models in
// backend/src/findmyb/db/models.py (Business, BusinessContact, Product, Category)
// so the sample data can be swapped for the API once it serves businesses.

export type ContactKind = "whatsapp" | "phone" | "email" | "contact_page";

export type Product = {
  name: string;
  price: string; // formatted, e.g. "₹420"
  imageUrl?: string;
};

export type Business = {
  id: string;
  name: string;
  /** Slug of the primary second-level category, see taxonomy.ts */
  category: string;
  area: string;
  areaShort: string;
  priceLevel: 1 | 2 | 3 | 4;
  hours: string;
  summary: string;
  tags: string[];
  photos: string[];
  website: string;
  shopUrl?: string;
  contacts: ContactKind[];
  products: Product[];
};
