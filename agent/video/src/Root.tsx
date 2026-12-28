import React from "react";
import { Composition } from "remotion";
import { Short } from "./Short";
import type { ShortProps } from "./types";

const defaultProps: ShortProps = {
  title: "Sample Shorts Title",
  fps: 30,
  seed: 7,
  scenes: [
    { text: "An octopus has three hearts and blue blood.", mood: "terkejut", audio: "", frames: 150 },
    { text: "Two hearts pump blood to the gills, one pumps it to the rest of the body.", mood: "semangat", audio: "", frames: 135 },
    { text: "And about two thirds of its neurons are in its eight arms.", mood: "lucu", audio: "", frames: 120 },
    { text: "So next time you see an octopus, remember: three hearts, blue blood, smart arms.", mood: "hangat", audio: "", frames: 120 },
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
