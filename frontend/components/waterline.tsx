"use client";

import { motion, useReducedMotion } from "framer-motion";
import { useId } from "react";

import { cn } from "@/lib/cn";
import type { Band } from "@/lib/types";

export interface WaterlinePoint {
  distance_m: number;
  elevation_m: number;
}

interface WaterlineProps {
  /** Ground profile along the downhill axis, property at distance 0. */
  profile: WaterlinePoint[];
  /** 0..100 flood risk. Drives how high the water sits against the parcel. */
  risk: number;
  band: Band;
  className?: string;
  showScale?: boolean;
}

const BAND_STROKE: Record<Band, string> = {
  low: "rgb(var(--band-low))",
  moderate: "rgb(var(--band-moderate))",
  elevated: "rgb(var(--band-elevated))",
  high: "rgb(var(--band-high))",
  severe: "rgb(var(--band-severe))",
};

const WIDTH = 800;
const HEIGHT = 260;
const PAD = 18;

/**
 * The one thing this product is remembered by.
 *
 * It is the parcel's real elevation cross-section, cut along the direction water
 * actually runs, with a waterline raised to the assessed risk. A dial would tell
 * you the number; this tells you the shape of the ground the number came from —
 * whether you are on a shoulder or in a bowl.
 */
export function Waterline({ profile, risk, band, className, showScale = true }: WaterlineProps) {
  const gradientId = useId();
  const reduceMotion = useReducedMotion();

  if (profile.length < 3) return null;

  const elevations = profile.map((p) => p.elevation_m);
  const distances = profile.map((p) => p.distance_m);
  const minE = Math.min(...elevations);
  const maxE = Math.max(...elevations);
  const spanE = Math.max(maxE - minE, 1.5);
  const minD = Math.min(...distances);
  const maxD = Math.max(...distances);
  const spanD = Math.max(maxD - minD, 1);

  const x = (d: number) => PAD + ((d - minD) / spanD) * (WIDTH - PAD * 2);
  const y = (e: number) => HEIGHT - PAD - ((e - minE + spanE * 0.12) / (spanE * 1.28)) * (HEIGHT - PAD * 2);

  const parcel = profile[Math.floor(profile.length / 2)]!;
  // Risk 0 leaves water in the local low point; risk 100 lifts it over the parcel.
  const waterElevation = minE + (parcel.elevation_m + spanE * 0.06 - minE) * (risk / 100);
  const waterY = Math.min(HEIGHT - PAD, y(waterElevation));

  const ground = profile.map((p, i) => `${i === 0 ? "M" : "L"} ${x(p.distance_m).toFixed(1)} ${y(p.elevation_m).toFixed(1)}`).join(" ");
  const groundFill = `${ground} L ${x(maxD).toFixed(1)} ${HEIGHT} L ${x(minD).toFixed(1)} ${HEIGHT} Z`;

  return (
    <figure className={cn("w-full", className)}>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        className="h-auto w-full"
        role="img"
        aria-label={`Terrain cross-section through the property. Ground falls from ${maxE.toFixed(
          1,
        )} to ${minE.toFixed(1)} metres; modelled water level reflects a flood risk of ${Math.round(
          risk,
        )} out of 100.`}
      >
        <defs>
          <linearGradient id={`${gradientId}-water`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="rgb(var(--hydro))" stopOpacity="0.34" />
            <stop offset="100%" stopColor="rgb(var(--hydro))" stopOpacity="0.12" />
          </linearGradient>
          <clipPath id={`${gradientId}-clip`}>
            <path d={groundFill} />
          </clipPath>
        </defs>

        {/* contour hairlines: five evenly spaced elevation lines */}
        {[0.2, 0.4, 0.6, 0.8].map((t) => (
          <line
            key={t}
            x1={PAD}
            x2={WIDTH - PAD}
            y1={y(minE + spanE * t)}
            y2={y(minE + spanE * t)}
            stroke="rgb(var(--rule))"
            strokeDasharray="2 6"
            strokeWidth="1"
          />
        ))}

        {/* water body, clipped so it only fills the ground's hollows */}
        <motion.g
          initial={reduceMotion ? false : { opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.5, delay: 0.25 }}
        >
          <motion.rect
            x={0}
            width={WIDTH}
            fill={`url(#${gradientId}-water)`}
            initial={reduceMotion ? { y: waterY, height: HEIGHT - waterY } : { y: HEIGHT, height: 0 }}
            animate={{ y: waterY, height: HEIGHT - waterY }}
            transition={{ duration: 1.1, ease: [0.22, 1, 0.36, 1], delay: 0.2 }}
          />
          <motion.line
            x1={0}
            x2={WIDTH}
            stroke="rgb(var(--hydro))"
            strokeWidth="1.5"
            initial={reduceMotion ? { y1: waterY, y2: waterY } : { y1: HEIGHT, y2: HEIGHT }}
            animate={{ y1: waterY, y2: waterY }}
            transition={{ duration: 1.1, ease: [0.22, 1, 0.36, 1], delay: 0.2 }}
          />
        </motion.g>

        <g clipPath={`url(#${gradientId}-clip)`}>
          <rect x={0} y={0} width={WIDTH} height={HEIGHT} fill="rgb(var(--raised))" />
        </g>
        <path d={ground} fill="none" stroke="rgb(var(--ink))" strokeWidth="1.8" strokeLinejoin="round" />

        {/* the parcel */}
        <line
          x1={x(parcel.distance_m)}
          x2={x(parcel.distance_m)}
          y1={y(parcel.elevation_m) - 34}
          y2={y(parcel.elevation_m)}
          stroke={BAND_STROKE[band]}
          strokeWidth="1.5"
        />
        <circle cx={x(parcel.distance_m)} cy={y(parcel.elevation_m)} r="5" fill={BAND_STROKE[band]} />
        <text
          x={x(parcel.distance_m) + 10}
          y={y(parcel.elevation_m) - 26}
          className="font-mono"
          fontSize="11"
          fill="rgb(var(--ink))"
        >
          {parcel.elevation_m.toFixed(1)} m
        </text>
      </svg>

      {showScale ? (
        <figcaption className="mt-2 flex items-center justify-between font-mono text-[0.6875rem] uppercase tracking-wider text-muted">
          <span>{Math.abs(minD) >= 1000 ? `${(minD / 1000).toFixed(1)} km` : `${Math.round(minD)} m`} uphill</span>
          <span>ground profile · water at risk {Math.round(risk)}</span>
          <span>{maxD >= 1000 ? `${(maxD / 1000).toFixed(1)} km` : `${Math.round(maxD)} m`} downhill</span>
        </figcaption>
      ) : null}
    </figure>
  );
}

/** A synthetic basin used on the landing page, clearly labelled as an example. */
export const SAMPLE_PROFILE: WaterlinePoint[] = Array.from({ length: 41 }, (_, i) => {
  const distance = -750 + i * 37.5;
  const basin = 5.6 * Math.exp(-((distance / 330) ** 2));
  const ridge = 1.9 * Math.sin((distance + 900) / 520);
  return {
    distance_m: Math.round(distance),
    elevation_m: Number((14.4 - basin + ridge).toFixed(2)),
  };
});
