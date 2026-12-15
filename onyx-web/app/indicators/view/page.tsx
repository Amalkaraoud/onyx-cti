import type { Metadata } from "next";
import { Suspense } from "react";
import { IndicatorDetail } from "@/components/pages/IndicatorDetail";
import { Loading } from "@/components/Status";

export const metadata: Metadata = { title: "Indicator" };

export default function IndicatorViewPage() {
  return (
    <Suspense fallback={<Loading what="the indicator" />}>
      <IndicatorDetail />
    </Suspense>
  );
}
