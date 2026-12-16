import type { Metadata } from "next";
import { Indicators } from "@/components/pages/Indicators";

export const metadata: Metadata = { title: "Indicators" };

export default function IndicatorsPage() {
  return (
    <>
      <p className="eyebrow">Indicators</p>
      <h1>Botnet command-and-control addresses</h1>
      <Indicators />
    </>
  );
}
