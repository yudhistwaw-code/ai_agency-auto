import React from "react";
import { Composition } from "remotion";
import { Short } from "./Short";
import type { ShortProps } from "./types";

const defaultProps: ShortProps = {
  title: "Contoh Judul Shorts",
  fps: 30,
  seed: 7,
  scenes: [
    { text: "Jam dua pagi token listrik bunyi ting, saldo tinggal tujuh belas ribu.", mood: "terkejut", audio: "", frames: 150 },
    { text: "Beras tinggal segenggam, mi instan sisa dua bungkus.", mood: "sedih", audio: "", frames: 135 },
    { text: "Di telepon ibu tetap jawab, aman kok bu.", mood: "hangat", audio: "", frames: 120 },
    { text: "Besoknya beli token sepuluh ribu, sisanya buat pulsa darurat.", mood: "lucu", audio: "", frames: 120 },
  ],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="Short"
      component={Short}
      durationInFrames={300}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={defaultProps}
      calculateMetadata={({ props }) => {
        const total = (props.scenes || []).reduce(
          (acc, s) => acc + Math.max(1, Math.round(Number(s.frames) || 1)),
          0
        );
        return { durationInFrames: Math.max(30, total), fps: Number(props.fps) || 30 };
      }}
    />
  );
};
