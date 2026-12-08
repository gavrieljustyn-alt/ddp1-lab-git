export type WorkspaceTabId = "dashboard" | "prediction" | "planner" | "courses" | "manage";

export interface GradeScaleEntry {
  huruf: string;
  min_nilai: number;
  bobot: number;
}

export interface GradeComponentInput {
  id: string;
  nama: string;
  bobot: number;
  nilai: number | null;
}

export interface PredictionCardItem {
  id: string;
  selectedCourseId: string;
  customCourseName: string;
  sks: number;
  semester: number;
  targetGrade: string;
  components: GradeComponentInput[];
  saved: boolean;
}

export interface GradePredictionResult {
  has_data: boolean;
  final_score: number | null;
  letter_grade: string | null;
  grade_point: number | null;
  total_weight: number;
  min_uas_needed: number | null;
  uas_status: "empty" | "already_met" | "achievable" | "unreachable" | "unavailable";
  warnings: string[];
}

export interface CourseRecord {
  id: string;
  kode: string;
  nama: string;
  sks: number;
  semester: number;
  nilai_angka: number | null;
  huruf_mutu: string | null;
  bobot_mutu: number | null;
  status: string;
}

export interface GradeDistributionItem {
  huruf: string;
  jumlah_mk: number;
  total_sks: number;
}

export interface CourseStatisticsResult {
  has_data: boolean;
  total_courses: number;
  total_sks: number;
  passed_sks: number;
  current_ipk: number | null;
  grade_distribution: GradeDistributionItem[];
}

export interface SemesterPlanItem {
  id: string;
  semester: string;
  rencana_sks: number;
  target_ips: number;
}

export interface GraduationTimelinePoint {
  label: string;
  sks_semester: number;
  akumulasi_sks: number;
  ips: number | null;
  ipk_proyeksi: number | null;
}

export interface GraduationPlanResult {
  has_data: boolean;
  completed_sks: number | null;
  planned_sks: number | null;
  remaining_sks: number | null;
  projected_ipk: number | null;
  estimated_graduation_semester: string | null;
  timeline: GraduationTimelinePoint[];
}
