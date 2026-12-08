import { useState } from "react";
import { ArrowRight } from "lucide-react";
import { EMPTY_DISPLAY, formatMetric } from "../adapters/teamAdapter";
import {
  CourseStatisticsResult,
  GradePredictionResult,
  GraduationPlanResult,
  WorkspaceTabId,
} from "../types/academic";

interface DashboardTabProps {
  prediction: GradePredictionResult;
  graduation: GraduationPlanResult;
  courseStats: CourseStatisticsResult;
  onOpenTab: (tab: WorkspaceTabId) => void;
}

const FEATURE_ICONS: Record<"prediction" | "planner" | "courses", { src: string; alt: string }> = {
  prediction: {
    src: "/src/assets/images/icon_grade_prediction_1796477857418.jpg",
    alt: "Ikon grafik dan target indikator prediksi nilai akhir",
  },
  planner: {
    src: "/src/assets/images/icon_graduation_planner_1796477859437.jpg",
    alt: "Ikon toga kelulusan di atas tangga SKS semester",
  },
  courses: {
    src: "/src/assets/images/icon_course_catalog_1796477859159.jpg",
    alt: "Ikon tumpukan kartu mata kuliah dan daftar kurikulum",
  },
};

export function DashboardTab({
  prediction,
  graduation,
  courseStats,
  onOpenTab,
}: DashboardTabProps) {
  const [brokenImages, setBrokenImages] = useState<Record<string, boolean>>({});

  const predictionSummary = prediction.has_data
    ? `${formatMetric(prediction.final_score)} (${prediction.letter_grade ?? EMPTY_DISPLAY})`
    : EMPTY_DISPLAY;

  const graduationSummary = graduation.has_data
    ? formatMetric(graduation.remaining_sks, 0, " SKS")
    : EMPTY_DISPLAY;

  const coursesSummary = courseStats.has_data
    ? `${formatMetric(courseStats.total_courses, 0, " MK")} · ${formatMetric(courseStats.total_sks, 0, " SKS")}`
    : EMPTY_DISPLAY;

  const cards: Array<{
    key: WorkspaceTabId;
    preset: "prediction" | "planner" | "courses";
    title: string;
    description: string;
    metricLabel: string;
    metricValue: string;
    buttonLabel: string;
  }> = [
    {
      key: "prediction",
      preset: "prediction",
      title: "Prediksi Nilai Akhir",
      description:
        "Simulasikan bobot komponen nilai serta hitung skor minimal ujian yang dibutuhkan untuk mencapai huruf mutu target.",
      metricLabel: "Status Prediksi Terakhir",
      metricValue: predictionSummary,
      buttonLabel: "Buka Prediksi Nilai",
    },
    {
      key: "planner",
      preset: "planner",
      title: "Perencana Kelulusan",
      description:
        "Rencanakan beban SKS per semester, pantau sisa SKS wajib, dan proyeksikan tren IPS serta IPK hingga lulus.",
      metricLabel: "Sisa SKS",
      metricValue: graduationSummary,
      buttonLabel: "Buka Perencana Lulus",
    },
    {
      key: "courses",
      preset: "courses",
      title: "Data Mata Kuliah",
      description:
        "Kelola daftar mata kuliah, filter riwayat semester, dan analisis sebaran SKS serta huruf mutu dalam satu tabel.",
      metricLabel: "Total Mata Kuliah & SKS",
      metricValue: coursesSummary,
      buttonLabel: "Buka Data Mata Kuliah",
    },
  ];

  return (
    <div>
      <div className="mb-6">
        <h2 className="font-display text-xl font-bold text-[#0F172A] md:text-2xl">
          Ringkasan Fitur Utama
        </h2>
        <p className="mt-1 text-sm text-[#64748B]">
          Pilih salah satu workspace di bawah ini untuk memulai simulasi nilai, rencana SKS, atau pengelolaan mata kuliah.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
        {cards.map((card) => {
          const iconMeta = FEATURE_ICONS[card.preset];
          const isBroken = Boolean(brokenImages[card.preset]);

          return (
            <article
              key={card.key}
              className="glass-card group flex flex-col justify-between rounded-2xl p-6"
            >
              <div>
                <div className="mb-5 flex items-center justify-center rounded-2xl border border-white/85 bg-[#F8FAFC]/85 p-4 transition-colors duration-200 group-hover:bg-white">
                  {!isBroken ? (
                    <div className="h-28 w-28 overflow-hidden rounded-2xl border border-slate-200/70 bg-white shadow-sm">
                      <img
                        src={iconMeta.src}
                        alt={iconMeta.alt}
                        referrerPolicy="no-referrer"
                        onError={() =>
                          setBrokenImages((prev) => ({ ...prev, [card.preset]: true }))
                        }
                        className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-105"
                      />
                    </div>
                  ) : (
                    <div className="flex h-28 w-28 items-center justify-center rounded-2xl border border-slate-200/70 bg-gradient-to-br from-[#BAE6FD]/40 to-[#DDD6FE]/40">
                      <span className="font-display text-xs font-bold text-[#3B82F6]">
                        {card.title.split(" ")[0]}
                      </span>
                    </div>
                  )}
                </div>

                <h3 className="font-display text-lg font-bold text-[#0F172A]">{card.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-[#64748B]">{card.description}</p>
              </div>

              <div className="mt-6 border-t border-slate-200/75 pt-4">
                <div className="text-xs font-medium text-[#64748B]">{card.metricLabel}</div>
                <div className="mt-1 tabular-nums text-lg font-semibold text-[#0F172A] truncate">
                  {card.metricValue}
                </div>

                <button
                  type="button"
                  onClick={() => onOpenTab(card.key)}
                  className="btn-micro mt-4 flex w-full items-center justify-center gap-2 rounded-full bg-gradient-to-r from-[#3B82F6] to-[#4F86F7] px-5 py-2.5 text-sm font-semibold text-white shadow-[0_8px_20px_rgba(59,130,246,0.24)] hover:brightness-105 active:scale-[0.96] transition-all cursor-pointer whitespace-nowrap"
                >
                  {card.buttonLabel}
                  <ArrowRight className="h-4 w-4 transition-transform duration-150 group-hover:translate-x-0.5" />
                </button>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}
