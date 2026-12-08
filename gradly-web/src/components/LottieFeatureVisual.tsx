import { useEffect, useRef, useState } from "react";
import lottie from "lottie-web";
import { LOTTIE_DATA } from "../data/lottieAnimations";

type VisualPreset = keyof typeof LOTTIE_DATA;

export function LottieFeatureVisual({ preset }: { preset: VisualPreset }) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [useFallback, setUseFallback] = useState(false);

  useEffect(() => {
    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (prefersReduced) {
      setUseFallback(true);
      return;
    }

    const node = containerRef.current;
    if (!node) return;

    try {
      const anim = lottie.loadAnimation({
        container: node,
        renderer: "svg",
        loop: true,
        autoplay: true,
        animationData: LOTTIE_DATA[preset],
      });
      // Slow loop sesuai spesifikasi (0.4x - 0.5x)
      anim.setSpeed(0.45);
      return () => anim.destroy();
    } catch {
      setUseFallback(true);
    }
  }, [preset]);

  if (useFallback) {
    return (
      <div className="flex h-24 w-full items-center justify-center">
        {preset === "prediction" && (
          <svg viewBox="0 0 160 112" className="h-24 w-36" fill="none">
            <rect x="24" y="14" width="112" height="84" rx="16" fill="rgba(59,130,246,0.08)" stroke="#3B82F6" strokeWidth="1.5" />
            <path d="M42 74 L68 50 L88 60 L118 34" stroke="#3B82F6" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="118" cy="34" r="5" fill="#7DD3FC" stroke="#3B82F6" strokeWidth="2" />
          </svg>
        )}
        {preset === "planner" && (
          <svg viewBox="0 0 160 112" className="h-24 w-36" fill="none">
            <rect x="24" y="14" width="112" height="84" rx="16" fill="rgba(79,134,247,0.08)" stroke="#4F86F7" strokeWidth="1.5" />
            <rect x="42" y="60" width="14" height="24" rx="4" fill="#BAE6FD" />
            <rect x="64" y="46" width="14" height="38" rx="4" fill="#7DD3FC" />
            <rect x="86" y="34" width="14" height="50" rx="4" fill="#3B82F6" />
            <rect x="108" y="26" width="12" height="58" rx="4" fill="#818CF8" />
          </svg>
        )}
        {preset === "courses" && (
          <svg viewBox="0 0 160 112" className="h-24 w-36" fill="none">
            <rect x="24" y="14" width="112" height="84" rx="16" fill="rgba(125,211,252,0.12)" stroke="#7DD3FC" strokeWidth="1.5" />
            <line x1="44" y1="38" x2="116" y2="38" stroke="#3B82F6" strokeWidth="3" strokeLinecap="round" />
            <line x1="44" y1="56" x2="104" y2="56" stroke="#64748B" strokeWidth="2.5" strokeLinecap="round" opacity="0.6" />
            <line x1="44" y1="74" x2="90" y2="74" stroke="#818CF8" strokeWidth="2.5" strokeLinecap="round" />
          </svg>
        )}
      </div>
    );
  }

  return (
    <div className="relative flex h-28 w-full items-center justify-center">
      <div ref={containerRef} className="h-28 w-44" />
    </div>
  );
}
