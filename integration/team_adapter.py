"""
Lapisan Adapter Integrasi Tim (Team Integration Adapter).

TUJUAN:
1. Memisahkan antarmuka Streamlit + Plotly dari logika perhitungan inti milik tim.
2. Menyediakan satu titik penyesuaian bila nama fungsi, parameter, atau struktur
   field/dictionary anggota tim berbeda.
3. Menjamin penanganan aman terhadap data kosong ("—") dan tipe data tidak valid.

CARA MENYAMBUNGKAN KODE TIM:
- Impor modul backend tim Anda di bagian `TEAM_BACKEND_HOOKS` di bawah ini.
- Sesuaikan `COURSE_FIELD_ALIASES` bila nama key/kolom Excel/Docs tim berbeda.
- Arahkan metode adapter (`predict_final_score`, `summarize_courses`, `plan_graduation`)
  ke fungsi tim tanpa mengubah file di folder `ui/`.
"""

from __future__ import annotations

import io
import xml.etree.ElementTree as ET
import zipfile
from typing import Any, Callable, Dict, List, Optional

import pandas as pd

from . import reference_engine as ref

from models.matkul import MataKuliah, Komponen
from services.grading import (
    total_bobot,
    nilai_sementara,
    hitung_nilai_akhir,
    nilai_minimal,
    hitung_ipk,
)
from services.planner import (
    ringkasan_kelulusan,
    target_ips_dibutuhkan,
)
from services.skala import (
    SKALA_UI,
    nilai_ke_huruf,
    huruf_ke_bobot,
    batas_bawah,
)

EMPTY_DISPLAY = "—"

# ---------------------------------------------------------------------------
# TITIK PENYESUAIAN 1: Pemetaan Fungsi Backend Anggota Tim
# ---------------------------------------------------------------------------
# Contoh ketika modul tim sudah tersedia:
#   from backend.grade_predictor import hitung_nilai_akhir, hitung_min_uas
#   from backend.graduation_planner import simulasi_kelulusan
#   TEAM_BACKEND_HOOKS["predict_final_score"] = fungsi_pembungkus_tim
TEAM_BACKEND_HOOKS: Dict[str, Optional[Callable[..., Dict[str, Any]]]] = {
    "predict_final_score": None,
    "summarize_courses": None,
    "plan_graduation": None,
}

# ---------------------------------------------------------------------------
# TITIK PENYESUAIAN 2: Pemetaan Alias Field Data Mata Kuliah
# ---------------------------------------------------------------------------
COURSE_FIELD_ALIASES: Dict[str, List[str]] = {
    "kode": ["kode", "kode_mk", "kode mk", "code", "course_code", "id"],
    "nama": ["nama", "nama mata kuliah", "nama_mk", "mata_kuliah", "mata kuliah", "name", "course_name", "title"],
    "sks": ["sks", "credits", "credit", "bobot_sks", "bobot sks"],
    "semester": ["semester", "sem", "term"],
    "nilai_angka": ["nilai_angka", "nilai angka", "nilai", "score", "final_score", "angka"],
    "huruf_mutu": ["huruf_mutu", "huruf mutu", "grade", "nilai_huruf", "letter_grade", "huruf", "indeks"],
    "bobot_mutu": ["bobot_mutu", "bobot mutu", "bobot", "grade_point", "mutu", "ip"],
    "status": ["status", "keterangan", "state"],
}


def safe_float(value: Any, default: Optional[float] = None) -> Optional[float]:
    if value is None or value == "" or str(value).strip() in {EMPTY_DISPLAY, "nan", "NaN", "None"}:
        return default
    try:
        num = float(value)
        if pd.isna(num):
            return default
        return num
    except (TypeError, ValueError):
        return default


def safe_int(value: Any, default: Optional[int] = None) -> Optional[int]:
    num = safe_float(value, None)
    if num is None:
        return default
    return int(round(num))


def format_metric(value: Any, decimals: int = 2, suffix: str = "") -> str:
    if value is None or value == "":
        return EMPTY_DISPLAY
    if isinstance(value, bool):
        return "Ya" if value else "Tidak"
    if isinstance(value, (int, float)):
        if pd.isna(value):
            return EMPTY_DISPLAY
        if isinstance(value, int) or decimals == 0:
            return f"{int(round(value))}{suffix}"
        return f"{value:.{decimals}f}{suffix}"
    text = str(value).strip()
    return f"{text}{suffix}" if text else EMPTY_DISPLAY


class AcademicIntegrationAdapter:
    """Adapter tunggal yang dikonsumsi seluruh komponen UI Streamlit."""

    def __init__(self, grade_scale: Optional[List[Dict[str, Any]]] = None) -> None:
        if grade_scale is not None:
            self.grade_scale = grade_scale
        else:
            self.grade_scale = [
                {
                    "huruf": huruf,
                    "min_nilai": batas,
                    "bobot": bobot,
                }
                for batas, huruf, bobot in SKALA_UI
            ]

    def get_grade_scale(self) -> List[Dict[str, Any]]:
        return self.grade_scale

    def normalize_course_record(self, raw: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not isinstance(raw, dict):
            return None

        lower_map = {str(k).strip().lower(): v for k, v in raw.items()}

        def pick(field_name: str) -> Any:
            for alias in COURSE_FIELD_ALIASES.get(field_name, [field_name]):
                if alias.lower() in lower_map and lower_map[alias.lower()] not in (None, ""):
                    return lower_map[alias.lower()]
            return None

        kode = str(pick("kode") or "").strip()
        nama = str(pick("nama") or "").strip()
        sks = safe_int(pick("sks"), None)
        if not nama or sks is None or sks <= 0:
            return None

        semester = safe_int(pick("semester"), 1) or 1
        nilai_angka = safe_float(pick("nilai_angka"), None)
        huruf_mutu_raw = pick("huruf_mutu")
        huruf_mutu = str(huruf_mutu_raw).strip().upper() if huruf_mutu_raw is not None else None
        bobot_mutu = safe_float(pick("bobot_mutu"), None)

        if nilai_angka is not None and not huruf_mutu:
            huruf_mutu, derived_point = ref.score_to_grade(nilai_angka, self.grade_scale)
            if bobot_mutu is None:
                bobot_mutu = derived_point
        elif huruf_mutu and bobot_mutu is None:
            bobot_mutu = ref.grade_to_point(huruf_mutu, self.grade_scale)

        status_raw = str(pick("status") or "").strip()
        if not status_raw:
            if huruf_mutu == "E":
                status_raw = "Mengulang"
            elif huruf_mutu or nilai_angka is not None:
                status_raw = "Lulus"
            else:
                status_raw = "Rencana"

        return {
            "kode": kode or EMPTY_DISPLAY,
            "nama": nama,
            "sks": sks,
            "semester": semester,
            "nilai_angka": round(nilai_angka, 2) if nilai_angka is not None else None,
            "huruf_mutu": huruf_mutu,
            "bobot_mutu": round(bobot_mutu, 2) if bobot_mutu is not None else None,
            "status": status_raw,
        }

    def _parse_docx_courses(self, raw_bytes: bytes) -> List[Dict[str, Any]]:
        records: List[Dict[str, Any]] = []
        try:
            from docx import Document  # type: ignore

            doc = Document(io.BytesIO(raw_bytes))
            for table in doc.tables:
                if len(table.rows) < 2:
                    continue
                headers = [cell.text.strip() for cell in table.rows[0].cells]
                table_records: List[Dict[str, Any]] = []
                for row in table.rows[1:]:
                    raw_row = {
                        headers[idx]: row.cells[idx].text.strip()
                        for idx in range(min(len(headers), len(row.cells)))
                        if headers[idx]
                    }
                    normalized = self.normalize_course_record(raw_row)
                    if normalized:
                        table_records.append(normalized)
                if table_records:
                    return table_records
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        except ImportError:
            with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                xml_bytes = zf.read("word/document.xml")
            root = ET.fromstring(xml_bytes)
            ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
            for tbl in root.findall(".//w:tbl", ns):
                rows_el = tbl.findall("./w:tr", ns)
                if len(rows_el) < 2:
                    continue
                matrix: List[List[str]] = []
                for tr in rows_el:
                    row_cells: List[str] = []
                    for tc in tr.findall("./w:tc", ns):
                        texts = [t.text or "" for t in tc.findall(".//w:t", ns)]
                        row_cells.append("".join(texts).strip())
                    matrix.append(row_cells)
                headers = matrix[0]
                table_records = []
                for row_cells in matrix[1:]:
                    raw_row = {
                        headers[idx]: row_cells[idx]
                        for idx in range(min(len(headers), len(row_cells)))
                        if headers[idx]
                    }
                    normalized = self.normalize_course_record(raw_row)
                    if normalized:
                        table_records.append(normalized)
                if table_records:
                    return table_records
            paragraphs = [
                "".join(t.text or "" for t in p.findall(".//w:t", ns)).strip()
                for p in root.findall(".//w:p", ns)
            ]
            paragraphs = [p for p in paragraphs if p]

        for sep in ("\t", "|", ";", ","):
            lines = [line for line in paragraphs if sep in line]
            if len(lines) >= 2:
                headers = [h.strip() for h in lines[0].split(sep)]
                for line in lines[1:]:
                    cols = [c.strip() for c in line.split(sep)]
                    raw_row = {
                        headers[idx]: cols[idx]
                        for idx in range(min(len(headers), len(cols)))
                        if headers[idx]
                    }
                    normalized = self.normalize_course_record(raw_row)
                    if normalized:
                        records.append(normalized)
                if records:
                    return records
        return records

    def parse_uploaded_courses(self, file_name: str, raw_bytes: bytes) -> List[Dict[str, Any]]:
        name_lower = file_name.lower()
        if name_lower.endswith((".xlsx", ".xls", ".xlsm")):
            sheets: Dict[str, pd.DataFrame] = pd.read_excel(io.BytesIO(raw_bytes), sheet_name=None)
            preferred = [n for n in sheets if "mata kuliah" in n.lower()] + [
                n for n in sheets if "mata kuliah" not in n.lower()
            ]
            for sheet_name in preferred:
                df = sheets[sheet_name]
                sheet_records: List[Dict[str, Any]] = []
                for item in df.to_dict(orient="records"):
                    normalized = self.normalize_course_record(item)
                    if normalized:
                        sheet_records.append(normalized)
                if sheet_records:
                    return sheet_records
            return []

        if name_lower.endswith(".docx"):
            return self._parse_docx_courses(raw_bytes)

        raise ValueError("Format berkas tidak didukung. Gunakan Excel (.xlsx/.xls) atau Docs (.docx).")

    def export_to_excel(
        self,
        courses: List[Dict[str, Any]],
        semester_plans: List[Dict[str, Any]],
        required_sks: int,
        target_ipk: float,
    ) -> bytes:
        stats = self.summarize_courses(courses)
        plan = self.plan_graduation(courses, semester_plans, required_sks)

        course_rows = [
            {
                "Kode": c.get("kode", EMPTY_DISPLAY),
                "Nama Mata Kuliah": c.get("nama", ""),
                "SKS": c.get("sks", 0),
                "Semester": c.get("semester", 1),
                "Nilai Angka": c.get("nilai_angka") if c.get("nilai_angka") is not None else EMPTY_DISPLAY,
                "Huruf Mutu": c.get("huruf_mutu") or EMPTY_DISPLAY,
                "Bobot Mutu": c.get("bobot_mutu") if c.get("bobot_mutu") is not None else EMPTY_DISPLAY,
                "Status": c.get("status", ""),
            }
            for c in courses
        ] or [
            {
                "Kode": "",
                "Nama Mata Kuliah": "",
                "SKS": "",
                "Semester": "",
                "Nilai Angka": "",
                "Huruf Mutu": "",
                "Bobot Mutu": "",
                "Status": "",
            }
        ]

        plan_rows = [
            {
                "Semester": p.get("semester", ""),
                "Rencana SKS": p.get("rencana_sks", 0),
                "Target IPS": p.get("target_ips", 0.0),
            }
            for p in semester_plans
        ] or [{"Semester": "", "Rencana SKS": "", "Target IPS": ""}]

        summary_rows = [
            {"Parameter": "Target SKS Kelulusan", "Nilai": required_sks},
            {"Parameter": "Target IPK Kelulusan", "Nilai": f"{target_ipk:.2f}"},
            {"Parameter": "Total Mata Kuliah", "Nilai": stats["total_courses"] if stats["has_data"] else EMPTY_DISPLAY},
            {"Parameter": "Total SKS Lulus", "Nilai": stats["passed_sks"] if stats["has_data"] else EMPTY_DISPLAY},
            {"Parameter": "IPK Saat Ini", "Nilai": format_metric(stats["current_ipk"]) if stats["has_data"] else EMPTY_DISPLAY},
            {"Parameter": "Sisa SKS Wajib", "Nilai": format_metric(plan["remaining_sks"], 0, " SKS") if plan["has_data"] else EMPTY_DISPLAY},
            {"Parameter": "Estimasi Kelulusan", "Nilai": plan["estimated_graduation_semester"] or EMPTY_DISPLAY},
        ]

        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            pd.DataFrame(course_rows).to_excel(writer, sheet_name="Mata Kuliah", index=False)
            pd.DataFrame(plan_rows).to_excel(writer, sheet_name="Rencana Semester", index=False)
            pd.DataFrame(summary_rows).to_excel(writer, sheet_name="Ringkasan", index=False)
        return buf.getvalue()

    def export_to_docx(
        self,
        courses: List[Dict[str, Any]],
        semester_plans: List[Dict[str, Any]],
        required_sks: int,
        target_ipk: float,
    ) -> bytes:
        from docx import Document  # type: ignore

        stats = self.summarize_courses(courses)
        plan = self.plan_graduation(courses, semester_plans, required_sks)
        doc = Document()
        doc.add_heading("Gradly — Laporan Akademik & Data Mata Kuliah", level=1)
        doc.add_paragraph(
            f"Target SKS Kelulusan: {required_sks} SKS  |  Target IPK: {target_ipk:.2f}"
        )
        doc.add_paragraph(
            f"IPK Saat Ini: {format_metric(stats['current_ipk']) if stats['has_data'] else EMPTY_DISPLAY}  |  "
            f"Sisa SKS Wajib: {format_metric(plan['remaining_sks'], 0, ' SKS') if plan['has_data'] else EMPTY_DISPLAY}  |  "
            f"Estimasi Lulus: {plan['estimated_graduation_semester'] or EMPTY_DISPLAY}"
        )

        doc.add_heading("Daftar Mata Kuliah", level=2)
        headers = ["Kode", "Nama Mata Kuliah", "SKS", "Semester", "Nilai Angka", "Huruf Mutu", "Bobot Mutu", "Status"]
        table = doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        for idx, h in enumerate(headers):
            table.rows[0].cells[idx].text = h

        if courses:
            for c in courses:
                row_cells = table.add_row().cells
                row_cells[0].text = str(c.get("kode") or EMPTY_DISPLAY)
                row_cells[1].text = str(c.get("nama") or "")
                row_cells[2].text = str(c.get("sks") or 0)
                row_cells[3].text = str(c.get("semester") or 1)
                row_cells[4].text = format_metric(c.get("nilai_angka"))
                row_cells[5].text = str(c.get("huruf_mutu") or EMPTY_DISPLAY)
                row_cells[6].text = format_metric(c.get("bobot_mutu"))
                row_cells[7].text = str(c.get("status") or "")
        else:
            row_cells = table.add_row().cells
            for idx in range(len(headers)):
                row_cells[idx].text = EMPTY_DISPLAY

        if semester_plans:
            doc.add_heading("Rencana SKS per Semester", level=2)
            p_headers = ["Semester", "Rencana SKS", "Target IPS"]
            p_table = doc.add_table(rows=1, cols=3)
            p_table.style = "Table Grid"
            for idx, h in enumerate(p_headers):
                p_table.rows[0].cells[idx].text = h
            for p in semester_plans:
                r_cells = p_table.add_row().cells
                r_cells[0].text = str(p.get("semester") or "")
                r_cells[1].text = str(p.get("rencana_sks") or 0)
                r_cells[2].text = f"{float(p.get('target_ips') or 0.0):.2f}"

        buf = io.BytesIO()
        doc.save(buf)
        return buf.getvalue()


    def predict_final_score(
        self,
        components: List[Dict[str, Any]],
        target_grade: str,
        uas_component_name: str = "Ujian",
    ) -> Dict[str, Any]:
        hook = TEAM_BACKEND_HOOKS.get("predict_final_score")
        if callable(hook):
            return hook(
                components=components,
                target_grade=target_grade,
                uas_component_name=uas_component_name,
                grade_scale=self.grade_scale,
            )

        try:
            komponen = [
                Komponen(
                    nama=str(item.get("nama", "Komponen")),
                    bobot=float(item.get("bobot", 0)),
                    nilai=safe_float(item.get("nilai")),
                )
                for item in components
                if safe_float(item.get("bobot"), 0) > 0
            ]

            matkul = MataKuliah(
                nama="Prediksi Nilai",
                sks=1,
                komponen=komponen,
            )

            total = total_bobot(matkul)
            nilai_sementara_ini = nilai_sementara(matkul)

            result = {
                "has_data": any(k.nilai is not None for k in komponen),
                "final_score": None,
                "letter_grade": None,
                "grade_point": None,
                "total_weight": total,
                "min_uas_needed": None,
                "uas_status": "empty",
                "warnings": [],
            }

            if not result["has_data"]:
                return result

            if total > 100:
                result["warnings"].append("Total bobot melebihi 100%.")
                result["uas_status"] = "unavailable"
                return result

            # Nilai akhir hanya tersedia jika seluruh komponen sudah dinilai.
            if total == 100 and all(k.nilai is not None for k in komponen):
                final_score = hitung_nilai_akhir(matkul)
                result["final_score"] = round(final_score, 2)
                result["letter_grade"] = nilai_ke_huruf(final_score)
                result["grade_point"] = huruf_ke_bobot(
                    result["letter_grade"]
                )
                result["uas_status"] = "already_met"
                return result

            # Cari komponen Ujian yang belum dinilai.
            uas = next(
                (
                    k for k in komponen
                    if k.nama.strip().lower() == uas_component_name.strip().lower()
                ),
                None,
            )

            if uas is None or uas.nilai is not None:
                result["uas_status"] = "unavailable"
                result["warnings"].append(
                    "Komponen Ujian yang belum dinilai tidak ditemukan."
                )
                return result

            komponen_kosong = [
                k for k in komponen if k.nilai is None
            ]

            if len(komponen_kosong) != 1:
                result["uas_status"] = "unavailable"
                result["warnings"].append(
                    "Isi komponen selain Ujian terlebih dahulu."
                )
                return result

            if total != 100:
                result["uas_status"] = "unavailable"
                result["warnings"].append(
                    "Total bobot komponen harus tepat 100%."
                )
                return result

            target = batas_bawah(target_grade)
            sisa_nilai = target - nilai_sementara_ini

            if sisa_nilai <= 0:
                result["min_uas_needed"] = 0.0
                result["uas_status"] = "already_met"
                return result

            min_uas = nilai_minimal(matkul, target_grade)

            if min_uas is None:
                result["uas_status"] = "unreachable"
            else:
                result["min_uas_needed"] = round(min_uas, 2)
                result["uas_status"] = "achievable"

            return result

        except (ValueError, TypeError, ZeroDivisionError) as error:
            return {
                "has_data": False,
                "final_score": None,
                "letter_grade": None,
                "grade_point": None,
                "total_weight": 0,
                "min_uas_needed": None,
                "uas_status": "unavailable",
                "warnings": [str(error)],
            }



    def summarize_courses(self, courses: List[Dict[str, Any]]) -> Dict[str, Any]:
        hook = TEAM_BACKEND_HOOKS.get("summarize_courses")
        if callable(hook):
            return hook(courses=courses, grade_scale=self.grade_scale)

        total_sks = 0
        passed_sks = 0
        riwayat_ipk = []

        grade_distribution = [
            {
                "huruf": huruf,
                "jumlah_mk": 0,
                "total_sks": 0,
            }
            for _, huruf, _ in SKALA_UI
        ]

        grade_lookup = {
            item["huruf"]: item
            for item in grade_distribution
        }

        for course in courses:
            sks = safe_int(course.get("sks"), 0) or 0
            huruf = str(course.get("huruf_mutu") or "").strip().upper()
            status = str(course.get("status") or "").strip().lower()

            if sks <= 0:
                continue

            total_sks += sks

            if huruf not in grade_lookup:
                continue

            riwayat_ipk.append((sks, huruf))

            grade_lookup[huruf]["jumlah_mk"] += 1
            grade_lookup[huruf]["total_sks"] += sks

            if huruf != "E" and status in status_lulus:
                passed_sks += sks

        current_ipk = hitung_ipk(riwayat_ipk) if riwayat_ipk else None

        return {
            "has_data": bool(courses),
            "total_courses": len(courses),
            "total_sks": total_sks,
            "passed_sks": passed_sks,
            "current_ipk": round(current_ipk, 2) if current_ipk is not None else None,
            "grade_distribution": grade_distribution,
        }

    def plan_graduation(
        self,
        courses: List[Dict[str, Any]],
        semester_plans: List[Dict[str, Any]],
        required_sks: int = 144,
    ) -> Dict[str, Any]:
        hook = TEAM_BACKEND_HOOKS.get("plan_graduation")
        if callable(hook):
            return hook(
                courses=courses,
                semester_plans=semester_plans,
                required_sks=required_sks,
                grade_scale=self.grade_scale,
            )

        # Ambil riwayat mata kuliah yang sudah lulus.
        riwayat = []

        for course in courses:
            sks = safe_int(course.get("sks"), 0) or 0
            huruf = str(course.get("huruf_mutu") or "").strip().upper()
            status = str(course.get("status") or "").strip().lower()

            if sks <= 0:
                continue

            if huruf not in {huruf for _, huruf, _ in SKALA_UI}:
                continue

            if huruf == "E" or status != "lulus":
                continue

            riwayat.append((sks, huruf))

        # Hitung progres kelulusan menggunakan backend.
        ringkasan = ringkasan_kelulusan(
            riwayat,
            target_sks=required_sks,
        )

        completed_sks = ringkasan["sks_lulus"]
        current_ipk = ringkasan["ipk_sekarang"]

        total_sks_rencana = 0
        total_poin_rencana = 0.0
        akumulasi_sks = completed_sks
        akumulasi_poin = current_ipk * completed_sks

        timeline = [
            {
                "label": "Saat ini",
                "sks_semester": 0,
                "akumulasi_sks": completed_sks,
                "ips": None,
                "ipk_proyeksi": round(current_ipk, 2),
            }
        ]

        estimated_graduation_semester = (
            "Memenuhi Syarat SKS"
            if completed_sks >= required_sks
            else None
        )

        for plan in semester_plans:
            sks = safe_int(plan.get("rencana_sks"), 0) or 0
            ips = safe_float(plan.get("target_ips"))
            label = str(plan.get("semester") or "Semester berikutnya")

            if sks <= 0 or ips is None or not (0 <= ips <= 4):
                continue

            total_sks_rencana += sks
            total_poin_rencana += sks * ips

            akumulasi_sks += sks
            akumulasi_poin += sks * ips

            ipk_proyeksi = (
                akumulasi_poin / akumulasi_sks
                if akumulasi_sks > 0
                else 0.0
            )

            timeline.append({
                "label": label,
                "sks_semester": sks,
                "akumulasi_sks": akumulasi_sks,
                "ips": ips,
                "ipk_proyeksi": round(ipk_proyeksi, 2),
            })

            if (
                estimated_graduation_semester is None
                and akumulasi_sks >= required_sks
            ):
                estimated_graduation_semester = label

        remaining_sks = max(
            0,
            required_sks - completed_sks - total_sks_rencana,
        )

        if estimated_graduation_semester is None:
            estimated_graduation_semester = (
                f"Belum tercukupi (-{remaining_sks} SKS)"
            )

        total_sks_proyeksi = completed_sks + total_sks_rencana

        projected_ipk = (
            (current_ipk * completed_sks + total_poin_rencana)
            / total_sks_proyeksi
            if total_sks_proyeksi > 0
            else 0.0
        )

        return {
            "completed_sks": completed_sks,
            "remaining_sks": remaining_sks,
            "projected_ipk": round(projected_ipk, 2),
            "estimated_graduation_semester": estimated_graduation_semester,
            "timeline": timeline,
            "has_data": bool(courses or semester_plans),
        }

    @staticmethod
    def get_optional_sample_data() -> Dict[str, Any]:
        """Hanya dipanggil jika pengguna secara sadar menekan tombol prasetel opsional."""
        return {
            "courses": [
                {"kode": "IF101", "nama": "Algoritma & Pemrograman", "sks": 4, "semester": 1, "nilai_angka": 88.0, "huruf_mutu": "A", "bobot_mutu": 4.00, "status": "Lulus"},
                {"kode": "IF102", "nama": "Matematika Diskrit", "sks": 3, "semester": 1, "nilai_angka": 81.5, "huruf_mutu": "A-", "bobot_mutu": 3.70, "status": "Lulus"},
                {"kode": "IF201", "nama": "Struktur Data", "sks": 4, "semester": 2, "nilai_angka": 77.0, "huruf_mutu": "B+", "bobot_mutu": 3.30, "status": "Lulus"},
                {"kode": "IF204", "nama": "Basis Data", "sks": 3, "semester": 3, "nilai_angka": 86.0, "huruf_mutu": "A", "bobot_mutu": 4.00, "status": "Lulus"},
                {"kode": "IF302", "nama": "Rekayasa Perangkat Lunak", "sks": 3, "semester": 4, "nilai_angka": 74.0, "huruf_mutu": "B", "bobot_mutu": 3.00, "status": "Lulus"},
            ],
            "semester_plans": [
                {"semester": "Semester 5", "rencana_sks": 21, "target_ips": 3.60},
                {"semester": "Semester 6", "rencana_sks": 22, "target_ips": 3.65},
                {"semester": "Semester 7", "rencana_sks": 20, "target_ips": 3.70},
                {"semester": "Semester 8", "rencana_sks": 12, "target_ips": 3.85},
            ],
            "prediction_components": [
                {"nama": "Tugas", "bobot": 25.0, "nilai": 86.0},
                {"nama": "Kuis", "bobot": 15.0, "nilai": 80.0},
                {"nama": "UTS", "bobot": 30.0, "nilai": 78.0},
                {"nama": "Ujian", "bobot": 30.0, "nilai": None},
            ],
        }
