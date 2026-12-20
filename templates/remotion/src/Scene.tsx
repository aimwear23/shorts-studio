import { AbsoluteFill, Img, interpolate, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { SAFE, textBox, theme } from "./theme";
import type { Plan, SceneSpec } from "./types";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// Moves full-frame media: a slow zoom or a side pan across the scene's length.
const useMediaTransform = (motion: SceneSpec["motion"]) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const p = interpolate(frame, [0, durationInFrames], [0, 1], clamp);
  switch (motion) {
    case "zoom-in":
      return `scale(${1.04 + 0.12 * p})`;
    case "zoom-out":
      return `scale(${1.16 - 0.12 * p})`;
    case "pan-left":
      return `scale(1.2) translateX(${6 - 12 * p}%)`;
    case "pan-right":
      return `scale(1.2) translateX(${-6 + 12 * p}%)`;
    default:
      return "scale(1.04)";
  }
};

// Text cards enter with a short rise and fade; zoom motions drift the card a little.
const useCardStyle = (motion: SceneSpec["motion"], delayFrames = 0): React.CSSProperties => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const enter = spring({ frame: frame - delayFrames, fps, config: { damping: 200 }, durationInFrames: 10 });
  const p = interpolate(frame, [0, durationInFrames], [0, 1], clamp);
  const drift = motion === "zoom-in" ? 1 + 0.05 * p : motion === "zoom-out" ? 1.05 - 0.05 * p : 1;
  return { opacity: enter, transform: `translateY(${(1 - enter) * 40}px) scale(${drift})` };
};

const Box: React.FC<{ children: React.ReactNode; centerY?: number }> = ({ children, centerY = 0.4 }) => {
  const { width, height } = useVideoConfig();
  const b = textBox(width, height);
  return (
    <div
      style={{
        position: "absolute",
        left: b.left,
        width: b.width,
        top: height * centerY,
        transform: "translateY(-50%)",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        textAlign: "center",
      }}
    >
      {children}
    </div>
  );
};

export const Scene: React.FC<{ scene: SceneSpec; plan: Plan }> = ({ scene: s, plan }) => {
  const t = theme(plan);
  const { height, fps } = useVideoConfig();
  const media = useMediaTransform(s.motion);
  const card = useCardStyle(s.motion);
  const frame = useCurrentFrame();
  const strong: React.CSSProperties = { color: t.fg, fontWeight: 900, lineHeight: 1.08, margin: 0 };

  if (s.layout === "image" || s.layout === "video" || s.layout === "stage") {
    // stage scenes are pre-drawn by render_stage.py; the camera move is already in the clip
    const fill: React.CSSProperties = {
      width: "100%",
      height: "100%",
      objectFit: "cover",
      transform: s.layout === "stage" ? undefined : media,
    };
    return (
      <AbsoluteFill style={{ overflow: "hidden" }}>
        {s.layout === "image" ? (
          <Img src={staticFile(s.src!)} style={fill} />
        ) : s.layout === "stage" ? (
          <OffthreadVideo src={staticFile(s.clip ?? `assets/stage/${s.id}.mp4`)} muted style={fill} />
        ) : (
          <OffthreadVideo src={staticFile(s.src!)} muted trimBefore={Math.round((s.trimStart ?? 0) * fps)} style={fill} />
        )}
        {s.text ? (
          <Box centerY={SAFE.top + 0.06}>
            <div
              style={{
                ...card,
                ...strong,
                fontSize: 64,
                background: "rgba(0,0,0,0.55)",
                padding: "14px 28px",
                borderRadius: 18,
              }}
            >
              {s.text}
            </div>
          </Box>
        ) : null}
      </AbsoluteFill>
    );
  }

  if (s.layout === "stat") {
    return (
      <Box centerY={0.4}>
        <div style={{ ...card, display: "flex", flexDirection: "column", alignItems: "center" }}>
          <p style={{ ...strong, color: t.accent, fontSize: height * 0.16 }}>{s.value}</p>
          <p style={{ ...strong, fontSize: 64, marginTop: 24 }}>{s.label}</p>
        </div>
      </Box>
    );
  }

  if (s.layout === "list") {
    const items = s.items ?? [];
    const step = Math.min(18, Math.floor((useVideoConfig().durationInFrames * 0.6) / Math.max(1, items.length)));
    return (
      <Box centerY={0.38}>
        <p style={{ ...strong, ...card, color: t.accent, fontSize: 82, marginBottom: 40 }}>{s.heading}</p>
        {items.map((it, i) => {
          const a = spring({ frame: frame - 6 - i * step, fps, config: { damping: 200 }, durationInFrames: 10 });
          return (
            <p key={i} style={{ ...strong, fontSize: 70, margin: "14px 0", opacity: a, transform: `translateX(${(1 - a) * -60}px)` }}>
              {it}
            </p>
          );
        })}
      </Box>
    );
  }

  if (s.layout === "quote") {
    return (
      <Box centerY={0.4}>
        <div style={{ ...card, borderLeft: `14px solid ${t.accent}`, paddingLeft: 36, textAlign: "left" }}>
          <p style={{ ...strong, fontSize: 84, fontStyle: "italic" }}>{"\u201c" + s.text + "\u201d"}</p>
          {s.by ? <p style={{ ...strong, color: t.accent, fontSize: 52, marginTop: 28 }}>{"\u2014 " + s.by}</p> : null}
        </div>
      </Box>
    );
  }

  // title, and any layout this renderer does not know yet (shown with its id so nothing silently disappears)
  return (
    <Box centerY={0.4}>
      <p style={{ ...strong, ...card, fontSize: 100 }}>{s.text ?? `[${s.layout}] ${s.id}`}</p>
    </Box>
  );
};
