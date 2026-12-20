#!/usr/bin/env node
// Render a Shorts Studio folder with this Remotion project.
//   node render.mjs <short-folder>              -> <short-folder>/out/short.mp4
//   node render.mjs <short-folder> --draft      -> first 6 s at half size, out/draft.mp4
//   node render.mjs <short-folder> --captions   -> transparent captions clip, out/captions.mov (ProRes 4444)
//   node render.mjs <short-folder> --studio     -> open Remotion Studio on that short
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const [dirArg, ...flags] = process.argv.slice(2);
if (!dirArg) {
  console.error("usage: node render.mjs <short-folder> [--draft | --captions | --studio]");
  process.exit(2);
}
const dir = resolve(dirArg);
if (!existsSync(join(dir, "plan.json"))) {
  console.error(`no plan.json in ${dir}`);
  process.exit(1);
}
const plan = JSON.parse(readFileSync(join(dir, "plan.json"), "utf8"));
if (!existsSync(join(dir, plan.audio.mix))) {
  console.error(`missing ${plan.audio.mix}: run mix_audio.py first`);
  process.exit(1);
}
mkdirSync(join(dir, "out"), { recursive: true });

const has = (f) => flags.includes(f);
const extra = flags.filter((f) => !["--draft", "--captions", "--studio"].includes(f));
let args;
if (has("--studio")) {
  args = ["remotion", "studio", `--public-dir=${dir}`];
} else if (has("--captions")) {
  args = ["remotion", "render", "CaptionsOnly", join(dir, "out", "captions.mov"), `--public-dir=${dir}`,
    "--codec=prores", "--prores-profile=4444", "--pixel-format=yuva444p10le", "--image-format=png"];
} else if (has("--draft")) {
  const last = Math.min(Math.round(6 * plan.format.fps), Math.round(plan.scenes.at(-1).end * plan.format.fps)) - 1;
  args = ["remotion", "render", "Short", join(dir, "out", "draft.mp4"), `--public-dir=${dir}`,
    `--frames=0-${last}`, "--scale=0.5"];
} else {
  args = ["remotion", "render", "Short", join(dir, "out", "short.mp4"), `--public-dir=${dir}`, "--crf=18"];
}
const r = spawnSync("npx", [...args, ...extra], { cwd: here, stdio: "inherit", shell: process.platform === "win32" });
process.exit(r.status ?? 1);
