import { useState } from "react";
import { Award, BookmarkCheck, Calculator, Check, Layers, LineChart, Plus, RotateCcw, Save, Target, Trash2 } from "lucide-react";
import type { Data, Layout } from "plotly.js";
import {
  createInitialEmptyComponents,
  DEFAULT_GRADE_SCALE,
  EMPTY_DISPLAY,
  formatMetric,
  predictFinalScore,
  safeNumber,
} from "../adapters/teamAdapter";
import {
  CourseRecord,
  GradeComponentInput,
  PredictionCardItem,
} from "../types/academic";
import { PlotlyChart } from "./PlotlyChart";

interface PredictionTabProps {
  courses: CourseRecord[];
  cards: PredictionCardItem[];
  activeCardId: string;
  saveNotice: string | null;
  onCardsChange: (next: PredictionCardItem[]) => void;
  onActiveCardChange: (cardId: string) => void;
  onSaveCard: (cardId: string) => void;
  onSaveAllCards: () => void;
  onResetTab: () => void;
}

export function PredictionTab({
  courses,
  cards,
  activeCardId,
  saveNotice,
  onCardsChange,
  onActiveCardChange,
  onSaveCard,
  onSaveAllCards,
  onResetTab,
}: PredictionTabProps) {
  const [cardWarningId, setCardWarningId] = useState<string | null>(null);

  const activeCard = cards.find((c) => c.id === activeCardId) ?? cards[0];
  const activeResult = activeCard
    ? predictFinalScore(activeCard.components, activeCard.targetGrade, DEFAULT_GRADE_SCALE)
    : predictFinalScore([], "A", DEFAULT_GRADE_SCALE);

  const activeCourse = activeCard
    ? courses.find((c) => c.id === activeCard.selectedCourseId) ?? null
    : null;
  const activeCourseLabel = activeCourse
    ? `${activeCourse.kode !== EMPTY_DISPLAY ? `${activeCourse.kode} — ` : ""}${activeCourse.nama}`
    : activeCard?.customCourseName.trim() || null;

  const readyToSaveCount = cards.filter((card) => {
    const res = predictFinalScore(card.components, card.targetGrade, DEFAULT_GRADE_SCALE);
    return res.has_data && res.final_score !== null;
  }).length;

  const hasPredictionData =
    cards.length > 1 ||
    cards.some(
      (card) =>
        card.selectedCourseId !== "manual" ||
        card.customCourseName.trim() !== "" ||
        card.saved ||
        card.components.some((c) => c.nilai !== null),
    ) ||
    saveNotice !== null;

  const handleAddCard = () => {
    const newId = `pred-card-${Date.now()}-${Math.random().toString(36).slice(2, 5)}`;
    const nextCard: PredictionCardItem = {
      id: newId,
      selectedCourseId: "manual",
      customCourseName: "",
      sks: 3,
      semester: 1,
      targetGrade: "A",
      components: createInitialEmptyComponents(),
      saved: false,
    };
    onCardsChange([...cards, nextCard]);
    onActiveCardChange(newId);
  };

  const handleDeleteCard = (cardId: string) => {
    if (cards.length <= 1) return;
    const remaining = cards.filter((c) => c.id !== cardId);
    onCardsChange(remaining);
    if (activeCardId === cardId && remaining[0]) {
      onActiveCardChange(remaining[0].id);
    }
  };

  const updateCard = (cardId: string, patch: Partial<PredictionCardItem>) => {
    setCardWarningId(null);
    onCardsChange(
      cards.map((card) =>
        card.id === cardId ? { ...card, ...patch, saved: patch.saved ?? false } : card,
      ),
    );
  };

  const handleUpdateComponent = (
    cardId: string,
    compId: string,
    patch: Partial<GradeComponentInput>,
  ) => {
    setCardWarningId(null);
    onCardsChange(
      cards.map((card) =>
        card.id === cardId
          ? {
              ...card,
              saved: false,
              components: card.components.map((c) => (c.id === compId ? { ...c, ...patch } : c)),
            }
          : card,
      ),
    );
  };

  const handleAddComponent = (cardId: string) => {
    onCardsChange(
      cards.map((card) =>
        card.id === cardId
          ? {
              ...card,
              saved: false,
              components: [
                ...card.components,
                {
                  id: `c-${Date.now()}-${Math.random().toString(36).slice(2, 5)}`,
                  nama: `Komponen ${card.components.length + 1}`,
                  bobot: 0,
                  nilai: null,
                },
              ],
            }
          : card,
      ),
    );
  };

  const handleDeleteComponent = (cardId: string, compId: string) => {
    onCardsChange(
      cards.map((card) =>
        card.id === cardId
          ? {
              ...card,
              saved: false,
              components: card.components.filter((c) => c.id !== compId),
            }
          : card,
      ),
    );
  };

  const handleSaveSingle = (card: PredictionCardItem) => {
    const linkedCourse = courses.find((c) => c.id === card.selectedCourseId);
    if (!linkedCourse && !card.customCourseName.trim()) {
      setCardWarningId(card.id);
      return;
    }
    setCardWarningId(null);
    onSaveCard(card.id);
  };

  // 1 Grafik Plotly Modern Glass untuk kartu aktif
  const orderedScale = [...DEFAULT_GRADE_SCALE].sort((a, b) => a.min_nilai - b.min_nilai);
  const letters = orderedScale.map((s) => s.huruf);
  const targetRow = orderedScale.find((r) => r.huruf === (activeCard?.targetGrade ?? "A"));
  const barTrace = {
    type: "bar",
    x: letters,
    y: orderedScale.map((s) => s.min_nilai),
    name: "Batas Huruf Mutu",
    text: orderedScale.map((s) => `${s.min_nilai}`),
    textposition: "outside",
    textfont: { family: "JetBrains Mono, monospace", size: 11, color: "#475569" },
    cliponaxis: false,
    marker: {
      color: orderedScale.map((s) =>
        s.huruf === activeCard?.targetGrade
          ? "rgba(59, 130, 246, 0.78)"
          : "rgba(186, 230, 253, 0.45)",
      ),
      line: {
        color: orderedScale.map((s) =>
          s.huruf === activeCard?.targetGrade
            ? "rgba(125, 211, 252, 0.95)"
            : "rgba(125, 211, 252, 0.85)",
        ),
        width: 1.5,
      },
      cornerradius: 10,
    },
    hovertemplate: "Huruf %{x}<br>Batas Minimal: %{y:.1f}<extra></extra>",
  } as unknown as Data;

  const chartData: Data[] = [
    barTrace,
    ...(activeResult.final_score !== null
      ? [
          {
            type: "scatter" as const,
            mode: "lines" as const,
            x: letters,
            y: letters.map(() => activeResult.final_score!),
            line: { color: "rgba(59, 130, 246, 0.22)", width: 9 },
            hoverinfo: "skip" as const,
            showlegend: false,
          },
          {
            type: "scatter" as const,
            mode: "lines+markers" as const,
            x: letters,
            y: letters.map(() => activeResult.final_score!),
            name: `Nilai Proyeksi (${activeResult.final_score.toFixed(2)})`,
            line: { color: "#0F172A", width: 2.6 },
            marker: {
              size: 7,
              color: "#3B82F6",
              line: { color: "#FFFFFF", width: 2 },
            },
            hovertemplate: `Nilai Proyeksi: ${activeResult.final_score.toFixed(2)}<extra></extra>`,
          },
        ]
      : []),
    ...(targetRow
      ? [
          {
            type: "scatter" as const,
            mode: "lines" as const,
            x: letters,
            y: letters.map(() => targetRow.min_nilai),
            name: `Target ${targetRow.huruf} (${targetRow.min_nilai})`,
            line: { color: "#818CF8", width: 2.2, dash: "dot" as const },
            hovertemplate: `Target ${targetRow.huruf}: ${targetRow.min_nilai}<extra></extra>`,
          },
        ]
      : []),
  ];

  const chartTitle = activeCourseLabel
    ? `Ambang Huruf Mutu · ${activeCourseLabel}`
    : "Posisi Nilai Proyeksi terhadap Ambang Batas Huruf Mutu";

  const chartLayout: Partial<Layout> = {
    title: {
      text: chartTitle,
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
    margin: { l: 54, r: 28, t: 68, b: 90 },
    xaxis: {
      title: { text: "Skala Huruf Mutu", standoff: 10 },
      gridcolor: "rgba(148, 163, 184, 0.16)",
      linecolor: "rgba(203, 213, 225, 0.7)",
    },
    yaxis: {
      title: { text: "Skor (0–100)" },
      range: [0, 112],
      gridcolor: "rgba(148, 163, 184, 0.2)",
      linecolor: "rgba(203, 213, 225, 0.7)",
    },
  };

  const activeMinUasText =
    !activeResult.has_data || activeResult.min_uas_needed === null
      ? EMPTY_DISPLAY
      : activeResult.uas_status === "already_met"
        ? "Sudah Tercapai"
        : formatMetric(activeResult.min_uas_needed);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="font-display text-xl font-bold text-[#0F172A] md:text-2xl">
            Prediksi Nilai Akhir &amp; Target Minimal Ujian
          </h2>
          <p className="mt-1 max-w-2xl text-sm text-[#64748B]">
            Tambah kartu untuk beberapa mata kuliah sekaligus, kosongkan nilai ujian bila ingin menghitung skor minimalnya, lalu simpan hasilnya ke Data Mata Kuliah.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={handleAddCard}
            className="btn-micro inline-flex items-center gap-1.5 rounded-full border border-[#3B82F6]/35 bg-white/85 px-4 py-2 text-xs font-semibold text-[#0F172A] hover:bg-white cursor-pointer whitespace-nowrap"
          >
            <Plus className="h-3.5 w-3.5 text-[#3B82F6]" />
            Tambah Kartu Matkul
          </button>

          <button
            type="button"
            disabled={readyToSaveCount === 0}
            onClick={onSaveAllCards}
            className={`btn-micro inline-flex items-center gap-1.5 rounded-full px-5 py-2 text-xs font-semibold text-white transition-all whitespace-nowrap ${
              readyToSaveCount > 0
                ? "bg-gradient-to-r from-[#3B82F6] to-[#4F86F7] shadow-[0_8px_20px_rgba(59,130,246,0.28)] hover:brightness-105 cursor-pointer"
                : "bg-slate-300 text-slate-500 cursor-not-allowed shadow-none"
            }`}
          >
            <Save className="h-3.5 w-3.5" />
            Simpan Semua ({readyToSaveCount})
          </button>

          <button
            type="button"
            disabled={!hasPredictionData}
            onClick={() => {
              setCardWarningId(null);
              onResetTab();
            }}
            className={`btn-micro inline-flex items-center gap-1.5 rounded-full border px-4 py-2 text-xs font-semibold transition-colors whitespace-nowrap ${
              hasPredictionData
                ? "border-red-200 bg-white/85 text-red-600 hover:bg-red-50 cursor-pointer"
                : "border-slate-200 bg-white/50 text-slate-400 cursor-not-allowed"
            }`}
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Hapus Data
          </button>
        </div>
      </div>

      {saveNotice && (
        <div className="flex items-center gap-2 rounded-2xl border border-[#3B82F6]/30 bg-[#BAE6FD]/35 px-4 py-3 text-xs font-semibold text-[#0F172A]">
          <BookmarkCheck className="h-4 w-4 shrink-0 text-[#3B82F6]" />
          <span>{saveNotice}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Daftar Kartu Prediksi Multi-Matkul */}
        <div className="space-y-5 lg:col-span-6">
          {cards.map((card, cardIdx) => {
            const res = predictFinalScore(card.components, card.targetGrade, DEFAULT_GRADE_SCALE);
            const selectedCourse = courses.find((c) => c.id === card.selectedCourseId) ?? null;
            const isChartActive = activeCard?.id === card.id;
            const minUasText =
              !res.has_data || res.min_uas_needed === null
                ? EMPTY_DISPLAY
                : res.uas_status === "already_met"
                  ? "Sudah Tercapai"
                  : formatMetric(res.min_uas_needed);

            return (
              <div
                key={card.id}
                onClick={() => onActiveCardChange(card.id)}
                className={`glass-card rounded-2xl p-5 transition-all ${
                  isChartActive
                    ? "ring-2 ring-[#3B82F6]/45 shadow-[0_16px_38px_rgba(59,130,246,0.12)]"
                    : ""
                }`}
              >
                {/* Header Kartu */}
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200/70 pb-3">
                  <div className="flex items-center gap-2">
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-[#3B82F6]/12 px-3 py-1 text-xs font-bold text-[#1E3A8A]">
                      <Layers className="h-3.5 w-3.5 text-[#3B82F6]" />
                      Matkul #{cardIdx + 1}
                    </span>
                    {card.saved && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/12 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700">
                        <Check className="h-3 w-3" />
                        Tersimpan
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onActiveCardChange(card.id);
                      }}
                      className={`btn-micro inline-flex items-center gap-1 rounded-full px-3 py-1 text-[11px] font-semibold transition-all cursor-pointer ${
                        isChartActive
                          ? "bg-[#3B82F6] text-white"
                          : "border border-slate-200 bg-white/80 text-[#64748B] hover:text-[#0F172A]"
                      }`}
                    >
                      <LineChart className="h-3 w-3" />
                      {isChartActive ? "Aktif di Grafik" : "Lihat Grafik"}
                    </button>

                    {cards.length > 1 && (
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteCard(card.id);
                        }}
                        aria-label={`Hapus Kartu Matkul #${cardIdx + 1}`}
                        className="flex h-7 w-7 items-center justify-center rounded-full text-slate-400 hover:bg-red-50 hover:text-red-600 transition-colors cursor-pointer"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                </div>

                {/* Pilihan Mata Kuliah & Target Indeks */}
                <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-12">
                  <div className="sm:col-span-8">
                    <label className="block text-xs font-medium text-[#0F172A]">
                      Pilih Mata Kuliah
                    </label>
                    <select
                      value={selectedCourse ? selectedCourse.id : "manual"}
                      onChange={(e) => updateCard(card.id, { selectedCourseId: e.target.value })}
                      className="mt-1 w-full rounded-xl border border-slate-200 bg-white/90 px-3 py-2 text-xs font-medium text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                    >
                      <option value="manual">
                        {courses.length > 0
                          ? "Input Manual / Mata Kuliah Baru"
                          : "Input Manual (Mata Kuliah Baru)"}
                      </option>
                      {courses.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.kode !== EMPTY_DISPLAY ? `${c.kode} — ` : ""}
                          {c.nama} ({c.sks} SKS · Sem {c.semester})
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="sm:col-span-4">
                    <label className="block text-xs font-medium text-[#0F172A]">
                      Target Indeks
                    </label>
                    <select
                      value={card.targetGrade}
                      onChange={(e) => updateCard(card.id, { targetGrade: e.target.value })}
                      className="mt-1 w-full rounded-xl border border-slate-200 bg-white/90 px-3 py-2 text-xs font-semibold text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                    >
                      {DEFAULT_GRADE_SCALE.map((g) => (
                        <option key={g.huruf} value={g.huruf}>
                          {g.huruf} (&ge; {g.min_nilai})
                        </option>
                      ))}
                    </select>
                  </div>

                  {!selectedCourse && (
                    <>
                      <div className="sm:col-span-6">
                        <label className="block text-xs font-medium text-[#0F172A]">
                          Nama Mata Kuliah
                        </label>
                        <input
                          type="text"
                          value={card.customCourseName}
                          onChange={(e) => updateCard(card.id, { customCourseName: e.target.value })}
                          placeholder="Misal: Kecerdasan Buatan"
                          className="mt-1 w-full rounded-xl border border-slate-200 bg-white/90 px-3 py-2 text-xs text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                        />
                      </div>
                      <div className="sm:col-span-3">
                        <label className="block text-xs font-medium text-[#0F172A]">SKS</label>
                        <input
                          type="number"
                          min={1}
                          max={10}
                          value={card.sks}
                          onChange={(e) =>
                            updateCard(card.id, { sks: Math.max(1, Number(e.target.value) || 3) })
                          }
                          className="mt-1 w-full rounded-xl border border-slate-200 bg-white/90 px-2.5 py-2 text-xs tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                        />
                      </div>
                      <div className="sm:col-span-3">
                        <label className="block text-xs font-medium text-[#0F172A]">Sem</label>
                        <input
                          type="number"
                          min={1}
                          max={14}
                          value={card.semester}
                          onChange={(e) =>
                            updateCard(card.id, {
                              semester: Math.max(1, Number(e.target.value) || 1),
                            })
                          }
                          className="mt-1 w-full rounded-xl border border-slate-200 bg-white/90 px-2.5 py-2 text-xs tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                        />
                      </div>
                    </>
                  )}
                </div>

                {/* Komponen Nilai */}
                <div className="mt-4 space-y-2 border-t border-slate-200/70 pt-3">
                  <div className="flex items-center justify-between text-[11px] font-medium text-[#64748B]">
                    <span>Komponen Penilaian</span>
                    <span className="tabular-nums">Total Bobot: {res.total_weight.toFixed(0)}%</span>
                  </div>

                  <div className="grid grid-cols-12 gap-2 text-[11px] font-medium text-[#64748B]">
                    <span className="col-span-5">Komponen</span>
                    <span className="col-span-3">Bobot (%)</span>
                    <span className="col-span-3">Nilai</span>
                    <span className="col-span-1"></span>
                  </div>

                  {card.components.map((comp) => (
                    <div key={comp.id} className="grid grid-cols-12 items-center gap-2">
                      <input
                        type="text"
                        value={comp.nama}
                        onChange={(e) =>
                          handleUpdateComponent(card.id, comp.id, { nama: e.target.value })
                        }
                        aria-label="Nama komponen"
                        className="col-span-5 rounded-xl border border-slate-200 bg-white/85 px-2.5 py-1.5 text-xs text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                      />
                      <input
                        type="number"
                        min={0}
                        max={100}
                        step={5}
                        value={comp.bobot}
                        onChange={(e) =>
                          handleUpdateComponent(card.id, comp.id, {
                            bobot: Number(e.target.value) || 0,
                          })
                        }
                        aria-label="Bobot persen"
                        className="col-span-3 rounded-xl border border-slate-200 bg-white/85 px-2 py-1.5 text-xs tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                      />
                      <input
                        type="text"
                        inputMode="decimal"
                        placeholder="—"
                        value={comp.nilai === null ? "" : String(comp.nilai)}
                        onChange={(e) => {
                          const raw = e.target.value.trim();
                          handleUpdateComponent(card.id, comp.id, {
                            nilai: raw === "" ? null : safeNumber(raw),
                          });
                        }}
                        aria-label="Skor komponen"
                        className="col-span-3 rounded-xl border border-slate-200 bg-white/85 px-2 py-1.5 text-xs tabular-nums text-[#0F172A] placeholder:text-slate-400 focus:border-[#3B82F6] focus:outline-none"
                      />
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeleteComponent(card.id, comp.id);
                        }}
                        aria-label={`Hapus ${comp.nama}`}
                        className="col-span-1 flex h-8 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 hover:text-red-600 transition-colors cursor-pointer"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>

                {res.warnings.length > 0 && (
                  <div className="mt-3 rounded-xl border border-amber-300/70 bg-amber-50/80 px-3 py-2 text-[11px] font-medium text-amber-900">
                    {res.warnings.join(" ")}
                  </div>
                )}

                {cardWarningId === card.id && (
                  <div className="mt-3 rounded-xl border border-red-300/70 bg-red-50/85 px-3 py-2 text-[11px] font-medium text-red-700">
                    Isi nama mata kuliah atau pilih dari daftar terlebih dahulu sebelum menyimpan.
                  </div>
                )}

                {/* Ringkasan & Tombol Simpan Per Kartu */}
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200/70 pt-3">
                  <div className="flex flex-wrap items-center gap-4 text-xs">
                    <div>
                      <span className="text-[#64748B]">Nilai: </span>
                      <span className="tabular-nums font-bold text-[#0F172A]">
                        {res.has_data ? formatMetric(res.final_score) : EMPTY_DISPLAY}
                      </span>
                    </div>
                    <div>
                      <span className="text-[#64748B]">Mutu: </span>
                      <span className="tabular-nums font-bold text-[#3B82F6]">
                        {res.has_data ? (res.letter_grade ?? EMPTY_DISPLAY) : EMPTY_DISPLAY}
                      </span>
                    </div>
                    <div>
                      <span className="text-[#64748B]">Skor Ujian Dibutuhkan ({card.targetGrade}): </span>
                      <span className="tabular-nums font-bold text-[#0F172A]">{minUasText}</span>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleAddComponent(card.id);
                      }}
                      className="btn-micro inline-flex items-center gap-1 rounded-full border border-slate-200 bg-white/85 px-3 py-1.5 text-[11px] font-semibold text-[#0F172A] hover:bg-white cursor-pointer whitespace-nowrap"
                    >
                      <Plus className="h-3 w-3 text-[#3B82F6]" />
                      Komponen
                    </button>

                    {res.has_data && res.final_score !== null && (
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleSaveSingle(card);
                        }}
                        className="btn-micro inline-flex items-center gap-1.5 rounded-full bg-[#3B82F6] px-3.5 py-1.5 text-[11px] font-semibold text-white hover:bg-[#2563EB] cursor-pointer whitespace-nowrap"
                      >
                        <Save className="h-3 w-3" />
                        {card.saved ? "Perbarui Simpan" : "Simpan Matkul"}
                      </button>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Panel Kanan Sticky: 3 KPI Kartu Aktif + 1 Grafik Plotly */}
        <div className="space-y-5 lg:col-span-6 lg:sticky lg:top-20 lg:self-start">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="glass-card rounded-2xl border-[#3B82F6]/40 bg-gradient-to-br from-[#EFF6FF]/95 via-white/95 to-[#E0F2FE]/85 p-4.5 shadow-[0_14px_34px_rgba(59,130,246,0.14)]">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#3B82F6] to-[#1D4ED8] text-white shadow-sm">
                  <Calculator className="h-3.5 w-3.5" />
                </div>
                <div className="font-display text-xs font-bold text-[#1E3A8A]">
                  Nilai Akhir Proyeksi
                </div>
              </div>
              <div className="mt-3 rounded-xl border border-[#3B82F6]/20 bg-white/90 px-3 py-2 shadow-sm">
                <div className="tabular-nums text-2xl font-extrabold tracking-tight text-[#0F172A] md:text-[1.7rem]">
                  {activeResult.has_data ? formatMetric(activeResult.final_score) : EMPTY_DISPLAY}
                </div>
              </div>
            </div>

            <div className="glass-card rounded-2xl border-[#3B82F6]/40 bg-gradient-to-br from-[#EFF6FF]/95 via-white/95 to-[#E0F2FE]/85 p-4.5 shadow-[0_14px_34px_rgba(59,130,246,0.14)]">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#3B82F6] to-[#1D4ED8] text-white shadow-sm">
                  <Award className="h-3.5 w-3.5" />
                </div>
                <div className="font-display text-xs font-bold text-[#1E3A8A]">
                  Indeks Nilai
                </div>
              </div>
              <div className="mt-3 rounded-xl border border-[#3B82F6]/20 bg-white/90 px-3 py-2 shadow-sm">
                <div className="tabular-nums text-2xl font-extrabold tracking-tight text-[#1D4ED8] md:text-[1.7rem]">
                  {activeResult.has_data
                    ? (activeResult.letter_grade ?? EMPTY_DISPLAY)
                    : EMPTY_DISPLAY}
                </div>
              </div>
            </div>

            <div className="glass-card rounded-2xl border-[#3B82F6]/40 bg-gradient-to-br from-[#EFF6FF]/95 via-white/95 to-[#E0F2FE]/85 p-4.5 shadow-[0_14px_34px_rgba(59,130,246,0.14)]">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#3B82F6] to-[#1D4ED8] text-white shadow-sm">
                  <Target className="h-3.5 w-3.5" />
                </div>
                <div className="font-display text-xs font-bold leading-snug text-[#1E3A8A]">
                  Skor Ujian Dibutuhkan ({activeCard?.targetGrade ?? "A"})
                </div>
              </div>
              <div className="mt-3 rounded-xl border border-[#3B82F6]/20 bg-white/90 px-3 py-2 shadow-sm">
                <div className="tabular-nums text-xl font-extrabold tracking-tight text-[#0F172A] md:text-[1.5rem] truncate">
                  {activeMinUasText}
                </div>
              </div>
            </div>
          </div>

          {activeResult.uas_status === "unreachable" && activeResult.min_uas_needed !== null && (
            <div className="rounded-2xl border border-[#3B82F6]/30 bg-[#BAE6FD]/35 px-4 py-3 text-xs font-medium text-[#0F172A]">
              Target {activeCard?.targetGrade ?? "A"} membutuhkan skor ujian{" "}
              {activeResult.min_uas_needed.toFixed(2)} (melebihi batas 100). Pertimbangkan Target
              Indeks di bawahnya.
            </div>
          )}

          <div className="glass-card rounded-2xl p-5">
            {activeResult.has_data && activeResult.final_score !== null ? (
              <PlotlyChart data={chartData} layout={chartLayout} />
            ) : (
              <div className="flex min-h-[360px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-300/80 bg-white/45 px-6 text-center">
                <h4 className="font-display text-base font-bold text-[#0F172A]">
                  Belum Ada Prediksi Nilai
                </h4>
                <p className="mt-1.5 max-w-md text-sm text-[#64748B]">
                  Masukkan minimal satu nilai komponen pada salah satu kartu mata kuliah untuk melihat posisi skor proyeksi terhadap skala A–E.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
