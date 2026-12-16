import type { Metadata } from "next";
import { Workspace } from "@/components/pages/Workspace";

export const metadata: Metadata = { title: "Workspace" };

export default function WorkspacePage() {
  return (
    <>
      <p className="eyebrow">Workspace</p>
      <h1>Analyst workspace</h1>
      <Workspace />
    </>
  );
}
