import Link from "next/link";
import { asset, REPO_URL } from "@/lib/config";

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <div className="container cols">
        <section>
          <h2>ONYX CTI Community</h2>
          <p>An open-source demonstration built from open data and labelled synthetic indicators. No tracking. Scores are heuristic confidence estimates, not probabilities.</p>
          <p><a href={REPO_URL} rel="noopener noreferrer">Source code</a> · © 2026 Amal Karaoud · Apache License 2.0 · <a href={asset("THIRD-PARTY-NOTICES.txt")}>Third-party licences</a></p>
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
