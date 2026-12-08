import { useEffect, useMemo, useState } from "react";
import {
  exportCoursesToDocx,
  exportCoursesToExcel,
  exportExcelTemplate,
  parseCourseDocumentFile,
} from "./adapters/documentIo";
import {
  computeGraduationYearsEstimate,
  createInitialEmptyComponents,
  EMPTY_DISPLAY,
  formatMetric,
  getOptionalSamplePreset,
  planGraduation,
  predictFinalScore,
  summarizeCourses,
} from "./adapters/teamAdapter";
import { CoursesTab } from "./components/CoursesTab";
import { DashboardTab } from "./components/DashboardTab";
import { HeroSection } from "./components/HeroSection";
import { ManageDataTab } from "./components/ManageDataTab";
import { MascotSection } from "./components/MascotSection";
import { PlannerTab } from "./components/PlannerTab";
import { PredictionTab } from "./components/PredictionTab";
import { RevealOnScroll, ScrollProgressBar } from "./components/ScrollCraft";
import { TopNav } from "./components/TopNav";
import {
  CourseRecord,
  PredictionCardItem,
  SemesterPlanItem,
  WorkspaceTabId,
} from "./types/academic";

function createEmptyPredictionCard(index = 1): PredictionCardItem {
  return {
    id: `pred-card-${Date.now()}-${index}`,
    selectedCourseId: "manual",
    customCourseName: "",
    sks: 3,
    semester: 1,
    targetGrade: "A",
    components: createInitialEmptyComponents(),
    saved: false,
  };
}

const TABS: Array<{ id: WorkspaceTabId; label: string }> = [
  { id: "dashboard", label: "Dashboard" },
  { id: "prediction", label: "Prediksi Nilai Akhir" },
  { id: "planner", label: "Perencana Kelulusan" },
  { id: "courses", label: "Data Mata Kuliah" },
  { id: "manage", label: "Kelola Data & Target" },
];

export default function App() {
  // Inisialisasi kosong bersih tanpa data dummy/simulasi tiruan
  const [courses, setCourses] = useState<CourseRecord[]>([]);
  const [semesterPlans, setSemesterPlans] = useState<SemesterPlanItem[]>([]);
  const [predictionCards, setPredictionCards] = useState<PredictionCardItem[]>(() => [
    createEmptyPredictionCard(1),
  ]);
  const [activePredictionCardId, setActivePredictionCardId] = useState<string>(
    () => predictionCards[0]?.id ?? "pred-card-initial",
  );
  const [saveNotice, setSaveNotice] = useState<string | null>(null);
  const [currentSemester, setCurrentSemester] = useState<number | null>(null);
  const [requiredSks, setRequiredSks] = useState(144);
  const [targetIpk, setTargetIpk] = useState(3.5);
  const [activeTab, setActiveTab] = useState<WorkspaceTabId>("dashboard");
  const [isInWorkspace, setIsInWorkspace] = useState(false);
  const [uploadNotice, setUploadNotice] = useState<{
    type: "success" | "error";
    text: string;
  } | null>(null);

  useEffect(() => {
    const checkWorkspaceVisibility = () => {
      const wsEl = document.getElementById("workspace-section");
      if (!wsEl) return;
      const rect = wsEl.getBoundingClientRect();
      setIsInWorkspace(rect.top <= 180);
    };
    checkWorkspaceVisibility();
    window.addEventListener("scroll", checkWorkspaceVisibility, { passive: true });
    window.addEventListener("resize", checkWorkspaceVisibility, { passive: true });
    return () => {
      window.removeEventListener("scroll", checkWorkspaceVisibility);
      window.removeEventListener("resize", checkWorkspaceVisibility);
    };
  }, []);

  const courseStats = useMemo(() => summarizeCourses(courses), [courses]);
  const graduationPlan = useMemo(
    () => planGraduation(courses, semesterPlans, requiredSks),
    [courses, semesterPlans, requiredSks],
  );
  const activePredictionCard =
    predictionCards.find((c) => c.id === activePredictionCardId) ?? predictionCards[0];
  const predictionResult = useMemo(
    () =>
      predictFinalScore(
        activePredictionCard?.components ?? [],
        activePredictionCard?.targetGrade ?? "A",
      ),
    [activePredictionCard],
  );

  const jumpToWorkspace = (tab?: WorkspaceTabId) => {
    if (tab) setActiveTab(tab);
    const el = document.getElementById("workspace-section");
    if (el) el.scrollIntoView({ behavior: "smooth" });
  };

  const handleUploadFile = async (file: File) => {
    try {
      const loaded = await parseCourseDocumentFile(file);
      if (loaded.length === 0) {
        setUploadNotice({
          type: "error",
          text: "Tidak ada baris mata kuliah valid ditemukan di berkas Excel/Docs.",
        });
        return;
      }
      setCourses(loaded);
      setPredictionCards((prev) =>
        prev.map((card) => ({ ...card, selectedCourseId: "manual", saved: false })),
      );
      setUploadNotice({
        type: "success",
        text: `Berhasil memuat ${loaded.length} mata kuliah dari ${file.name}.`,
      });
    } catch {
      setUploadNotice({
        type: "error",
        text: "Gagal memproses berkas. Pastikan format Excel (.xlsx/.xls) atau Docs (.docx) valid.",
      });
    }
  };

  const handleExportExcel = () => {
    exportCoursesToExcel(courses, semesterPlans, requiredSks, targetIpk);
  };

  const handleExportDocs = async () => {
    await exportCoursesToDocx(courses, semesterPlans, requiredSks, targetIpk);
  };

  const handleLoadSample = () => {
    const preset = getOptionalSamplePreset();
    setCourses(preset.courses);
    setSemesterPlans(preset.semesterPlans);
    const sampleCard: PredictionCardItem = {
      id: `pred-card-sample-${Date.now()}`,
      selectedCourseId: preset.courses[0]?.id ?? "manual",
      customCourseName: "",
      sks: preset.courses[0]?.sks ?? 3,
      semester: preset.courses[0]?.semester ?? 1,
      targetGrade: "A",
      components: preset.components,
      saved: false,
    };
    setPredictionCards([sampleCard]);
    setActivePredictionCardId(sampleCard.id);
    setCurrentSemester(5);
    setSaveNotice(null);
    setUploadNotice({
      type: "success",
      text: "Prasetel contoh dimuat. Anda tetap dapat mengedit atau mereset kapan saja.",
    });
  };

  const handleResetAll = () => {
    const freshCard = createEmptyPredictionCard(1);
    setCourses([]);
    setSemesterPlans([]);
    setPredictionCards([freshCard]);
    setActivePredictionCardId(freshCard.id);
    setCurrentSemester(null);
    setSaveNotice(null);
    setUploadNotice(null);
  };

  const upsertPredictedCards = (targetCardIds: string[]) => {
    let updatedCourses = [...courses];
    let savedCount = 0;
    const linkedMap: Record<string, string> = {};

    predictionCards.forEach((card, idx) => {
      if (!targetCardIds.includes(card.id)) return;
      const res = predictFinalScore(card.components, card.targetGrade);
      if (!res.has_data || res.final_score === null || !res.letter_grade || res.grade_point === null) {
        return;
      }

      const existingIdx = updatedCourses.findIndex((c) => c.id === card.selectedCourseId);
      const statusText = res.letter_grade === "E" ? "Mengulang" : "Lulus";

      if (existingIdx >= 0) {
        updatedCourses[existingIdx] = {
          ...updatedCourses[existingIdx],
          nilai_angka: res.final_score,
          huruf_mutu: res.letter_grade,
          bobot_mutu: res.grade_point,
          status: statusText,
        };
        linkedMap[card.id] = updatedCourses[existingIdx].id;
        savedCount += 1;
      } else {
        const nameText = card.customCourseName.trim() || `Mata Kuliah #${idx + 1}`;
        const sameNameIdx = updatedCourses.findIndex(
          (c) => c.nama.trim().toLowerCase() === nameText.toLowerCase(),
        );
        if (sameNameIdx >= 0) {
          updatedCourses[sameNameIdx] = {
            ...updatedCourses[sameNameIdx],
            sks: card.sks,
            semester: card.semester,
            nilai_angka: res.final_score,
            huruf_mutu: res.letter_grade,
            bobot_mutu: res.grade_point,
            status: statusText,
          };
          linkedMap[card.id] = updatedCourses[sameNameIdx].id;
        } else {
          const newCourse: CourseRecord = {
            id: `mk-pred-${Date.now()}-${idx}`,
            kode: EMPTY_DISPLAY,
            nama: nameText,
            sks: card.sks,
            semester: card.semester,
            nilai_angka: res.final_score,
            huruf_mutu: res.letter_grade,
            bobot_mutu: res.grade_point,
            status: statusText,
          };
          updatedCourses.push(newCourse);
          linkedMap[card.id] = newCourse.id;
        }
        savedCount += 1;
      }
    });

    if (savedCount === 0) return;

    setCourses(updatedCourses);
    setPredictionCards((prev) =>
      prev.map((c) =>
        linkedMap[c.id]
          ? { ...c, selectedCourseId: linkedMap[c.id], saved: true }
          : c,
      ),
    );
    setSaveNotice(
      savedCount === 1
        ? "1 hasil prediksi mata kuliah berhasil disimpan ke Data Mata Kuliah."
        : `${savedCount} hasil prediksi mata kuliah berhasil disimpan ke Data Mata Kuliah.`,
    );
  };

  const handleSavePredictionCard = (cardId: string) => {
    upsertPredictedCards([cardId]);
  };

  const handleSaveAllPredictions = () => {
    const ids = predictionCards.map((c) => c.id);
    upsertPredictedCards(ids);
  };

  const activePredictionCourse = activePredictionCard
    ? courses.find((c) => c.id === activePredictionCard.selectedCourseId) ?? null
    : null;
  const heroPredictedCourseName = activePredictionCourse
    ? activePredictionCourse.nama
    : activePredictionCard?.customCourseName.trim() || null;

  const heroGradYears = useMemo(
    () =>
      computeGraduationYearsEstimate(
        courses,
        semesterPlans,
        graduationPlan,
        requiredSks,
        currentSemester,
      ),
    [courses, semesterPlans, graduationPlan, requiredSks, currentSemester],
  );

  const heroProjectedIpk = graduationPlan.has_data
    ? formatMetric(graduationPlan.projected_ipk)
    : EMPTY_DISPLAY;
  const heroRemainingSks = graduationPlan.has_data
    ? formatMetric(graduationPlan.remaining_sks, 0, " SKS")
    : EMPTY_DISPLAY;
  const heroPredictedScore = predictionResult.has_data
    ? `${formatMetric(predictionResult.final_score)} (${predictionResult.letter_grade ?? EMPTY_DISPLAY})`
    : EMPTY_DISPLAY;
  const heroEstimatedGradYears = heroGradYears.primary;

  return (
    <div className="min-h-screen gradient-mesh-canvas text-[#0F172A]">
      <ScrollProgressBar />
      <TopNav onJumpToWorkspace={() => jumpToWorkspace("dashboard")} isInWorkspace={isInWorkspace} />

      {/* Expanded Full-Width Hero Section */}
      <HeroSection
        projectedIpk={heroProjectedIpk}
        remainingSks={heroRemainingSks}
        predictedScore={heroPredictedScore}
        predictedCourseName={heroPredictedCourseName}
        estimatedGradYears={heroEstimatedGradYears}
        onPrimaryAction={() => jumpToWorkspace("prediction")}
        onSecondaryAction={() => jumpToWorkspace("dashboard")}
      />

      {/* Segmen Maskot: Graduate Smarter with Gradly + Pandy — The Study Buddy */}
      <RevealOnScroll>
        <MascotSection onStartPlanning={() => jumpToWorkspace("dashboard")} />
      </RevealOnScroll>

      {/* Main Workspace Container seamlessly blended below hero */}
      <main id="workspace-section" className="relative z-10 mx-auto max-w-[1440px] px-6 pt-2 pb-14 lg:px-10 lg:pb-16">
        <RevealOnScroll>
          <div className="w-full">
            <nav
              aria-label="Navigasi Tab Workspace"
              className="glass-card mb-6 flex flex-wrap items-center gap-1.5 rounded-2xl p-1.5"
            >
              {TABS.map((tab) => {
                const isActive = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setActiveTab(tab.id)}
                    className={`rounded-xl px-4 py-2.5 text-sm font-semibold transition-all cursor-pointer whitespace-nowrap shrink-0 ${
                      isActive
                        ? "bg-[#3B82F6] text-white shadow-[0_6px_16px_rgba(59,130,246,0.28)]"
                        : "text-[#64748B] hover:bg-white/60 hover:text-[#0F172A]"
                    }`}
                  >
                    {tab.label}
                  </button>
                );
              })}
            </nav>

            <section aria-live="polite">
              {activeTab === "dashboard" && (
                <DashboardTab
                  prediction={predictionResult}
                  graduation={graduationPlan}
                  courseStats={courseStats}
                  onOpenTab={(tab) => setActiveTab(tab)}
                />
              )}

              {activeTab === "prediction" && (
                <PredictionTab
                  courses={courses}
                  cards={predictionCards}
                  activeCardId={activePredictionCard?.id ?? ""}
                  saveNotice={saveNotice}
                  onCardsChange={(next) => {
                    setSaveNotice(null);
                    setPredictionCards(next);
                  }}
                  onActiveCardChange={setActivePredictionCardId}
                  onSaveCard={handleSavePredictionCard}
                  onSaveAllCards={handleSaveAllPredictions}
                  onResetTab={() => {
                    const freshCard = createEmptyPredictionCard(1);
                    setPredictionCards([freshCard]);
                    setActivePredictionCardId(freshCard.id);
                    setSaveNotice(null);
                  }}
                />
              )}

              {activeTab === "planner" && (
                <PlannerTab
                  courses={courses}
                  semesterPlans={semesterPlans}
                  requiredSks={requiredSks}
                  currentSemester={currentSemester}
                  onRequiredSksChange={setRequiredSks}
                  onCurrentSemesterChange={setCurrentSemester}
                  onPlansChange={setSemesterPlans}
                />
              )}

              {activeTab === "courses" && (
                <CoursesTab courses={courses} onCoursesChange={setCourses} />
              )}

              {activeTab === "manage" && (
                <ManageDataTab
                  requiredSks={requiredSks}
                  targetIpk={targetIpk}
                  courseCount={courses.length}
                  uploadNotice={uploadNotice}
                  onRequiredSksChange={setRequiredSks}
                  onTargetIpkChange={setTargetIpk}
                  onUploadFile={handleUploadFile}
                  onDownloadTemplate={exportExcelTemplate}
                  onExportExcel={handleExportExcel}
                  onExportDocs={handleExportDocs}
                  onLoadSample={handleLoadSample}
                  onResetAll={handleResetAll}
                />
              )}
            </section>
          </div>
        </RevealOnScroll>
      </main>

      <footer className="border-t border-slate-200/70 bg-white/40 py-6 text-center text-xs text-[#64748B]">
        Gradly — Sistem Prediksi Nilai Akhir &amp; Perencana Kelulusan Mahasiswa
      </footer>
    </div>
  );
}
