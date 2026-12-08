import { useEffect, useRef } from "react";
import Plotly from "plotly.js-dist-min";
import type { Config, Data, Layout } from "plotly.js";

interface PlotlyChartProps {
  data: Data[];
  layout: Partial<Layout>;
  className?: string;
}

export function PlotlyChart({ data, layout, className = "" }: PlotlyChartProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const mergedLayout: Partial<Layout> = {
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(255,255,255,0.28)",
      separators: ".,",
      font: { family: "DM Sans, sans-serif", color: "#64748B", size: 12 },
      margin: { l: 56, r: 56, t: 68, b: 90 },
      hoverlabel: {
        bgcolor: "rgba(255,255,255,0.92)",
        bordercolor: "rgba(125,211,252,0.9)",
        font: { color: "#0F172A", family: "DM Sans, sans-serif", size: 12 },
      },
      ...layout,
      legend: {
        bgcolor: "rgba(255,255,255,0.68)",
        bordercolor: "rgba(255,255,255,0.95)",
        borderwidth: 1,
        ...layout.legend,
      },
    };

    const config: Partial<Config> = {
      responsive: true,
      displayModeBar: false,
    };

    void Plotly.react(el, data, mergedLayout, config);

    const resizeObserver = new ResizeObserver(() => {
      if (containerRef.current) {
        Plotly.Plots.resize(containerRef.current);
      }
    });
    resizeObserver.observe(el);

    return () => {
      resizeObserver.disconnect();
    };
  }, [data, layout]);

  return (
    <div className="relative overflow-hidden rounded-2xl border border-white/85 bg-gradient-to-br from-white/75 via-sky-50/40 to-indigo-50/40 p-3 shadow-[inset_0_1px_0_rgba(255,255,255,0.92),0_12px_30px_rgba(59,130,246,0.06)] backdrop-blur-md">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-16 -right-16 h-44 w-44 rounded-full bg-[#BAE6FD]/35 blur-2xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-16 -left-16 h-44 w-44 rounded-full bg-[#DDD6FE]/35 blur-2xl"
      />
      <div ref={containerRef} className={`relative z-10 w-full min-h-[410px] ${className}`} />
    </div>
  );
}
