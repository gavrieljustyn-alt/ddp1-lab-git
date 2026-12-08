import { useEffect, useRef } from "react";
import * as THREE from "three";
import VantaWaves from "vanta/dist/vanta.waves.min";

import { EMPTY_DISPLAY } from "../adapters/teamAdapter";

interface HeroSectionProps {
  projectedIpk: string;
  remainingSks: string;
  predictedScore: string;
  predictedCourseName?: string | null;
  estimatedGradYears: string;
  onPrimaryAction: () => void;
  onSecondaryAction: () => void;
}

export function HeroSection({
  projectedIpk,
  remainingSks,
  predictedScore,
  predictedCourseName,
  estimatedGradYears,
  onPrimaryAction,
  onSecondaryAction,
}: HeroSectionProps) {
  const vantaContainerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced || !vantaContainerRef.current) return;

    let effect: { destroy: () => void } | null = null;
    try {
      effect = VantaWaves({
        el: vantaContainerRef.current,
        THREE,
        mouseControls: true,
        touchControls: true,
        gyroControls: false,
        minHeight: 520,
        minWidth: 300,
        scale: 1.0,
        scaleMobile: 1.0,
        color: 0x1e3a8a,
        shininess: 38,
        waveHeight: 15,
        waveSpeed: 0.55,
        zoom: 0.85,
      });
    } catch {
      // Fallback gracefully to the glossy CSS/SVG ribbon spectrum if WebGL is unavailable
    }

    return () => {
      try {
        effect?.destroy();
      } catch {
        // ignore cleanup failure
      }
    };
  }, []);

  return (
    <section
      id="hero-section"
      className="relative w-full overflow-hidden bg-gradient-to-br from-[#0F172A] via-[#1E3A8A] to-[#0F172A]"
    >
      {/* Vanta.js Interactive Blue Waves Layer */}
      <div
        ref={vantaContainerRef}
        aria-hidden="true"
        className="absolute inset-0 z-0 opacity-85"
      />

      {/* Sweeping Glossy Curved Light Ribbons & Rim Glow */}
      <svg
        aria-hidden="true"
        viewBox="0 0 1600 620"
        preserveAspectRatio="none"
        className="hero-ribbon-drift pointer-events-none absolute inset-0 z-[1] h-full w-full"
      >
        <defs>
          <linearGradient id="heroRibbonFillA" x1="0%" y1="15%" x2="100%" y2="85%">
            <stop offset="0%" stopColor="#1E3A8A" stopOpacity="0.12" />
            <stop offset="42%" stopColor="#3B82F6" stopOpacity="0.56" />
            <stop offset="76%" stopColor="#7DD3FC" stopOpacity="0.72" />
            <stop offset="100%" stopColor="#BAE6FD" stopOpacity="0.24" />
          </linearGradient>
          <linearGradient id="heroRibbonFillB" x1="15%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#4F86F7" stopOpacity="0.08" />
            <stop offset="50%" stopColor="#3B82F6" stopOpacity="0.34" />
            <stop offset="100%" stopColor="#BAE6FD" stopOpacity="0.45" />
          </linearGradient>
          <linearGradient id="heroRimGlow" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#3B82F6" stopOpacity="0.15" />
            <stop offset="50%" stopColor="#7DD3FC" stopOpacity="0.95" />
            <stop offset="100%" stopColor="#BAE6FD" stopOpacity="0.6" />
          </linearGradient>
        </defs>

        <path
          d="M-120,485 C260,310 560,550 960,315 C1270,130 1440,210 1720,75 L1720,255 C1440,365 1230,275 920,435 C540,635 240,415 -120,560 Z"
          fill="url(#heroRibbonFillA)"
        />
        <path
          d="M-120,485 C260,310 560,550 960,315 C1270,130 1440,210 1720,75"
          fill="none"
          stroke="url(#heroRimGlow)"
          strokeWidth="2.8"
        />
        <path
          d="M-60,185 C320,55 680,295 1060,135 C1320,25 1490,95 1700,30 L1700,115 C1480,175 1290,115 1030,220 C650,375 300,150 -60,260 Z"
          fill="url(#heroRibbonFillB)"
        />
        <path
          d="M-60,185 C320,55 680,295 1060,135 C1320,25 1490,95 1700,30"
          fill="none"
          stroke="url(#heroRimGlow)"
          strokeWidth="1.6"
          opacity="0.78"
        />
      </svg>

      {/* Contrast Scrim for WCAG AA Legibility */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 z-[2] bg-gradient-to-r from-[#0F172A]/85 via-[#0F172A]/55 to-[#1E3A8A]/35"
      />

      {/* Smooth Bottom Blend Transition into #F8FAFC Workspace */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 bottom-0 z-[3] h-32 md:h-44 bg-gradient-to-b from-transparent via-[#BAE6FD]/35 to-[#F8FAFC]"
      />

      {/* Wide Expanded Hero Content */}
      <div className="relative z-10 mx-auto max-w-[1440px] px-6 pt-16 pb-24 md:pt-24 md:pb-32 lg:px-12 lg:pt-28 lg:pb-36">
        <div className="grid grid-cols-1 items-center gap-12 lg:grid-cols-12 lg:gap-14">
          <div className="lg:col-span-7">
            <span className="hero-fade-up inline-block rounded-full border border-[#7DD3FC]/40 bg-[#3B82F6]/20 px-4 py-1.5 text-xs font-semibold tracking-wide text-[#BAE6FD] backdrop-blur-md">
              Sistem Prediksi Nilai &amp; Perencana Kelulusan
            </span>

            <h1 className="hero-fade-up-delay-1 mt-5 font-display text-[clamp(2.35rem,4.3vw,3.85rem)] font-extrabold leading-[1.08] tracking-tight text-white [text-wrap:balance]">
              Plan Your Path, Shape Your Future
            </h1>

            <p className="hero-fade-up-delay-2 mt-5 max-w-[54ch] text-base leading-relaxed text-slate-200 md:text-lg">
              Simulasikan nilai akhir, susun rencana SKS hingga lulus, dan pantau transkrip secara terpadu.
            </p>

            <div className="hero-fade-up-delay-3 mt-8 flex flex-wrap items-center gap-4">
              <button
                type="button"
                onClick={onPrimaryAction}
                className="btn-micro rounded-full bg-gradient-to-r from-[#3B82F6] to-[#4F86F7] px-7 py-3.5 text-sm font-semibold text-white shadow-[0_12px_28px_rgba(59,130,246,0.42)] hover:brightness-110 active:scale-[0.96] transition-all cursor-pointer whitespace-nowrap focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#7DD3FC]"
              >
                Mulai Perencanaan
              </button>
              <button
                type="button"
                onClick={onSecondaryAction}
                className="btn-micro rounded-full border border-[#BAE6FD]/35 bg-white/10 px-6 py-3.5 text-sm font-semibold text-white backdrop-blur-md hover:bg-white/20 active:scale-[0.96] transition-all cursor-pointer whitespace-nowrap focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#7DD3FC]"
              >
                Lihat Ringkasan Fitur
              </button>
            </div>
          </div>

          {/* Wide Glass Preview Card (Empty "—" until data is loaded/entered) */}
          <div className="lg:col-span-5 hero-fade-up-delay-2">
            <div className="hero-card-float rounded-3xl border border-[#BAE6FD]/30 bg-[#0F172A]/50 p-6 md:p-7 backdrop-blur-xl shadow-[0_24px_60px_rgba(15,23,42,0.45)] transition-all duration-300 hover:-translate-y-1 hover:border-[#7DD3FC]/55 hover:shadow-[0_28px_68px_rgba(59,130,246,0.28)]">
              <div className="flex items-start justify-between gap-4 border-b border-white/10 pb-4">
                <div>
                  <h2 className="font-display text-base font-bold text-white">
                    Pratinjau Status Akademik
                  </h2>
                </div>
              </div>

              <div className="mt-5 grid grid-cols-2 gap-3.5">
                <div className="rounded-2xl border border-[#BAE6FD]/15 bg-white/8 p-4">
                  <div className="text-xs font-medium text-[#BAE6FD]">Proyeksi IPK</div>
                  <div className="mt-1.5 tabular-nums text-2xl font-semibold text-white">
                    {projectedIpk}
                  </div>
                </div>
                <div className="rounded-2xl border border-[#BAE6FD]/15 bg-white/8 p-4">
                  <div className="text-xs font-medium text-[#BAE6FD]">Sisa SKS Wajib</div>
                  <div className="mt-1.5 tabular-nums text-2xl font-semibold text-white">
                    {remainingSks}
                  </div>
                </div>
                <div className="rounded-2xl border border-[#BAE6FD]/15 bg-white/8 p-4">
                  <div className="text-xs font-medium text-[#BAE6FD]">Prediksi Nilai Akhir</div>
                  <div className="mt-1.5 tabular-nums text-xl font-semibold text-white truncate">
                    {predictedScore}
                  </div>
                  <div
                    className="mt-1 truncate text-xs font-medium text-slate-300"
                    title={predictedCourseName || undefined}
                  >
                    {predictedCourseName || EMPTY_DISPLAY}
                  </div>
                </div>
                <div className="rounded-2xl border border-[#BAE6FD]/15 bg-white/8 p-4">
                  <div className="text-xs font-medium text-[#BAE6FD]">Estimasi Lulus (Tahun)</div>
                  <div className="mt-1.5 tabular-nums text-xl font-semibold text-white truncate">
                    {estimatedGradYears}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
