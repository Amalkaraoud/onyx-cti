import type { Metadata } from "next";
import { Analyzer } from "@/components/pages/Analyzer";

export const metadata: Metadata = { title: "Report analyzer" };

export default function AnalyzerPage() {
  return (
    <>
      <p className="eyebrow">SciBERT</p>
      <h1>From a report to ATT&amp;CK techniques</h1>
      <p className="lead">
        Paste a paragraph of threat intelligence. Rules extract the indicators; a SciBERT model suggests
        techniques for an analyst to check. Your text stays in this browser.
      </p>
      <Analyzer />
    </>
  );
}
