import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Finder } from "@/components/Finder";
import { Globe } from "@/components/home/Globe";
import { DataStamp } from "@/components/home/DataStamp";
import { SiteHeader } from "@/components/SiteHeader";
import { ColumnChart } from "@/components/charts/ColumnChart";

const state = vi.hoisted(() => ({ status: "ready" }));
vi.mock("next/navigation", () => ({ usePathname: () => "/lab/" }));
vi.mock("@/lib/data", () => ({
  useDataset: () => ({
    status: state.status,
    data: {
      generated_at: "2026-12-15T12:00:00Z", algorithm_version: "3",
      sources: [
        { source: { id: "cisa-kev" }, status: "ok", records: 1250 },
        { source: { id: "mitre-attack" }, status: "ok", records: 0 },
        { source: { id: "feodotracker" }, status: "unavailable", records: 0 }
      ],
      groups: [{ id: "G0001", name: "Test Group", aliases: ["Orchid"] }],
      vulnerabilities: [{ cve: "CVE-2026-1234", vendor: "Acme", product: "Demo", name: "Example" }]
    }
  })
}));
afterEach(() => {
  state.status = "ready";
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

it("distinguishes unavailable feeds from a successful empty feed", () => {
  const { rerender } = render(<DataStamp />);
  for (const value of ["1,250","2 / 3","Unavailable","0"]) expect(screen.getByText(value)).toBeTruthy();
  state.status = "loading";
  rerender(<DataStamp />);
  expect(screen.getByRole("status").textContent).toMatch(/Reading/);
  state.status = "error";
  rerender(<DataStamp />);
  expect(screen.getByRole("status").textContent).toMatch(/unavailable/);
});

it("marks the current page and opens a searchable snapshot by keyboard", () => {
  const {container} = render(<SiteHeader />);
  expect(screen.getByText("Signal Lab").getAttribute("aria-current")).toBe("page");
  const dialog = container.querySelector("dialog")!;
  dialog.showModal = () => dialog.setAttribute("open", "");
  dialog.close = () => {dialog.removeAttribute("open"); fireEvent(dialog,new Event("close"))};
  fireEvent.keyDown(window,{key:"k"});
  expect(dialog.open).toBe(false);
  fireEvent.keyDown(window,{key:"k",ctrlKey:true});
  const input = screen.getByRole("searchbox");
  expect(document.activeElement).toBe(input);
  const search = (value:string) => fireEvent.change(input,{target:{value}});
  search(" ORCHID ");
  expect(screen.getByText("Test Group").closest("a")?.getAttribute("href")).toContain("id=G0001");
  expect(screen.queryByText("CVE-2026-1234")).toBeNull();
  search("acme");
  expect(screen.getByText("CVE-2026-1234").closest("a")?.getAttribute("href")).toContain("q=CVE-2026-1234");
  search("missing");
  expect(screen.getByRole("status").textContent).toMatch(/No matches/);
  fireEvent.click(screen.getByText("Close"));
  expect(dialog.open).toBe(false);
});

it("reports loading and unavailable sources in the finder", () => {
  state.status="loading";
  const {container,rerender}=render(<Finder/>);
  const dialog=container.querySelector("dialog")!;
  dialog.showModal=()=>dialog.setAttribute("open","");
  fireEvent.click(screen.getByRole("button",{name:"Search intelligence"}));
  expect(screen.getByRole("status").textContent).toMatch(/Loading/);
  state.status="error";
  rerender(<Finder/>);
  expect(screen.getByRole("status").textContent).toMatch(/unavailable/);
});

it("filters the time window and inspects both area and bar values", () => {
  const data=Array.from({length:24},(_,i)=>({label:"Period "+(i+1),value:i+1}));
  const {container}=render(<ColumnChart title="KEV" description="Entries" data={data}/>);
  const output=()=>container.querySelector("output")!.textContent;
  expect(output()).toContain("300 entries");
  fireEvent.click(screen.getByText("6M"));
  expect(output()).toContain("129 entries");
  expect(container.querySelectorAll("rect")).toHaveLength(6);
  fireEvent.click(screen.getByText("Area"));
  expect(container.querySelectorAll("circle")).toHaveLength(6);
  const scrub=screen.getByRole("slider");
  fireEvent.focus(scrub);
  expect(output()).toContain("Period 24");
  fireEvent.change(scrub,{target:{value:"0"}});
  expect(output()).toContain("Period 19");
  fireEvent.blur(scrub);
  fireEvent.click(screen.getByText("Bars"));
  const svg=screen.getByRole("img");
  vi.spyOn(svg,"getBoundingClientRect").mockReturnValue(new DOMRect(0,0,760,220));
  fireEvent(svg,new MouseEvent("pointermove",{clientX:50,bubbles:true}));
  expect(output()).toContain("Period 19");
  fireEvent.pointerLeave(svg);
  expect(output()).toContain("129 entries");
});

it("renders the globe, respects reduced motion and responds to rotation controls", () => {
  vi.stubGlobal("matchMedia",()=>({matches:true}));
  let tick:FrameRequestCallback=()=>{};
  vi.stubGlobal("requestAnimationFrame",(fn:FrameRequestCallback)=>{tick=fn;return 42});
  const cancel=vi.fn();
  vi.stubGlobal("cancelAnimationFrame",cancel);
  const clearRect=vi.fn(),fillRect=vi.fn();
  const gradient=()=>({addColorStop:vi.fn()});
  const ctx=new Proxy<Record<string,unknown>>({clearRect,fillRect,createRadialGradient:gradient,createLinearGradient:gradient},
    {get:(o,k:string)=>o[k]??(()=>undefined)});
  vi.spyOn(HTMLCanvasElement.prototype,"getContext").mockReturnValue(ctx as unknown as CanvasRenderingContext2D);
  const {container,unmount}=render(<Globe/>);
  expect(fillRect.mock.calls.length).toBeGreaterThan(100);
  act(()=>tick(200));
  expect(clearRect).toHaveBeenCalledTimes(1);
  fireEvent.click(screen.getByLabelText("Rotate globe left"));
  act(()=>tick(300));
  expect(clearRect).toHaveBeenCalledTimes(2);
  fireEvent.click(screen.getByLabelText("Rotate globe right"));
  const canvas=container.querySelector("canvas")!;
  canvas.setPointerCapture=vi.fn();
  fireEvent(canvas,new MouseEvent("pointerdown",{clientX:20,bubbles:true}));
  fireEvent(canvas,new MouseEvent("pointermove",{clientX:70,bubbles:true}));
  act(()=>tick(400));
  expect(clearRect).toHaveBeenCalledTimes(3);
  fireEvent.lostPointerCapture(canvas);
  fireEvent.click(screen.getByText("Rotate"));
  act(()=>tick(500));
  expect(screen.getByText("Pause")).toBeTruthy();
  unmount();
  expect(cancel).toHaveBeenCalledWith(42);
});
