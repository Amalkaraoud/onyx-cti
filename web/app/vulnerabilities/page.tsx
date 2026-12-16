import type { Metadata } from "next";
import { Suspense } from "react";
import { Vulnerabilities } from "@/components/pages/Vulnerabilities";
import { Loading } from "@/components/Status";

export const metadata: Metadata = { title: "Vulnerabilities" };

export default function VulnerabilitiesPage() {
  return (
    <>
      <p className="eyebrow">Vulnerabilities</p>
      <h1>Exploited in the wild, and how likely next</h1>
      <Suspense fallback={<Loading what="vulnerabilities" />}>
        <Vulnerabilities />
      </Suspense>
    </>
  );
}
