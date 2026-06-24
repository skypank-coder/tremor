"use client";

// Tremor mark: a core detonation with concentric shockwave rings — the blast
// radius itself, rendered as the logo.
export default function Logo({ size = 34 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-label="Tremor"
    >
      <defs>
        <radialGradient id="tremor-core" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#ffffff" />
          <stop offset="55%" stopColor="#22d3ee" />
          <stop offset="100%" stopColor="#7c3aed" />
        </radialGradient>
        <linearGradient id="tremor-ring" x1="0" y1="0" x2="48" y2="48">
          <stop offset="0%" stopColor="#22d3ee" />
          <stop offset="60%" stopColor="#7c3aed" />
          <stop offset="100%" stopColor="#ec4899" />
        </linearGradient>
      </defs>
      <circle cx="24" cy="24" r="21" stroke="url(#tremor-ring)" strokeWidth="1.4" opacity="0.32" />
      <circle cx="24" cy="24" r="15" stroke="url(#tremor-ring)" strokeWidth="1.7" opacity="0.6" />
      <circle cx="24" cy="24" r="9" stroke="url(#tremor-ring)" strokeWidth="2" opacity="0.9" />
      <circle cx="24" cy="24" r="4.2" fill="url(#tremor-core)" />
    </svg>
  );
}
