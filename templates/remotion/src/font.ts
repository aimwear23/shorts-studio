import { useEffect, useState } from "react";
import { continueRender, delayRender, staticFile } from "remotion";
import type { Plan } from "./types";

// Loads style.fontFile (a path inside the short's folder) as the "PlanFont" family before frames are captured.
export const usePlanFont = (plan: Plan | null) => {
  const file = plan?.style?.fontFile;
  const [handle] = useState(() => (file ? delayRender("Loading " + file) : null));
  useEffect(() => {
    if (!file || handle === null) return;
    const face = new FontFace("PlanFont", `url(${staticFile(file)})`);
    face
      .load()
      .then((f) => (document.fonts as unknown as { add: (f: FontFace) => void }).add(f))
      .catch((e) => console.warn("Could not load fontFile, using fallback fonts", e))
      .finally(() => continueRender(handle));
  }, [file, handle]);
};
