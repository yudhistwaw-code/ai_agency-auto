import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { Character2D } from "./Character2D";
import { FONT, THEMES } from "./theme";
import type { Mood, SceneData } from "./types";

const CLAMP = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** PRNG sederhana (deterministik) supaya dekorasi background konsisten tiap render. */
function makeRng(seed: number) {
  let s = Math.floor(seed) % 2147483647;
  if (s <= 0) s += 2147483646;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

type TimedWord = { text: string; start: number; end: number };

/**
 * Perkiraan waktu tiap kata dari durasi voiceover scene (tanpa perlu timestamp TTS):
 * kata panjang & diikuti tanda baca mendapat porsi waktu lebih besar.
 */
function buildTimeline(text: string, durationInFrames: number): TimedWord[] {
  const words = text.trim().split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  const weights = words.map((w) => {
    const clean = w.replace(/[^\p{L}\p{N}]/gu, "");
    const pause = /[.,!?;:…"—]$/.test(w) ? 5 : 0;
    return Math.max(2, clean.length) + pause;
  });
  const total = weights.reduce((a, b) => a + b, 0) || 1;
  const lead = Math.min(10, Math.floor(durationInFrames * 0.05));
  const usable = Math.max(1, durationInFrames - lead - 6);
  let cursor = lead;
  return words.map((w, i) => {
    const dur = Math.max(4, (weights[i] / total) * usable);
    const item: TimedWord = { text: w, start: cursor, end: cursor + dur };
    cursor += dur;
    return item;
  });
}

const Caption: React.FC<{ text: string; duration: number; accent: string; glow: string }> = ({
  text,
  duration,
  accent,
  glow,
}) => {
  const frame = useCurrentFrame();
  const words = React.useMemo(() => buildTimeline(text, duration), [text, duration]);
  if (!words.length) return null;

  const fontSize = words.length > 30 ? 60 : 72;
  let active = -1;
  for (let i = 0; i < words.length; i++) {
    if (frame >= words[i].start) active = i;
  }

  return (
    <div
      style={{
        position: "absolute",
        left: 62,
        right: 62,
        top: 1210,
        display: "flex",
        justifyContent: "center",
      }}
    >
      <div
        style={{
          maxWidth: 956,
          width: "100%",
          padding: "42px 44px 48px",
          borderRadius: 46,
          background: "rgba(8,8,20,0.6)",
          border: "4px solid rgba(255,255,255,0.10)",
          boxShadow: "0 26px 70px rgba(0,0,0,0.4)",
          textAlign: "center",
        }}
      >
        <div
          style={{
            fontSize,
            lineHeight: 1.24,
            fontWeight: 800,
            letterSpacing: -0.4,
            color: "#ffffff",
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "center",
            alignItems: "baseline",
            columnGap: "0.26em",
            rowGap: "0.08em",
          }}
        >
          {words.map((w, i) => {
            const isActive = i === active;
            const done = i < active;
            const pop = interpolate(frame, [w.start - 2, w.start + 3], [0, 1], CLAMP);
            const opacity = done ? 0.96 : isActive ? 1 : i === active + 1 ? 0.52 : 0.34;
            return (
              <span
                key={i}
                style={{
                  display: "inline-block",
                  whiteSpace: "pre",
                  opacity,
                  color: isActive ? accent : "#ffffff",
                  transform: isActive
                    ? `translateY(${-6 * pop}px) scale(${1 + 0.09 * pop})`
                    : "translateY(0px) scale(1)",
                  textShadow: isActive ? `0 0 28px ${glow}` : "0 3px 0 rgba(0,0,0,0.35)",
                }}
              >
                {w.text}
              </span>
            );
          })}
        </div>
      </div>
    </div>
  );
};

const Background: React.FC<{ mood: Mood; frame: number; seed: number }> = ({ mood, frame, seed }) => {
  const theme = THEMES[mood];
  const blobs = React.useMemo(() => {
    const r = makeRng(seed * 977 + 13);
    return Array.from({ length: 5 }, (_, i) => ({
      x: 120 + r() * 840,
      y: 220 + r() * 1500,
      size: 520 + r() * 420,
      color: i % 2 === 0 ? theme.accent : theme.accent2,
      speed: 0.008 + r() * 0.01,
      phase: r() * Math.PI * 2,
      opacity: 0.34 + r() * 0.18,
    }));
  }, [seed, theme.accent, theme.accent2]);

  const particles = React.useMemo(() => {
    const r = makeRng(seed * 331 + 7);
    return Array.from({ length: 14 }, () => ({
      x: r() * 1080,
      y0: r() * 1920,
      size: 12 + r() * 22,
      speed: 1.4 + r() * 3.2,
      round: r() > 0.45,
      color: r() > 0.5 ? theme.accent : theme.accent2,
      alpha: 0.16 + r() * 0.22,
    }));
  }, [seed, theme.accent, theme.accent2]);

  return (
    <AbsoluteFill>
      <AbsoluteFill
        style={{
          background: `linear-gradient(168deg, ${theme.bgTop} 0%, ${theme.bgBottom} 100%)`,
        }}
      />
      {/* pola garis diagonal tipis supaya background tidak terasa kosong */}
      <AbsoluteFill
        style={{
          background:
            "repeating-linear-gradient(132deg, rgba(255,255,255,0.055) 0px, rgba(255,255,255,0.055) 3px, transparent 3px, transparent 54px)",
        }}
      />
      {/* blob warna lembut yang bergerak pelan */}
      {blobs.map((b, i) => {
        const dx = Math.sin(frame * b.speed + b.phase) * 70;
        const dy = Math.cos(frame * b.speed * 0.8 + b.phase) * 80;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: b.x - b.size / 2 + dx,
              top: b.y - b.size / 2 + dy,
              width: b.size,
              height: b.size,
              borderRadius: "50%",
              background: `radial-gradient(circle at 38% 36%, ${b.color} 0%, transparent 68%)`,
              opacity: b.opacity,
            }}
          />
        );
      })}
      {/* cahaya di belakang karakter */}
      <div
        style={{
          position: "absolute",
          left: 90,
          top: 210,
          width: 900,
          height: 980,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${theme.glow} 0%, transparent 62%)`,
          opacity: 0.3 + 0.06 * Math.sin(frame / 14),
          transform: `scale(${1 + 0.03 * Math.sin(frame / 18)})`,
        }}
      />
      {/* partikel kecil melayang naik */}
      {particles.map((p, i) => {
        const y = (((p.y0 - frame * p.speed) % 2020) + 2020) % 2020 - 50;
        const x = p.x + Math.sin(frame / 22 + i) * 22;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: x,
              top: y,
              width: p.size,
              height: p.size,
              borderRadius: p.round ? "50%" : "28%",
              background: p.color,
              opacity: p.alpha,
              transform: p.round ? undefined : `rotate(${frame * 1.2 + i * 30}deg)`,
            }}
          />
        );
      })}
      {/* vignette bawah supaya caption selalu terbaca */}
      <AbsoluteFill
        style={{
          background: "linear-gradient(180deg, transparent 55%, rgba(0,0,0,0.5) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};

export const Scene: React.FC<{ scene: SceneData; index: number; total: number; seed?: number }> = ({
  scene,
  index,
  total,
  seed = 1,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const mood: Mood = scene.mood && THEMES[scene.mood] ? scene.mood : "netral";
  const theme = THEMES[mood];
  const dur = Math.max(1, durationInFrames);

  const enter = interpolate(frame, [0, 10], [0, 1], CLAMP);
  const scaleIn = interpolate(frame, [0, 14], [1.05, 1], CLAMP);
  const label = scene.label || `BAGIAN ${index + 1}/${total}`;

  return (
    <AbsoluteFill style={{ backgroundColor: theme.bgBottom, fontFamily: FONT, color: "#ffffff" }}>
      <Background mood={mood} frame={frame} seed={seed * 31 + index} />

      <AbsoluteFill style={{ opacity: enter, transform: `scale(${scaleIn})` }}>
        <Character2D mood={mood} />

        {/* label bagian */}
        <div
          style={{
            position: "absolute",
            left: 70,
            top: 1146,
            padding: "10px 24px",
            borderRadius: 999,
            background: theme.accent,
            color: theme.ink,
            fontSize: 30,
            fontWeight: 800,
            letterSpacing: 1.2,
            boxShadow: "0 10px 26px rgba(0,0,0,0.3)",
          }}
        >
          {label}
        </div>

        <Caption text={scene.text} duration={dur} accent={theme.accent} glow={theme.glow} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
