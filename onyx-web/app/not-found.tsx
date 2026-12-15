import Link from "next/link";

export default function NotFound() {
  return (
    <div className="stack">
      <p className="eyebrow">Error 404</p>
      <h1>This page does not exist</h1>
      <p>The address may be mistyped, or the page may have moved.</p>
      <p><Link className="btn" href="/">Back to the overview</Link></p>
    </div>
  );
}
