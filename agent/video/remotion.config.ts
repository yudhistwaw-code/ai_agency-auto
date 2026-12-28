import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.setCodec("h264");
// 2D murni (DOM/SVG) — tidak butuh GPU/WebGL sama sekali.
Config.setChromiumOpenGlRenderer("swangle");
