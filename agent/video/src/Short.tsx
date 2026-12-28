import React from "react";
import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
} from "remotion";
import { Scene } from "./Scene";
import { FONT, THEMES } from "./theme";
import type { ShortProps } from "./types";

const CLAMP = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

export const Short: React.FC<ShortProps> = ({ title, scenes, seed = 1 }) => {
  const frame = useCurrentFrame();

  // Hitung posisi mulai tiap scene (kumulatif) — jumlah frame sudah dihitung agent dari durasi voiceover.
  const lengths = scenes.map((s) => Math.max(1, Math.round(Number(s.frames) || 1)));
  const starts: number[] = [];
  let cursor = 0;
  for (const len of lengths) {
    starts.push(cursor);
    cursor += len;
  }
  const total = Math.max(1, cursor);

  return (
    <AbsoluteFill style={{ backgroundColor: "#07070f", fontFamily: FONT, color: "#ffffff" }}>
      {scenes.map((s, i) => (
        <Sequence key={i} from={starts[i]} durationInFrames={lengths[i]} name={`Scene ${i + 1}`}>
          <Scene scene={s} index={i} total={scenes.length} seed={seed + i} />
          {s.audio ? <Audio src={staticFile(s.audio)} /> : null}
        </Sequence>
      ))}

      {/* Judul di atas (di bawah area UI atas Shorts) */}
      {title ? (
        <div
          style={{
            position: "absolute",
            top: 128,
            left: 60,
            right: 60,
            display: "flex",
            justifyContent: "center",
          }}
        >
          <div
            style={{
              maxWidth: 900,
              padding: "20px 38px",
              borderRadius: 999,
              background: "rgba(6,6,16,0.58)",
              border: "3px solid rgba(255,255,255,0.16)",
              fontSize: 40,
              fontWeight: 800,
              lineHeight: 1.16,
              textAlign: "center",
              letterSpacing: 0.2,
              textShadow: "0 2px 0 rgba(0,0,0,0.35)",
            }}
          >
            {title}
          </div>
        </div>
      ) : null}

      {/* Progress bar tersegmentasi di paling atas */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 16,
          display: "flex",
          gap: 8,
          padding: "0 16px",
          alignItems: "center",
        }}
      >
        {scenes.map((s, i) => {
          const len = lengths[i];
          const theme = THEMES[s.mood] ?? THEMES.netral;
          const p = interpolate(frame, [starts[i], starts[i] + len], [0, 1], CLAMP);
          return (
            <div
              key={i}
              style={{
                flex: len,
                height: 8,
                borderRadius: 999,
                background: "rgba(255,255,255,0.24)",
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  width: `${Math.max(0, Math.min(1, p)) * 100}%`,
                  height: "100%",
                  borderRadius: 999,
                  background: theme.accent,
                }}
              />
            </div>
          );
        })}
      </div>

      {/* Penanda akhir total durasi (tidak tampil; menjaga referensi total tetap terpakai) */}
      <div style={{ display: "none" }} data-total-frames={total} />
    </AbsoluteFill>
  );
};
