import { stateOf, type StateStyle } from "@/lib/states";

export function StateShape({ state, size = 12 }: { state: StateStyle; size?: number }) {
  const s = size;
  const c = state.color;
  const common = { fill: c, stroke: "#000", strokeWidth: 0.8 };
  return (
    <svg width={s} height={s} viewBox="0 0 12 12" aria-hidden="true" focusable="false">
      {state.shape === "circle" && <circle cx="6" cy="6" r="5" {...common} />}
      {state.shape === "triangle" && <polygon points="6,1 11,11 1,11" {...common} />}
      {state.shape === "square" && <rect x="1.5" y="1.5" width="9" height="9" {...common} />}
      {state.shape === "diamond" && <polygon points="6,0.5 11.5,6 6,11.5 0.5,6" {...common} />}
      {state.shape === "cross" && <path d="M2 2 L10 10 M10 2 L2 10" stroke={c} strokeWidth="2.6" strokeLinecap="round" />}
    </svg>
  );
}

export function StateBadge({ state }: { state: string }) {
  const st = stateOf(state);
  return (
    <span className="badge" title={st.meaning}>
      <StateShape state={st} />
      {st.label}
    </span>
  );
}
