import type { Metadata } from "next";

export const metadata: Metadata = { title: "FindMyBBot — FindMyB" };

export default function BotPage() {
  return (
    <main className="mx-auto flex max-w-2xl flex-1 flex-col gap-4 p-8 leading-relaxed">
      <h1 className="text-2xl font-semibold">About FindMyBBot</h1>
      <p>
        FindMyBBot is the crawler behind FindMyB, a directory that helps people discover local
        businesses. It reads a handful of public pages per business website (home, about, contact,
        shop) to keep listings accurate.
      </p>
      <ul className="list-disc pl-6">
        <li>It obeys robots.txt, including Crawl-delay.</li>
        <li>It makes at most one request per second to any website, and backs off on errors.</li>
        <li>It revisits pages rarely (weekly at most, less often if nothing changes) and uses conditional requests.</li>
        <li>It never submits forms, logs in, or collects personal data beyond published business contact details.</li>
      </ul>
      <h2 className="text-lg font-semibold">Opting out</h2>
      <p>Add this to your site&apos;s robots.txt and FindMyBBot will stop crawling it within a day:</p>
      <pre className="rounded bg-zinc-100 p-3 text-sm dark:bg-zinc-900">
        User-agent: FindMyBBot{"\n"}Disallow: /
      </pre>
    </main>
  );
}
