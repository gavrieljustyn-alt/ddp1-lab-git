import React, { useMemo, useState } from "react";
import { BookOpen, Check, GraduationCap, Layers, Pencil, Plus, RotateCcw, Search, Trash2, X } from "lucide-react";
import type { Data, Layout } from "plotly.js";
import {
  EMPTY_DISPLAY,
  formatMetric,
  normalizeCourseRecord,
  summarizeCourses,
} from "../adapters/teamAdapter";
import { CourseRecord } from "../types/academic";
import { PlotlyChart } from "./PlotlyChart";

interface CoursesTabProps {
  courses: CourseRecord[];
  onCoursesChange: (next: CourseRecord[]) => void;
}

export function CoursesTab({ courses, onCoursesChange }: CoursesTabProps) {
  const [kode, setKode] = useState("");
  const [nama, setNama] = useState("");
  const [sks, setSks] = useState(3);
  const [semester, setSemester] = useState(1);
  const [nilaiStr, setNilaiStr] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editKode, setEditKode] = useState("");
  const [editNama, setEditNama] = useState("");
  const [editSks, setEditSks] = useState(3);
  const [editSemester, setEditSemester] = useState(1);
  const [editNilaiStr, setEditNilaiStr] = useState("");
  const [editError, setEditError] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState("");
  const [semesterFilter, setSemesterFilter] = useState("Semua");
  const [statusFilter, setStatusFilter] = useState("Semua");

  const semesterOptions = useMemo(
    () =>
      [
        "Semua",
        ...Array.from(new Set(courses.map((c) => String(c.semester)))).sort(
          (a, b) => Number(a) - Number(b),
        ),
      ],
    [courses],
  );
  const statusOptions = useMemo(
    () => ["Semua", ...Array.from(new Set(courses.map((c) => c.status)))],
    [courses],
  );

  const filtered = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return courses.filter((c) => {
      const matchesQuery =
        !q || c.nama.toLowerCase().includes(q) || c.kode.toLowerCase().includes(q);
      const matchesSem = semesterFilter === "Semua" || String(c.semester) === semesterFilter;
      const matchesStatus = statusFilter === "Semua" || c.status === statusFilter;
      return matchesQuery && matchesSem && matchesStatus;
    });
  }, [courses, searchQuery, semesterFilter, statusFilter]);

  const stats = useMemo(() => summarizeCourses(filtered), [filtered]);
  const hasAnyDistribution = stats.grade_distribution.some((d) => d.jumlah_mk > 0);

  const handleAddCourse = (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    const normalized = normalizeCourseRecord(
      {
        kode,
        nama,
        sks,
        semester,
        nilai_angka: nilaiStr.trim() ? nilaiStr.trim() : null,
      },
      courses.length,
    );
    if (!normalized) {
      setFormError("Nama mata kuliah wajib diisi dan SKS harus lebih dari 0.");
      return;
    }
    onCoursesChange([...courses, normalized]);
    setKode("");
    setNama("");
    setNilaiStr("");
  };

  const handleStartEdit = (course: CourseRecord) => {
    setEditError(null);
    setEditingId(course.id);
    setEditKode(course.kode === EMPTY_DISPLAY ? "" : course.kode);
    setEditNama(course.nama);
    setEditSks(course.sks);
    setEditSemester(course.semester);
    setEditNilaiStr(course.nilai_angka !== null ? String(course.nilai_angka) : "");
  };

  const handleCancelEdit = () => {
    setEditingId(null);
    setEditError(null);
  };

  const handleSaveEdit = (courseId: string) => {
    setEditError(null);
    const normalized = normalizeCourseRecord(
      {
        kode: editKode,
        nama: editNama,
        sks: editSks,
        semester: editSemester,
        nilai_angka: editNilaiStr.trim() ? editNilaiStr.trim() : null,
      },
      0,
    );
    if (!normalized) {
      setEditError("Nama mata kuliah wajib diisi dan SKS harus lebih dari 0.");
      return;
    }
    onCoursesChange(
      courses.map((c) => (c.id === courseId ? { ...normalized, id: courseId } : c)),
    );
    setEditingId(null);
  };

  const handleDeleteCourse = (id: string) => {
    if (editingId === id) setEditingId(null);
    onCoursesChange(courses.filter((c) => c.id !== id));
  };

  // 1 Grafik Plotly 2D Modern Glass: Distribusi Total SKS & Jumlah Mata Kuliah per Huruf Mutu
  const letters = stats.grade_distribution.map((d) => d.huruf);
  const maxVal = Math.max(
    1,
    ...stats.grade_distribution.map((d) => Math.max(d.total_sks, d.jumlah_mk)),
  );

  const sksBarTrace = {
    type: "bar",
    x: letters,
    y: stats.grade_distribution.map((d) => d.total_sks),
    name: "Total SKS",
    text: stats.grade_distribution.map((d) => (d.total_sks > 0 ? String(d.total_sks) : "")),
    textposition: "outside",
    textfont: { family: "JetBrains Mono, monospace", size: 11, color: "#1E3A8A" },
    cliponaxis: false,
    marker: {
      color: "rgba(59, 130, 246, 0.70)",
      line: { color: "rgba(125, 211, 252, 0.95)", width: 1.5 },
      cornerradius: 10,
    },
    hovertemplate: "Huruf %{x}<br>Total SKS: %{y}<extra></extra>",
  } as unknown as Data;

  const mkBarTrace = {
    type: "bar",
    x: letters,
    y: stats.grade_distribution.map((d) => d.jumlah_mk),
    name: "Jumlah Mata Kuliah",
    text: stats.grade_distribution.map((d) => (d.jumlah_mk > 0 ? String(d.jumlah_mk) : "")),
    textposition: "outside",
    textfont: { family: "JetBrains Mono, monospace", size: 11, color: "#4338CA" },
    cliponaxis: false,
    marker: {
      color: "rgba(129, 140, 248, 0.58)",
      line: { color: "rgba(199, 210, 254, 0.95)", width: 1.5 },
      cornerradius: 10,
    },
    hovertemplate: "Huruf %{x}<br>Jumlah Mata Kuliah: %{y}<extra></extra>",
  } as unknown as Data;

  const chartData: Data[] = [sksBarTrace, mkBarTrace];

  const chartLayout: Partial<Layout> = {
    title: {
      text: "Distribusi SKS & Jumlah Mata Kuliah per Huruf Mutu",
      font: { family: "Plus Jakarta Sans, sans-serif", size: 15, color: "#0F172A" },
      x: 0.01,
      y: 0.96,
      yanchor: "top",
    },
    barmode: "group",
    bargap: 0.28,
    bargroupgap: 0.14,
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
      title: { text: "Huruf Mutu", standoff: 10 },
      gridcolor: "rgba(148, 163, 184, 0.16)",
      linecolor: "rgba(203, 213, 225, 0.7)",
    },
    yaxis: {
      title: { text: "Jumlah" },
      range: [0, Math.ceil(maxVal * 1.24) + 1],
      gridcolor: "rgba(148, 163, 184, 0.2)",
      linecolor: "rgba(203, 213, 225, 0.7)",
    },
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="font-display text-xl font-bold text-[#0F172A] md:text-2xl">
            Data &amp; Distribusi Mata Kuliah
          </h2>
          <p className="mt-1 text-sm text-[#64748B]">
            Tambah, edit, cari, dan saring daftar mata kuliah beserta SKS, nilai angka, dan huruf mutunya.
          </p>
        </div>

        <button
          type="button"
          disabled={courses.length === 0}
          onClick={() => {
            setEditingId(null);
            setSearchQuery("");
            setSemesterFilter("Semua");
            setStatusFilter("Semua");
            onCoursesChange([]);
          }}
          className={`btn-micro inline-flex items-center gap-1.5 rounded-full border px-4 py-2 text-xs font-semibold transition-colors whitespace-nowrap ${
            courses.length > 0
              ? "border-red-200 bg-white/85 text-red-600 hover:bg-red-50 cursor-pointer"
              : "border-slate-200 bg-white/50 text-slate-400 cursor-not-allowed"
          }`}
        >
          <RotateCcw className="h-3.5 w-3.5" />
          Hapus Data
        </button>
      </div>

      {/* 3 Kartu KPI Inti Data Mata Kuliah */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="glass-card rounded-2xl border-[#3B82F6]/40 bg-gradient-to-br from-[#EFF6FF]/95 via-white/95 to-[#E0F2FE]/85 p-4.5 shadow-[0_12px_30px_rgba(59,130,246,0.12)]">
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#3B82F6] to-[#1D4ED8] text-white shadow-sm">
              <BookOpen className="h-3.5 w-3.5" />
            </div>
            <div className="font-display text-xs font-bold text-[#1E3A8A]">Total Mata Kuliah</div>
          </div>
          <div className="mt-3 rounded-xl border border-[#3B82F6]/20 bg-white/90 px-3 py-2 shadow-sm">
            <div className="tabular-nums text-2xl font-extrabold tracking-tight text-[#0F172A] md:text-[1.7rem]">
              {stats.has_data ? stats.total_courses : EMPTY_DISPLAY}
            </div>
          </div>
        </div>

        <div className="glass-card rounded-2xl border-[#3B82F6]/40 bg-gradient-to-br from-[#EFF6FF]/95 via-white/95 to-[#E0F2FE]/85 p-4.5 shadow-[0_12px_30px_rgba(59,130,246,0.12)]">
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#3B82F6] to-[#1D4ED8] text-white shadow-sm">
              <Layers className="h-3.5 w-3.5" />
            </div>
            <div className="font-display text-xs font-bold text-[#1E3A8A]">Total SKS</div>
          </div>
          <div className="mt-3 rounded-xl border border-[#3B82F6]/20 bg-white/90 px-3 py-2 shadow-sm">
            <div className="tabular-nums text-2xl font-extrabold tracking-tight text-[#0F172A] md:text-[1.7rem]">
              {stats.has_data ? stats.total_sks : EMPTY_DISPLAY}
            </div>
          </div>
        </div>

        <div className="glass-card rounded-2xl border-[#3B82F6]/40 bg-gradient-to-br from-[#EFF6FF]/95 via-white/95 to-[#E0F2FE]/85 p-4.5 shadow-[0_12px_30px_rgba(59,130,246,0.12)]">
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-[#3B82F6] to-[#1D4ED8] text-white shadow-sm">
              <GraduationCap className="h-3.5 w-3.5" />
            </div>
            <div className="font-display text-xs font-bold text-[#1E3A8A]">IPK Terhitung</div>
          </div>
          <div className="mt-3 rounded-xl border border-[#3B82F6]/20 bg-white/90 px-3 py-2 shadow-sm">
            <div className="tabular-nums text-2xl font-extrabold tracking-tight text-[#1D4ED8] md:text-[1.7rem]">
              {stats.current_ipk !== null ? formatMetric(stats.current_ipk) : EMPTY_DISPLAY}
            </div>
          </div>
        </div>
      </div>

      {/* Form Tambah Mata Kuliah */}
      <form onSubmit={handleAddCourse} className="glass-card rounded-2xl p-5">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-12 sm:items-end">
          <div className="sm:col-span-2">
            <label htmlFor="mk-kode" className="block text-xs font-medium text-[#0F172A]">
              Kode MK
            </label>
            <input
              id="mk-kode"
              type="text"
              value={kode}
              onChange={(e) => setKode(e.target.value)}
              placeholder="IF101"
              className="mt-1 w-full rounded-xl border border-slate-200 bg-white/85 px-3 py-2 text-sm text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
            />
          </div>

          <div className="sm:col-span-4">
            <label htmlFor="mk-nama" className="block text-xs font-medium text-[#0F172A]">
              Nama Mata Kuliah
            </label>
            <input
              id="mk-nama"
              type="text"
              value={nama}
              onChange={(e) => setNama(e.target.value)}
              placeholder="Struktur Data"
              className="mt-1 w-full rounded-xl border border-slate-200 bg-white/85 px-3 py-2 text-sm text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
            />
          </div>

          <div className="sm:col-span-1">
            <label htmlFor="mk-sks" className="block text-xs font-medium text-[#0F172A]">
              SKS
            </label>
            <input
              id="mk-sks"
              type="number"
              min={1}
              max={12}
              value={sks}
              onChange={(e) => setSks(Number(e.target.value) || 1)}
              className="mt-1 w-full rounded-xl border border-slate-200 bg-white/85 px-2.5 py-2 text-sm tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
            />
          </div>

          <div className="sm:col-span-1">
            <label htmlFor="mk-sem" className="block text-xs font-medium text-[#0F172A]">
              Sem
            </label>
            <input
              id="mk-sem"
              type="number"
              min={1}
              max={14}
              value={semester}
              onChange={(e) => setSemester(Number(e.target.value) || 1)}
              className="mt-1 w-full rounded-xl border border-slate-200 bg-white/85 px-2.5 py-2 text-sm tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
            />
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="mk-nilai" className="block text-xs font-medium text-[#0F172A]">
              Nilai (0–100)
            </label>
            <input
              id="mk-nilai"
              type="text"
              inputMode="decimal"
              value={nilaiStr}
              onChange={(e) => setNilaiStr(e.target.value.replace(",", "."))}
              placeholder="Kosong = Rencana"
              className="mt-1 w-full rounded-xl border border-slate-200 bg-white/85 px-3 py-2 text-sm tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
            />
          </div>

          <div className="sm:col-span-2">
            <button
              type="submit"
              className="btn-micro flex w-full items-center justify-center gap-1.5 rounded-full bg-gradient-to-r from-[#3B82F6] to-[#4F86F7] px-4 py-2.5 text-xs font-semibold text-white shadow-[0_6px_16px_rgba(59,130,246,0.24)] hover:brightness-105 active:scale-[0.96] transition-all cursor-pointer whitespace-nowrap"
            >
              <Plus className="h-3.5 w-3.5" />
              Tambah MK
            </button>
          </div>
        </div>
        {formError && <p className="mt-2.5 text-xs font-medium text-red-600">{formError}</p>}
      </form>

      {/* Filter & Tabel dengan Edit Inline */}
      <div className="glass-card rounded-2xl p-5 shadow-[0_20px_48px_rgba(15,23,42,0.08)]">
        <div className="mb-4 grid grid-cols-1 gap-3 md:grid-cols-12">
          <div className="relative md:col-span-6">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Cari kode atau nama mata kuliah..."
              className="w-full rounded-xl border border-slate-200 bg-white/85 pl-9 pr-3 py-2 text-sm text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
            />
          </div>
          <div className="md:col-span-3">
            <select
              value={semesterFilter}
              onChange={(e) => setSemesterFilter(e.target.value)}
              aria-label="Filter semester"
              className="w-full rounded-xl border border-slate-200 bg-white/85 px-3 py-2 text-sm text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
            >
              {semesterOptions.map((opt) => (
                <option key={opt} value={opt}>
                  {opt === "Semua" ? "Semua Semester" : `Semester ${opt}`}
                </option>
              ))}
            </select>
          </div>
          <div className="md:col-span-3">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              aria-label="Filter status"
              className="w-full rounded-xl border border-slate-200 bg-white/85 px-3 py-2 text-sm text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
            >
              {statusOptions.map((opt) => (
                <option key={opt} value={opt}>
                  {opt === "Semua" ? "Semua Status" : opt}
                </option>
              ))}
            </select>
          </div>
        </div>

        {editError && (
          <p className="mb-3 rounded-xl border border-red-200 bg-red-50/85 px-3 py-2 text-xs font-medium text-red-700">
            {editError}
          </p>
        )}

        {filtered.length > 0 ? (
          <div className="overflow-x-auto rounded-xl border border-slate-200/80 bg-white/60 shadow-[inset_0_1px_0_rgba(255,255,255,0.9)]">
            <table className="w-full border-collapse text-left text-sm">
              <thead className="bg-gradient-to-b from-slate-50/90 to-slate-100/70">
                <tr className="border-b border-slate-200 text-xs font-semibold text-[#64748B]">
                  <th className="py-3 pl-4 pr-3">Kode</th>
                  <th className="py-3 px-3">Mata Kuliah</th>
                  <th className="py-3 px-3 text-right">Sem</th>
                  <th className="py-3 px-3 text-right">SKS</th>
                  <th className="py-3 px-3 text-right">Nilai</th>
                  <th className="py-3 px-3 text-center">Huruf</th>
                  <th className="py-3 px-3">Status</th>
                  <th className="py-3 pl-3 pr-4 text-right">Aksi</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200/70">
                {filtered.map((course) => {
                  const isEditing = editingId === course.id;
                  if (isEditing) {
                    return (
                      <tr key={course.id} className="bg-sky-50/60">
                        <td className="py-2 pl-4 pr-2">
                          <input
                            type="text"
                            value={editKode}
                            onChange={(e) => setEditKode(e.target.value)}
                            aria-label="Edit kode mata kuliah"
                            placeholder="IF101"
                            className="w-20 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                          />
                        </td>
                        <td className="py-2 px-2">
                          <input
                            type="text"
                            value={editNama}
                            onChange={(e) => setEditNama(e.target.value)}
                            aria-label="Edit nama mata kuliah"
                            className="w-full min-w-[160px] rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                          />
                        </td>
                        <td className="py-2 px-2 text-right">
                          <input
                            type="number"
                            min={1}
                            max={14}
                            value={editSemester}
                            onChange={(e) => setEditSemester(Number(e.target.value) || 1)}
                            aria-label="Edit semester"
                            className="w-14 rounded-lg border border-slate-300 bg-white px-2 py-1 text-right text-xs tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                          />
                        </td>
                        <td className="py-2 px-2 text-right">
                          <input
                            type="number"
                            min={1}
                            max={12}
                            value={editSks}
                            onChange={(e) => setEditSks(Number(e.target.value) || 1)}
                            aria-label="Edit SKS"
                            className="w-14 rounded-lg border border-slate-300 bg-white px-2 py-1 text-right text-xs tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                          />
                        </td>
                        <td className="py-2 px-2 text-right">
                          <input
                            type="text"
                            inputMode="decimal"
                            value={editNilaiStr}
                            onChange={(e) => setEditNilaiStr(e.target.value.replace(",", "."))}
                            aria-label="Edit nilai"
                            placeholder="—"
                            className="w-20 rounded-lg border border-slate-300 bg-white px-2 py-1 text-right text-xs tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
                          />
                        </td>
                        <td className="py-2 px-3 text-center text-xs text-[#64748B]">Otomatis</td>
                        <td className="py-2 px-3 text-xs text-[#64748B]">Otomatis</td>
                        <td className="py-2 pl-2 pr-4 text-right">
                          <div className="inline-flex items-center gap-1.5">
                            <button
                              type="button"
                              onClick={() => handleSaveEdit(course.id)}
                              aria-label="Simpan perubahan"
                              className="inline-flex h-7 w-7 items-center justify-center rounded-lg bg-[#3B82F6] text-white hover:bg-[#2563EB] transition-colors cursor-pointer"
                            >
                              <Check className="h-3.5 w-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={handleCancelEdit}
                              aria-label="Batal edit"
                              className="inline-flex h-7 w-7 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-500 hover:text-[#0F172A] transition-colors cursor-pointer"
                            >
                              <X className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  }

                  return (
                    <tr key={course.id} className="hover:bg-white/90 transition-colors">
                      <td className="py-2.5 pl-4 pr-3 tabular-nums text-xs font-medium text-[#64748B]">
                        {course.kode}
                      </td>
                      <td className="py-2.5 px-3 font-medium text-[#0F172A]">{course.nama}</td>
                      <td className="py-2.5 px-3 text-right tabular-nums text-[#64748B]">
                        {course.semester}
                      </td>
                      <td className="py-2.5 px-3 text-right tabular-nums text-[#0F172A]">
                        {course.sks}
                      </td>
                      <td className="py-2.5 px-3 text-right tabular-nums text-[#0F172A]">
                        {course.nilai_angka !== null ? formatMetric(course.nilai_angka) : EMPTY_DISPLAY}
                      </td>
                      <td className="py-2.5 px-3 text-center tabular-nums font-semibold text-[#3B82F6]">
                        {course.huruf_mutu ?? EMPTY_DISPLAY}
                      </td>
                      <td className="py-2.5 px-3 text-xs text-[#64748B]">{course.status}</td>
                      <td className="py-2.5 pl-3 pr-4 text-right">
                        <div className="inline-flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => handleStartEdit(course)}
                            aria-label={`Edit ${course.nama}`}
                            className="text-slate-400 hover:text-[#3B82F6] transition-colors cursor-pointer"
                          >
                            <Pencil className="h-4 w-4" />
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteCourse(course.id)}
                            aria-label={`Hapus ${course.nama}`}
                            className="text-slate-400 hover:text-red-600 transition-colors cursor-pointer"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="rounded-xl border border-dashed border-slate-300/80 bg-white/45 py-10 text-center">
            <h4 className="font-display text-sm font-bold text-[#0F172A]">
              Daftar Mata Kuliah Kosong
            </h4>
            <p className="mt-1 text-xs text-[#64748B]">
              Belum ada mata kuliah tersimpan atau sesuai filter. Tambahkan lewat form di atas atau unggah Excel/Docs di tab Kelola Data &amp; Target.
            </p>
          </div>
        )}
      </div>

      {/* 1 Grafik Plotly 2D Modern Glass */}
      <div className="glass-card rounded-2xl p-5 shadow-[0_22px_52px_rgba(59,130,246,0.09)]">
        {hasAnyDistribution ? (
          <PlotlyChart data={chartData} layout={chartLayout} />
        ) : (
          <div className="flex min-h-[300px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-300/80 bg-white/45 px-6 text-center">
            <h4 className="font-display text-base font-bold text-[#0F172A]">
              Grafik Sebaran SKS &amp; Huruf Mutu
            </h4>
            <p className="mt-1.5 max-w-md text-sm text-[#64748B]">
              Grafik distribusi SKS dan jumlah mata kuliah per huruf mutu akan tampil otomatis setelah minimal satu mata kuliah bernilai ditambahkan.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
