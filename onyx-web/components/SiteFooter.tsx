import Link from "next/link";
import { REPO_URL } from "@/lib/config";

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="container cols">
        <section>
          <h2>ONYX CTI, public edition</h2>
          <p>A read-only demonstration built from open data. No account, no tracking, no write access. Scores are heuristic confidence estimates, not probabilities.</p>
          <p><a href={REPO_URL} rel="noopener noreferrer">Source code</a> · © 2026 Amal Karaoud. All rights reserved.</p>
        </section>
        <section>
          <h2>Data attribution</h2>
          <ul>
            <li>MITRE ATT&amp;CK®: © The MITRE Corporation. This work is reproduced and distributed with the permission of The MITRE Corporation.</li>
            <li>CISA Known Exploited Vulnerabilities catalog (CC0 1.0).</li>
            <li>EPSS scores: see EPSS at <a href="https://www.first.org/epss" rel="noopener noreferrer">first.org/epss</a>.</li>
            <li>abuse.ch Feodo Tracker (CC0).</li>
          </ul>
        </section>
        <section>
          <h2>Using this data</h2>
          <p>Indicators are listed for defensive use. Do not connect to the infrastructure they describe. Verify before blocking: addresses are reassigned.</p>
          <p><Link href="/methodology/#limits">Known limits of this edition</Link></p>
        </section>
      </div>
    </footer>
  );
}
