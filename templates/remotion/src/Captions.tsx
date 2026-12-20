import { AbsoluteFill, interpolate, Sequence, useCurrentFrame, useVideoConfig } from "remotion";
import { usePlanFont } from "./font";
import { CAPTION_Y, textBox, theme } from "./theme";
import type { CaptionGroup, Plan, ShortProps } from "./types";

const Caption: React.FC<{ text: string; font: string }> = ({ text, font }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const b = textBox(width, height);
  // 5-frame pop: 0.85 -> 1.06 -> 1
  const scale = interpolate(frame, [0, 3, 5], [0.85, 1.06, 1], { extrapolateRight: "clamp" });
  return (
    <div
      style={{
        position: "absolute",
        left: b.left,
        width: b.width,
        top: height * CAPTION_Y,
        transform: `translateY(-50%) scale(${scale})`,
        textAlign: "center",
        fontFamily: font,
        fontWeight: 900,
        fontSize: 76,
        lineHeight: 1.05,
        color: "#FFFFFF",
        WebkitTextStroke: "12px #000",
        paintOrder: "stroke fill",
        textShadow: "6px 6px 0 #000",
      }}
    >
      {text}
    </div>
  );
};

export const Captions: React.FC<{ groups: CaptionGroup[]; plan: Plan }> = ({ groups, plan }) => {
  const { fps } = useVideoConfig();
  const font = theme(plan).font;
  return (
    <AbsoluteFill>
      {groups.map((g, i) => (
        <Sequence
          key={i}
          name={g.text}
          from={Math.round(g.start * fps)}
          durationInFrames={Math.max(1, Math.round(g.end * fps) - Math.round(g.start * fps))}
          layout="none"
        >
          <Caption text={g.text} font={font} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

// Transparent clip with only the captions, for editing in CapCut / Premiere / After Effects.
export const CaptionsOnly: React.FC<ShortProps> = ({ plan, captions }) => {
  usePlanFont(plan);
  if (!plan) return null;
  return <Captions groups={captions} plan={plan} />;
};
