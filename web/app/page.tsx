import { DiscoverApp } from "@/components/discover/DiscoverApp";
import { BUSINESSES } from "@/lib/discover/sample-data";

// Discover: a photo-first feed of local businesses with a category filter and smart search.
// Uses sample data until the API serves businesses.
export default function Home() {
  return <DiscoverApp businesses={BUSINESSES} />;
}
