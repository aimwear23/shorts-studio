import { AbsoluteFill, Html5Audio, Sequence, staticFile, useVideoConfig } from "remotion";
import { Captions } from "./Captions";
import { usePlanFont } from "./font";
import { Scene } from "./Scene";
import { theme } from "./theme";
import type { ShortProps } from "./types";

export const Short: React.FC<ShortProps> = ({ plan, captions }) => {
  const { fps } = useVideoConfig();
  usePlanFont(plan);
  if (!plan) return null;
  const t = theme(plan);
  const burnIn = plan.captions?.burnIn ?? true;
  return (
    <AbsoluteFill style={{ backgroundColor: t.bg, fontFamily: t.font }}>
      {plan.scenes.map((s) => (
        <Sequence
          key={s.id}
          name={s.id}
          from={Math.round(s.start * fps)}
          durationInFrames={Math.max(1, Math.round(s.end * fps) - Math.round(s.start * fps))}
        >
          <Scene scene={s} plan={plan} />
        </Sequence>
      ))}
      {burnIn && <Captions groups={captions} plan={plan} />}
      <Html5Audio src={staticFile(plan.audio.mix)} />
    </AbsoluteFill>
  );
};
