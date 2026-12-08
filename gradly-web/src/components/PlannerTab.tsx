import React, { useState } from "react";
import { BookCheck, GraduationCap, Layers, Plus, RotateCcw, Trash2, TrendingUp } from "lucide-react";
import type { Data, Layout } from "plotly.js";
import {
  computeGraduationYearsEstimate,
  EMPTY_DISPLAY,
  extractSemesterNumber,
  formatMetric,
  planGraduation,
  safeNumber,
} from "../adapters/teamAdapter";
import { CourseRecord, SemesterPlanItem } from "../types/academic";
import { PlotlyChart } from "./PlotlyChart";

interface PlannerTabProps {
  courses: CourseRecord[];
  semesterPlans: SemesterPlanItem[];
  requiredSks: number;
  currentSemester: number | null;
  onRequiredSksChange: (sks: number) => void;
  onCurrentSemesterChange: (sem: number | null) => void;
  onPlansChange: (next: SemesterPlanItem[]) => void;
}

function matchesSemesterLabel(label: string, currentSemester: number | null): boolean {
  if (currentSemester === null) return false;
  const num = extractSemesterNumber(label);
  return num !== null && num === currentSemester;
}

export function PlannerTab({
  courses,
  semesterPlans,
  requiredSks,
  currentSemester,
  onRequiredSksChange,
  onCurrentSemesterChange,
  onPlansChange,
}: PlannerTabProps) {
  const [semLabel, setSemLabel] = useState("");
  const [sksInput, setSksInput] = useState(20);
  const [ipsInputStr, setIpsInputStr] = useState("3.50");

  const grad = planGraduation(courses, semesterPlans, requiredSks);
  const gradYears = computeGraduationYearsEstimate(
    courses,
    semesterPlans,
    grad,
    requiredSks,
    currentSemester,
  );

  const handleAddPlan = (e: React.FormEvent) => {
    e.preventDefault();
    const label = semLabel.trim() || `Semester ${semesterPlans.length + 1}`;
    const parsedIps = safeNumber(ipsInputStr);
    const clampedIps = Math.min(4, Math.max(0, parsedIps ?? 3.5));
    onPlansChange([
      ...semesterPlans,
      {
        id: `plan-${Date.now()}`,
        semester: label,
        rencana_sks: Math.max(1, Math.min(24, Number(sksInput) || 20)),
        target_ips: Number(clampedIps.toFixed(2)),
      },
    ]);
    setSemLabel("");
    setIpsInputStr(clampedIps.toFixed(2));
  };

  const handleDeletePlan = (id: string) => {
    onPlansChange(semesterPlans.filter((p) => p.id !== id));
  };

  // 1 Grafik Plotly 2D Modern Glass: Proyeksi IPS saja (dengan sorotan semester saat ini)
  const labels = grad.timeline.map((t) => t.label);
  const ipsValues = grad.timeline.map((t) => t.ips);
  const matchedIndices = grad.timeline
    .map((t, idx) => (matchesSemesterLabel(t.label, currentSemester) ? idx : -1))
    .filter((idx) => idx >= 0);

  const ipsGlowTrace: Data = {
    type: "scatter",
    mode: "lines",
    x: labels,
    y: ipsValues,
    line: { color: "rgba(59, 130, 246, 0.22)", width: 10, shape: "spline", smoothing: 0.75 },
    hoverinfo: "skip",
    showlegend: false,
  };

  const ipsMainTrace: Data = {
    type: "scatter",
    mode: "text+lines+markers",
    x: labels,
    y: ipsValues,
    name: "Target IPS",
    fill: "tozeroy",
    fillcolor: "rgba(125, 211, 252, 0.22)",
    line: { color: "#3B82F6", width: 3.2, shape: "spline", smoothing: 0.75 },
    text: ipsValues.map((v) => (v !== null ? v.toFixed(2) : "")),
    textposition: "top center",
    textfont: { family: "JetBrains Mono, monospace", size: 11, color: "#1E3A8A" },
    cliponaxis: false,
    marker: {
      size: grad.timeline.map((_, idx) => (matchedIndices.includes(idx) ? 12 : 8.5)),
      color: grad.timeline.map((_, idx) => (matchedIndices.includes(idx) ? "#1D4ED8" : "#3B82F6")),
      line: { color: "#FFFFFF", width: 2.2 },
    },
    hovertemplate: "%{x}<br>Target IPS: %{y:.2f}<extra></extra>",
  };

  const highlightMarkers: Data[] =
    matchedIndices.length > 0
      ? [
          {
            type: "scatter",
            mode: "markers",
            x: matchedIndices.map((idx) => labels[idx]),
            y: matchedIndices.map((idx) => ipsValues[idx]),
            name: `Semester Saat Ini (Sem ${currentSemester})`,
            marker: {
              size: 20,
              color: "rgba(37, 99, 235, 0.18)",
              line: { color: "#2563EB", width: 2.8 },
              symbol: "circle",
            },
            hovertemplate: `Semester Saat Ini (${currentSemester})<br>%{x}<br>Target IPS: %{y:.2f}<extra></extra>`,
          },
        ]
      : [];

  const chartData: Data[] = [ipsGlowTrace, ipsMainTrace, ...highlightMarkers];

  const chartLayout: Partial<Layout> = {
    title: {
      text:
        currentSemester !== null && matchedIndices.length > 0
          ? `Proyeksi IPS per Semester · Sorotan Semester ${currentSemester}`
          : "Proyeksi IPS per Semester",
      font: { family: "Plus Jakarta Sans, sans-serif", size: 15, color: "#0F172A" },
      x: 0.01,
      y: 0.96,
      yanchor: "top",
    },
    legend: {
      orientation: "h",
      y: -0.24,
      yanchor: "top",
      x: 0.5,
      xanchor: "center",
      font: { color: "#0F172A", size: 12 },
    },
    margin: { l: 68, r: 36, t: 68, b: 96 },
    shapes: matchedIndices.map((idx) => ({
      type: "line",
      xref: "x",
      yref: "y",
      x0: labels[idx],
      x1: labels[idx],
      y0: 0,
      y1: ipsValues[idx] ?? 0,
      line: { color: "rgba(37, 99, 235, 0.45)", width: 2, dash: "dot" },
    })),
    xaxis: {
      range: labels.length === 1 ? [-0.8, 0.8] : [-0.65, labels.length - 0.35],
      gridcolor: "rgba(148, 163, 184, 0.16)",
      linecolor: "rgba(203, 213, 225, 0.7)",
    },
    yaxis: {
      title: { text: "IPS (0.00–4.00)", standoff: 14 },
      range: [0, 4.45],
      tickformat: ".2f",
      ticklen: 6,
      tickcolor: "rgba(0,0,0,0)",
      gridcolor: "rgba(148, 163, 184, 0.2)",
      linecolor: "rgba(203, 213, 225, 0.7)",
    },
  };

  const hasPlannerData = semesterPlans.length > 0 || currentSemester !== null;

  const handleResetPlannerTab = () => {
    onPlansChange([]);
    onCurrentSemesterChange(null);
    setSemLabel("");
    setIpsInputStr("3.50");
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display text-xl font-bold text-[#0F172A] md:text-2xl">
          Perencana SKS &amp; Proyeksi Kelulusan
        </h2>
        <p className="mt-1 text-sm text-[#64748B]">
          Isi posisi semester saat ini, atur total SKS wajib, dan susun rencana semester untuk memantau target IPS, proyeksi IPK, serta estimasi kelulusan.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Form Posisi Semester Saat Ini, Total SKS & Rencana Semester */}
        <div className="glass-card rounded-2xl p-6 lg:col-span-4">
          <div className="mb-4 rounded-xl border border-[#3B82F6]/25 bg-sky-50/55 p-3.5">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label htmlFor="current-semester-input" className="block text-xs font-semibold text-[#0F172A]">
                  Semester saat ini:
                </label>
                <input
                  id="current-semester-input"
                  type="number"
                  min={1}
                  max={14}
                  placeholder="—"
                  value={currentSemester === null ? "" : currentSemester}
                  onChange={(e) => {
                    const raw = e.target.value.trim();
                    onCurrentSemesterChange(raw === "" ? null : Math.max(1, Math.min(14, Number(raw) || 1)));
                  }}
                  className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white/90 px-3 py-2 text-sm tabular-nums text-[#0F172A] placeholder:text-slate-400 focus:border-[#3B82F6] focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="planner-total-sks-input" className="block text-xs font-semibold text-[#0F172A]">
                  Total SKS
                </label>
                <input
                  id="planner-total-sks-input"
                  type="number"
                  min={1}
                  max={240}
                  value={requiredSks}
                  onChange={(e) =>
                    onRequiredSksChange(Math.max(1, Math.min(240, Number(e.target.value) || 144)))
                  }
                  className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white/90 px-3 py-2 text-sm tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                />
              </div>
            </div>
            {currentSemester !== null && grad.timeline.length > 0 && matchedIndices.length === 0 && (
              <p className="mt-2 text-[11px] text-[#64748B]">
                Tambahkan rencana berlabel &ldquo;Semester {currentSemester}&rdquo; untuk menyorot posisinya di grafik.
              </p>
            )}
          </div>

          <h3 className="font-display text-base font-bold text-[#0F172A]">
            Rencana Semester
          </h3>

          <form onSubmit={handleAddPlan} className="mt-3 space-y-3">
            <div>
              <label htmlFor="plan-sem" className="block text-xs font-medium text-[#0F172A]">
                Label Semester
              </label>
              <input
                id="plan-sem"
                type="text"
                value={semLabel}
                onChange={(e) => setSemLabel(e.target.value)}
                placeholder="Contoh: Semester 5"
                className="mt-1 w-full rounded-xl border border-slate-200 bg-white/85 px-3 py-2 text-sm text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label htmlFor="plan-sks" className="block text-xs font-medium text-[#0F172A]">
                  Rencana SKS
                </label>
                <input
                  id="plan-sks"
                  type="number"
                  min={1}
                  max={24}
                  value={sksInput}
                  onChange={(e) => setSksInput(Number(e.target.value) || 20)}
                  className="mt-1 w-full rounded-xl border border-slate-200 bg-white/85 px-3 py-2 text-sm tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                />
              </div>
              <div>
                <label htmlFor="plan-ips" className="block text-xs font-medium text-[#0F172A]">
                  Target IPS (0.00–4.00)
                </label>
                <input
                  id="plan-ips"
                  type="text"
                  inputMode="decimal"
                  value={ipsInputStr}
                  onChange={(e) => setIpsInputStr(e.target.value.replace(",", "."))}
                  onBlur={() => {
                    const parsed = safeNumber(ipsInputStr);
                    const clamped = Math.min(4, Math.max(0, parsed ?? 3.5));
                    setIpsInputStr(clamped.toFixed(2));
                  }}
                  placeholder="3.50"
                  className="mt-1 w-full rounded-xl border border-slate-200 bg-white/85 px-3 py-2 text-sm tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                />
              </div>
            </div>

            <button
              type="submit"
              className="btn-micro flex w-full items-center justify-center gap-2 rounded-full bg-gradient-to-r from-[#3B82F6] to-[#4F86F7] px-5 py-2.5 text-sm font-semibold text-white shadow-[0_8px_20px_rgba(59,130,246,0.24)] hover:brightness-105 transition-all cursor-pointer"
            >
              <Plus className="h-4 w-4" />
              Tambah Rencana Semester
            </button>
          </form>

          <div className="mt-5 border-t border-slate-200/75 pt-4">
            {semesterPlans.length === 0 ? (
              <p className="text-xs text-[#64748B]">
                Belum ada rencana semester yang ditambahkan.
              </p>
            ) : (
              <ul className="space-y-2">
                {semesterPlans.map((p) => {
                  const isCurrent = matchesSemesterLabel(p.semester, currentSemester);
                  return (
                    <li
                      key={p.id}
                      className={`flex items-center justify-between rounded-xl border px-3 py-2 text-xs ${
                        isCurrent
                          ? "border-[#3B82F6]/60 bg-sky-50/85"
                          : "border-slate-200/80 bg-white/65"
                      }`}
                    >
                      <span className="font-semibold text-[#0F172A]">
                        {p.semester}
                        {isCurrent && (
                          <span className="ml-1.5 rounded-full bg-[#3B82F6] px-2 py-0.5 text-[10px] font-semibold text-white">
                            Saat Ini
                          </span>
                        )}
                      </span>
                      <div className="flex items-center gap-3 tabular-nums text-[#64748B]">
                        <span>{p.rencana_sks} SKS</span>
                        <span>IPS {p.target_ips.toFixed(2)}</span>
                        <button
                          type="button"
                          onClick={() => handleDeletePlan(p.id)}
                          aria-label={`Hapus ${p.semester}`}
                          className="text-slate-400 hover:text-red-600 cursor-pointer"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </li>
                  );
                })}
              </ul>
            )}

            <button
              type="button"
              disabled={!hasPlannerData}
              onClick={handleResetPlannerTab}
              className={`btn-micro mt-4 flex w-full items-center justify-center gap-1.5 rounded-full border px-4 py-2.5 text-xs font-semibold transition-colors whitespace-nowrap ${
                hasPlannerData
                  ? "border-red-200 bg-white/85 text-red-600 hover:bg-red-50 cursor-pointer"
                  : "border-slate-200 bg-white/50 text-slate-400 cursor-not-allowed"
              }`}
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset Semua
            </button>
          </div>
        </div>

        {/* Ringkasan (3 kartu di atas + Estimasi Kelulusan (Tahun) di bawah) + 1 Grafik IPS */}
        <div className="space-y-4 lg:col-span-8">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="glass-card rounded-2xl border-[#3B82F6]/40 bg-gradient-to-br from-[#EFF6FF]/95 via-white/95 to-[#E0F2FE]/85 p-4.5 shadow-[0_12px_30px_rgba(59,130,246,0.12)]">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#3B82F6] to-[#1D4ED8] text-white shadow-sm">
                  <BookCheck className="h-3.5 w-3.5" />
                </div>
                <div className="font-display text-xs font-bold text-[#1E3A8A]">SKS Lulus</div>
              </div>
              <div className="mt-3 rounded-xl border border-[#3B82F6]/20 bg-white/90 px-3 py-2 shadow-sm">
                <div className="tabular-nums text-2xl font-extrabold tracking-tight text-[#0F172A] md:text-[1.7rem]">
                  {grad.has_data ? formatMetric(grad.completed_sks, 0) : EMPTY_DISPLAY}
                </div>
              </div>
            </div>

            <div className="glass-card rounded-2xl border-[#3B82F6]/40 bg-gradient-to-br from-[#EFF6FF]/95 via-white/95 to-[#E0F2FE]/85 p-4.5 shadow-[0_12px_30px_rgba(59,130,246,0.12)]">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#3B82F6] to-[#1D4ED8] text-white shadow-sm">
                  <Layers className="h-3.5 w-3.5" />
                </div>
                <div className="font-display text-xs font-bold text-[#1E3A8A]">Sisa SKS Wajib</div>
              </div>
              <div className="mt-3 rounded-xl border border-[#3B82F6]/20 bg-white/90 px-3 py-2 shadow-sm">
                <div className="tabular-nums text-2xl font-extrabold tracking-tight text-[#0F172A] md:text-[1.7rem]">
                  {grad.has_data ? formatMetric(grad.remaining_sks, 0) : EMPTY_DISPLAY}
                </div>
              </div>
            </div>

            <div className="glass-card rounded-2xl border-[#3B82F6]/40 bg-gradient-to-br from-[#EFF6FF]/95 via-white/95 to-[#E0F2FE]/85 p-4.5 shadow-[0_12px_30px_rgba(59,130,246,0.12)]">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#3B82F6] to-[#1D4ED8] text-white shadow-sm">
                  <TrendingUp className="h-3.5 w-3.5" />
                </div>
                <div className="font-display text-xs font-bold text-[#1E3A8A]">Proyeksi IPK</div>
              </div>
              <div className="mt-3 rounded-xl border border-[#3B82F6]/20 bg-white/90 px-3 py-2 shadow-sm">
                <div className="tabular-nums text-2xl font-extrabold tracking-tight text-[#1D4ED8] md:text-[1.7rem]">
                  {grad.has_data ? formatMetric(grad.projected_ipk) : EMPTY_DISPLAY}
                </div>
              </div>
            </div>
          </div>

          <div className="glass-card rounded-2xl border-[#3B82F6]/45 bg-gradient-to-r from-[#EFF6FF]/95 via-white/90 to-[#E0F2FE]/90 p-5 shadow-[0_14px_34px_rgba(59,130,246,0.16)] flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3.5">
              <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-[#3B82F6] to-[#1D4ED8] text-white shadow-[0_8px_18px_rgba(37,99,235,0.28)]">
                <GraduationCap className="h-5 w-5" />
              </div>
              <div>
                <div className="font-display text-sm font-bold tracking-wide text-[#1E3A8A]">
                  Estimasi Kelulusan (Tahun)
                </div>
                {gradYears.detail && (
                  <div className="mt-0.5 text-xs font-medium text-[#475569]">{gradYears.detail}</div>
                )}
              </div>
            </div>
            <div className="rounded-2xl border border-[#3B82F6]/25 bg-white/85 px-4 py-2 shadow-sm">
              <div className="tabular-nums text-2xl font-extrabold tracking-tight text-[#1D4ED8] md:text-3xl">
                {gradYears.primary}
              </div>
            </div>
          </div>

          <div className="glass-card rounded-2xl p-5">
            {grad.has_data && grad.timeline.length > 0 ? (
              <PlotlyChart data={chartData} layout={chartLayout} />
            ) : (
              <div className="flex min-h-[340px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-300/80 bg-white/45 px-6 text-center">
                <h4 className="font-display text-base font-bold text-[#0F172A]">
                  Belum Ada Grafik Proyeksi IPS
                </h4>
                <p className="mt-1.5 max-w-md text-sm text-[#64748B]">
                  Tambahkan minimal satu rencana semester di panel kiri agar grafik proyeksi IPS per semester muncul sesuai data Anda.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
