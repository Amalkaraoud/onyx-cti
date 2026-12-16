import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// Responses recorded from a real API run (synthetic indicators only).
const dir = join(__dirname, "..", "fixtures", "api");
const load = (name: string) => JSON.parse(readFileSync(join(dir, name), "utf8")) as Record<string, unknown>;
const health = load("health.json");
const list = load("indicators.json");
const detail = load("indicator.json");

const config = vi.hoisted(() => ({ API_URL: "https://api.example", REPO_URL: "https://github.com/x/y" }));
vi.mock("@/lib/config", () => config);

type Call = { url: string; init: RequestInit };
let calls: Call[] = [];
let healthFailures = 0;
let role = "analyst";
let readOnly = false;

function respond(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

beforeEach(() => {
  calls = [];
  healthFailures = 0;
  role = "analyst";
  readOnly = false;
  config.API_URL = "https://api.example";
  vi.stubGlobal("fetch", vi.fn(async (url: string, init: RequestInit) => {
    calls.push({ url, init });
    const path = url.replace("https://api.example", "");
    if (path === "/api/health") {
      if (healthFailures > 0) { healthFailures -= 1; throw new TypeError("network"); }
      return respond(200, { ...health, read_only: readOnly });
    }
    if (path.startsWith("/api/indicators?")) return respond(200, list);
    if (path === `/api/indicators/${String(detail.id)}`) return respond(200, detail);
    if (path === "/api/auth/token") {
      const body = JSON.parse(String(init.body)) as { password: string };
      return body.password === "right-password-1"
        ? respond(200, { access_token: "t0k3n", token_type: "bearer", expires_at: "2026-12-16T00:00:00Z", role })
        : respond(401, { detail: "wrong username or password" });
    }
    if (path === `/api/indicators/${String(detail.id)}/decisions`) {
      return respond(201, { ...detail, decisions: [{ id: 1, score: 70, note: "", author: "ana", at: "2026-12-15T23:00:00Z" }] });
    }
    if (path === `/api/indicators/${String(detail.id)}/observations`) {
      const body = JSON.parse(String(init.body)) as { source: string };
      if (body.source === "bad") return respond(422, { detail: [{ loc: ["body", "source"], msg: "String should match pattern" }] });
      return respond(201, detail);
    }
    if (path === "/api/indicators" && init.method === "POST") return respond(201, { ...detail, display: "192.0.2[.]10", score: 12, state: "valid" });
    if (path.startsWith("/api/audit")) {
      return respond(200, { items: [{ id: 1, at: "2026-12-15T22:00:00Z", actor: "admin", action: "auth.success", target: "", client: "192.0.2.0/24", detail: {} }] });
    }
    return respond(404, { detail: "not found" });
  }));
});

afterEach(() => vi.unstubAllGlobals());

const { Workspace } = await import("@/components/pages/Workspace");

describe("workspace", () => {
  it("explains how to run the API when the build has none", () => {
    config.API_URL = "";
    render(<Workspace />);
    expect(screen.getByText(/No API is connected/)).toBeTruthy();
    expect(screen.getByText(/docker compose up --build/)).toBeTruthy();
  });

  it("offers STIX, MISP, Sigma and YARA downloads from the API and the TAXII address", async () => {
    render(<Workspace />);
    const region = await screen.findByRole("region", { name: "Export to other security tools" });
    const links = within(region).getAllByRole("link");
    expect(links.map((a) => a.getAttribute("href"))).toEqual([
      "https://api.example/api/export/indicators.stix.json",
      "https://api.example/api/export/indicators.misp.json",
      "https://api.example/api/export/rules.sigma.yml",
      "https://api.example/api/export/rules.yar",
    ]);
    expect(links.every((a) => a.hasAttribute("download"))).toBe(true);
    expect(within(region).getByText("https://api.example/taxii2/")).toBeTruthy();
  });

  it("lists live indicators, labels them synthetic and explains one", async () => {
    render(<Workspace />);
    expect(await screen.findByText(/scoring algorithm 3\.0\.0/)).toBeTruthy();
    expect(screen.getByText(/Synthetic indicators\./)).toBeTruthy();
    const table = await screen.findByRole("table");
    const rows = within(table).getAllByRole("row");
    expect(rows.length - 1).toBe((list.items as unknown[]).length);
    fireEvent.click(within(rows[1]!).getByRole("button", { name: /Explain/ }));
    expect(await screen.findByLabelText("Score explanation")).toBeTruthy();
    expect(screen.getByText(/Sign in as an analyst/)).toBeTruthy();
    expect(calls.every((c) => c.init.credentials === "omit")).toBe(true);
  });

  it("signs in with a token kept in memory, sends it as a bearer header, and records a decision", async () => {
    const store = vi.spyOn(Storage.prototype, "setItem");
    render(<Workspace />);
    fireEvent.click(await screen.findByText("Analyst sign-in"));
    fireEvent.change(screen.getByLabelText("Username"), { target: { value: "ana" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "wrong" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("wrong username or password")).toBeTruthy();

    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "right-password-1" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText(/Signed in as/)).toBeTruthy();
    expect(store).not.toHaveBeenCalled();

    const table = await screen.findByRole("table");
    fireEvent.click(within(within(table).getAllByRole("row")[1]!).getByRole("button", { name: /Explain/ }));
    const score = await screen.findByLabelText(/Your confidence/);
    fireEvent.change(score, { target: { value: "70" } });
    fireEvent.click(screen.getByRole("button", { name: "Record decision" }));
    expect(await screen.findByText("Decision recorded.")).toBeTruthy();
    const write = calls.find((c) => c.url.endsWith("/decisions"));
    expect((write?.init.headers as Record<string, string>).Authorization).toBe("Bearer t0k3n");
    expect(JSON.parse(String(write?.init.body))).toEqual({ score: 70, note: "" });

    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    expect(screen.getByText("Analyst sign-in")).toBeTruthy();
  });

  it("waits for a sleeping API instead of failing", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    healthFailures = 2;
    render(<Workspace />);
    expect(await screen.findByText(/is waking up/)).toBeTruthy();
    await vi.advanceTimersByTimeAsync(9000);
    await waitFor(() => expect(screen.getByText(/scoring algorithm/)).toBeTruthy());
    vi.useRealTimers();
  });

  it("lets an administrator record an indicator and an observation, and read the audit log", async () => {
    role = "admin";
    render(<Workspace />);
    fireEvent.click(await screen.findByText("Analyst sign-in"));
    fireEvent.change(screen.getByLabelText("Username"), { target: { value: "admin" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "right-password-1" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("auth.success")).toBeTruthy();
    expect(screen.getByText("192.0.2.0/24")).toBeTruthy();

    const form = screen.getByRole("heading", { name: "Record a new indicator" }).closest("section")!;
    fireEvent.change(within(form).getByLabelText(/^Value/), { target: { value: "192.0.2[.]10" } });
    fireEvent.change(within(form).getByLabelText(/^Tags/), { target: { value: "Demo, phishing" } });
    fireEvent.change(within(form).getByLabelText(/^Source \(/), { target: { value: "demo-sector-isac" } });
    fireEvent.change(within(form).getByLabelText(/^Source grade/), { target: { value: "B" } });
    fireEvent.click(within(form).getByRole("button", { name: "Record indicator" }));
    expect(await screen.findByText(/with a score of 12\/100/)).toBeTruthy();
    const created = JSON.parse(String(calls.find((c) => c.url.endsWith("/api/indicators") && c.init.method === "POST")?.init.body)) as Record<string, unknown>;
    expect(created.tags).toEqual(["demo", "phishing"]);
    expect((created.observations as Record<string, unknown>[])[0]).toMatchObject({ source: "demo-sector-isac", grade: "B", verdict: "malicious" });

    fireEvent.click((await screen.findAllByRole("button", { name: /Explain/ }))[0]!);
    const obsForm = (await screen.findByRole("heading", { name: "Add an observation" })).closest("form")!;
    fireEvent.change(within(obsForm).getByLabelText(/^Source \(/), { target: { value: "bad" } });
    fireEvent.submit(obsForm);
    expect(await screen.findByText("String should match pattern")).toBeTruthy();
    fireEvent.change(within(obsForm).getByLabelText(/^Source \(/), { target: { value: "demo-honeypot-net" } });
    fireEvent.change(within(obsForm).getByLabelText(/^Copies another/), { target: { value: "demo-community-list" } });
    fireEvent.submit(obsForm);
    expect(await screen.findByText(/Observation added/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  });

  it("says when the instance is read-only and when the API cannot be reached", async () => {
    readOnly = true;
    const { unmount } = render(<Workspace />);
    expect(await screen.findByText(/read-only instance/)).toBeTruthy();
    unmount();

    vi.useFakeTimers({ shouldAdvanceTime: true });
    healthFailures = 1000;
    render(<Workspace />);
    await vi.advanceTimersByTimeAsync(130_000);
    expect(await screen.findByText(/The API is not reachable right now/)).toBeTruthy();
    vi.useRealTimers();
  });
});
