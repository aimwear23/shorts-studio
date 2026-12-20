export type Motion = "none" | "zoom-in" | "zoom-out" | "pan-left" | "pan-right";

export type SceneSpec = {
  id: string;
  start: number;
  end: number;
  layout: "title" | "image" | "video" | "stat" | "list" | "quote" | "stage" | string;
  clip?: string;
  motion?: Motion;
  text?: string;
  src?: string;
  trimStart?: number;
  value?: string;
  label?: string;
  heading?: string;
  items?: string[];
  by?: string;
};

export type Plan = {
  version: number;
  title: string;
  format: { width: number; height: number; fps: number };
  audio: { voice: string; mix: string };
  captions?: { file: string; burnIn?: boolean; uppercase?: boolean };
  style?: { background?: string; text?: string; accent?: string; font?: string; fontFile?: string };
  scenes: SceneSpec[];
};

export type CaptionGroup = { text: string; start: number; end: number };

export type ShortProps = { plan: Plan | null; captions: CaptionGroup[] };
