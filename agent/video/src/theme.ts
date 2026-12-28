import type { Mood } from "./types";

export const FONT = '"DejaVu Sans", "Liberation Sans", "Noto Sans", Arial, Helvetica, sans-serif';

export type MoodTheme = {
  bgTop: string;
  bgBottom: string;
  accent: string;
  accent2: string;
  glow: string;
  shirt: string;
  shirt2: string;
  skin: string;
  skinShade: string;
  hair: string;
  ink: string;
  cheek: string;
};

export const THEMES: Record<Mood, MoodTheme> = {
  terkejut: {
    bgTop: "#2a1a52", bgBottom: "#0b0a1f", accent: "#ffd166", accent2: "#ff7b54",
    glow: "#ffb703", shirt: "#ff7b54", shirt2: "#b23a18", skin: "#f3c6a5",
    skinShade: "#dba57f", hair: "#24140a", ink: "#1b102e", cheek: "#ff7b8a",
  },
  sedih: {
    bgTop: "#12314a", bgBottom: "#07121d", accent: "#9ad1ff", accent2: "#5c8fb8",
    glow: "#4f8fbf", shirt: "#3d6b8c", shirt2: "#1f3f57", skin: "#efc3a3",
    skinShade: "#d3a482", hair: "#0f1720", ink: "#07121d", cheek: "#e58a9a",
  },
  hangat: {
    bgTop: "#4a1d3f", bgBottom: "#180a1a", accent: "#ffd28a", accent2: "#ff9e6d",
    glow: "#ffb26b", shirt: "#ff9e6d", shirt2: "#b34a2c", skin: "#f3c6a5",
    skinShade: "#dba57f", hair: "#24110c", ink: "#1f0d1c", cheek: "#ff8fa3",
  },
  lucu: {
    bgTop: "#0f3d3e", bgBottom: "#06191b", accent: "#ffe066", accent2: "#7ae582",
    glow: "#5fd38d", shirt: "#2bb673", shirt2: "#12704a", skin: "#f3c6a5",
    skinShade: "#dba57f", hair: "#14211c", ink: "#06191b", cheek: "#ff8fa3",
  },
  semangat: {
    bgTop: "#40200f", bgBottom: "#150906", accent: "#ffcf5c", accent2: "#ff6b4a",
    glow: "#ff8c42", shirt: "#ff6b4a", shirt2: "#a82d18", skin: "#f3c6a5",
    skinShade: "#dba57f", hair: "#1e0e08", ink: "#150906", cheek: "#ff8fa3",
  },
  netral: {
    bgTop: "#1f2a44", bgBottom: "#0b111e", accent: "#ffd166", accent2: "#6ec6ff",
    glow: "#7aa2f7", shirt: "#4c6ef5", shirt2: "#283d9c", skin: "#f3c6a5",
    skinShade: "#dba57f", hair: "#141a26", ink: "#0b111e", cheek: "#ff8fa3",
  },
};
