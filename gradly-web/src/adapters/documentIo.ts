import {
  BorderStyle,
  Document as DocxDocument,
  HeadingLevel,
  Packer,
  Paragraph,
  ShadingType,
  Table,
  TableCell,
  TableRow,
  TextRun,
  WidthType,
} from "docx";
import JSZip from "jszip";
import * as XLSX from "xlsx";
import {
  CourseRecord,
  GradeScaleEntry,
  SemesterPlanItem,
} from "../types/academic";
import {
  DEFAULT_GRADE_SCALE,
  EMPTY_DISPLAY,
  formatMetric,
  normalizeCourseRecord,
  planGraduation,
  summarizeCourses,
} from "./teamAdapter";

function normalizeWorksheetRows(
  rows: Record<string, unknown>[],
  gradeScale: GradeScaleEntry[],
): CourseRecord[] {
  const results: CourseRecord[] = [];
  rows.forEach((row, idx) => {
    const normalized = normalizeCourseRecord(row, idx, gradeScale);
    if (normalized) results.push(normalized);
  });
  return results;
}

function getElementsLocal(parent: globalThis.Document | Element, localName: string): Element[] {
  return Array.from(parent.getElementsByTagNameNS("*", localName));
}

function extractParagraphText(el: Element): string {
  const textNodes = getElementsLocal(el, "t");
  return textNodes.map((n) => n.textContent ?? "").join("").trim();
}

async function parseDocxCourses(
  buffer: ArrayBuffer,
  gradeScale: GradeScaleEntry[],
): Promise<CourseRecord[]> {
  const zip = await JSZip.loadAsync(buffer);
  const docFile = zip.file("word/document.xml");
  if (!docFile) {
    throw new Error("Struktur berkas .docx tidak valid.");
  }
  const xmlText = await docFile.async("string");
  const parser = new DOMParser();
  const xmlDoc = parser.parseFromString(xmlText, "application/xml");

  const tables = getElementsLocal(xmlDoc, "tbl");
  for (const tbl of tables) {
    const rowEls = getElementsLocal(tbl, "tr");
    if (rowEls.length < 2) continue;

    const matrix = rowEls.map((tr) =>
      getElementsLocal(tr, "tc").map((tc) => extractParagraphText(tc)),
    );
    const headers = matrix[0].map((h) => h.trim());
    const rowObjects: Record<string, unknown>[] = [];
    for (let i = 1; i < matrix.length; i++) {
      const cells = matrix[i];
      const obj: Record<string, unknown> = {};
      headers.forEach((h, colIdx) => {
        if (h) obj[h] = cells[colIdx] ?? "";
      });
      rowObjects.push(obj);
    }

    const parsed = normalizeWorksheetRows(rowObjects, gradeScale);
    if (parsed.length > 0) return parsed;
  }

  // Fallback: baris teks berpemisah koma, titik-koma, tab, atau pipa di paragraf Word
  const paragraphs = getElementsLocal(xmlDoc, "p")
    .map((p) => extractParagraphText(p))
    .filter(Boolean);
  if (paragraphs.length >= 2) {
    for (const sep of ["\t", "|", ";", ","]) {
      const candidateLines = paragraphs.filter((line) => line.includes(sep));
      if (candidateLines.length >= 2) {
        const headers = candidateLines[0].split(sep).map((h) => h.trim());
        const rowObjects: Record<string, unknown>[] = [];
        for (let i = 1; i < candidateLines.length; i++) {
          const cols = candidateLines[i].split(sep).map((c) => c.trim());
          const obj: Record<string, unknown> = {};
          headers.forEach((h, idx) => {
            if (h) obj[h] = cols[idx] ?? "";
          });
          rowObjects.push(obj);
        }
        const parsed = normalizeWorksheetRows(rowObjects, gradeScale);
        if (parsed.length > 0) return parsed;
      }
    }
  }

  return [];
}

export async function parseCourseDocumentFile(
  file: File,
  gradeScale: GradeScaleEntry[] = DEFAULT_GRADE_SCALE,
): Promise<CourseRecord[]> {
  const lower = file.name.toLowerCase();
  const buffer = await file.arrayBuffer();

  if (lower.endsWith(".xlsx") || lower.endsWith(".xls") || lower.endsWith(".xlsm")) {
    const workbook = XLSX.read(buffer, { type: "array" });
    const preferredOrder = [
      ...workbook.SheetNames.filter((n) => n.toLowerCase().includes("mata kuliah")),
      ...workbook.SheetNames.filter((n) => !n.toLowerCase().includes("mata kuliah")),
    ];

    for (const sheetName of preferredOrder) {
      const sheet = workbook.Sheets[sheetName];
      if (!sheet) continue;
      const rows = XLSX.utils.sheet_to_json<Record<string, unknown>>(sheet, { defval: "" });
      const parsed = normalizeWorksheetRows(rows, gradeScale);
      if (parsed.length > 0) return parsed;
    }
    return [];
  }

  if (lower.endsWith(".docx")) {
    return parseDocxCourses(buffer, gradeScale);
  }

  throw new Error("Format berkas tidak didukung. Gunakan Excel (.xlsx/.xls) atau Docs (.docx).");
}

export function exportCoursesToExcel(
  courses: CourseRecord[],
  semesterPlans: SemesterPlanItem[],
  requiredSks: number,
  targetIpk: number,
): void {
  const stats = summarizeCourses(courses);
  const plan = planGraduation(courses, semesterPlans, requiredSks);
  const wb = XLSX.utils.book_new();

  const courseRows =
    courses.length > 0
      ? courses.map((c) => ({
          Kode: c.kode,
          "Nama Mata Kuliah": c.nama,
          SKS: c.sks,
          Semester: c.semester,
          "Nilai Angka": c.nilai_angka ?? EMPTY_DISPLAY,
          "Huruf Mutu": c.huruf_mutu ?? EMPTY_DISPLAY,
          "Bobot Mutu": c.bobot_mutu ?? EMPTY_DISPLAY,
          Status: c.status,
        }))
      : [
          {
            Kode: "",
            "Nama Mata Kuliah": "",
            SKS: "",
            Semester: "",
            "Nilai Angka": "",
            "Huruf Mutu": "",
            "Bobot Mutu": "",
            Status: "",
          },
        ];

  const courseSheet = XLSX.utils.json_to_sheet(courseRows);
  courseSheet["!cols"] = [
    { wch: 12 },
    { wch: 34 },
    { wch: 8 },
    { wch: 10 },
    { wch: 13 },
    { wch: 12 },
    { wch: 12 },
    { wch: 14 },
  ];
  XLSX.utils.book_append_sheet(wb, courseSheet, "Mata Kuliah");

  const planRows =
    semesterPlans.length > 0
      ? semesterPlans.map((p) => ({
          Semester: p.semester,
          "Rencana SKS": p.rencana_sks,
          "Target IPS": p.target_ips,
        }))
      : [{ Semester: "", "Rencana SKS": "", "Target IPS": "" }];
  const planSheet = XLSX.utils.json_to_sheet(planRows);
  planSheet["!cols"] = [{ wch: 18 }, { wch: 14 }, { wch: 14 }];
  XLSX.utils.book_append_sheet(wb, planSheet, "Rencana Semester");

  const summaryRows = [
    { Parameter: "Target SKS Kelulusan", Nilai: requiredSks },
    { Parameter: "Target IPK Kelulusan", Nilai: targetIpk.toFixed(2) },
    {
      Parameter: "Total Mata Kuliah",
      Nilai: stats.has_data ? stats.total_courses : EMPTY_DISPLAY,
    },
    {
      Parameter: "Total SKS Lulus",
      Nilai: stats.has_data ? stats.passed_sks : EMPTY_DISPLAY,
    },
    {
      Parameter: "IPK Saat Ini",
      Nilai: stats.has_data ? formatMetric(stats.current_ipk) : EMPTY_DISPLAY,
    },
    {
      Parameter: "Sisa SKS Wajib",
      Nilai: plan.has_data ? formatMetric(plan.remaining_sks, 0, " SKS") : EMPTY_DISPLAY,
    },
    {
      Parameter: "Estimasi Kelulusan",
      Nilai: plan.estimated_graduation_semester ?? EMPTY_DISPLAY,
    },
  ];
  const summarySheet = XLSX.utils.json_to_sheet(summaryRows);
  summarySheet["!cols"] = [{ wch: 26 }, { wch: 22 }];
  XLSX.utils.book_append_sheet(wb, summarySheet, "Ringkasan");

  XLSX.writeFile(wb, "gradly_akademik.xlsx");
}

export function exportExcelTemplate(): void {
  const wb = XLSX.utils.book_new();
  const sampleRows = [
    {
      Kode: "IF101",
      "Nama Mata Kuliah": "Algoritma & Pemrograman",
      SKS: 4,
      Semester: 1,
      "Nilai Angka": 88.0,
      Status: "Lulus",
    },
    {
      Kode: "IF201",
      "Nama Mata Kuliah": "Struktur Data",
      SKS: 3,
      Semester: 2,
      "Nilai Angka": 77.5,
      Status: "Lulus",
    },
  ];
  const sheet = XLSX.utils.json_to_sheet(sampleRows);
  sheet["!cols"] = [
    { wch: 12 },
    { wch: 32 },
    { wch: 8 },
    { wch: 10 },
    { wch: 14 },
    { wch: 12 },
  ];
  XLSX.utils.book_append_sheet(wb, sheet, "Mata Kuliah");
  XLSX.writeFile(wb, "template_mata_kuliah_gradly.xlsx");
}

function makeDocCell(text: string, isHeader = false): TableCell {
  return new TableCell({
    shading: isHeader
      ? { type: ShadingType.CLEAR, color: "auto", fill: "EFF6FF" }
      : undefined,
    borders: {
      top: { style: BorderStyle.SINGLE, size: 4, color: "CBD5E1" },
      bottom: { style: BorderStyle.SINGLE, size: 4, color: "CBD5E1" },
      left: { style: BorderStyle.SINGLE, size: 4, color: "CBD5E1" },
      right: { style: BorderStyle.SINGLE, size: 4, color: "CBD5E1" },
    },
    children: [
      new Paragraph({
        spacing: { before: 70, after: 70 },
        children: [
          new TextRun({
            text,
            bold: isHeader,
            size: 19,
            color: isHeader ? "0F172A" : "1E293B",
          }),
        ],
      }),
    ],
  });
}

export async function exportCoursesToDocx(
  courses: CourseRecord[],
  semesterPlans: SemesterPlanItem[],
  requiredSks: number,
  targetIpk: number,
): Promise<void> {
  const stats = summarizeCourses(courses);
  const plan = planGraduation(courses, semesterPlans, requiredSks);

  const courseHeaders = [
    "Kode",
    "Nama Mata Kuliah",
    "SKS",
    "Semester",
    "Nilai Angka",
    "Huruf Mutu",
    "Bobot Mutu",
    "Status",
  ];

  const courseTableRows: TableRow[] = [
    new TableRow({
      tableHeader: true,
      children: courseHeaders.map((h) => makeDocCell(h, true)),
    }),
    ...(courses.length > 0
      ? courses.map(
          (c) =>
            new TableRow({
              children: [
                makeDocCell(c.kode),
                makeDocCell(c.nama),
                makeDocCell(String(c.sks)),
                makeDocCell(String(c.semester)),
                makeDocCell(formatMetric(c.nilai_angka)),
                makeDocCell(c.huruf_mutu ?? EMPTY_DISPLAY),
                makeDocCell(formatMetric(c.bobot_mutu)),
                makeDocCell(c.status),
              ],
            }),
        )
      : [
          new TableRow({
            children: courseHeaders.map(() => makeDocCell(EMPTY_DISPLAY)),
          }),
        ]),
  ];

  const children: Array<Paragraph | Table> = [
    new Paragraph({
      heading: HeadingLevel.HEADING_1,
      spacing: { after: 140 },
      children: [
        new TextRun({
          text: "Gradly — Laporan Akademik & Data Mata Kuliah",
          bold: true,
          color: "0F172A",
          size: 30,
        }),
      ],
    }),
    new Paragraph({
      spacing: { after: 80 },
      children: [
        new TextRun({
          text: `Target SKS Kelulusan: ${requiredSks} SKS   |   Target IPK: ${targetIpk.toFixed(2)}`,
          size: 21,
          color: "475569",
        }),
      ],
    }),
    new Paragraph({
      spacing: { after: 200 },
      children: [
        new TextRun({
          text: `IPK Saat Ini: ${stats.has_data ? formatMetric(stats.current_ipk) : EMPTY_DISPLAY}   |   Sisa SKS Wajib: ${plan.has_data ? formatMetric(plan.remaining_sks, 0, " SKS") : EMPTY_DISPLAY}   |   Estimasi Lulus: ${plan.estimated_graduation_semester ?? EMPTY_DISPLAY}`,
          size: 21,
          color: "0F172A",
        }),
      ],
    }),
    new Paragraph({
      heading: HeadingLevel.HEADING_2,
      spacing: { before: 120, after: 120 },
      children: [
        new TextRun({
          text: "Daftar Mata Kuliah",
          bold: true,
          size: 24,
          color: "0F172A",
        }),
      ],
    }),
    new Table({
      width: { size: 100, type: WidthType.PERCENTAGE },
      rows: courseTableRows,
    }),
  ];

  if (semesterPlans.length > 0) {
    const planTableRows: TableRow[] = [
      new TableRow({
        tableHeader: true,
        children: ["Semester", "Rencana SKS", "Target IPS"].map((h) => makeDocCell(h, true)),
      }),
      ...semesterPlans.map(
        (p) =>
          new TableRow({
            children: [
              makeDocCell(p.semester),
              makeDocCell(String(p.rencana_sks)),
              makeDocCell(p.target_ips.toFixed(2)),
            ],
          }),
      ),
    ];

    children.push(
      new Paragraph({
        heading: HeadingLevel.HEADING_2,
        spacing: { before: 260, after: 120 },
        children: [
          new TextRun({
            text: "Rencana SKS per Semester",
            bold: true,
            size: 24,
            color: "0F172A",
          }),
        ],
      }),
      new Table({
        width: { size: 100, type: WidthType.PERCENTAGE },
        rows: planTableRows,
      }),
    );
  }

  const doc = new DocxDocument({
    sections: [{ children }],
  });

  const blob = await Packer.toBlob(doc);
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "gradly_akademik.docx";
  link.click();
  URL.revokeObjectURL(url);
}
