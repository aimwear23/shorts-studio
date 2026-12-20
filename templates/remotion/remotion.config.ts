import { Config } from "@remotion/cli/config";

// The short's own folder (plan.json, captions.json, audio/, assets/) is passed with --public-dir,
// so one install of this renderer serves every short. render.mjs does that for you.
Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
