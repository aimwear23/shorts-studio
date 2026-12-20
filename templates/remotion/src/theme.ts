import type { Plan } from "./types";

// Safe area for text and faces, as fractions of the frame (platform buttons and labels sit outside it).
export const SAFE = { top: 0.1, bottom: 0.22, left: 0.06, right: 0.14 };
export const CAPTION_Y = 0.68;

export const theme = (plan: Plan) => {
  const s = plan.style ?? {};
  return {
    bg: s.background ?? "#11151C",
    fg: s.text ?? "#FFFFFF",
    accent: s.accent ?? "#FFD23F",
    font: `${s.fontFile ? "PlanFont, " : ""}${s.font ? `"${s.font}", ` : ""}"Inter", "Arial Black", Arial, sans-serif`,
  };
};

// The text box: inside the safe area, centred on the safe area's middle.
export const textBox = (w: number, h: number) => ({
  left: w * SAFE.left,
  width: w * (1 - SAFE.left - SAFE.right),
  top: h * SAFE.top,
  height: h * (1 - SAFE.top - SAFE.bottom),
});
