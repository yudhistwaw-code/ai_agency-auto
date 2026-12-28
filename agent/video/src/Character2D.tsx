import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { THEMES } from "./theme";
import type { Mood } from "./types";

type Pt = [number, number];
type Arm = { shoulder: Pt; elbow: Pt; hand: Pt };

type Pose = {
  bob: number;
  breathe: number;
  sway: number;
  headTilt: number;
  left: Arm;
  right: Arm;
  rays: number; // 0..1, hanya untuk terkejut / semangat
  tear: number; // 0..1 kemajuan tetesan air mata (sedih)
};

const BASE_LEFT: Arm = { shoulder: [212, 446], elbow: [160, 540], hand: [166, 632] };
const BASE_RIGHT: Arm = { shoulder: [408, 446], elbow: [460, 540], hand: [454, 632] };

function poseFor(mood: Mood, frame: number, fps: number): Pose {
  const t = frame / Math.max(1, fps);
  const bob = Math.sin(t * 2.2) * 7;
  const breathe = 1 + Math.sin(t * 2.2) * 0.008;
  const sway = Math.sin(t * 1.1) * 1.2;
  let headTilt = 0;
  let left: Arm = BASE_LEFT;
  let right: Arm = BASE_RIGHT;
  let rays = 0;
  let tear = 0;

  switch (mood) {
    case "terkejut": {
      const shake = Math.sin(t * 22) * 7;
      left = { shoulder: [212, 446], elbow: [128, 392], hand: [146, 248 + shake] };
      right = { shoulder: [408, 446], elbow: [492, 392], hand: [474, 248 - shake] };
      headTilt = Math.sin(t * 16) * 1.6;
      rays = 0.5 + 0.5 * Math.sin(t * 12);
      break;
    }
    case "sedih": {
      left = { shoulder: [212, 446], elbow: [172, 560], hand: [252, 632] };
      right = { shoulder: [408, 446], elbow: [448, 560], hand: [368, 632] };
      headTilt = 8 + Math.sin(t * 1.0) * 1.6;
      tear = (t * 0.7) % 1;
      break;
    }
    case "hangat": {
      left = BASE_LEFT;
      right = { shoulder: [408, 446], elbow: [408, 540], hand: [334, 486 + Math.sin(t * 2.2) * 3] };
      headTilt = -5 + Math.sin(t * 1.3) * 2;
      break;
    }
    case "lucu": {
      left = { shoulder: [212, 446], elbow: [158, 548], hand: [176, 634] };
      right = {
        shoulder: [408, 446],
        elbow: [478, 388],
        hand: [458 + Math.sin(t * 8) * 28, 238 + Math.cos(t * 8) * 12],
      };
      headTilt = Math.sin(t * 4) * 4;
      break;
    }
    case "semangat": {
      const pump = Math.sin(t * 9) * 10;
      left = { shoulder: [212, 446], elbow: [148, 430], hand: [150, 284 + pump] };
      right = { shoulder: [408, 446], elbow: [472, 430], hand: [470, 284 - pump + 2] };
      headTilt = Math.sin(t * 3) * 2;
      rays = 0.5 + 0.5 * Math.sin(t * 10);
      break;
    }
    default:
      break;
  }
  return { bob, breathe, sway, headTilt, left, right, rays, tear };
}

const ArmShape: React.FC<{ arm: Arm; shirt: string; skin: string }> = ({ arm, shirt, skin }) => {
  const [sx, sy] = arm.shoulder;
  const [ex, ey] = arm.elbow;
  const [hx, hy] = arm.hand;
  return (
    <g>
      <path d={`M ${sx} ${sy} L ${ex} ${ey}`} stroke={shirt} strokeWidth={54} strokeLinecap="round" fill="none" />
      <circle cx={ex} cy={ey} r={25} fill={shirt} />
      <path d={`M ${ex} ${ey} L ${hx} ${hy}`} stroke={skin} strokeWidth={38} strokeLinecap="round" fill="none" />
      <circle cx={hx} cy={hy} r={28} fill={skin} />
      <circle cx={sx} cy={sy} r={32} fill={shirt} />
    </g>
  );
};

export const Character2D: React.FC<{ mood: Mood }> = ({ mood }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const theme = THEMES[mood] ?? THEMES.netral;
  const p = poseFor(mood, frame, fps);
  const { ink, accent, skin, skinShade, hair, shirt, shirt2, cheek } = theme;

  const browW = 10;
  const showCheeks = mood === "hangat" || mood === "lucu" || mood === "semangat";

  const tearY = 270 + p.tear * 46;
  const tearOpacity = mood === "sedih" ? Math.max(0, 1 - p.tear * 1.1) : 0;

  return (
    <svg
      viewBox="0 0 620 700"
      width={760}
      height={858}
      style={{ position: "absolute", left: 160, top: 292, overflow: "visible" }}
    >
      {/* bayangan di bawah karakter */}
      <ellipse cx={310} cy={672} rx={190 + p.bob * 1.5} ry={26} fill="rgba(0,0,0,0.38)" />

      <g
        transform={`translate(0 ${p.bob}) translate(310 640) scale(${p.breathe}) translate(-310 -640) rotate(${p.sway} 310 640)`}
      >
        {/* badan */}
        <path d="M 205 420 Q 310 372 415 420 L 442 652 Q 310 692 178 652 Z" fill={shirt} />
        <path d="M 205 420 Q 310 372 415 420 L 420 462 Q 310 418 200 462 Z" fill={shirt2} opacity={0.55} />
        <path d="M 268 402 Q 310 444 352 402" stroke={shirt2} strokeWidth={14} fill="none" strokeLinecap="round" />
        <rect x={352} y={528} width={46} height={40} rx={9} fill={shirt2} opacity={0.5} />

        {/* lengan (di belakang kepala supaya tangan terangkat tidak menutupi wajah) */}
        <ArmShape arm={p.left} shirt={shirt} skin={skin} />
        <ArmShape arm={p.right} shirt={shirt} skin={skin} />

        {/* leher */}
        <rect x={286} y={346} width={48} height={58} rx={16} fill={skinShade} />

        {/* sinar kejutan / semangat di sekitar kepala */}
        {p.rays > 0 ? (
          <g opacity={0.45 + 0.55 * p.rays} stroke={accent} strokeWidth={12} strokeLinecap="round">
            {[-2.72, -2.32, -1.57, -0.82, -0.42].map((a, i) => {
              const r1 = 170 + p.rays * 8;
              const r2 = 206 + p.rays * 24;
              const cx = 310;
              const cy = 238;
              return (
                <line
                  key={i}
                  x1={cx + Math.cos(a) * r1 * 1.12}
                  y1={cy + Math.sin(a) * r1 * 0.95}
                  x2={cx + Math.cos(a) * r2 * 1.12}
                  y2={cy + Math.sin(a) * r2 * 0.95}
                />
              );
            })}
          </g>
        ) : null}

        {/* kepala */}
        <g transform={`rotate(${p.headTilt} 310 372)`}>
          <circle cx={188} cy={256} r={22} fill={skin} />
          <circle cx={432} cy={256} r={22} fill={skin} />
          <ellipse cx={310} cy={246} rx={124} ry={128} fill={skin} />
          {/* rambut */}
          <path
            d="M 186 246 C 178 128 248 88 310 88 C 380 88 444 138 434 250 C 408 194 366 174 310 174 C 256 174 212 198 186 246 Z"
            fill={hair}
          />
          <path
            d="M 250 124 C 286 106 340 106 376 128"
            stroke={accent}
            strokeOpacity={0.3}
            strokeWidth={10}
            strokeLinecap="round"
            fill="none"
          />

          {/* pipi merona */}
          {showCheeks ? (
            <g fill={cheek} opacity={mood === "semangat" ? 0.35 : 0.55}>
              <circle cx={232} cy={296} r={21} />
              <circle cx={388} cy={296} r={21} />
            </g>
          ) : null}

          {/* alis + mata per mood */}
          {mood === "terkejut" ? (
            <g>
              <path d="M 234 204 Q 262 186 290 200" stroke={ink} strokeWidth={browW} strokeLinecap="round" fill="none" />
              <path d="M 386 204 Q 358 186 330 200" stroke={ink} strokeWidth={browW} strokeLinecap="round" fill="none" />
              <circle cx={262} cy={254} r={29} fill="#ffffff" />
              <circle cx={358} cy={254} r={29} fill="#ffffff" />
              <circle cx={262} cy={256} r={12} fill={ink} />
              <circle cx={358} cy={256} r={12} fill={ink} />
              <circle cx={266} cy={251} r={4} fill="#ffffff" />
              <circle cx={362} cy={251} r={4} fill="#ffffff" />
            </g>
          ) : null}

          {mood === "sedih" ? (
            <g>
              <path d="M 236 222 Q 262 214 288 230" stroke={ink} strokeWidth={browW} strokeLinecap="round" fill="none" />
              <path d="M 384 222 Q 358 214 332 230" stroke={ink} strokeWidth={browW} strokeLinecap="round" fill="none" />
              <path d="M 238 256 Q 262 270 286 256" stroke={ink} strokeWidth={10} strokeLinecap="round" fill="none" />
              <path d="M 382 256 Q 358 270 334 256" stroke={ink} strokeWidth={10} strokeLinecap="round" fill="none" />
              <path
                d={`M 372 ${tearY} q 9 14 0 20 q -9 -6 0 -20 Z`}
                fill="#8fd3ff"
                opacity={tearOpacity}
              />
            </g>
          ) : null}

          {mood === "hangat" ? (
            <g>
              <path d="M 236 214 Q 262 202 288 214" stroke={ink} strokeWidth={9} strokeLinecap="round" fill="none" />
              <path d="M 384 214 Q 358 202 332 214" stroke={ink} strokeWidth={9} strokeLinecap="round" fill="none" />
              <path d="M 238 258 Q 262 234 286 258" stroke={ink} strokeWidth={11} strokeLinecap="round" fill="none" />
              <path d="M 382 258 Q 358 234 334 258" stroke={ink} strokeWidth={11} strokeLinecap="round" fill="none" />
            </g>
          ) : null}

          {mood === "lucu" ? (
            <g>
              <path d="M 234 206 Q 262 190 290 204" stroke={ink} strokeWidth={browW} strokeLinecap="round" fill="none" />
              <path d="M 386 206 Q 358 190 330 204" stroke={ink} strokeWidth={browW} strokeLinecap="round" fill="none" />
              <circle cx={262} cy={254} r={27} fill="#ffffff" />
              <circle cx={358} cy={254} r={27} fill="#ffffff" />
              <circle cx={260} cy={250} r={12} fill={ink} />
              <circle cx={356} cy={250} r={12} fill={ink} />
              <circle cx={264} cy={245} r={4} fill="#ffffff" />
              <circle cx={360} cy={245} r={4} fill="#ffffff" />
            </g>
          ) : null}

          {mood === "semangat" ? (
            <g>
              <path d="M 234 220 L 288 236" stroke={ink} strokeWidth={browW} strokeLinecap="round" />
              <path d="M 386 220 L 332 236" stroke={ink} strokeWidth={browW} strokeLinecap="round" />
              <circle cx={262} cy={258} r={25} fill="#ffffff" />
              <circle cx={358} cy={258} r={25} fill="#ffffff" />
              <circle cx={264} cy={258} r={12} fill={ink} />
              <circle cx={356} cy={258} r={12} fill={ink} />
              <circle cx={268} cy={253} r={4} fill="#ffffff" />
              <circle cx={360} cy={253} r={4} fill="#ffffff" />
            </g>
          ) : null}

          {mood === "netral" ? (
            <g fill={ink}>
              <circle cx={262} cy={254} r={14} />
              <circle cx={358} cy={254} r={14} />
            </g>
          ) : null}

          {/* mulut per mood */}
          {mood === "terkejut" ? <ellipse cx={310} cy={330} rx={24} ry={31} fill="#3b1220" /> : null}
          {mood === "sedih" ? (
            <path d="M 288 338 Q 310 318 332 338" stroke={ink} strokeWidth={9} strokeLinecap="round" fill="none" />
          ) : null}
          {mood === "hangat" ? (
            <path d="M 280 320 Q 310 348 340 320" stroke={ink} strokeWidth={10} strokeLinecap="round" fill="none" />
          ) : null}
          {mood === "lucu" ? (
            <g>
              <path d="M 262 314 Q 310 380 358 314 Z" fill="#3b1220" />
              <ellipse cx={310} cy={342} rx={20} ry={11} fill="#ff6b81" />
            </g>
          ) : null}
          {mood === "semangat" ? (
            <g>
              <path d="M 276 318 Q 310 360 344 318 Z" fill="#3b1220" />
              <ellipse cx={310} cy={336} rx={16} ry={8} fill="#ff6b81" />
            </g>
          ) : null}
          {mood === "netral" ? (
            <path d="M 290 326 Q 310 340 330 326" stroke={ink} strokeWidth={9} strokeLinecap="round" fill="none" />
          ) : null}
        </g>
      </g>
    </svg>
  );
};
