import type { Metadata } from "next";
import { Suspense } from "react";
import { SignalLab } from "@/components/lab/SignalLab";
import { Loading } from "@/components/Status";

export const metadata: Metadata = { title: "Signal Lab" };

export default function LabPage() {
  return (
    <>
      <p className="eyebrow">Signal Lab</p>
      <h1>See how evidence moves a score</h1>
      <p className="lead">Two controlled scenarios isolate the two ideas behind the ONYX engine: independent confirmation and ageing evidence.</p>
      <Suspense fallback={<Loading what="the lab" />}>
        <SignalLab />
      </Suspense>
    </>
  );
}
