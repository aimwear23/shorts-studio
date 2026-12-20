import { CalculateMetadataFunction, Composition, staticFile } from "remotion";
import { CaptionsOnly } from "./Captions";
import { Short } from "./Short";
import type { CaptionGroup, Plan, ShortProps } from "./types";

// Reads ../plan.json and ../captions.json (see remotion.config.ts) and sizes the video from the plan.
const loadPlan: CalculateMetadataFunction<ShortProps> = async () => {
  const plan: Plan = await fetch(staticFile("plan.json")).then((r) => {
    if (!r.ok) throw new Error("plan.json not found one folder above the Remotion project");
    return r.json();
  });
  let captions: CaptionGroup[] = [];
  if (plan.captions?.file) {
    captions = await fetch(staticFile(plan.captions.file))
      .then((r) => (r.ok ? r.json() : { groups: [] }))
      .then((j) => j.groups ?? [])
      .catch(() => []);
  }
  const { width, height, fps } = plan.format;
  const end = plan.scenes[plan.scenes.length - 1].end;
  return { width, height, fps, durationInFrames: Math.max(1, Math.round(end * fps)), props: { plan, captions } };
};

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="Short"
      component={Short}
      defaultProps={{ plan: null, captions: [] } as ShortProps}
      calculateMetadata={loadPlan}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={300}
    />
    <Composition
      id="CaptionsOnly"
      component={CaptionsOnly}
      defaultProps={{ plan: null, captions: [] } as ShortProps}
      calculateMetadata={loadPlan}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={300}
    />
  </>
);
