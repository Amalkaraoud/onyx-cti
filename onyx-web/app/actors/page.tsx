import type { Metadata } from "next";
import { Actors } from "@/components/pages/Actors";

export const metadata: Metadata = { title: "Threat groups" };

export default function ActorsPage() {
  return (
    <>
      <p className="eyebrow">Threat groups</p>
      <h1>Behavioural profiles from MITRE ATT&amp;CK</h1>
      <Actors />
    </>
  );
}
