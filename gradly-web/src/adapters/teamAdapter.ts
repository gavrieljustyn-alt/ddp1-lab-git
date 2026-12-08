import {
  CourseRecord,
  CourseStatisticsResult,
  GradeComponentInput,
  GradeDistributionItem,
  GradePredictionResult,
  GradeScaleEntry,
  GraduationPlanResult,
  GraduationTimelinePoint,
  SemesterPlanItem,
} from "../types/academic";

export const EMPTY_DISPLAY = "—";

/**
 * TITIK PENYESUAIAN INTEGRASI TIM (Team Backend Hooks):
 * UI tidak menyimpan rumus bisnis sendiri; seluruh kalkulasi dan pemetaan field
 * melewati adapter ini agar mudah disambungkan dengan modul atau API anggota tim.
 */
export const DEFAULT_GRADE_SCALE: GradeScaleEntry[] = [
  { huruf: "A", min_nilai: 85, bobot: 4.0 },
  { huruf: "A-", min_nilai: 80, bobot: 3.7 },
  { huruf: "B+", min_nilai: 75, bobot: 3.3 },
  { huruf: "B", min_nilai: 70, bobot: 3.0 },
  { huruf: "B-", min_nilai: 65, bobot: 2.7 },
  { huruf: "C+", min_nilai: 60, bobot: 2.3 },
  { huruf: "C", min_nilai: 55, bobot: 2.0 },
  { huruf: "D", min_nilai: 45, bobot: 1.0 },
  { huruf: "E", min_nilai: 0, bobot: 0.0 },
];

export const COURSE_FIELD_ALIASES: Record<string, string[]> = {
  kode: ["kode", "kode_mk", "kode mk", "code", "course_code", "id"],
  nama: ["nama", "nama mata kuliah", "nama_mk", "mata_kuliah", "mata kuliah", "name", "course_name", "title"],
  sks: ["sks", "credits", "credit", "bobot_sks", "bobot sks"],
  semester: ["semester", "sem", "term"],
  nilai_angka: ["nilai_angka", "nilai angka", "nilai", "score", "final_score", "angka"],
  huruf_mutu: ["huruf_mutu", "huruf mutu", "grade", "nilai_huruf", "letter_grade", "huruf", "indeks"],
  bobot_mutu: ["bobot_mutu", "bobot mutu", "bobot", "grade_point", "mutu", "ip"],
  status: ["status", "keterangan", "state"],
};

export interface TeamBackendHooks {
  predictFinalScore?: (
    components: GradeComponentInput[],
    targetGrade: string,
    gradeScale: GradeScaleEntry[],
  ) => GradePredictionResult;
  summarizeCourses?: (
    courses: CourseRecord[],
    gradeScale: GradeScaleEntry[],
  ) => CourseStatisticsResult;
  planGraduation?: (
    courses: CourseRecord[],
    semesterPlans: SemesterPlanItem[],
    requiredSks: number,
    gradeScale: GradeScaleEntry[],
  ) => GraduationPlanResult;
}

export const TEAM_BACKEND_HOOKS: TeamBackendHooks = {};

export function safeNumber(val: unknown): number | null {
  if (val === null || val === undefined || val === "") return null;
  const trimmed = String(val).trim().replace(",", ".");
  if (trimmed === EMPTY_DISPLAY || trimmed.toLowerCase() === "nan" || trimmed.toLowerCase() === "none") {
    return null;
  }
  const num = Number(trimmed);
  return Number.isFinite(num) ? num : null;
}

export function formatMetric(val: number | string | null | undefined, decimals = 2, suffix = ""): string {
  if (val === null || val === undefined || val === "") return EMPTY_DISPLAY;
  if (typeof val === "number") {
    if (!Number.isFinite(val)) return EMPTY_DISPLAY;
    return decimals === 0 ? `${Math.round(val)}${suffix}` : `${val.toFixed(decimals)}${suffix}`;
  }
  const s = String(val).trim();
  return s ? `${s}${suffix}` : EMPTY_DISPLAY;
}

export function scoreToGrade(
  score: number,
  gradeScale: GradeScaleEntry[] = DEFAULT_GRADE_SCALE,
): { huruf: string; bobot: number } {
  const ordered = [...gradeScale].sort((a, b) => b.min_nilai - a.min_nilai);
  for (const row of ordered) {
    if (score >= row.min_nilai) {
      return { huruf: row.huruf, bobot: row.bobot };
    }
  }
  const last = ordered[ordered.length - 1];
  return { huruf: last.huruf, bobot: last.bobot };
}

export function gradeToPoint(
  letter: string,
  gradeScale: GradeScaleEntry[] = DEFAULT_GRADE_SCALE,
): number | null {
  const target = letter.trim().toUpperCase();
  const found = gradeScale.find((r) => r.huruf.trim().toUpperCase() === target);
  return found ? found.bobot : null;
}

export function normalizeCourseRecord(
  raw: Record<string, unknown>,
  index = 0,
  gradeScale: GradeScaleEntry[] = DEFAULT_GRADE_SCALE,
): CourseRecord | null {
  const lowerMap: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(raw)) {
    lowerMap[k.trim().toLowerCase()] = v;
  }

  const pick = (field: string): unknown => {
    const aliases = COURSE_FIELD_ALIASES[field] ?? [field];
    for (const alias of aliases) {
      const val = lowerMap[alias.toLowerCase()];
      if (val !== undefined && val !== null && String(val).trim() !== "") {
        return val;
      }
    }
    return null;
  };

  const nama = String(pick("nama") ?? "").trim();
  const sksNum = safeNumber(pick("sks"));
  if (!nama || sksNum === null || sksNum <= 0) return null;

  const kode = String(pick("kode") ?? "").trim() || EMPTY_DISPLAY;
  const semester = Math.max(1, Math.round(safeNumber(pick("semester")) ?? 1));
  const nilaiAngka = safeNumber(pick("nilai_angka"));
  const rawHuruf = pick("huruf_mutu");
  let hurufMutu = rawHuruf !== null ? String(rawHuruf).trim().toUpperCase() : null;
  let bobotMutu = safeNumber(pick("bobot_mutu"));

  if (nilaiAngka !== null && !hurufMutu) {
    const derived = scoreToGrade(nilaiAngka, gradeScale);
    hurufMutu = derived.huruf;
    if (bobotMutu === null) bobotMutu = derived.bobot;
  } else if (hurufMutu && bobotMutu === null) {
    bobotMutu = gradeToPoint(hurufMutu, gradeScale);
  }

  let status = String(pick("status") ?? "").trim();
  if (!status) {
    if (hurufMutu === "E") status = "Mengulang";
    else if (hurufMutu || nilaiAngka !== null) status = "Lulus";
    else status = "Rencana";
  }

  return {
    id: `mk-${Date.now()}-${index}-${Math.random().toString(36).slice(2, 6)}`,
    kode,
    nama,
    sks: Math.round(sksNum),
    semester,
    nilai_angka: nilaiAngka !== null ? Number(nilaiAngka.toFixed(2)) : null,
    huruf_mutu: hurufMutu,
    bobot_mutu: bobotMutu !== null ? Number(bobotMutu.toFixed(2)) : null,
    status,
  };
}

export function parseCourseFileText(
  fileName: string,
  text: string,
  gradeScale: GradeScaleEntry[] = DEFAULT_GRADE_SCALE,
): CourseRecord[] {
  if (fileName.toLowerCase().endsWith(".json")) {
    const parsed = JSON.parse(text) as unknown;
    let candidates: unknown[] = [];
    if (Array.isArray(parsed)) {
      candidates = parsed;
    } else if (parsed && typeof parsed === "object") {
      const obj = parsed as Record<string, unknown>;
      candidates = (obj.courses as unknown[]) || (obj.mata_kuliah as unknown[]) || [];
    }
    return candidates
      .map((item, idx) =>
        item && typeof item === "object"
          ? normalizeCourseRecord(item as Record<string, unknown>, idx, gradeScale)
          : null,
      )
      .filter((x): x is CourseRecord => x !== null);
  }

  // CSV parser ringan yang mendukung koma atau titik-koma
  const lines = text
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);
  if (lines.length < 2) return [];

  const delimiter = lines[0].includes(";") && !lines[0].includes(",") ? ";" : ",";
  const headers = lines[0].split(delimiter).map((h) => h.replace(/^"|"$/g, "").trim());
  const records: CourseRecord[] = [];

  for (let i = 1; i < lines.length; i++) {
    const cols = lines[i].split(delimiter).map((c) => c.replace(/^"|"$/g, "").trim());
    const rowObj: Record<string, unknown> = {};
    headers.forEach((h, idx) => {
      rowObj[h] = cols[idx] ?? "";
    });
    const normalized = normalizeCourseRecord(rowObj, i, gradeScale);
    if (normalized) records.push(normalized);
  }
  return records;
}

export function predictFinalScore(
  components: GradeComponentInput[],
  targetGrade: string,
  gradeScale: GradeScaleEntry[] = DEFAULT_GRADE_SCALE,
  uasComponentName = "Ujian",
): GradePredictionResult {
  if (TEAM_BACKEND_HOOKS.predictFinalScore) {
    return TEAM_BACKEND_HOOKS.predictFinalScore(components, targetGrade, gradeScale);
  }

  if (!components.length) {
    return {
      has_data: false,
      final_score: null,
      letter_grade: null,
      grade_point: null,
      total_weight: 0,
      min_uas_needed: null,
      uas_status: "empty",
      warnings: [],
    };
  }

  const warnings: string[] = [];
  let totalWeight = 0;
  let filledCount = 0;
  let weightedSum = 0;
  let uasWeight = 0;
  let nonUasContribution = 0;

  for (const comp of components) {
    const w = Number.isFinite(comp.bobot) ? comp.bobot : 0;
    totalWeight += w;
    const normalizedName = comp.nama.trim().toLowerCase();
    const isUas =
      normalizedName === uasComponentName.trim().toLowerCase() ||
      normalizedName === "ujian" ||
      normalizedName === "uas";
    if (isUas) uasWeight += w;

    if (comp.nilai !== null && Number.isFinite(comp.nilai)) {
      if (comp.nilai < 0 || comp.nilai > 100) {
        warnings.push(`Nilai "${comp.nama || "Komponen"}" harus berada di rentang 0–100.`);
      }
      filledCount += 1;
      weightedSum += (comp.nilai * w) / 100;
      if (!isUas) nonUasContribution += (comp.nilai * w) / 100;
    }
  }

  if (Math.abs(totalWeight - 100) > 0.01) {
    warnings.push(`Total bobot saat ini ${totalWeight.toFixed(1)}% (harus tepat 100%).`);
  }

  if (filledCount === 0) {
    return {
      has_data: false,
      final_score: null,
      letter_grade: null,
      grade_point: null,
      total_weight: Number(totalWeight.toFixed(2)),
      min_uas_needed: null,
      uas_status: "empty",
      warnings,
    };
  }

  const finalScore = Number(weightedSum.toFixed(2));
  const { huruf, bobot } = scoreToGrade(finalScore, gradeScale);
  const targetRow = gradeScale.find(
    (r) => r.huruf.trim().toUpperCase() === targetGrade.trim().toUpperCase(),
  );

  let minUasNeeded: number | null = null;
  let uasStatus: GradePredictionResult["uas_status"] = "unavailable";
  if (targetRow && uasWeight > 0) {
    const needed = ((targetRow.min_nilai - nonUasContribution) * 100) / uasWeight;
    minUasNeeded = Number(needed.toFixed(2));
    if (needed <= 0) uasStatus = "already_met";
    else if (needed > 100) uasStatus = "unreachable";
    else uasStatus = "achievable";
  }

  return {
    has_data: true,
    final_score: finalScore,
    letter_grade: huruf,
    grade_point: bobot,
    total_weight: Number(totalWeight.toFixed(2)),
    min_uas_needed: minUasNeeded,
    uas_status: uasStatus,
    warnings,
  };
}

export function summarizeCourses(
  courses: CourseRecord[],
  gradeScale: GradeScaleEntry[] = DEFAULT_GRADE_SCALE,
): CourseStatisticsResult {
  if (TEAM_BACKEND_HOOKS.summarizeCourses) {
    return TEAM_BACKEND_HOOKS.summarizeCourses(courses, gradeScale);
  }

  if (!courses.length) {
    return {
      has_data: false,
      total_courses: 0,
      total_sks: 0,
      passed_sks: 0,
      current_ipk: null,
      grade_distribution: [],
    };
  }

  let totalSks = 0;
  let passedSks = 0;
  let gradedSks = 0;
  let totalPoints = 0;

  const distMap = new Map<string, GradeDistributionItem>(
    gradeScale.map((g) => [g.huruf, { huruf: g.huruf, jumlah_mk: 0, total_sks: 0 }]),
  );

  for (const c of courses) {
    totalSks += c.sks;
    const statusLower = c.status.trim().toLowerCase();
    if (c.huruf_mutu && distMap.has(c.huruf_mutu)) {
      const entry = distMap.get(c.huruf_mutu)!;
      entry.jumlah_mk += 1;
      entry.total_sks += c.sks;
    }

    if (
      statusLower === "lulus" ||
      statusLower === "selesai" ||
      (c.huruf_mutu && c.huruf_mutu !== "E" && statusLower !== "rencana" && statusLower !== "sedang diambil")
    ) {
      passedSks += c.sks;
    }

    if (c.bobot_mutu !== null && c.sks > 0) {
      gradedSks += c.sks;
      totalPoints += c.bobot_mutu * c.sks;
    }
  }

  return {
    has_data: true,
    total_courses: courses.length,
    total_sks: totalSks,
    passed_sks: passedSks,
    current_ipk: gradedSks > 0 ? Number((totalPoints / gradedSks).toFixed(2)) : null,
    grade_distribution: Array.from(distMap.values()),
  };
}

export function planGraduation(
  courses: CourseRecord[],
  semesterPlans: SemesterPlanItem[],
  requiredSks = 144,
  gradeScale: GradeScaleEntry[] = DEFAULT_GRADE_SCALE,
): GraduationPlanResult {
  if (TEAM_BACKEND_HOOKS.planGraduation) {
    return TEAM_BACKEND_HOOKS.planGraduation(courses, semesterPlans, requiredSks, gradeScale);
  }

  const courseStats = summarizeCourses(courses, gradeScale);
  const hasCourses = courseStats.has_data;
  const hasPlans = semesterPlans.length > 0;

  if (!hasCourses && !hasPlans) {
    return {
      has_data: false,
      completed_sks: null,
      planned_sks: null,
      remaining_sks: null,
      projected_ipk: null,
      estimated_graduation_semester: null,
      timeline: [],
    };
  }

  const completedSks = hasCourses ? courseStats.passed_sks : 0;
  let basePoints = 0;
  let baseGradedSks = 0;
  for (const c of courses) {
    if (c.bobot_mutu !== null && c.sks > 0) {
      baseGradedSks += c.sks;
      basePoints += c.bobot_mutu * c.sks;
    }
  }

  let cumulativeSks = completedSks;
  let cumulativePoints = basePoints;
  let cumulativeGradedSks = baseGradedSks;
  const timeline: GraduationTimelinePoint[] = [];

  let plannedSks = 0;
  let estGradLabel: string | null =
    requiredSks > 0 && cumulativeSks >= requiredSks ? "Memenuhi Syarat SKS" : null;

  semesterPlans.forEach((plan, idx) => {
    const label = plan.semester.trim() || `Semester +${idx + 1}`;
    const sksSem = Math.max(0, plan.rencana_sks);
    const ips = Number.isFinite(plan.target_ips) ? plan.target_ips : null;

    plannedSks += sksSem;
    cumulativeSks += sksSem;

    if (ips !== null && sksSem > 0) {
      cumulativePoints += ips * sksSem;
      cumulativeGradedSks += sksSem;
    }

    const ipkProj =
      cumulativeGradedSks > 0 ? Number((cumulativePoints / cumulativeGradedSks).toFixed(2)) : null;

    timeline.push({
      label,
      sks_semester: sksSem,
      akumulasi_sks: cumulativeSks,
      ips: ips !== null ? Number(ips.toFixed(2)) : null,
      ipk_proyeksi: ipkProj,
    });

    if (estGradLabel === null && requiredSks > 0 && cumulativeSks >= requiredSks) {
      estGradLabel = label;
    }
  });

  const remainingSks = Math.max(0, requiredSks - cumulativeSks);
  if (estGradLabel === null && remainingSks > 0) {
    estGradLabel = `Kurang ${remainingSks} SKS`;
  }

  return {
    has_data: true,
    completed_sks: completedSks,
    planned_sks: plannedSks,
    remaining_sks: remainingSks,
    projected_ipk:
      cumulativeGradedSks > 0 ? Number((cumulativePoints / cumulativeGradedSks).toFixed(2)) : null,
    estimated_graduation_semester: estGradLabel,
    timeline,
  };
}

export function createInitialEmptyComponents(): GradeComponentInput[] {
  return [
    { id: "c-tugas", nama: "Tugas", bobot: 25, nilai: null },
    { id: "c-kuis", nama: "Kuis", bobot: 15, nilai: null },
    { id: "c-uts", nama: "UTS", bobot: 30, nilai: null },
    { id: "c-uas", nama: "Ujian", bobot: 30, nilai: null },
  ];
}

export function extractSemesterNumber(label: string): number | null {
  const match = label.match(/\d+/);
  return match ? Number(match[0]) : null;
}

export function formatYearValue(years: number): string {
  const rounded = Math.round(years * 10) / 10;
  return Number.isInteger(rounded) ? `${rounded}` : rounded.toFixed(1);
}

export function computeGraduationYearsEstimate(
  courses: CourseRecord[],
  semesterPlans: SemesterPlanItem[],
  grad: GraduationPlanResult,
  requiredSks: number,
  currentSemester: number | null,
): { primary: string; detail: string | null } {
  if (!grad.has_data) {
    return { primary: EMPTY_DISPLAY, detail: null };
  }

  const maxCourseSem = courses.reduce((max, c) => Math.max(max, c.semester), 0);
  const completedSks = grad.completed_sks ?? 0;

  if (requiredSks > 0 && completedSks >= requiredSks) {
    const baseSem = maxCourseSem > 0 ? maxCourseSem : currentSemester ?? 0;
    const primary = baseSem > 0 ? `${formatYearValue(baseSem / 2)} Tahun` : "0 Tahun";
    return {
      primary,
      detail: `Syarat ${requiredSks} SKS sudah terpenuhi`,
    };
  }

  const hitIdx = grad.timeline.findIndex(
    (point) => requiredSks > 0 && point.akumulasi_sks >= requiredSks,
  );
  if (hitIdx >= 0) {
    const hitPoint = grad.timeline[hitIdx];
    const semNum = extractSemesterNumber(hitPoint.label) ?? maxCourseSem + hitIdx + 1;
    const yearsStr = formatYearValue(semNum / 2);
    const remainingNote =
      currentSemester !== null && semNum >= currentSemester
        ? ` · Sisa ${formatYearValue((semNum - currentSemester) / 2)} tahun dari Sem ${currentSemester}`
        : "";
    return {
      primary: `${yearsStr} Tahun`,
      detail: `Tercapai pada ${hitPoint.label}${remainingNote}`,
    };
  }

  const remainingSks = grad.remaining_sks ?? 0;
  const avgPlanSks =
    semesterPlans.length > 0 && (grad.planned_sks ?? 0) > 0
      ? Math.max(12, Math.round((grad.planned_sks ?? 0) / semesterPlans.length))
      : 20;
  const lastPlanSem = grad.timeline.reduce((max, pt, idx) => {
    const num = extractSemesterNumber(pt.label);
    return Math.max(max, num ?? maxCourseSem + idx + 1);
  }, maxCourseSem || currentSemester || 0);
  const extraSemesters = Math.ceil(remainingSks / avgPlanSks);
  const estTotalSemesters = lastPlanSem + extraSemesters;
  const yearsStr = formatYearValue(estTotalSemesters / 2);
  const remainingNote =
    currentSemester !== null && estTotalSemesters >= currentSemester
      ? ` · Sisa ~${formatYearValue((estTotalSemesters - currentSemester) / 2)} tahun dari Sem ${currentSemester}`
      : "";

  return {
    primary: `~${yearsStr} Tahun`,
    detail: `Perkiraan (kurang ${remainingSks} SKS dari rencana saat ini${remainingNote})`,
  };
}

export function getOptionalSamplePreset(): {
  courses: CourseRecord[];
  semesterPlans: SemesterPlanItem[];
  components: GradeComponentInput[];
} {
  return {
    courses: [
      { id: "s1", kode: "IF101", nama: "Algoritma & Pemrograman", sks: 4, semester: 1, nilai_angka: 88, huruf_mutu: "A", bobot_mutu: 4.0, status: "Lulus" },
      { id: "s2", kode: "IF102", nama: "Matematika Diskrit", sks: 3, semester: 1, nilai_angka: 81.5, huruf_mutu: "A-", bobot_mutu: 3.7, status: "Lulus" },
      { id: "s3", kode: "IF201", nama: "Struktur Data", sks: 4, semester: 2, nilai_angka: 77, huruf_mutu: "B+", bobot_mutu: 3.3, status: "Lulus" },
      { id: "s4", kode: "IF204", nama: "Basis Data", sks: 3, semester: 3, nilai_angka: 86, huruf_mutu: "A", bobot_mutu: 4.0, status: "Lulus" },
      { id: "s5", kode: "IF302", nama: "Rekayasa Perangkat Lunak", sks: 3, semester: 4, nilai_angka: 74, huruf_mutu: "B", bobot_mutu: 3.0, status: "Lulus" },
    ],
    semesterPlans: [
      { id: "p1", semester: "Semester 5", rencana_sks: 21, target_ips: 3.6 },
      { id: "p2", semester: "Semester 6", rencana_sks: 22, target_ips: 3.65 },
      { id: "p3", semester: "Semester 7", rencana_sks: 20, target_ips: 3.7 },
      { id: "p4", semester: "Semester 8", rencana_sks: 12, target_ips: 3.85 },
    ],
    components: [
      { id: "c-tugas", nama: "Tugas", bobot: 25, nilai: 86 },
      { id: "c-kuis", nama: "Kuis", bobot: 15, nilai: 80 },
      { id: "c-uts", nama: "UTS", bobot: 30, nilai: 78 },
      { id: "c-uas", nama: "Ujian", bobot: 30, nilai: null },
    ],
  };
}
