import type { Metadata } from "next";
import { Suspense } from "react";
import { ActorDetail } from "@/components/pages/ActorDetail";
import { Loading } from "@/components/Status";

export const metadata: Metadata = { title: "Threat group" };

export default function ActorViewPage() {
  return (
    <Suspense fallback={<Loading what="the group" />}>
      <ActorDetail />
    </Suspense>
  );
}
