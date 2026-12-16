// Visual vocabulary for score states. Colour is never the only cue: each state
// also has a distinct shape and always a text label.
export type StateKey = "valid" | "degrading" | "stale" | "obsolete" | "contested";

export interface StateStyle {
  key: StateKey;
  label: string;
  color: string;
  shape: "circle" | "triangle" | "square" | "diamond" | "cross";
  meaning: string;
}

export const STATES: Record<StateKey, StateStyle> = {
  valid: { key: "valid", label: "Fresh", color: "#007a5a", shape: "circle", meaning: "Recently observed: freshness above 0.80." },
  degrading: { key: "degrading", label: "Ageing", color: "#b26b00", shape: "triangle", meaning: "Freshness between 0.50 and 0.80." },
  stale: { key: "stale", label: "Stale", color: "#c4410c", shape: "square", meaning: "Freshness between 0.15 and 0.50: verify before blocking." },
  obsolete: { key: "obsolete", label: "Obsolete", color: "#5f6368", shape: "cross", meaning: "Freshness at or below 0.15: likely reassigned or abandoned." },
  contested: { key: "contested", label: "Disputed", color: "#7b3fa0", shape: "diamond", meaning: "No source still supports it; at least one disputes it." },
};

export function stateOf(key: string): StateStyle {
  return (STATES as Record<string, StateStyle>)[key] ?? STATES.obsolete;
}

/** Okabe-Ito palette: distinguishable with the common forms of colour blindness. */
export const SERIES_COLORS = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9"] as const;

export function confidenceLevel(composite: number): "high" | "moderate" | "low" {
  return composite >= 0.7 ? "high" : composite >= 0.45 ? "moderate" : "low";
}
