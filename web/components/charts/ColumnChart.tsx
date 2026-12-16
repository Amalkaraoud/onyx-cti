"use client";
import {useState, useId} from "react";
import { linearScale, niceTicks } from "@/lib/chart";

/** Vertical bars for a short series (for example, counts per month). */
export function ColumnChart({ title, description, data:all, color = "#0072B2", height = 220 }: {
  title: string;
  description: string;
  data: { label: string; value: number }[];
  color?: string;
  height?: number;
}) {
  const [months,setMonths]=useState(24);
  const [area,setArea]=useState(false);
  const [active,setActive]=useState<number|null>(null);
  const id=useId();
  const data=all.slice(-months);
  const W = 760;
  const M = { top: 12, right: 10, bottom: 40, left: 40 };
  const max = Math.max(1, ...data.map((d) => d.value));
  const ticks = niceTicks(0, max, 4);
  const top = Math.max(max, ticks[ticks.length - 1] ?? max);
  const y = linearScale([0, top], [height - M.bottom, M.top]);
  const bw = (W - M.left - M.right) / Math.max(1, data.length);
  return (
    <figure className="trend">
      <figcaption>{title}</figcaption>
      <div className="trendbar">
        <output>{active!==null&&data[active]?data[active].label+" · "+data[active].value+" entries":data.reduce((s,d)=>s+d.value,0).toLocaleString("en-GB")+" entries · "+data.length+" months"}</output>
        <div>{[6,12,24].map(n=><button key={n} aria-pressed={months===n} onClick={()=>{setMonths(n);setActive(null)}}>{n}M</button>)}</div>
        <div><button aria-pressed={!area} onClick={()=>setArea(false)}>Bars</button><button aria-pressed={area} onClick={()=>setArea(true)}>Area</button></div>
      </div>
      <svg onPointerLeave={()=>setActive(null)} onPointerMove={e=>{
        const box=e.currentTarget.getBoundingClientRect();
        const i=Math.floor(((e.clientX-box.left)*W/box.width-M.left)/bw);
        setActive(i>=0&&i<data.length?i:null)
      }} className="chart" viewBox={`0 0 ${W} ${height}`} role="img" aria-label={`${title}. ${description}`}>
        <defs><linearGradient id={id} x1="0" y1="0" x2="0" y2="1">
        <stop stopColor="#036ea7"/><stop offset="1" stopColor="#5140c9" stopOpacity={area?.04:1}/></linearGradient></defs>
        {area && data.length>0 && <polygon fill={"url(#"+id+")"} points={[[M.left+bw/2,y(0)],...data.map((d,i)=>[M.left+(i+.5)*bw,y(d.value)]),[W-M.right-bw/2,y(0)]].map(a=>a.join(",")).join(" ")}/>}
        {area && <polyline fill="none" stroke={color} strokeWidth="2" points={data.map((d,i)=>[M.left+(i+.5)*bw,y(d.value)].join(",")).join(" ")}/>}
        <g className="grid">{ticks.map((t) => <line key={t} x1={M.left} x2={W - M.right} y1={y(t)} y2={y(t)} />)}</g>
        <g className="axis">
          {ticks.map((t) => <text key={t} x={M.left - 6} y={y(t) + 4} textAnchor="end">{t}</text>)}
          <line x1={M.left} x2={W - M.right} y1={height - M.bottom} y2={height - M.bottom} />
        </g>
        {data.map((d, i) => (
          <g key={d.label}>
            {area?<circle cx={M.left+(i+.5)*bw} cy={y(d.value)} r={active===i?5:3} fill={active===i?"#bb4126":"#243897"}/>:<rect rx="3" x={M.left + i * bw + 2} y={y(d.value)} width={Math.max(1, bw - 4)} height={height - M.bottom - y(d.value)} fill={active===i?"#b63821":"url(#"+id+")"}>
              <title>{`${d.label}: ${d.value}`}</title>
            </rect>}
            {(i % Math.ceil(data.length / 6) === 0) && (
              <text x={M.left + i * bw + bw / 2} y={height - M.bottom + 16} textAnchor="middle">{d.label}</text>
            )}
          </g>
        ))}
      </svg>
      <label className="scrub">Inspect a month<input type="range" min="0" max={Math.max(0,data.length-1)} value={active??data.length-1} onChange={e=>setActive(Number(e.target.value))} onFocus={()=>setActive(data.length-1)} onBlur={()=>setActive(null)}/></label>
      <details>
        <summary>Show the data as a table</summary>
        <table><thead><tr><th scope="col">Period</th><th scope="col" className="num">Count</th></tr></thead>
          <tbody>{data.map((d) => <tr key={d.label}><td>{d.label}</td><td className="num">{d.value}</td></tr>)}</tbody></table>
      </details>
    </figure>
  );
}
