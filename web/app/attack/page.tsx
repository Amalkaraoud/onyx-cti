import type { Metadata } from "next";
import { AttackMatrix } from "@/components/pages/AttackMatrix";

export const metadata: Metadata = { title: "ATT&CK coverage" };

export default function AttackPage() {
  return (
    <>
      <p className="eyebrow">MITRE ATT&amp;CK</p>
      <h1>Which techniques groups rely on</h1>
      <AttackMatrix />
    </>
  );
}
