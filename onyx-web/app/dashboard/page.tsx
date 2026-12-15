import type { Metadata } from "next";
import { Dashboard } from "@/components/pages/Dashboard";

export const metadata: Metadata = { title: "Overview" };

export default function DashboardPage() {
  return (
    <>
      <p className="eyebrow">Overview</p>
      <h1>Threat landscape from open sources</h1>
      <Dashboard />
    </>
  );
}
