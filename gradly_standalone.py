"""
Gradly — Aplikasi Streamlit Terintegrasi Backend Tim
Sistem Prediksi Nilai Akhir dan Perencana Kelulusan Mahasiswa.

Cara menjalankan:
    pip install streamlit plotly pandas openpyxl python-docx
    streamlit run app.py
"""

from __future__ import annotations

import html
import io
import json
import math
from pathlib import Path
import re
from typing import Any, Callable, Dict, List, Optional, Tuple
import xml.etree.ElementTree as ET
import zipfile
import textwrap

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from db.csv_loader import baca_csv_riwayat
from db.database import (
    DEFAULT_DB_PATH,
    ambil_riwayat_ipk,
    ambil_semua_matkul,
    hapus_matkul,
    init_db,
    simpan_matkul,
    update_nilai_komponen,
)
from models.matkul import Komponen, MataKuliah
from services.grading import (
    hitung_ipk,
    hitung_nilai_akhir,
    nilai_minimal,
    nilai_sementara,
    total_bobot,
)
from services.planner import (
    MAX_SKS_PER_SEMESTER,
    TARGET_SKS_DEFAULT,
    hitung_sisa_sks,
    ringkasan_kelulusan,
    simulasi_ipk,
    target_ips_dibutuhkan,
)
from services.skala import SKALA_UI, batas_bawah, huruf_ke_bobot, nilai_ke_huruf


# ==============================================================================
# 1. KONSTANTA, SKALA NILAI & PEMETAAN KOLOM
# ==============================================================================

EMPTY_DISPLAY = "—"


def _scale_from_team() -> List[Dict[str, Any]]:
    return [
        {"huruf": huruf, "min_nilai": float(batas), "bobot": float(bobot)}
        for batas, huruf, bobot in SKALA_UI
    ]


DEFAULT_GRADE_SCALE: List[Dict[str, Any]] = _scale_from_team()

TEAM_BACKEND_HOOKS: Dict[str, Optional[Callable[..., Dict[str, Any]]]] = {
    "predict_final_score": None,
    "summarize_courses": None,
    "plan_graduation": None,
}

COURSE_FIELD_ALIASES: Dict[str, List[str]] = {
    "id": ["id", "matkul_id", "course_id"],
    "kode": ["kode", "kode_mk", "kode mk", "code", "course_code"],
    "nama": ["nama", "nama mata kuliah", "nama_mk", "mata_kuliah", "mata kuliah", "name", "course_name", "title"],
    "sks": ["sks", "credits", "credit", "bobot_sks", "bobot sks"],
    "semester": ["semester", "sem", "term"],
    "nilai_angka": ["nilai_angka", "nilai angka", "nilai", "score", "final_score", "angka"],
    "huruf_mutu": ["huruf_mutu", "huruf mutu", "grade", "nilai_huruf", "letter_grade", "huruf", "indeks"],
    "bobot_mutu": ["bobot_mutu", "bobot mutu", "bobot", "grade_point", "mutu", "ip"],
    "status": ["status", "keterangan", "state"],
}

TAB_NAMES = [
    "Dashboard",
    "Prediksi Nilai Akhir",
    "Perencana Kelulusan",
    "Data Mata Kuliah",
    "Kelola Data & Target",
]


# ==============================================================================
# 2. UTILITAS DATA, ADAPTER INTEGRASI & IMPOR/EKSPOR EXCEL/DOCS/CSV
# ==============================================================================


def safe_float(value: Any, default: Optional[float] = None) -> Optional[float]:
    if value is None or value == "" or str(value).strip() in {EMPTY_DISPLAY, "nan", "NaN", "None"}:
        return default
    try:
        num = float(str(value).strip().replace(",", "."))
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


def extract_semester_number(label: str) -> Optional[int]:
    match = re.search(r"\d+", str(label))
    return int(match.group(0)) if match else None


def format_year_value(years: float) -> str:
    rounded = round(years * 10) / 10
    return f"{int(rounded)}" if rounded.is_integer() else f"{rounded:.1f}"


def compute_graduation_years_estimate(
    courses: List[Dict[str, Any]],
    plans: List[Dict[str, Any]],
    grad_res: Dict[str, Any],
    required_sks: int,
    current_sem: Optional[int],
) -> Tuple[str, Optional[str]]:
    if not grad_res.get("has_data"):
        return EMPTY_DISPLAY, None

    max_course_sem = max((int(c.get("semester") or 0) for c in courses), default=0)
    completed_sks = int(grad_res.get("completed_sks") or 0)

    if required_sks > 0 and completed_sks >= required_sks:
        base_sem = max_course_sem if max_course_sem > 0 else (current_sem or 0)
        primary = f"{format_year_value(base_sem / 2)} Tahun" if base_sem > 0 else "0 Tahun"
        return primary, f"Syarat {required_sks} SKS sudah terpenuhi"

    timeline = grad_res.get("timeline") or []
    hit = next(
        ((idx, pt) for idx, pt in enumerate(timeline) if required_sks > 0 and pt["akumulasi_sks"] >= required_sks),
        None,
    )
    if hit is not None:
        hit_idx, hit_point = hit
        sem_num = extract_semester_number(hit_point["label"]) or (max_course_sem + hit_idx + 1)
        years_str = format_year_value(sem_num / 2)
        rem_note = (
            f" · Sisa {format_year_value((sem_num - current_sem) / 2)} tahun dari Sem {current_sem}"
            if current_sem is not None and sem_num >= current_sem
            else ""
        )
        return f"{years_str} Tahun", f"Tercapai pada {hit_point['label']}{rem_note}"

    remaining_sks = int(grad_res.get("remaining_sks") or 0)
    planned_sks = int(grad_res.get("planned_sks") or 0)
    avg_plan_sks = max(12, round(planned_sks / len(plans))) if plans and planned_sks > 0 else 20
    last_plan_sem = max(
        [max_course_sem or current_sem or 0]
        + [(extract_semester_number(pt["label"]) or (max_course_sem + idx + 1)) for idx, pt in enumerate(timeline)]
    )
    extra_sems = math.ceil(remaining_sks / avg_plan_sks) if remaining_sks > 0 else 0
    est_total_sems = last_plan_sem + extra_sems
    years_str = format_year_value(est_total_sems / 2)
    rem_note = (
        f" · Sisa ~{format_year_value((est_total_sems - current_sem) / 2)} tahun dari Sem {current_sem}"
        if current_sem is not None and est_total_sems >= current_sem
        else ""
    )
    return f"~{years_str} Tahun", f"Perkiraan (kurang {remaining_sks} SKS dari rencana saat ini{rem_note})"


def _to_db_status(status_text: Optional[str], has_grade: bool) -> str:
    low = (status_text or "").strip().lower()
    if low in {"lulus", "selesai", "passed"}:
        return "lulus"
    if low in {"aktif", "sedang diambil", "rencana", "mengulang"}:
        return "aktif"
    return "lulus" if has_grade else "aktif"


def _build_komponen_list(components: List[Dict[str, Any]]) -> Tuple[List[Komponen], float, List[str]]:
    valid_komponen: List[Komponen] = []
    sum_bobot = 0.0
    warnings: List[str] = []

    for idx, comp in enumerate(components, start=1):
        nama = str(comp.get("nama") or "").strip() or f"Komponen {idx}"
        bobot_val = safe_float(comp.get("bobot"), None)
        nilai_val = safe_float(comp.get("nilai"), None)

        if bobot_val is None:
            continue
        sum_bobot += bobot_val

        if bobot_val <= 0 or bobot_val > 100:
            warnings.append(f"Bobot '{nama}' harus berada di rentang 0–100 (lebih dari 0).")
            continue
        if nilai_val is not None and (nilai_val < 0 or nilai_val > 100):
            warnings.append(f"Nilai '{nama}' harus berada di rentang 0–100.")
            continue

        valid_komponen.append(Komponen(nama=nama, bobot=bobot_val, nilai=nilai_val))

    if abs(sum_bobot - 100.0) > 0.01:
        warnings.append(f"Total bobot saat ini {sum_bobot:.1f}% (ideal 100%).")

    return valid_komponen, sum_bobot, warnings


class AcademicIntegrationAdapter:
    """Adapter tunggal yang menghubungkan UI Streamlit dengan modul backend tim."""

    def __init__(
        self,
        grade_scale: Optional[List[Dict[str, Any]]] = None,
        db_path: str | Path = DEFAULT_DB_PATH,
    ) -> None:
        self.grade_scale = grade_scale or _scale_from_team()
        self.db_path = Path(db_path)

    def get_grade_scale(self) -> List[Dict[str, Any]]:
        return self.grade_scale

    def init_database(self) -> None:
        init_db(db_path=self.db_path)

    def normalize_course_record(self, raw: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not isinstance(raw, dict):
            return None

        lower_map = {str(k).strip().lower(): v for k, v in raw.items()}

        def pick(field_name: str) -> Any:
            for alias in COURSE_FIELD_ALIASES.get(field_name, [field_name]):
                if alias.lower() in lower_map and lower_map[alias.lower()] not in (None, ""):
                    return lower_map[alias.lower()]
            return None

        db_id = safe_int(pick("id"), None)
        kode = str(pick("kode") or "").strip()
        nama = str(pick("nama") or "").strip()
        sks = safe_int(pick("sks"), None)
        if not nama or sks is None or sks <= 0:
            return None

        semester = safe_int(pick("semester"), 1) or 1
        if semester <= 0:
            semester = 1

        nilai_angka = safe_float(pick("nilai_angka"), None)
        huruf_raw = pick("huruf_mutu")
        huruf_mutu = str(huruf_raw).strip().upper() if huruf_raw is not None else None
        bobot_mutu = safe_float(pick("bobot_mutu"), None)

        if nilai_angka is not None and 0 <= nilai_angka <= 100 and not huruf_mutu:
            try:
                huruf_mutu = nilai_ke_huruf(nilai_angka)
            except ValueError:
                huruf_mutu = None

        if huruf_mutu:
            try:
                bobot_mutu = huruf_ke_bobot(huruf_mutu)
            except ValueError:
                huruf_mutu = None
                bobot_mutu = None

        status_raw = str(pick("status") or "").strip()
        db_status = _to_db_status(status_raw, has_grade=bool(huruf_mutu))
        display_status = status_raw or ("Lulus" if db_status == "lulus" else "Aktif")

        komp_raw = raw.get("komponen")
        komp_list: List[Komponen] = []
        if isinstance(komp_raw, list):
            for k in komp_raw:
                if isinstance(k, Komponen):
                    komp_list.append(k)
                elif isinstance(k, dict):
                    kn = str(k.get("nama") or "").strip()
                    kb = safe_float(k.get("bobot"), None)
                    kv = safe_float(k.get("nilai"), None)
                    if kn and kb is not None and 0 < kb <= 100 and (kv is None or 0 <= kv <= 100):
                        komp_list.append(Komponen(nama=kn, bobot=kb, nilai=kv))

        matkul_obj = MataKuliah(nama=nama, sks=sks, komponen=komp_list)

        return {
            "id": db_id,
            "kode": kode or EMPTY_DISPLAY,
            "nama": matkul_obj.nama,
            "sks": matkul_obj.sks,
            "semester": semester,
            "nilai_angka": round(nilai_angka, 2) if nilai_angka is not None else None,
            "huruf_mutu": huruf_mutu,
            "bobot_mutu": round(bobot_mutu, 2) if bobot_mutu is not None else None,
            "status": display_status,
            "db_status": db_status,
            "matkul": matkul_obj,
        }

    def load_courses_from_db(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        self.init_database()
        db_status = _to_db_status(status, has_grade=False) if status else None
        rows = ambil_semua_matkul(status=db_status, db_path=self.db_path)
        records: List[Dict[str, Any]] = []
        for row in rows:
            matkul_obj: MataKuliah = row["matkul"]
            huruf = row.get("nilai_huruf")
            bobot = None
            if huruf:
                try:
                    bobot = huruf_ke_bobot(str(huruf).strip().upper())
                except ValueError:
                    bobot = None
            records.append(
                {
                    "id": row.get("id"),
                    "kode": EMPTY_DISPLAY,
                    "nama": matkul_obj.nama,
                    "sks": matkul_obj.sks,
                    "semester": int(row.get("semester") or 1),
                    "nilai_angka": None,
                    "huruf_mutu": str(huruf).strip().upper() if huruf else None,
                    "bobot_mutu": round(bobot, 2) if bobot is not None else None,
                    "status": "Lulus" if row.get("status") == "lulus" else "Aktif",
                    "db_status": row.get("status") or "aktif",
                    "matkul": matkul_obj,
                }
            )
        return records

    def load_ipk_history_from_db(self) -> List[Tuple[int, str]]:
        self.init_database()
        return ambil_riwayat_ipk(db_path=self.db_path)

    def save_course_to_db(self, course: Dict[str, Any]) -> Optional[int]:
        norm = self.normalize_course_record(course)
        if not norm:
            return None
        self.init_database()
        return simpan_matkul(
            matkul=norm["matkul"],
            semester=int(norm["semester"]),
            status=norm["db_status"],
            nilai_huruf=norm["huruf_mutu"],
            db_path=self.db_path,
        )

    def update_component_score_in_db(
        self,
        matkul_id: int,
        nama_komponen: str,
        nilai_baru: Optional[float],
    ) -> bool:
        self.init_database()
        return update_nilai_komponen(
            matkul_id=matkul_id,
            nama_komponen=nama_komponen,
            nilai_baru=nilai_baru,
            db_path=self.db_path,
        )

    def delete_course_from_db(self, matkul_id: int) -> bool:
        self.init_database()
        return hapus_matkul(matkul_id=matkul_id, db_path=self.db_path)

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

        if name_lower.endswith(".csv"):
            rows = baca_csv_riwayat(io.BytesIO(raw_bytes))
            records: List[Dict[str, Any]] = []
            for item in rows:
                mk: MataKuliah = item["matkul"]
                huruf = item.get("nilai_huruf")
                bobot = huruf_ke_bobot(huruf) if huruf else None
                records.append(
                    {
                        "id": None,
                        "kode": EMPTY_DISPLAY,
                        "nama": mk.nama,
                        "sks": mk.sks,
                        "semester": int(item.get("semester") or 1),
                        "nilai_angka": None,
                        "huruf_mutu": huruf,
                        "bobot_mutu": round(bobot, 2) if bobot is not None else None,
                        "status": "Lulus" if item.get("status") == "lulus" else "Aktif",
                        "db_status": item.get("status") or "aktif",
                        "matkul": mk,
                    }
                )
            return records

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

        raise ValueError("Format berkas tidak didukung. Gunakan CSV (.csv), Excel (.xlsx/.xls), atau Docs (.docx).")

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

    def export_excel_template(self) -> bytes:
        sample_rows = [
            {
                "Kode": "IF101",
                "Nama Mata Kuliah": "Algoritma & Pemrograman",
                "SKS": 4,
                "Semester": 1,
                "Nilai Angka": 88.0,
                "Status": "Lulus",
            },
            {
                "Kode": "IF201",
                "Nama Mata Kuliah": "Struktur Data",
                "SKS": 3,
                "Semester": 2,
                "Nilai Angka": 77.5,
                "Status": "Lulus",
            },
        ]
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            pd.DataFrame(sample_rows).to_excel(writer, sheet_name="Mata Kuliah", index=False)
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

        if not components:
            return {
                "has_data": False,
                "final_score": None,
                "letter_grade": None,
                "grade_point": None,
                "total_weight": 0.0,
                "min_uas_needed": None,
                "uas_status": "empty",
                "warnings": [],
            }

        komp_list, sum_bobot, warnings = _build_komponen_list(components)
        if not komp_list:
            return {
                "has_data": False,
                "final_score": None,
                "letter_grade": None,
                "grade_point": None,
                "total_weight": round(sum_bobot, 2),
                "min_uas_needed": None,
                "uas_status": "empty",
                "warnings": warnings,
            }

        matkul_dummy = MataKuliah(nama="Simulasi", sks=1, komponen=komp_list)
        bobot_terhitung = total_bobot(matkul_dummy)
        poin_sementara = float(nilai_sementara(matkul_dummy))
        ada_yang_dinilai = any(k.nilai is not None for k in komp_list)
        semua_dinilai = all(k.nilai is not None for k in komp_list)

        if not ada_yang_dinilai:
            return {
                "has_data": False,
                "final_score": None,
                "letter_grade": None,
                "grade_point": None,
                "total_weight": round(bobot_terhitung, 2),
                "min_uas_needed": None,
                "uas_status": "empty",
                "warnings": warnings,
            }

        if semua_dinilai and abs(bobot_terhitung - 100.0) <= 0.01:
            try:
                final_score = round(float(hitung_nilai_akhir(matkul_dummy)), 2)
            except ValueError:
                final_score = round(poin_sementara, 2)
        else:
            final_score = round(poin_sementara, 2)

        try:
            letter_grade = nilai_ke_huruf(final_score)
            grade_point = float(huruf_ke_bobot(letter_grade))
        except ValueError:
            letter_grade = None
            grade_point = None

        min_uas_needed: Optional[float] = None
        uas_status = "unavailable"
        try:
            batas_bawah(target_grade)
            req = nilai_minimal(matkul_dummy, target_grade)
            if req == 0:
                min_uas_needed = 0.0
                uas_status = "already_met"
            elif req is None:
                has_ungraded = any(k.nilai is None for k in komp_list)
                uas_status = "unreachable" if has_ungraded else "unavailable"
            else:
                min_uas_needed = round(float(req), 2)
                uas_status = "achievable"
        except ValueError:
            uas_status = "unavailable"

        return {
            "has_data": True,
            "final_score": final_score,
            "letter_grade": letter_grade,
            "grade_point": grade_point,
            "total_weight": round(bobot_terhitung, 2),
            "min_uas_needed": min_uas_needed,
            "uas_status": uas_status,
            "warnings": warnings,
        }

    def summarize_courses(self, courses: List[Dict[str, Any]]) -> Dict[str, Any]:
        hook = TEAM_BACKEND_HOOKS.get("summarize_courses")
        if callable(hook):
            return hook(courses=courses, grade_scale=self.grade_scale)

        dist_map: Dict[str, Dict[str, Any]] = {
            item["huruf"]: {"huruf": item["huruf"], "jumlah_mk": 0, "total_sks": 0}
            for item in self.grade_scale
        }

        if not courses:
            return {
                "has_data": False,
                "total_courses": 0,
                "total_sks": 0,
                "passed_sks": 0,
                "current_ipk": None,
                "grade_distribution": list(dist_map.values()),
            }

        total_sks = 0
        riwayat_ipk: List[Tuple[int, str]] = []

        for course in courses:
            norm = self.normalize_course_record(course)
            if not norm:
                continue
            sks = int(norm["sks"])
            total_sks += sks
            huruf = norm.get("huruf_mutu")

            if huruf and huruf in dist_map:
                dist_map[huruf]["jumlah_mk"] += 1
                dist_map[huruf]["total_sks"] += sks
                if norm["db_status"] == "lulus":
                    riwayat_ipk.append((sks, huruf))

        ipk_raw = hitung_ipk(riwayat_ipk)
        current_ipk = round(float(ipk_raw), 2) if riwayat_ipk else None

        try:
            progres = hitung_sisa_sks(riwayat_ipk, target_sks=TARGET_SKS_DEFAULT)
            passed_sks = int(progres["sks_lulus"])
        except ValueError:
            passed_sks = 0

        return {
            "has_data": True,
            "total_courses": len(courses),
            "total_sks": total_sks,
            "passed_sks": passed_sks,
            "current_ipk": current_ipk,
            "grade_distribution": list(dist_map.values()),
        }

    def plan_graduation(
        self,
        courses: List[Dict[str, Any]],
        semester_plans: List[Dict[str, Any]],
        required_sks: int = TARGET_SKS_DEFAULT,
    ) -> Dict[str, Any]:
        hook = TEAM_BACKEND_HOOKS.get("plan_graduation")
        if callable(hook):
            return hook(
                courses=courses,
                semester_plans=semester_plans,
                required_sks=required_sks,
                grade_scale=self.grade_scale,
            )

        req_sks = int(required_sks) if int(required_sks) > 0 else TARGET_SKS_DEFAULT
        has_courses = len(courses) > 0
        has_plans = len(semester_plans) > 0

        if not has_courses and not has_plans:
            return {
                "has_data": False,
                "completed_sks": None,
                "planned_sks": None,
                "remaining_sks": None,
                "projected_ipk": None,
                "estimated_graduation_semester": None,
                "timeline": [],
            }

        riwayat_lulus: List[Tuple[int, str]] = []
        for c in courses:
            norm = self.normalize_course_record(c)
            if norm and norm.get("huruf_mutu") and norm["db_status"] == "lulus":
                riwayat_lulus.append((int(norm["sks"]), str(norm["huruf_mutu"])))

        ringkasan_awal = ringkasan_kelulusan(
            riwayat_lulus,
            target_sks=req_sks,
            sks_per_semester=20,
        )
        completed_sks = int(ringkasan_awal["sks_lulus"])
        cumulative_sks = completed_sks
        planned_sks = 0

        rencana_tuples: List[Tuple[int, str]] = []
        timeline: List[Dict[str, Any]] = []
        est_grad_label: Optional[str] = (
            "Memenuhi Syarat SKS" if completed_sks >= req_sks else None
        )

        for idx, plan in enumerate(semester_plans, start=1):
            sem_label = str(plan.get("semester") or f"Semester +{idx}")
            sks_sem = int(plan.get("rencana_sks") or 0)
            ips_val = safe_float(plan.get("target_ips"), None)

            planned_sks += sks_sem
            cumulative_sks += sks_sem

            if ips_val is not None and sks_sem > 0:
                clamped_ips = max(0.0, min(4.0, float(ips_val)))
                ordered_scale = sorted(self.grade_scale, key=lambda r: float(r["bobot"]))
                closest = min(ordered_scale, key=lambda r: abs(float(r["bobot"]) - clamped_ips))
                rencana_tuples.append((sks_sem, str(closest["huruf"])))

            sim = simulasi_ipk(riwayat_lulus, rencana_tuples)
            ipk_proj = round(float(sim["ipk_proyeksi"]), 2) if (riwayat_lulus or rencana_tuples) else None

            timeline.append(
                {
                    "label": sem_label,
                    "sks_semester": sks_sem,
                    "akumulasi_sks": cumulative_sks,
                    "ips": round(float(ips_val), 2) if ips_val is not None else None,
                    "ipk_proyeksi": ipk_proj,
                }
            )

            if est_grad_label is None and cumulative_sks >= req_sks:
                est_grad_label = sem_label

        remaining_sks = max(0, req_sks - cumulative_sks)
        if est_grad_label is None and remaining_sks > 0:
            est_grad_label = f"Belum tercukupi (-{remaining_sks} SKS)"

        sim_akhir = simulasi_ipk(riwayat_lulus, rencana_tuples)
        projected_ipk = (
            round(float(sim_akhir["ipk_proyeksi"]), 2)
            if (riwayat_lulus or rencana_tuples)
            else None
        )

        return {
            "has_data": True,
            "completed_sks": completed_sks,
            "planned_sks": planned_sks,
            "remaining_sks": remaining_sks,
            "projected_ipk": projected_ipk,
            "estimated_graduation_semester": est_grad_label,
            "timeline": timeline,
        }

    def required_ips_for_target(
        self,
        courses: List[Dict[str, Any]],
        sks_rencana: int,
        target_ipk: float,
    ) -> Optional[float]:
        riwayat = [
            (int(norm["sks"]), str(norm["huruf_mutu"]))
            for c in courses
            if (norm := self.normalize_course_record(c))
            and norm.get("huruf_mutu")
            and norm["db_status"] == "lulus"
        ]
        return target_ips_dibutuhkan(riwayat, sks_rencana=sks_rencana, target_ipk=target_ipk)

    @staticmethod
    def get_optional_sample_data() -> Dict[str, Any]:
        return {
            "courses": [
                {"kode": "IF101", "nama": "Algoritma & Pemrograman", "sks": 4, "semester": 1, "nilai_angka": 88.0, "huruf_mutu": "A", "bobot_mutu": 4.00, "status": "Lulus", "db_status": "lulus"},
                {"kode": "IF102", "nama": "Matematika Diskrit", "sks": 3, "semester": 1, "nilai_angka": 81.5, "huruf_mutu": "A-", "bobot_mutu": 3.70, "status": "Lulus", "db_status": "lulus"},
                {"kode": "IF201", "nama": "Struktur Data", "sks": 4, "semester": 2, "nilai_angka": 77.0, "huruf_mutu": "B+", "bobot_mutu": 3.30, "status": "Lulus", "db_status": "lulus"},
                {"kode": "IF204", "nama": "Basis Data", "sks": 3, "semester": 3, "nilai_angka": 86.0, "huruf_mutu": "A", "bobot_mutu": 4.00, "status": "Lulus", "db_status": "lulus"},
                {"kode": "IF302", "nama": "Rekayasa Perangkat Lunak", "sks": 3, "semester": 4, "nilai_angka": 74.0, "huruf_mutu": "B", "bobot_mutu": 3.00, "status": "Lulus", "db_status": "lulus"},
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


# ==============================================================================
# 3. TEMA GLOBAL (FROSTED GLASS, TOPBAR, GRADIENT MESH)
# ==============================================================================


def inject_global_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

        :root {
            --bg-base: #F8FAFC;
            --bg-pure: #FFFFFF;
            --mesh-cyan-1: #BAE6FD;
            --mesh-cyan-2: #7DD3FC;
            --mesh-lav-1: #C7D2FE;
            --mesh-lav-2: #DDD6FE;
            --accent-blue: #3B82F6;
            --accent-cornflower: #4F86F7;
            --text-heading: #0F172A;
            --text-muted: #64748B;
            --glass-surface: rgba(255, 255, 255, 0.7);
            --glass-border: rgba(255, 255, 255, 0.85);
        }

        html {
            scroll-behavior: smooth;
        }

        .stApp {
            font-family: 'DM Sans', sans-serif;
            color: var(--text-heading);
            background-color: var(--bg-base);
            background-image:
                radial-gradient(circle at 8% 12%, rgba(186, 230, 253, 0.65) 0%, transparent 42%),
                radial-gradient(circle at 92% 38%, rgba(125, 211, 252, 0.45) 0%, transparent 40%),
                radial-gradient(circle at 52% 68%, rgba(199, 210, 254, 0.48) 0%, transparent 46%),
                radial-gradient(circle at 20% 94%, rgba(221, 214, 254, 0.55) 0%, transparent 44%),
                linear-gradient(180deg, #F8FAFC 0%, #FFFFFF 100%);
            background-attachment: fixed;
        }

        .block-container {
            max-width: 1380px;
            padding-top: 4.5rem;
            padding-bottom: 4rem;
        }

        h1, h2, h3, h4 {
            font-family: 'Plus Jakarta Sans', sans-serif;
            color: var(--text-heading);
            letter-spacing: -0.02em;
        }

        .tabular-num, [data-testid="stMetricValue"] {
            font-family: 'JetBrains Mono', monospace !important;
            font-variant-numeric: tabular-nums;
        }

        /* Scroll Progress Bar */
        #scroll-progress-bar {
            position: fixed;
            top: 0;
            left: 0;
            height: 3px;
            width: 0%;
            background: linear-gradient(90deg, #3B82F6, #7DD3FC);
            z-index: 99999;
            transition: width 100ms ease-out;
        }

        /* Sticky Glass Top Navigation */
        .glass-topbar {
            position: fixed;
            top: 3px;
            left: 0;
            right: 0;
            z-index: 99990;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 2rem;
            padding: 0.75rem 2rem;
            background: rgba(255, 255, 255, 0.72);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border-bottom: 1px solid rgba(255, 255, 255, 0.85);
            box-shadow: 0 4px 24px rgba(15, 23, 42, 0.04);
        }

        .glass-topbar-brand {
            display: inline-flex;
            align-items: center;
            gap: 0.6rem;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-weight: 800;
            font-size: 1.08rem;
            color: #0F172A;
            text-decoration: none;
            white-space: nowrap;
        }

        .glass-topbar-links {
            display: flex;
            align-items: center;
            gap: 1.75rem;
        }

        .glass-topbar-links a {
            font-size: 0.9rem;
            font-weight: 500;
            color: #64748B;
            text-decoration: none;
            white-space: nowrap;
            transition: color 160ms ease;
        }

        .glass-topbar-links a:hover {
            color: #0F172A;
        }

        .glass-topbar-cta {
            background: #3B82F6;
            color: #FFFFFF !important;
            padding: 0.5rem 1.15rem;
            border-radius: 9999px;
            font-size: 0.85rem;
            font-weight: 600;
            text-decoration: none;
            white-space: nowrap;
            box-shadow: 0 6px 18px rgba(59, 130, 246, 0.25);
            transition: background 160ms ease, transform 160ms ease;
        }

        .glass-topbar-cta:hover {
            background: #2563EB;
            transform: translateY(-1px);
            box-shadow: 0 8px 22px rgba(59, 130, 246, 0.34), 0 0 14px rgba(125, 211, 252, 0.35);
        }

        .glass-topbar-cta:active {
            transform: scale(0.96);
            box-shadow: 0 4px 14px rgba(59, 130, 246, 0.38), 0 0 18px rgba(79, 134, 247, 0.45);
        }

        .glass-topbar-cta.is-hidden {
            opacity: 0;
            visibility: hidden;
            pointer-events: none;
            transform: scale(0.95);
        }

        /* Frosted Glass Cards */
        .glass-card {
            background: rgba(255, 255, 255, 0.7);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.88);
            border-radius: 20px;
            padding: 1.5rem;
            box-shadow: 0 10px 30px rgba(15, 23, 42, 0.05);
            transition: transform 220ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 220ms cubic-bezier(0.16, 1, 0.3, 1), border-color 220ms ease;
        }

        .glass-card:hover {
            transform: translateY(-4px);
            border-color: rgba(125, 211, 252, 0.72);
            box-shadow: 0 20px 44px rgba(59, 130, 246, 0.13), 0 0 24px rgba(125, 211, 252, 0.22);
        }

        .empty-state-box {
            background: rgba(255, 255, 255, 0.68);
            backdrop-filter: blur(12px);
            border: 1px dashed rgba(100, 116, 139, 0.28);
            border-radius: 18px;
            padding: 2.25rem 1.5rem;
            text-align: center;
            color: #64748B;
        }

        /* Modern Frosted Glass Frame for Plotly Charts */
        [data-testid="stPlotlyChart"] {
            background: linear-gradient(135deg, rgba(255, 255, 255, 0.74), rgba(224, 242, 254, 0.36), rgba(238, 242, 255, 0.36));
            backdrop-filter: blur(14px);
            -webkit-backdrop-filter: blur(14px);
            border: 1px solid rgba(255, 255, 255, 0.88);
            border-radius: 20px;
            padding: 0.75rem;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.92), 0 12px 30px rgba(59, 130, 246, 0.07);
        }

        /* Pill Primary & Secondary Buttons with Press-Shrink + Glow */
        div.stButton > button {
            transition: transform 150ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 180ms cubic-bezier(0.16, 1, 0.3, 1), filter 160ms ease !important;
        }

        div.stButton > button:hover {
            box-shadow: 0 8px 22px rgba(59, 130, 246, 0.28), 0 0 14px rgba(125, 211, 252, 0.3) !important;
        }

        div.stButton > button:active {
            transform: scale(0.96) !important;
            box-shadow: 0 4px 14px rgba(59, 130, 246, 0.36), 0 0 18px rgba(79, 134, 247, 0.44) !important;
        }

        div.stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #3B82F6, #4F86F7);
            border: none;
            border-radius: 9999px;
            padding: 0.55rem 1.4rem;
            font-weight: 600;
            color: #FFFFFF;
            box-shadow: 0 8px 20px rgba(59, 130, 246, 0.24);
        }

        div.stButton > button[kind="secondary"] {
            background: rgba(255, 255, 255, 0.75);
            border: 1px solid rgba(203, 213, 225, 0.8);
            border-radius: 9999px;
            color: #0F172A;
            font-weight: 600;
        }

        /* Sidebar Glass Styling */
        section[data-testid="stSidebar"] {
            background: rgba(248, 250, 252, 0.86);
            backdrop-filter: blur(12px);
            border-right: 1px solid rgba(226, 232, 240, 0.8);
        }

        @media (prefers-reduced-motion: reduce) {
            html { scroll-behavior: auto; }
            .glass-card, .glass-card:hover, .glass-topbar-cta, .glass-topbar-cta:active, div.stButton > button, div.stButton > button:active {
                transform: none !important;
                transition: none !important;
            }
        }
        </style>

        <div id="scroll-progress-bar"></div>
        <nav class="glass-topbar" aria-label="Navigasi Utama">
            <a href="#hero-section" class="glass-topbar-brand">
                <svg width="28" height="28" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                    <defs>
                        <linearGradient id="stGradlyBg" x1="0" y1="0" x2="36" y2="36" gradientUnits="userSpaceOnUse">
                            <stop offset="0%" stop-color="#1E3A8A"/>
                            <stop offset="55%" stop-color="#3B82F6"/>
                            <stop offset="100%" stop-color="#7DD3FC"/>
                        </linearGradient>
                    </defs>
                    <rect x="2" y="2" width="32" height="32" rx="10" fill="url(#stGradlyBg)"/>
                    <path d="M10 23.5L16.2 17.5L20 20.5L26 13" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M21.5 13H26V17.5" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                    <circle cx="10" cy="23.5" r="2" fill="#BAE6FD"/>
                </svg>
                <span>Gradly</span>
            </a>
            <div class="glass-topbar-links">
                <a href="#hero-section">Beranda</a>
                <a href="#workspace-section">Ringkasan Fitur</a>
                <a href="#workspace-section">Workspace</a>
            </div>
            <a href="#workspace-section" class="glass-topbar-cta">Buka Workspace</a>
        </nav>

        <script>
        (function() {
            const updateProgress = () => {
                const doc = document.documentElement;
                const scrollTop = window.scrollY || doc.scrollTop || 0;
                const scrollHeight = doc.scrollHeight - doc.clientHeight;
                const ratio = scrollHeight > 0 ? Math.min(100, (scrollTop / scrollHeight) * 100) : 0;
                const bar = document.getElementById('scroll-progress-bar');
                if (bar) bar.style.width = ratio + '%';

                const ws = document.getElementById('workspace-section');
                const cta = document.querySelector('.glass-topbar-cta');
                if (ws && cta) {
                    const inWorkspace = ws.getBoundingClientRect().top <= 180;
                    cta.classList.toggle('is-hidden', inWorkspace);
                }
            };
            window.addEventListener('scroll', updateProgress, { passive: true });
            window.addEventListener('resize', updateProgress, { passive: true });
            updateProgress();
        })();
        </script>
        """,
        unsafe_allow_html=True,
    )


# ==============================================================================
# 4. HERO SECTION & MASKOT PANDY
# ==============================================================================


def render_hero_section(
    ipk_display: str = EMPTY_DISPLAY,
    remaining_sks_display: str = EMPTY_DISPLAY,
    prediction_display: str = EMPTY_DISPLAY,
    graduation_display: str = EMPTY_DISPLAY,
    prediction_course_name: str | None = None,
) -> None:
    """Merender Hero Section yang diperlebar beserta Glass Summary Preview Card."""
    ipk_safe = html.escape(ipk_display)
    sks_safe = html.escape(remaining_sks_display)
    pred_safe = html.escape(prediction_display)
    pred_course_safe = html.escape(prediction_course_name or EMPTY_DISPLAY)
    grad_safe = html.escape(graduation_display)

    hero_html = f"""
    <!doctype html>
    <html>
    <head>
      <meta charset="utf-8" />
      <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&family=Plus+Jakarta+Sans:wght@700;800&display=swap" rel="stylesheet" />
      <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ font-family: 'DM Sans', sans-serif; background: transparent; overflow: hidden; }}
        .hero-wrap {{
          position: relative;
          width: 100%;
          min-height: 510px;
          border-radius: 28px 28px 0 0;
          overflow: hidden;
          background: radial-gradient(circle at 18% 20%, #1E3A8A 0%, #0F172A 68%);
          display: flex;
          align-items: center;
          padding: 3.25rem 3.75rem 5.5rem 3.75rem;
        }}
        #vanta-hero-bg {{
          position: absolute;
          inset: 0;
          z-index: 0;
        }}
        .ribbon-layer {{
          position: absolute;
          inset: 0;
          z-index: 1;
          pointer-events: none;
          opacity: 0.92;
          animation: heroRibbonDrift 14s ease-in-out infinite;
        }}
        @keyframes heroRibbonDrift {{
          0%, 100% {{ transform: translate3d(0, 0, 0) scale(1); }}
          50% {{ transform: translate3d(14px, -10px, 0) scale(1.02); }}
        }}
        @keyframes heroCardFloat {{
          0%, 100% {{ transform: translate3d(0, 0, 0); }}
          50% {{ transform: translate3d(0, -8px, 0); }}
        }}
        @keyframes heroFadeUp {{
          from {{ opacity: 0; transform: translate3d(0, 18px, 0); }}
          to {{ opacity: 1; transform: translate3d(0, 0, 0); }}
        }}
        .contrast-overlay {{
          position: absolute;
          inset: 0;
          z-index: 2;
          background: linear-gradient(102deg, rgba(15, 23, 42, 0.78) 0%, rgba(15, 23, 42, 0.42) 55%, rgba(30, 58, 138, 0.35) 100%);
        }}
        .bottom-blend {{
          position: absolute;
          left: 0;
          right: 0;
          bottom: 0;
          height: 120px;
          z-index: 2;
          pointer-events: none;
          background: linear-gradient(to bottom, rgba(15, 23, 42, 0) 0%, rgba(186, 230, 253, 0.36) 55%, #F8FAFC 100%);
        }}
        .hero-grid {{
          position: relative;
          z-index: 3;
          width: 100%;
          display: grid;
          grid-template-columns: 1.28fr 0.92fr;
          gap: 3rem;
          align-items: center;
        }}
        .hero-badge {{
          display: inline-block;
          padding: 0.4rem 0.95rem;
          border-radius: 9999px;
          font-size: 0.8rem;
          font-weight: 600;
          color: #BAE6FD;
          background: rgba(59, 130, 246, 0.18);
          border: 1px solid rgba(125, 211, 252, 0.38);
          backdrop-filter: blur(8px);
          margin-bottom: 1.15rem;
          animation: heroFadeUp 650ms cubic-bezier(0.16, 1, 0.3, 1) both;
        }}
        .hero-title {{
          font-family: 'Plus Jakarta Sans', sans-serif;
          font-size: clamp(2.25rem, 3.6vw, 3.5rem);
          font-weight: 800;
          line-height: 1.08;
          color: #FFFFFF;
          letter-spacing: -0.025em;
          margin-bottom: 1rem;
          animation: heroFadeUp 650ms cubic-bezier(0.16, 1, 0.3, 1) 90ms both;
        }}
        .hero-sub {{
          font-size: 1.02rem;
          line-height: 1.65;
          color: #CBD5E1;
          max-width: 58ch;
          margin-bottom: 1.85rem;
          animation: heroFadeUp 650ms cubic-bezier(0.16, 1, 0.3, 1) 180ms both;
        }}
        .cta-row {{
          display: flex;
          flex-wrap: wrap;
          gap: 0.9rem;
          animation: heroFadeUp 650ms cubic-bezier(0.16, 1, 0.3, 1) 260ms both;
        }}
        .btn-pill-primary {{
          display: inline-block;
          background: linear-gradient(135deg, #3B82F6, #4F86F7);
          color: #FFFFFF;
          text-decoration: none;
          font-weight: 600;
          font-size: 0.95rem;
          padding: 0.8rem 1.65rem;
          border-radius: 9999px;
          box-shadow: 0 10px 26px rgba(59, 130, 246, 0.42);
          transition: transform 150ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 180ms ease, filter 160ms ease;
        }}
        .btn-pill-primary:hover {{
          filter: brightness(1.08);
          box-shadow: 0 12px 30px rgba(59, 130, 246, 0.5), 0 0 18px rgba(125, 211, 252, 0.35);
        }}
        .btn-pill-primary:active {{
          transform: scale(0.96);
          box-shadow: 0 6px 18px rgba(59, 130, 246, 0.45), 0 0 20px rgba(79, 134, 247, 0.45);
        }}
        .btn-pill-secondary {{
          display: inline-block;
          background: rgba(255, 255, 255, 0.12);
          color: #F8FAFC;
          text-decoration: none;
          font-weight: 600;
          font-size: 0.95rem;
          padding: 0.8rem 1.5rem;
          border-radius: 9999px;
          border: 1px solid rgba(186, 230, 253, 0.35);
          backdrop-filter: blur(8px);
          transition: transform 150ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 180ms ease, background 160ms ease;
        }}
        .btn-pill-secondary:hover {{
          background: rgba(255, 255, 255, 0.2);
          box-shadow: 0 8px 22px rgba(59, 130, 246, 0.24), 0 0 14px rgba(125, 211, 252, 0.28);
        }}
        .btn-pill-secondary:active {{
          transform: scale(0.96);
        }}
        .preview-glass {{
          background: rgba(15, 23, 42, 0.48);
          backdrop-filter: blur(16px);
          -webkit-backdrop-filter: blur(16px);
          border: 1px solid rgba(186, 230, 253, 0.28);
          border-radius: 22px;
          padding: 1.65rem;
          box-shadow: 0 20px 50px rgba(15, 23, 42, 0.4), inset 0 1px 0 rgba(255,255,255,0.22);
          transition: transform 240ms cubic-bezier(0.16, 1, 0.3, 1), border-color 220ms ease, box-shadow 240ms ease;
          animation: heroFadeUp 650ms cubic-bezier(0.16, 1, 0.3, 1) 180ms both, heroCardFloat 7s ease-in-out 700ms infinite;
        }}
        .preview-glass:hover {{
          transform: translateY(-4px);
          border-color: rgba(125, 211, 252, 0.55);
          box-shadow: 0 26px 58px rgba(59, 130, 246, 0.24), inset 0 1px 0 rgba(255,255,255,0.28);
        }}
        .preview-title {{
          font-family: 'Plus Jakarta Sans', sans-serif;
          color: #F8FAFC;
          font-size: 1rem;
          font-weight: 700;
          margin-bottom: 0.3rem;
        }}
        .metric-grid {{
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 0.85rem;
        }}
        .metric-cell {{
          background: rgba(255, 255, 255, 0.08);
          border: 1px solid rgba(186, 230, 253, 0.16);
          border-radius: 14px;
          padding: 0.9rem 1rem;
        }}
        .metric-label {{
          font-size: 0.75rem;
          color: #BAE6FD;
          margin-bottom: 0.3rem;
        }}
        .metric-val {{
          font-family: 'JetBrains Mono', monospace;
          font-variant-numeric: tabular-nums;
          font-size: 1.3rem;
          font-weight: 600;
          color: #FFFFFF;
        }}
        .metric-sub {{
          margin-top: 0.28rem;
          font-size: 0.75rem;
          font-weight: 500;
          color: #CBD5E1;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }}
        @media (prefers-reduced-motion: reduce) {{
          .ribbon-layer, .hero-badge, .hero-title, .hero-sub, .cta-row, .preview-glass {{
            animation: none !important;
            transform: none !important;
            opacity: 1 !important;
          }}
        }}
        @media (max-width: 900px) {{
          .hero-wrap {{ padding: 2rem 1.5rem; min-height: auto; }}
          .hero-grid {{ grid-template-columns: 1fr; gap: 1.5rem; }}
        }}
      </style>
    </head>
    <body>
      <div id="hero-section" class="hero-wrap">
        <div id="vanta-hero-bg"></div>
        <svg class="ribbon-layer" viewBox="0 0 1440 520" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <linearGradient id="rib1" x1="0%" y1="15%" x2="100%" y2="85%">
              <stop offset="0%" stop-color="#1E3A8A" stop-opacity="0.1"/>
              <stop offset="45%" stop-color="#3B82F6" stop-opacity="0.58"/>
              <stop offset="78%" stop-color="#7DD3FC" stop-opacity="0.72"/>
              <stop offset="100%" stop-color="#BAE6FD" stop-opacity="0.22"/>
            </linearGradient>
            <linearGradient id="rim1" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stop-color="#3B82F6" stop-opacity="0.15"/>
              <stop offset="55%" stop-color="#7DD3FC" stop-opacity="0.95"/>
              <stop offset="100%" stop-color="#BAE6FD" stop-opacity="0.5"/>
            </linearGradient>
          </defs>
          <path d="M-80,410 C220,250 480,470 840,260 C1120,95 1300,190 1520,65 L1520,220 C1280,315 1080,225 810,370 C470,550 210,360 -80,485 Z" fill="url(#rib1)"/>
          <path d="M-80,410 C220,250 480,470 840,260 C1120,95 1300,190 1520,65" fill="none" stroke="url(#rim1)" stroke-width="2.6"/>
          <path d="M-40,145 C290,30 580,260 940,115 C1190,15 1350,80 1500,25" fill="none" stroke="url(#rim1)" stroke-width="1.6" opacity="0.75"/>
        </svg>
        <div class="contrast-overlay"></div>
        <div class="bottom-blend"></div>
        <div class="hero-grid">
          <div>
            <span class="hero-badge">Perencanaan Akademik &amp; Proyeksi Kelulusan</span>
            <h1 class="hero-title">Plan Your Path, Shape Your Future</h1>
            <p class="hero-sub">
              Simulasikan nilai akhir, susun rencana SKS hingga lulus, dan pantau transkrip secara terpadu.
            </p>
            <div class="cta-row">
              <a href="#workspace-section" target="_top" class="btn-pill-primary">Mulai Perencanaan</a>
              <a href="#workspace-section" target="_top" class="btn-pill-secondary">Jelajahi Ringkasan Fitur</a>
            </div>
          </div>
          <div class="preview-glass">
            <div class="preview-title" style="margin-bottom:1.05rem;">Pratinjau Status Akademik</div>
            <div class="metric-grid">
              <div class="metric-cell">
                <div class="metric-label">Proyeksi IPK</div>
                <div class="metric-val">{ipk_safe}</div>
              </div>
              <div class="metric-cell">
                <div class="metric-label">Sisa SKS Wajib</div>
                <div class="metric-val">{sks_safe}</div>
              </div>
              <div class="metric-cell">
                <div class="metric-label">Prediksi Nilai Akhir</div>
                <div class="metric-val">{pred_safe}</div>
                <div class="metric-sub" title="{pred_course_safe}">{pred_course_safe}</div>
              </div>
              <div class="metric-cell">
                <div class="metric-label">Estimasi Lulus (Tahun)</div>
                <div class="metric-val" style="font-size:1.25rem;">{grad_safe}</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r134/three.min.js"></script>
      <script src="https://cdn.jsdelivr.net/npm/vanta@latest/dist/vanta.waves.min.js"></script>
      <script>
        (function() {{
          const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
          if (!reduced && window.VANTA && window.VANTA.WAVES) {{
            try {{
              window.VANTA.WAVES({{
                el: "#vanta-hero-bg",
                mouseControls: true,
                touchControls: true,
                gyroControls: false,
                minHeight: 490.00,
                minWidth: 200.00,
                scale: 1.00,
                scaleMobile: 1.00,
                color: 0x1e3a8a,
                shininess: 36.00,
                waveHeight: 14.00,
                waveSpeed: 0.55,
                zoom: 0.85
              }});
            }} catch (e) {{}}
          }}
        }})();
      </script>
    </body>
    </html>
    """
    components.html(hero_html, height=530)


PANDY_SVG_FALLBACK = """
<div style="display:flex;justify-content:center;align-items:center;padding:0.5rem 0;">
  <svg width="200" height="200" viewBox="0 0 220 220" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Pandy — The Study Buddy">
    <defs>
      <linearGradient id="pandyBg" x1="20" y1="20" x2="200" y2="200" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stop-color="#E0F2FE"/>
        <stop offset="100%" stop-color="#DBEAFE"/>
      </linearGradient>
    </defs>
    <rect x="14" y="14" width="192" height="192" rx="34" fill="url(#pandyBg)" stroke="#BAE6FD" stroke-width="2"/>
    <circle cx="64" cy="70" r="22" fill="#0F172A"/>
    <circle cx="156" cy="70" r="22" fill="#0F172A"/>
    <ellipse cx="110" cy="118" rx="58" ry="52" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="2"/>
    <ellipse cx="86" cy="112" rx="14" ry="17" transform="rotate(-14 86 112)" fill="#0F172A"/>
    <ellipse cx="134" cy="112" rx="14" ry="17" transform="rotate(14 134 112)" fill="#0F172A"/>
    <circle cx="88" cy="110" r="4.5" fill="#FFFFFF"/>
    <circle cx="132" cy="110" r="4.5" fill="#FFFFFF"/>
    <ellipse cx="110" cy="128" rx="8" ry="5.5" fill="#0F172A"/>
    <path d="M101 138C105 143 115 143 119 138" stroke="#0F172A" stroke-width="3" stroke-linecap="round"/>
    <polygon points="110,44 156,60 110,76 64,60" fill="#1E3A8A"/>
    <rect x="86" y="64" width="48" height="10" rx="4" fill="#3B82F6"/>
    <line x1="150" y1="62" x2="150" y2="88" stroke="#7DD3FC" stroke-width="3" stroke-linecap="round"/>
    <circle cx="150" cy="91" r="4" fill="#3B82F6"/>
  </svg>
</div>
"""


def render_mascot_spotlight() -> None:
    """Segmen setelah Hero: Graduate Smarter with Gradly + maskot Pandy — The Study Buddy."""
    mascot_path = (
        Path(__file__).resolve().parent
        / "src"
        / "assets"
        / "images"
        / "mascot_pandy_buddy_1796478678857.jpg"
    )

    st.markdown('<div class="glass-card" style="margin-top:0.5rem;margin-bottom:1.5rem;">', unsafe_allow_html=True)
    left_col, right_col = st.columns([1.45, 0.85], gap="large")
    with left_col:
        st.caption("Pendamping Akademik Gradly")
        st.markdown("## Graduate Smarter with Gradly")
        st.write(
            "Kenalan dengan **Pandy — The Study Buddy**, maskot panda Gradly yang menemani setiap langkahmu menghitung target nilai ujian, menata beban SKS per semester, dan memantau kelulusan secara terstruktur."
        )
    with right_col:
        if mascot_path.exists():
            st.image(str(mascot_path), width=230)
        else:
            st.markdown(PANDY_SVG_FALLBACK, unsafe_allow_html=True)
        st.markdown("**Pandy — The Study Buddy**")
    st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 5. LOTTIE SLOW-LOOP & FALLBACK SVG UNTUK KARTU DASHBOARD
# ==============================================================================


def _rect_group(
    name: str,
    pos: list[int],
    size: list[int],
    radius: int,
    fill_rgb: list[float],
    opacity: int = 100,
    scale_anim: dict | None = None,
) -> dict:
    return {
        "ty": "gr",
        "nm": name,
        "it": [
            {"ty": "rc", "d": 1, "s": {"a": 0, "k": size}, "p": {"a": 0, "k": [0, 0]}, "r": {"a": 0, "k": radius}},
            {"ty": "fl", "c": {"a": 0, "k": fill_rgb + [1]}, "o": {"a": 0, "k": opacity}},
            {
                "ty": "tr",
                "p": {"a": 0, "k": pos},
                "a": {"a": 0, "k": [0, 0]},
                "s": scale_anim or {"a": 0, "k": [100, 100]},
                "r": {"a": 0, "k": 0},
                "o": {"a": 0, "k": 100},
            },
        ],
    }


def _make_prediction_lottie() -> dict:
    return {
        "v": "5.7.4",
        "fr": 30,
        "ip": 0,
        "op": 120,
        "w": 180,
        "h": 112,
        "nm": "GradePredictionLottie",
        "ddd": 0,
        "assets": [],
        "layers": [
            {
                "ddd": 0,
                "ind": 1,
                "ty": 4,
                "nm": "OrbitTarget",
                "sr": 1,
                "ks": {
                    "o": {"a": 0, "k": 100},
                    "r": {"a": 1, "k": [{"t": 0, "s": [0]}, {"t": 120, "s": [360]}]},
                    "p": {"a": 0, "k": [52, 56, 0]},
                    "a": {"a": 0, "k": [0, 0, 0]},
                    "s": {"a": 0, "k": [100, 100, 100]},
                },
                "shapes": [
                    {
                        "ty": "gr",
                        "nm": "RingOuter",
                        "it": [
                            {"ty": "el", "d": 1, "s": {"a": 0, "k": [64, 64]}, "p": {"a": 0, "k": [0, 0]}},
                            {
                                "ty": "st",
                                "c": {"a": 0, "k": [0.23, 0.51, 0.96, 1]},
                                "o": {"a": 0, "k": 90},
                                "w": {"a": 0, "k": 3.5},
                                "d": [{"n": "d", "nm": "dash", "v": {"a": 0, "k": 14}}, {"n": "g", "nm": "gap", "v": {"a": 0, "k": 8}}],
                            },
                            {"ty": "tr", "p": {"a": 0, "k": [0, 0]}, "a": {"a": 0, "k": [0, 0]}, "s": {"a": 0, "k": [100, 100]}, "r": {"a": 0, "k": 0}, "o": {"a": 0, "k": 100}},
                        ],
                    }
                ],
                "ip": 0,
                "op": 120,
                "st": 0,
            },
            {
                "ddd": 0,
                "ind": 2,
                "ty": 4,
                "nm": "PulseCore",
                "sr": 1,
                "ks": {
                    "o": {"a": 1, "k": [{"t": 0, "s": [45]}, {"t": 60, "s": [95]}, {"t": 120, "s": [45]}]},
                    "r": {"a": 0, "k": 0},
                    "p": {"a": 0, "k": [52, 56, 0]},
                    "a": {"a": 0, "k": [0, 0, 0]},
                    "s": {"a": 1, "k": [{"t": 0, "s": [85, 85, 100]}, {"t": 60, "s": [110, 110, 100]}, {"t": 120, "s": [85, 85, 100]}]},
                },
                "shapes": [
                    {
                        "ty": "gr",
                        "nm": "CoreDot",
                        "it": [
                            {"ty": "el", "d": 1, "s": {"a": 0, "k": [28, 28]}, "p": {"a": 0, "k": [0, 0]}},
                            {"ty": "fl", "c": {"a": 0, "k": [0.49, 0.83, 0.99, 1]}, "o": {"a": 0, "k": 60}},
                            {"ty": "tr", "p": {"a": 0, "k": [0, 0]}, "a": {"a": 0, "k": [0, 0]}, "s": {"a": 0, "k": [100, 100]}, "r": {"a": 0, "k": 0}, "o": {"a": 0, "k": 100}},
                        ],
                    }
                ],
                "ip": 0,
                "op": 120,
                "st": 0,
            },
            {
                "ddd": 0,
                "ind": 3,
                "ty": 4,
                "nm": "ScoreBars",
                "sr": 1,
                "ks": {"o": {"a": 0, "k": 100}, "r": {"a": 0, "k": 0}, "p": {"a": 0, "k": [122, 56, 0]}, "a": {"a": 0, "k": [0, 0, 0]}, "s": {"a": 0, "k": [100, 100, 100]}},
                "shapes": [
                    _rect_group("Bar1", [-18, 10], [12, 30], 4, [0.73, 0.9, 0.99], 95, {"a": 1, "k": [{"t": 0, "s": [100, 75]}, {"t": 60, "s": [100, 105]}, {"t": 120, "s": [100, 75]}]}),
                    _rect_group("Bar2", [0, 2], [12, 46], 4, [0.31, 0.53, 0.97], 95, {"a": 1, "k": [{"t": 0, "s": [100, 105]}, {"t": 60, "s": [100, 78]}, {"t": 120, "s": [100, 105]}]}),
                    _rect_group("Bar3", [18, -5], [12, 60], 4, [0.23, 0.51, 0.96], 100, {"a": 1, "k": [{"t": 0, "s": [100, 82]}, {"t": 60, "s": [100, 108]}, {"t": 120, "s": [100, 82]}]}),
                ],
                "ip": 0,
                "op": 120,
                "st": 0,
            },
        ],
    }


def _make_planner_lottie() -> dict:
    return {
        "v": "5.7.4",
        "fr": 30,
        "ip": 0,
        "op": 120,
        "w": 180,
        "h": 112,
        "nm": "GraduationPlannerLottie",
        "ddd": 0,
        "assets": [],
        "layers": [
            {
                "ddd": 0,
                "ind": 1,
                "ty": 4,
                "nm": "StepStairs",
                "sr": 1,
                "ks": {"o": {"a": 0, "k": 100}, "r": {"a": 0, "k": 0}, "p": {"a": 0, "k": [90, 58, 0]}, "a": {"a": 0, "k": [0, 0, 0]}, "s": {"a": 0, "k": [100, 100, 100]}},
                "shapes": [
                    _rect_group("Step1", [-42, 18], [18, 22], 5, [0.73, 0.9, 0.99], 95, {"a": 1, "k": [{"t": 0, "s": [100, 90]}, {"t": 40, "s": [100, 108]}, {"t": 120, "s": [100, 90]}]}),
                    _rect_group("Step2", [-14, 10], [18, 38], 5, [0.49, 0.83, 0.99], 95, {"a": 1, "k": [{"t": 0, "s": [100, 95]}, {"t": 60, "s": [100, 110]}, {"t": 120, "s": [100, 95]}]}),
                    _rect_group("Step3", [14, 1], [18, 56], 5, [0.23, 0.51, 0.96], 100, {"a": 1, "k": [{"t": 0, "s": [100, 90]}, {"t": 80, "s": [100, 108]}, {"t": 120, "s": [100, 90]}]}),
                    _rect_group("Step4", [42, -7], [18, 72], 5, [0.51, 0.55, 0.97], 95, {"a": 1, "k": [{"t": 0, "s": [100, 88]}, {"t": 95, "s": [100, 106]}, {"t": 120, "s": [100, 88]}]}),
                ],
                "ip": 0,
                "op": 120,
                "st": 0,
            },
            {
                "ddd": 0,
                "ind": 2,
                "ty": 4,
                "nm": "MilestoneBeacon",
                "sr": 1,
                "ks": {
                    "o": {"a": 1, "k": [{"t": 0, "s": [55]}, {"t": 60, "s": [100]}, {"t": 120, "s": [55]}]},
                    "r": {"a": 0, "k": 0},
                    "p": {"a": 1, "k": [{"t": 0, "s": [48, 28, 0]}, {"t": 60, "s": [132, 18, 0]}, {"t": 120, "s": [48, 28, 0]}]},
                    "a": {"a": 0, "k": [0, 0, 0]},
                    "s": {"a": 0, "k": [100, 100, 100]},
                },
                "shapes": [
                    {
                        "ty": "gr",
                        "nm": "BeaconOrb",
                        "it": [
                            {"ty": "el", "d": 1, "s": {"a": 0, "k": [14, 14]}, "p": {"a": 0, "k": [0, 0]}},
                            {"ty": "fl", "c": {"a": 0, "k": [0.23, 0.51, 0.96, 1]}, "o": {"a": 0, "k": 95}},
                            {"ty": "tr", "p": {"a": 0, "k": [0, 0]}, "a": {"a": 0, "k": [0, 0]}, "s": {"a": 0, "k": [100, 100]}, "r": {"a": 0, "k": 0}, "o": {"a": 0, "k": 100}},
                        ],
                    }
                ],
                "ip": 0,
                "op": 120,
                "st": 0,
            },
        ],
    }


def _make_courses_lottie() -> dict:
    return {
        "v": "5.7.4",
        "fr": 30,
        "ip": 0,
        "op": 120,
        "w": 180,
        "h": 112,
        "nm": "CourseCatalogLottie",
        "ddd": 0,
        "assets": [],
        "layers": [
            {
                "ddd": 0,
                "ind": 1,
                "ty": 4,
                "nm": "CardFrame",
                "sr": 1,
                "ks": {"o": {"a": 0, "k": 100}, "r": {"a": 0, "k": 0}, "p": {"a": 0, "k": [90, 56, 0]}, "a": {"a": 0, "k": [0, 0, 0]}, "s": {"a": 0, "k": [100, 100, 100]}},
                "shapes": [
                    _rect_group("SheetBg", [0, 0], [116, 76], 12, [0.73, 0.9, 0.99], 32),
                    _rect_group("Row1", [-6, -18], [84, 10], 5, [0.23, 0.51, 0.96], 95, {"a": 1, "k": [{"t": 0, "s": [90, 100]}, {"t": 60, "s": [104, 100]}, {"t": 120, "s": [90, 100]}]}),
                    _rect_group("Row2", [-12, 0], [72, 10], 5, [0.49, 0.83, 0.99], 95, {"a": 1, "k": [{"t": 0, "s": [104, 100]}, {"t": 60, "s": [86, 100]}, {"t": 120, "s": [104, 100]}]}),
                    _rect_group("Row3", [-8, 18], [80, 10], 5, [0.51, 0.55, 0.97], 90, {"a": 1, "k": [{"t": 0, "s": [88, 100]}, {"t": 60, "s": [102, 100]}, {"t": 120, "s": [88, 100]}]}),
                ],
                "ip": 0,
                "op": 120,
                "st": 0,
            }
        ],
    }


LOTTIE_PRESETS = {
    "prediction": _make_prediction_lottie(),
    "planner": _make_planner_lottie(),
    "courses": _make_courses_lottie(),
}

SVG_FALLBACKS = {
    "prediction": """
        <svg viewBox="0 0 180 112" width="100%" height="104" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="26" y="14" width="128" height="84" rx="16" fill="rgba(59,130,246,0.08)" stroke="#3B82F6" stroke-width="1.5"/>
          <path d="M46 74 L74 50 L96 60 L128 34" stroke="#3B82F6" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="128" cy="34" r="5" fill="#7DD3FC" stroke="#3B82F6" stroke-width="2"/>
        </svg>
    """,
    "planner": """
        <svg viewBox="0 0 180 112" width="100%" height="104" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="26" y="14" width="128" height="84" rx="16" fill="rgba(79,134,247,0.08)" stroke="#4F86F7" stroke-width="1.5"/>
          <rect x="46" y="60" width="14" height="24" rx="4" fill="#BAE6FD"/>
          <rect x="68" y="46" width="14" height="38" rx="4" fill="#7DD3FC"/>
          <rect x="90" y="34" width="14" height="50" rx="4" fill="#3B82F6"/>
          <rect x="112" y="26" width="14" height="58" rx="4" fill="#818CF8"/>
        </svg>
    """,
    "courses": """
        <svg viewBox="0 0 180 112" width="100%" height="104" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="26" y="14" width="128" height="84" rx="16" fill="rgba(125,211,252,0.12)" stroke="#7DD3FC" stroke-width="1.5"/>
          <line x1="48" y1="38" x2="128" y2="38" stroke="#3B82F6" stroke-width="3" stroke-linecap="round"/>
          <line x1="48" y1="56" x2="114" y2="56" stroke="#64748B" stroke-width="2.5" stroke-linecap="round" opacity="0.6"/>
          <line x1="48" y1="74" x2="100" y2="74" stroke="#818CF8" stroke-width="2.5" stroke-linecap="round"/>
        </svg>
    """,
}


def render_slow_lottie(preset_key: str, height: int = 112) -> None:
    """Menjalankan Lottie dalam slow loop (~0.45x) dengan fallback ilustrasi SVG."""
    payload = json.dumps(LOTTIE_PRESETS.get(preset_key, LOTTIE_PRESETS["prediction"]))
    fallback_svg = SVG_FALLBACKS.get(preset_key, SVG_FALLBACKS["prediction"])
    elem_id = f"lottie-{preset_key}"

    lottie_html = f"""
    <div style="display:flex;align-items:center;justify-content:center;width:100%;height:{height}px;overflow:hidden;">
      <div id="{elem_id}" style="width:176px;height:{height}px;"></div>
      <div id="{elem_id}-fallback" style="display:none;width:176px;height:{height}px;">{fallback_svg}</div>
    </div>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/lottie-web/5.12.2/lottie.min.js"></script>
    <script>
      (function() {{
        const container = document.getElementById("{elem_id}");
        const fallback = document.getElementById("{elem_id}-fallback");
        const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        try {{
          if (window.lottie && container) {{
            const anim = window.lottie.loadAnimation({{
              container: container,
              renderer: "svg",
              loop: !reduced,
              autoplay: !reduced,
              animationData: {payload}
            }});
            anim.setSpeed(0.45);
          }} else {{
            throw new Error("Lottie unavailable");
          }}
        }} catch (err) {{
          if (container) container.style.display = "none";
          if (fallback) fallback.style.display = "block";
        }}
      }})();
    </script>
    """
    components.html(lottie_html, height=height + 8)


# ==============================================================================
# 6. PEMBANGUN GRAFIK PLOTLY (FROSTED GLASS)
# ==============================================================================


def _matches_semester_label(label: str, current_semester: Optional[int]) -> bool:
    if current_semester is None:
        return False
    num = extract_semester_number(label)
    return num is not None and num == int(current_semester)


def _apply_glass_layout(fig: go.Figure, title: str, height: int = 420) -> go.Figure:
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(family="Plus Jakarta Sans, sans-serif", size=15, color="#0F172A"),
            x=0.01,
            y=0.96,
            yanchor="top",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.28)",
        separators=".,",
        font=dict(family="DM Sans, sans-serif", color="#64748B", size=12),
        height=height,
        margin=dict(l=56, r=56, t=68, b=92),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.24,
            xanchor="center",
            x=0.5,
            bgcolor="rgba(255,255,255,0.68)",
            bordercolor="rgba(255,255,255,0.95)",
            borderwidth=1,
            font=dict(color="#0F172A", size=12),
        ),
        hoverlabel=dict(
            bgcolor="rgba(255,255,255,0.92)",
            bordercolor="rgba(125,211,252,0.9)",
            font=dict(color="#0F172A", family="DM Sans, sans-serif", size=12),
        ),
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor="rgba(148, 163, 184, 0.16)",
        zeroline=False,
        linecolor="rgba(203, 213, 225, 0.7)",
        tickfont=dict(color="#64748B"),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor="rgba(148, 163, 184, 0.2)",
        zeroline=False,
        linecolor="rgba(203, 213, 225, 0.7)",
        tickfont=dict(color="#64748B"),
    )
    return fig


def build_grade_threshold_chart(
    grade_scale: List[Dict[str, Any]],
    projected_score: Optional[float],
    target_grade: str,
) -> Optional[go.Figure]:
    if projected_score is None:
        return None

    ordered = sorted(grade_scale, key=lambda item: float(item["min_nilai"]))
    letters = [str(item["huruf"]) for item in ordered]
    thresholds = [float(item["min_nilai"]) for item in ordered]
    target_row = next((r for r in ordered if str(r["huruf"]).upper() == target_grade.upper()), None)

    bar_colors = [
        "rgba(59, 130, 246, 0.78)" if str(item["huruf"]).upper() == target_grade.upper() else "rgba(186, 230, 253, 0.45)"
        for item in ordered
    ]
    border_colors = [
        "rgba(125, 211, 252, 0.95)" if str(item["huruf"]).upper() == target_grade.upper() else "rgba(125, 211, 252, 0.85)"
        for item in ordered
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=letters,
            y=thresholds,
            name="Batas Huruf Mutu",
            text=[f"{t:.0f}" for t in thresholds],
            textposition="outside",
            textfont=dict(family="JetBrains Mono, monospace", size=11, color="#475569"),
            cliponaxis=False,
            marker=dict(
                color=bar_colors,
                line=dict(color=border_colors, width=1.5),
                cornerradius=10,
            ),
            hovertemplate="Huruf %{x}<br>Batas Minimal: %{y:.1f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=letters,
            y=[projected_score] * len(letters),
            mode="lines",
            line=dict(color="rgba(59, 130, 246, 0.22)", width=9),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=letters,
            y=[projected_score] * len(letters),
            name=f"Nilai Proyeksi ({projected_score:.2f})",
            mode="lines+markers",
            line=dict(color="#0F172A", width=2.6),
            marker=dict(size=7, color="#3B82F6", line=dict(color="#FFFFFF", width=2)),
            hovertemplate=f"Nilai Proyeksi: {projected_score:.2f}<extra></extra>",
        )
    )
    if target_row is not None:
        target_val = float(target_row["min_nilai"])
        fig.add_trace(
            go.Scatter(
                x=letters,
                y=[target_val] * len(letters),
                name=f"Target {target_grade} ({target_val:.0f})",
                mode="lines",
                line=dict(color="#818CF8", width=2.2, dash="dot"),
                hovertemplate=f"Target {target_grade}: {target_val:.0f}<extra></extra>",
            )
        )

    fig.update_yaxes(range=[0, 112], title_text="Skor (0–100)")
    fig.update_xaxes(title_text="Skala Huruf Mutu")
    return _apply_glass_layout(fig, "Posisi Nilai Proyeksi terhadap Ambang Huruf Mutu")


def build_graduation_projection_chart(
    timeline: List[Dict[str, Any]],
    current_semester: Optional[int] = None,
) -> Optional[go.Figure]:
    if not timeline:
        return None

    labels = [str(item["label"]) for item in timeline]
    ips_vals = [item["ips"] for item in timeline]
    if not any(v is not None for v in ips_vals):
        return None

    matched_indices = [idx for idx, lbl in enumerate(labels) if _matches_semester_label(lbl, current_semester)]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=labels,
            y=ips_vals,
            mode="lines",
            line=dict(color="rgba(59, 130, 246, 0.22)", width=10, shape="spline", smoothing=0.75),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=labels,
            y=ips_vals,
            name="Target IPS",
            mode="lines+markers+text",
            fill="tozeroy",
            fillcolor="rgba(125, 211, 252, 0.22)",
            line=dict(color="#3B82F6", width=3.2, shape="spline", smoothing=0.75),
            text=[f"{v:.2f}" if v is not None else "" for v in ips_vals],
            textposition="top center",
            textfont=dict(family="JetBrains Mono, monospace", size=11, color="#1E3A8A"),
            cliponaxis=False,
            marker=dict(
                size=[12 if idx in matched_indices else 8.5 for idx in range(len(labels))],
                color=["#1D4ED8" if idx in matched_indices else "#3B82F6" for idx in range(len(labels))],
                line=dict(color="#FFFFFF", width=2.2),
            ),
            hovertemplate="%{x}<br>Target IPS: %{y:.2f}<extra></extra>",
        )
    )

    shapes = []
    if matched_indices and current_semester is not None:
        fig.add_trace(
            go.Scatter(
                x=[labels[idx] for idx in matched_indices],
                y=[ips_vals[idx] for idx in matched_indices],
                name=f"Semester Saat Ini (Sem {current_semester})",
                mode="markers",
                marker=dict(
                    size=20,
                    color="rgba(37, 99, 235, 0.18)",
                    line=dict(color="#2563EB", width=2.8),
                ),
                hovertemplate=f"Semester Saat Ini ({current_semester})<br>%{{x}}<br>Target IPS: %{{y:.2f}}<extra></extra>",
            )
        )
        for idx in matched_indices:
            shapes.append(
                dict(
                    type="line",
                    xref="x",
                    yref="y",
                    x0=labels[idx],
                    x1=labels[idx],
                    y0=0,
                    y1=ips_vals[idx] or 0,
                    line=dict(color="rgba(37, 99, 235, 0.45)", width=2, dash="dot"),
                )
            )

    x_range = [-0.8, 0.8] if len(labels) == 1 else [-0.65, len(labels) - 0.35]

    fig.update_yaxes(
        title_text="IPS (0.00–4.00)",
        title_standoff=14,
        ticklen=6,
        tickcolor="rgba(0,0,0,0)",
        tickformat=".2f",
        range=[0, 4.45],
        showgrid=True,
        gridcolor="rgba(148, 163, 184, 0.2)",
    )
    if shapes:
        fig.update_layout(shapes=shapes)

    chart_title = (
        f"Proyeksi IPS per Semester · Sorotan Semester {current_semester}"
        if matched_indices and current_semester is not None
        else "Proyeksi IPS per Semester"
    )
    fig = _apply_glass_layout(fig, chart_title, height=430)
    fig.update_xaxes(range=x_range)
    fig.update_layout(margin=dict(l=68, r=36, t=68, b=96))
    return fig


def build_course_distribution_chart(grade_distribution: List[Dict[str, Any]]) -> Optional[go.Figure]:
    has_any = any((item.get("jumlah_mk") or 0) > 0 for item in grade_distribution)
    if not has_any:
        return None

    letters = [str(d["huruf"]) for d in grade_distribution]
    sks_vals = [int(d.get("total_sks") or 0) for d in grade_distribution]
    mk_vals = [int(d.get("jumlah_mk") or 0) for d in grade_distribution]
    max_val = max([1, *sks_vals, *mk_vals])

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=letters,
            y=sks_vals,
            name="Total SKS",
            text=[str(v) if v > 0 else "" for v in sks_vals],
            textposition="outside",
            textfont=dict(family="JetBrains Mono, monospace", size=11, color="#1E3A8A"),
            cliponaxis=False,
            marker=dict(
                color="rgba(59, 130, 246, 0.70)",
                line=dict(color="rgba(125, 211, 252, 0.95)", width=1.5),
                cornerradius=10,
            ),
            hovertemplate="Huruf %{x}<br>Total SKS: %{y}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=letters,
            y=mk_vals,
            name="Jumlah Mata Kuliah",
            text=[str(v) if v > 0 else "" for v in mk_vals],
            textposition="outside",
            textfont=dict(family="JetBrains Mono, monospace", size=11, color="#4338CA"),
            cliponaxis=False,
            marker=dict(
                color="rgba(129, 140, 248, 0.58)",
                line=dict(color="rgba(199, 210, 254, 0.95)", width=1.5),
                cornerradius=10,
            ),
            hovertemplate="Huruf %{x}<br>Jumlah Mata Kuliah: %{y}<extra></extra>",
        )
    )

    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.14)
    fig.update_xaxes(title_text="Huruf Mutu")
    fig.update_yaxes(title_text="Jumlah", range=[0, int(max_val * 1.24) + 1])
    return _apply_glass_layout(fig, "Distribusi SKS & Jumlah Mata Kuliah per Huruf Mutu")


# ==============================================================================
# 7. KOMPONEN 5 TAB UTAMA WORKSPACE
# ==============================================================================


ASSETS_DIR = Path(__file__).resolve().parent / "src" / "assets" / "images"
FEATURE_ICON_FILES = {
    "prediction": ASSETS_DIR / "icon_grade_prediction_1796477857418.jpg",
    "planner": ASSETS_DIR / "icon_graduation_planner_1796477859437.jpg",
    "courses": ASSETS_DIR / "icon_course_catalog_1796477859159.jpg",
}


def _render_spotlight_kpi_row(items: list[tuple[str, str, str]]) -> None:
    if not items:
        return
    cols = st.columns(len(items))
    for col, (label, value, accent) in zip(cols, items):
        label_safe = html.escape(label)
        value_safe = html.escape(value)
        accent_safe = html.escape(accent)
        card_html = textwrap.dedent(f"""
        <div class="glass-card" style="padding:1rem 1.1rem;margin-bottom:0.85rem;border:1px solid rgba(59,130,246,0.42);background:linear-gradient(135deg,rgba(239,246,255,0.95),rgba(255,255,255,0.94),rgba(224,242,254,0.88));box-shadow:0 12px 30px rgba(59,130,246,0.13);">
            <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:0.8rem;font-weight:700;color:#1E3A8A;margin-bottom:0.55rem;">
                {label_safe}
            </div>
            <div style="background:rgba(255,255,255,0.92);border:1px solid rgba(59,130,246,0.22);border-radius:12px;padding:0.45rem 0.75rem;box-shadow:0 3px 10px rgba(59,130,246,0.06);">
                <div class="tabular-num" style="font-size:1.55rem;font-weight:800;letter-spacing:-0.02em;color:{accent_safe};white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">
                    {value_safe}
                </div>
            </div>
        </div>
        """).strip()
        col.markdown(card_html, unsafe_allow_html=True)


def _render_empty_chart_panel(title: str, description: str) -> None:
    st.markdown(
        f"""
        <div class="empty-state-box">
            <div style="font-family:'Plus Jakarta Sans',sans-serif;font-weight:700;color:#0F172A;font-size:1rem;margin-bottom:0.35rem;">
                {title}
            </div>
            <div style="font-size:0.9rem;color:#64748B;max-width:46ch;margin:0 auto;">
                {description}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_dashboard_visual(preset_key: str) -> None:
    icon_path = FEATURE_ICON_FILES.get(preset_key)
    if icon_path and icon_path.exists():
        c_left, c_mid, c_right = st.columns([0.25, 0.5, 0.25])
        with c_mid:
            st.image(str(icon_path), use_container_width=True)
    else:
        render_slow_lottie(preset_key)


def render_dashboard_tab(
    prediction_res: dict,
    graduation_res: dict,
    course_stats: dict,
) -> None:
    """Tab 1: Ringkasan 3 fitur website dalam 3 kartu glassmorphism."""
    st.markdown("### Ringkasan Workspace Akademik")
    st.caption("Pilih salah satu fitur di bawah untuk mulai menghitung prediksi nilai, merencanakan kelulusan, atau mengelola data mata kuliah.")

    col1, col2, col3 = st.columns(3, gap="large")

    pred_status = (
        f"{format_metric(prediction_res['final_score'])} ({prediction_res['letter_grade']})"
        if prediction_res.get("has_data")
        else EMPTY_DISPLAY
    )
    grad_status = (
        format_metric(graduation_res["remaining_sks"], 0, " SKS")
        if graduation_res.get("has_data")
        else EMPTY_DISPLAY
    )
    course_status = (
        f"{format_metric(course_stats['total_courses'], 0, ' MK')} · {format_metric(course_stats['total_sks'], 0, ' SKS')}"
        if course_stats.get("has_data")
        else EMPTY_DISPLAY
    )

    with col1:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        _render_dashboard_visual("prediction")
        st.markdown("#### Prediksi Nilai Akhir")
        st.caption("Simulasikan bobot komponen nilai serta hitung target minimal ujian untuk meraih huruf mutu incaran.")
        st.metric("Status Prediksi Terakhir", pred_status)
        if st.button("Buka Prediksi Nilai", key="dash_go_pred", type="primary", use_container_width=True):
            st.session_state["active_tab"] = "Prediksi Nilai Akhir"
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with col2:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        _render_dashboard_visual("planner")
        st.markdown("#### Perencana Kelulusan")
        st.caption("Rencanakan beban SKS per semester, pantau sisa SKS wajib, dan proyeksikan tren IPS serta IPK lulus.")
        st.metric("Sisa SKS", grad_status)
        if st.button("Buka Perencana Lulus", key="dash_go_plan", type="primary", use_container_width=True):
            st.session_state["active_tab"] = "Perencana Kelulusan"
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with col3:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        _render_dashboard_visual("courses")
        st.markdown("#### Data Mata Kuliah")
        st.caption("Kelola daftar mata kuliah, filter riwayat semester, dan analisis sebaran SKS serta huruf mutu.")
        st.metric("Total Mata Kuliah & SKS", course_status)
        if st.button("Buka Data Mata Kuliah", key="dash_go_courses", type="primary", use_container_width=True):
            st.session_state["active_tab"] = "Data Mata Kuliah"
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)


def _upsert_prediction_cards(adapter: AcademicIntegrationAdapter, card_indices: list[int]) -> int:
    cards = st.session_state["prediction_cards"]
    courses = st.session_state["courses"]
    saved_count = 0

    for c_idx in card_indices:
        if c_idx < 0 or c_idx >= len(cards):
            continue
        card = cards[c_idx]
        res = adapter.predict_final_score(card["components"], card.get("target_grade", "A"))
        if not res["has_data"] or res["final_score"] is None:
            continue

        sel_idx = card.get("selected_course_idx")
        db_status = "aktif" if res["letter_grade"] == "E" else "lulus"
        display_status = "Mengulang" if res["letter_grade"] == "E" else "Lulus"

        if sel_idx is not None and 0 <= sel_idx < len(courses):
            courses[sel_idx]["nilai_angka"] = res["final_score"]
            courses[sel_idx]["huruf_mutu"] = res["letter_grade"]
            courses[sel_idx]["bobot_mutu"] = res["grade_point"]
            courses[sel_idx]["status"] = display_status
            courses[sel_idx]["db_status"] = db_status
            card["saved"] = True
            saved_count += 1
        else:
            name_text = str(card.get("custom_name") or "").strip() or f"Mata Kuliah #{c_idx + 1}"
            existing_match = next(
                (i for i, item in enumerate(courses) if str(item.get("nama", "")).strip().lower() == name_text.lower()),
                None,
            )
            if existing_match is not None:
                courses[existing_match]["sks"] = int(card.get("sks") or 3)
                courses[existing_match]["semester"] = int(card.get("semester") or 1)
                courses[existing_match]["nilai_angka"] = res["final_score"]
                courses[existing_match]["huruf_mutu"] = res["letter_grade"]
                courses[existing_match]["bobot_mutu"] = res["grade_point"]
                courses[existing_match]["status"] = display_status
                courses[existing_match]["db_status"] = db_status
                card["selected_course_idx"] = existing_match
            else:
                courses.append(
                    {
                        "id": None,
                        "kode": EMPTY_DISPLAY,
                        "nama": name_text,
                        "sks": int(card.get("sks") or 3),
                        "semester": int(card.get("semester") or 1),
                        "nilai_angka": res["final_score"],
                        "huruf_mutu": res["letter_grade"],
                        "bobot_mutu": res["grade_point"],
                        "status": display_status,
                        "db_status": db_status,
                    }
                )
                card["selected_course_idx"] = len(courses) - 1
            card["saved"] = True
            saved_count += 1

    return saved_count


def _new_empty_prediction_card(card_id: str = "card-1") -> dict:
    return {
        "id": card_id,
        "selected_course_idx": None,
        "custom_name": "",
        "sks": 3,
        "semester": 1,
        "target_grade": "A",
        "components": [
            {"nama": "Tugas", "bobot": 25.0, "nilai": None},
            {"nama": "Kuis", "bobot": 15.0, "nilai": None},
            {"nama": "UTS", "bobot": 30.0, "nilai": None},
            {"nama": "Ujian", "bobot": 30.0, "nilai": None},
        ],
        "saved": False,
    }


def render_prediction_tab(adapter: AcademicIntegrationAdapter) -> None:
    """Tab 2: Banyak kartu Prediksi Nilai Akhir + simpan ke Data Mata Kuliah + tepat 1 grafik Plotly."""
    hdr_l, hdr_r = st.columns([3.2, 0.8])
    with hdr_l:
        st.markdown("### Prediksi Nilai Akhir & Target Minimal Ujian")
    with hdr_r:
        if st.button("Hapus Data", key="pred_reset_tab", use_container_width=True):
            st.session_state["prediction_cards"] = [_new_empty_prediction_card("card-1")]
            st.session_state["active_prediction_card_idx"] = 0
            st.session_state["prediction_save_notice"] = None
            st.rerun()
    st.caption("Tambahkan kartu untuk memprediksi beberapa mata kuliah sekaligus, kosongkan nilai ujian bila ingin menghitung skor minimalnya, lalu simpan ke Data Mata Kuliah.")

    cards = st.session_state["prediction_cards"]
    courses = st.session_state["courses"]
    grade_scale = adapter.get_grade_scale()
    grade_options = [str(item["huruf"]) for item in grade_scale]

    top_c1, top_c2, _ = st.columns([1.0, 1.0, 1.4])
    if top_c1.button("＋ Tambah Kartu Matkul", use_container_width=True):
        new_id = f"card-{len(cards) + 1}-{pd.Timestamp.now().value}"
        cards.append(_new_empty_prediction_card(new_id))
        st.session_state["active_prediction_card_idx"] = len(cards) - 1
        st.session_state["prediction_save_notice"] = None
        st.rerun()

    if top_c2.button("Simpan Semua Prediksi", type="primary", use_container_width=True):
        count = _upsert_prediction_cards(adapter, list(range(len(cards))))
        if count > 0:
            st.session_state["prediction_save_notice"] = (
                f"{count} hasil prediksi mata kuliah berhasil disimpan ke Data Mata Kuliah."
            )
            st.rerun()
        else:
            st.warning("Isi minimal satu nilai komponen pada kartu yang ingin disimpan.")

    if st.session_state.get("prediction_save_notice"):
        st.success(st.session_state["prediction_save_notice"])

    left_col, right_col = st.columns([1.08, 1.12], gap="large")

    with left_col:
        for c_idx, card in enumerate(cards):
            card_id = card["id"]
            st.markdown('<div class="glass-card" style="margin-bottom:1rem;">', unsafe_allow_html=True)
            hdr1, hdr2, hdr3 = st.columns([1.4, 1.0, 0.45])
            status_badge = " · ✓ Tersimpan" if card.get("saved") else ""
            hdr1.markdown(f"**Matkul #{c_idx + 1}**{status_badge}")
            is_active = st.session_state.get("active_prediction_card_idx", 0) == c_idx
            if hdr2.button(
                "Aktif di Grafik" if is_active else "Lihat Grafik",
                key=f"focus_card_{card_id}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                st.session_state["active_prediction_card_idx"] = c_idx
                st.rerun()
            if len(cards) > 1 and hdr3.button("✕", key=f"del_card_{card_id}", help="Hapus kartu matkul"):
                cards.pop(c_idx)
                st.session_state["active_prediction_card_idx"] = max(
                    0, min(st.session_state.get("active_prediction_card_idx", 0), len(cards) - 1)
                )
                st.rerun()

            course_options = ["Input Manual / Mata Kuliah Baru"] + [
                f"{idx}::{(c['kode'] + ' — ') if c['kode'] != EMPTY_DISPLAY else ''}{c['nama']} ({c['sks']} SKS)"
                for idx, c in enumerate(courses)
            ]
            current_sel_idx = card.get("selected_course_idx")
            default_opt_idx = (
                current_sel_idx + 1
                if (current_sel_idx is not None and 0 <= current_sel_idx < len(courses))
                else 0
            )

            sel_c, tgt_c = st.columns([1.55, 0.85])
            selected_option = sel_c.selectbox(
                "Pilih Mata Kuliah",
                options=course_options,
                index=default_opt_idx,
                format_func=lambda opt: opt.split("::", 1)[1] if "::" in opt else opt,
                key=f"card_course_{card_id}",
            )
            new_sel_idx = int(selected_option.split("::", 1)[0]) if "::" in selected_option else None
            if new_sel_idx != card.get("selected_course_idx"):
                card["selected_course_idx"] = new_sel_idx
                card["saved"] = False

            cur_target = card.get("target_grade", "A")
            target_idx = grade_options.index(cur_target) if cur_target in grade_options else 0
            card["target_grade"] = tgt_c.selectbox(
                "Target Indeks",
                options=grade_options,
                index=target_idx,
                key=f"card_target_{card_id}",
            )

            if new_sel_idx is None:
                m_name, m_sks, m_sem = st.columns([1.6, 0.65, 0.65])
                card["custom_name"] = m_name.text_input(
                    "Nama Mata Kuliah",
                    value=str(card.get("custom_name", "")),
                    placeholder="Misal: Kecerdasan Buatan",
                    key=f"card_cname_{card_id}",
                )
                card["sks"] = int(
                    m_sks.number_input("SKS", min_value=1, max_value=10, value=int(card.get("sks") or 3), key=f"card_sks_{card_id}")
                )
                card["semester"] = int(
                    m_sem.number_input("Sem", min_value=1, max_value=14, value=int(card.get("semester") or 1), key=f"card_sem_{card_id}")
                )

            updated_components = []
            for idx, comp in enumerate(card["components"]):
                c1, c2, c3, c4 = st.columns([1.4, 0.9, 1.1, 0.45])
                nama = c1.text_input("Komponen", value=str(comp.get("nama", "")), key=f"comp_name_{card_id}_{idx}", label_visibility="collapsed")
                bobot = c2.number_input("Bobot %", min_value=0.0, max_value=100.0, value=float(comp.get("bobot") or 0.0), step=5.0, key=f"comp_w_{card_id}_{idx}", label_visibility="collapsed")
                raw_val = "" if comp.get("nilai") is None else str(comp.get("nilai"))
                nilai_txt = c3.text_input("Nilai (0-100)", value=raw_val, placeholder="Kosong (—)", key=f"comp_v_{card_id}_{idx}", label_visibility="collapsed")

                parsed_score = None
                if nilai_txt.strip() != "":
                    parsed_score = safe_float(nilai_txt, None)
                    if parsed_score is None:
                        st.warning(f"Nilai komponen '{nama}' harus berupa angka.")
                if not c4.button("✕", key=f"del_comp_{card_id}_{idx}", help="Hapus komponen"):
                    updated_components.append({"nama": nama, "bobot": bobot, "nilai": parsed_score})
                else:
                    card["components"] = [c for i, c in enumerate(card["components"]) if i != idx]
                    card["saved"] = False
                    st.rerun()

            card["components"] = updated_components
            card_res = adapter.predict_final_score(card["components"], card["target_grade"])

            min_uas_card = (
                EMPTY_DISPLAY
                if not card_res["has_data"] or card_res["min_uas_needed"] is None
                else ("Sudah Tercapai" if card_res["uas_status"] == "already_met" else format_metric(card_res["min_uas_needed"]))
            )
            st.caption(
                f"Nilai: **{format_metric(card_res['final_score']) if card_res['has_data'] else EMPTY_DISPLAY}** · "
                f"Mutu: **{card_res['letter_grade'] if card_res['has_data'] else EMPTY_DISPLAY}** · "
                f"Skor Ujian Dibutuhkan ({card['target_grade']}): **{min_uas_card}**"
            )

            btn1, btn2 = st.columns(2)
            if btn1.button("＋ Tambah Komponen", key=f"add_comp_{card_id}", use_container_width=True):
                card["components"].append({"nama": f"Komponen {len(updated_components)+1}", "bobot": 0.0, "nilai": None})
                card["saved"] = False
                st.rerun()
            if card_res["has_data"] and card_res["final_score"] is not None:
                if btn2.button("Simpan Matkul Ini", key=f"save_card_{card_id}", type="primary", use_container_width=True):
                    if card.get("selected_course_idx") is None and not str(card.get("custom_name") or "").strip():
                        st.warning("Isi nama mata kuliah atau pilih dari daftar sebelum menyimpan.")
                    else:
                        _upsert_prediction_cards(adapter, [c_idx])
                        st.session_state["prediction_save_notice"] = "Hasil prediksi mata kuliah berhasil disimpan ke Data Mata Kuliah."
                        st.rerun()

            for warn in card_res.get("warnings", []):
                st.warning(warn)

            st.markdown("</div>", unsafe_allow_html=True)

    active_idx = min(int(st.session_state.get("active_prediction_card_idx", 0)), max(0, len(cards) - 1))
    active_card = cards[active_idx]
    active_result = adapter.predict_final_score(active_card["components"], active_card["target_grade"])
    sel_course_idx = active_card.get("selected_course_idx")
    if sel_course_idx is not None and 0 <= sel_course_idx < len(courses):
        active_course_label = courses[sel_course_idx]["nama"]
    else:
        active_course_label = str(active_card.get("custom_name") or "").strip() or None

    with right_col:
        final_val_str = format_metric(active_result["final_score"]) if active_result["has_data"] else EMPTY_DISPLAY
        letter_val_str = (active_result["letter_grade"] or EMPTY_DISPLAY) if active_result["has_data"] else EMPTY_DISPLAY
        min_uas_str = (
            EMPTY_DISPLAY
            if not active_result["has_data"] or active_result["min_uas_needed"] is None
            else ("Sudah Tercapai" if active_result["uas_status"] == "already_met" else format_metric(active_result["min_uas_needed"]))
        )
        _render_spotlight_kpi_row(
            [
                ("Nilai Akhir Proyeksi", final_val_str, "#0F172A"),
                ("Indeks Nilai", letter_val_str, "#1D4ED8"),
                (f"Skor Ujian Dibutuhkan ({active_card['target_grade']})", min_uas_str, "#0F172A"),
            ]
        )

        if active_result.get("uas_status") == "unreachable":
            st.info(
                f"Untuk target {active_card['target_grade']}, kebutuhan nilai ujian melebihi 100 atau tidak ada bobot tersisa. Pertimbangkan Target Indeks di bawahnya."
            )

        fig = build_grade_threshold_chart(grade_scale, active_result["final_score"], active_card["target_grade"])
        if fig is not None:
            if active_course_label:
                fig.update_layout(title_text=f"Ambang Huruf Mutu · {active_course_label}")
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            _render_empty_chart_panel(
                "Grafik Ambang Batas Huruf Mutu",
                "Belum ada nilai komponen yang diisi pada kartu aktif. Masukkan minimal satu nilai komponen untuk melihat posisi prediksi terhadap skala A–E.",
            )


def render_planner_tab(adapter: AcademicIntegrationAdapter) -> None:
    """Tab 3: Area kerja Perencana Kelulusan + tepat 1 grafik Plotly Proyeksi IPS."""
    st.markdown("### Perencana SKS & Proyeksi Kelulusan")

    required_sks = int(st.session_state.get("required_sks", TARGET_SKS_DEFAULT))
    plans = st.session_state["semester_plans"]
    courses = st.session_state["courses"]

    left_col, right_col = st.columns([0.95, 1.25], gap="large")

    with left_col:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        sem_c, tot_c = st.columns(2)
        cur_sem_val = sem_c.number_input(
            "Semester saat ini:",
            min_value=1,
            max_value=14,
            value=st.session_state.get("current_semester"),
            step=1,
            placeholder="—",
            key="planner_current_semester_input",
        )
        current_sem = int(cur_sem_val) if cur_sem_val is not None else None
        st.session_state["current_semester"] = current_sem

        total_sks_val = tot_c.number_input(
            "Total SKS",
            min_value=1,
            max_value=240,
            value=required_sks,
            step=1,
            key="planner_total_sks_input",
        )
        required_sks = int(total_sks_val)
        st.session_state["required_sks"] = required_sks

        if current_sem is not None and plans and not any(_matches_semester_label(p["semester"], current_sem) for p in plans):
            st.caption(f"Tambahkan rencana berlabel 'Semester {current_sem}' untuk menyorot posisinya di grafik.")

        st.markdown("##### Rencana Semester")
        with st.form("add_plan_form", clear_on_submit=True):
            sem_name = st.text_input("Label Semester", placeholder="Contoh: Semester 5")
            c1, c2 = st.columns(2)
            sks_plan = c1.number_input("Rencana SKS", min_value=1, max_value=MAX_SKS_PER_SEMESTER, value=20, step=1)
            target_ips = c2.number_input(
                "Target IPS (0.00–4.00)",
                min_value=0.0,
                max_value=4.0,
                value=3.50,
                step=0.05,
                format="%.2f",
            )
            if st.form_submit_button("Tambah Rencana Semester", type="primary", use_container_width=True):
                label = sem_name.strip() or f"Semester {len(plans) + 1}"
                st.session_state["semester_plans"].append(
                    {"semester": label, "rencana_sks": int(sks_plan), "target_ips": float(target_ips)}
                )
                st.rerun()

        if plans:
            for idx, item in enumerate(plans):
                r1, r2, r3, r4 = st.columns([1.4, 0.8, 0.9, 0.45])
                is_current = _matches_semester_label(item["semester"], current_sem)
                r1.write(f"**{item['semester']}** · Saat Ini" if is_current else item["semester"])
                r2.write(f"{item['rencana_sks']} SKS")
                r3.write(f"IPS {item['target_ips']:.2f}")
                if r4.button("✕", key=f"del_plan_{idx}"):
                    st.session_state["semester_plans"] = [p for i, p in enumerate(plans) if i != idx]
                    st.rerun()
        else:
            st.caption("Belum ada rencana semester yang ditambahkan.")

        if st.button("Reset Semua", key="planner_reset_tab", use_container_width=True):
            st.session_state["semester_plans"] = []
            st.session_state["current_semester"] = None
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    grad_res = adapter.plan_graduation(courses, st.session_state["semester_plans"], required_sks)
    est_years_primary, est_years_detail = compute_graduation_years_estimate(
        courses, plans, grad_res, required_sks, current_sem
    )

    with right_col:
        _render_spotlight_kpi_row(
            [
                ("SKS Lulus", format_metric(grad_res["completed_sks"], 0) if grad_res["has_data"] else EMPTY_DISPLAY, "#0F172A"),
                ("Sisa SKS Wajib", format_metric(grad_res["remaining_sks"], 0) if grad_res["has_data"] else EMPTY_DISPLAY, "#0F172A"),
                ("Proyeksi IPK", format_metric(grad_res["projected_ipk"]) if grad_res["has_data"] else EMPTY_DISPLAY, "#1D4ED8"),
            ]
        )

        detail_html = (
            f'<div style="font-size:0.84rem;font-weight:500;color:#475569;margin-top:0.25rem;">{html.escape(str(est_years_detail))}</div>'
            if est_years_detail
            else ""
        )

        grad_card_html = (
            f'<div class="glass-card" style="padding:1.25rem 1.5rem;margin-bottom:1rem;border:1px solid rgba(59,130,246,0.45);background:linear-gradient(120deg,rgba(239,246,255,0.94),rgba(255,255,255,0.9),rgba(224,242,254,0.9));box-shadow:0 14px 34px rgba(59,130,246,0.16);display:flex;align-items:center;justify-content:space-between;gap:1.25rem;flex-wrap:wrap;">'
            f'<div><div style="font-family:\'Plus Jakarta Sans\',sans-serif;font-size:0.95rem;font-weight:700;letter-spacing:0.01em;color:#1E3A8A;">Estimasi Kelulusan (Tahun)</div>{detail_html}</div>'
            f'<div style="background:rgba(255,255,255,0.9);border:1px solid rgba(59,130,246,0.28);border-radius:16px;padding:0.55rem 1.15rem;box-shadow:0 4px 12px rgba(59,130,246,0.08);">'
            f'<div class="tabular-num" style="font-size:2rem;font-weight:800;letter-spacing:-0.02em;color:#1D4ED8;white-space:nowrap;">{html.escape(str(est_years_primary))}</div>'
            f'</div></div>'
        )

        st.markdown(grad_card_html, unsafe_allow_html=True)

        fig = build_graduation_projection_chart(grad_res["timeline"], current_semester=current_sem)
        if fig is not None:
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            _render_empty_chart_panel(
                "Belum Ada Grafik Proyeksi IPS",
                "Tambahkan minimal satu rencana semester di panel kiri agar grafik proyeksi IPS per semester muncul sesuai data Anda.",
            )


def render_courses_tab(adapter: AcademicIntegrationAdapter) -> None:
    """Tab 4: Data Mata Kuliah + tambah/edit/hapus + tepat 1 grafik Plotly 2D distribusi huruf & SKS."""
    hdr_l, hdr_r = st.columns([3.2, 0.8])
    with hdr_l:
        st.markdown("### Data & Distribusi Mata Kuliah")
    with hdr_r:
        if st.button("Hapus Data", key="courses_reset_tab", use_container_width=True):
            st.session_state["courses"] = []
            st.rerun()
    courses = st.session_state["courses"]

    with st.expander("Tambah Mata Kuliah Baru", expanded=len(courses) == 0):
        with st.form("add_course_form", clear_on_submit=True):
            c1, c2, c3, c4, c5 = st.columns([0.9, 1.8, 0.7, 0.8, 1.0])
            kode = c1.text_input("Kode MK", placeholder="IF101")
            nama = c2.text_input("Nama Mata Kuliah", placeholder="Struktur Data")
            sks = c3.number_input("SKS", min_value=1, max_value=12, value=3, step=1)
            semester = c4.number_input("Semester", min_value=1, max_value=14, value=1, step=1)
            nilai_str = c5.text_input("Nilai Angka", placeholder="Kosong = Rencana")
            if st.form_submit_button("Simpan Mata Kuliah", type="primary"):
                normalized = adapter.normalize_course_record(
                    {
                        "kode": kode,
                        "nama": nama,
                        "sks": sks,
                        "semester": semester,
                        "nilai_angka": nilai_str if nilai_str.strip() else None,
                    }
                )
                if normalized:
                    st.session_state["courses"].append(normalized)
                    st.rerun()
                else:
                    st.warning("Pastikan nama mata kuliah diisi dan SKS lebih dari 0.")

    if courses:
        with st.expander("Edit / Hapus Mata Kuliah Tersimpan", expanded=False):
            edit_options = list(range(len(courses)))
            sel_edit_idx = st.selectbox(
                "Pilih mata kuliah yang ingin diubah",
                options=edit_options,
                format_func=lambda idx: (
                    f"{(courses[idx]['kode'] + ' — ') if courses[idx]['kode'] != EMPTY_DISPLAY else ''}"
                    f"{courses[idx]['nama']} (Sem {courses[idx]['semester']}, {courses[idx]['sks']} SKS)"
                ),
                key="select_course_to_edit",
            )
            target_course = courses[sel_edit_idx]
            with st.form(f"edit_course_form_{sel_edit_idx}"):
                e1, e2, e3, e4, e5 = st.columns([0.9, 1.8, 0.7, 0.8, 1.0])
                e_kode = e1.text_input(
                    "Kode MK",
                    value="" if target_course["kode"] == EMPTY_DISPLAY else str(target_course["kode"]),
                )
                e_nama = e2.text_input("Nama Mata Kuliah", value=str(target_course["nama"]))
                e_sks = e3.number_input("SKS", min_value=1, max_value=12, value=int(target_course["sks"]), step=1)
                e_sem = e4.number_input("Semester", min_value=1, max_value=14, value=int(target_course["semester"]), step=1)
                e_nilai = e5.text_input(
                    "Nilai Angka",
                    value="" if target_course.get("nilai_angka") is None else str(target_course["nilai_angka"]),
                    placeholder="Kosong = Rencana",
                )
                btn_save, btn_del = st.columns(2)
                if btn_save.form_submit_button("Simpan Perubahan", type="primary", use_container_width=True):
                    normalized = adapter.normalize_course_record(
                        {
                            "kode": e_kode,
                            "nama": e_nama,
                            "sks": e_sks,
                            "semester": e_sem,
                            "nilai_angka": e_nilai if e_nilai.strip() else None,
                        }
                    )
                    if normalized:
                        st.session_state["courses"][sel_edit_idx] = normalized
                        st.rerun()
                    else:
                        st.warning("Pastikan nama mata kuliah diisi dan SKS lebih dari 0.")
                if btn_del.form_submit_button("Hapus Mata Kuliah", use_container_width=True):
                    st.session_state["courses"].pop(sel_edit_idx)
                    st.rerun()

    f1, f2, f3 = st.columns([1.6, 0.9, 0.9])
    search_q = f1.text_input("Cari Kode / Nama Mata Kuliah", placeholder="Ketik kata kunci...")
    sem_options = ["Semua"] + sorted({str(c["semester"]) for c in courses}, key=lambda x: int(x))
    sem_filter = f2.selectbox("Filter Semester", options=sem_options)
    status_options = ["Semua"] + sorted({str(c["status"]) for c in courses})
    status_filter = f3.selectbox("Filter Status", options=status_options)

    filtered = [
        c for c in courses
        if (not search_q.strip() or search_q.lower() in c["nama"].lower() or search_q.lower() in c["kode"].lower())
        and (sem_filter == "Semua" or str(c["semester"]) == sem_filter)
        and (status_filter == "Semua" or c["status"] == status_filter)
    ]

    if filtered:
        df = pd.DataFrame(filtered)
        keep_cols = [col for col in ["kode", "nama", "sks", "semester", "nilai_angka", "huruf_mutu", "bobot_mutu", "status"] if col in df.columns]
        display_df = df[keep_cols].rename(
            columns={
                "kode": "Kode",
                "nama": "Mata Kuliah",
                "sks": "SKS",
                "semester": "Semester",
                "nilai_angka": "Nilai",
                "huruf_mutu": "Huruf",
                "bobot_mutu": "Bobot",
                "status": "Status",
            }
        ).fillna(EMPTY_DISPLAY)
        st.dataframe(display_df, use_container_width=True, hide_index=True)
    else:
        _render_empty_chart_panel(
            "Daftar Mata Kuliah Kosong",
            "Belum ada mata kuliah yang tersimpan atau sesuai filter. Tambahkan manual di atas atau unggah berkas CSV/Excel/Docs melalui tab Kelola Data & Target.",
        )

    stats = adapter.summarize_courses(filtered)
    _render_spotlight_kpi_row(
        [
            ("Total Mata Kuliah", format_metric(stats["total_courses"], 0) if stats["has_data"] else EMPTY_DISPLAY, "#0F172A"),
            ("Total SKS", format_metric(stats["total_sks"], 0) if stats["has_data"] else EMPTY_DISPLAY, "#0F172A"),
            ("IPK Terhitung", format_metric(stats["current_ipk"]) if stats.get("current_ipk") is not None else EMPTY_DISPLAY, "#1D4ED8"),
        ]
    )
    fig = build_course_distribution_chart(stats["grade_distribution"])
    if fig is not None:
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        _render_empty_chart_panel(
            "Grafik Sebaran SKS & Huruf Mutu",
            "Grafik distribusi huruf mutu dan total SKS akan muncul otomatis setelah minimal satu mata kuliah memiliki nilai.",
        )


def render_manage_tab(
    adapter: AcademicIntegrationAdapter,
    new_empty_card_fn: Callable[[str], dict],
    reset_fn: Callable[[], None],
) -> None:
    """Tab 5: Kelola Data & Target."""
    st.markdown("### Kelola Data & Target")
    st.caption(
        "Unggah berkas CSV (.csv), Excel (.xlsx), atau Docs (.docx), atur parameter target kelulusan, dan ekspor seluruh ringkasan akademik agar tersinkronisasi di seluruh tab."
    )

    col_imp, col_tgt, col_exp = st.columns([1.2, 1.0, 0.95], gap="large")

    with col_imp:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("##### Impor & Prasetel Data")
        uploaded = st.file_uploader("Unggah CSV / Excel / Docs Mata Kuliah", type=["csv", "xlsx", "xls", "docx"], key="manage_file_uploader")
        try:
            template_bytes = adapter.export_excel_template()
            st.download_button(
                "Unduh contoh format Excel (.xlsx)",
                data=template_bytes,
                file_name="template_mata_kuliah_gradly.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="manage_download_template",
            )
        except ImportError:
            pass
        if uploaded is not None:
            try:
                loaded_courses = adapter.parse_uploaded_courses(uploaded.name, uploaded.getvalue())
                if loaded_courses:
                    st.session_state["courses"] = loaded_courses
                    st.success(f"Berhasil memuat {len(loaded_courses)} mata kuliah.")
                else:
                    st.warning("Tidak ada baris mata kuliah valid yang ditemukan di berkas.")
            except Exception as exc:
                st.error(f"Gagal membaca berkas: {exc}")

        b1, b2 = st.columns(2)
        if b1.button("Muat Contoh Data", use_container_width=True):
            sample = adapter.get_optional_sample_data()
            st.session_state["courses"] = sample["courses"]
            st.session_state["semester_plans"] = sample["semester_plans"]
            st.session_state["current_semester"] = 5
            sample_card = new_empty_card_fn("card-sample")
            sample_card["selected_course_idx"] = 0
            sample_card["components"] = sample["prediction_components"]
            st.session_state["prediction_cards"] = [sample_card]
            st.session_state["active_prediction_card_idx"] = 0
            st.session_state["prediction_save_notice"] = None
            st.rerun()

        if b2.button("Reset ke Kosong (—)", type="secondary", use_container_width=True):
            reset_fn()
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with col_tgt:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("##### Target Kelulusan")
        st.session_state["required_sks"] = st.number_input(
            "Target SKS Kelulusan",
            min_value=1,
            max_value=240,
            value=int(st.session_state["required_sks"]),
            step=1,
            key="manage_required_sks",
        )
        st.session_state["target_ipk"] = st.number_input(
            "Target IPK Kelulusan",
            min_value=0.0,
            max_value=4.0,
            value=float(st.session_state["target_ipk"]),
            step=0.05,
            format="%.2f",
            key="manage_target_ipk",
        )
        st.markdown("</div>", unsafe_allow_html=True)

    with col_exp:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("##### Ekspor Dokumen")
        st.caption(f"Total mata kuliah saat ini: {len(st.session_state['courses'])} MK")
        try:
            excel_bytes = adapter.export_to_excel(
                st.session_state["courses"],
                st.session_state["semester_plans"],
                int(st.session_state["required_sks"]),
                float(st.session_state["target_ipk"]),
            )
            st.download_button(
                "Ekspor Excel (.xlsx)",
                data=excel_bytes,
                file_name="gradly_akademik.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                type="primary",
            )
        except ImportError:
            st.caption("Pasang `openpyxl` untuk mengaktifkan ekspor Excel (.xlsx).")

        try:
            docx_bytes = adapter.export_to_docx(
                st.session_state["courses"],
                st.session_state["semester_plans"],
                int(st.session_state["required_sks"]),
                float(st.session_state["target_ipk"]),
            )
            st.download_button(
                "Ekspor Docs (.docx)",
                data=docx_bytes,
                file_name="gradly_akademik.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        except ImportError:
            st.caption("Pasang `python-docx` untuk mengaktifkan ekspor Docs (.docx).")
        st.markdown("</div>", unsafe_allow_html=True)


# ==============================================================================
# 8. INISIALISASI STATE & TITIK MASUK UTAMA APLIKASI STREAMLIT
# ==============================================================================


def _init_empty_state() -> None:
    if "courses" not in st.session_state:
        st.session_state["courses"] = []
    if "semester_plans" not in st.session_state:
        st.session_state["semester_plans"] = []
    if "prediction_cards" not in st.session_state:
        st.session_state["prediction_cards"] = [_new_empty_prediction_card("card-1")]
    if "active_prediction_card_idx" not in st.session_state:
        st.session_state["active_prediction_card_idx"] = 0
    if "prediction_save_notice" not in st.session_state:
        st.session_state["prediction_save_notice"] = None
    if "required_sks" not in st.session_state:
        st.session_state["required_sks"] = TARGET_SKS_DEFAULT
    if "target_ipk" not in st.session_state:
        st.session_state["target_ipk"] = 3.50
    if "current_semester" not in st.session_state:
        st.session_state["current_semester"] = None
    if "active_tab" not in st.session_state:
        st.session_state["active_tab"] = "Dashboard"


def _reset_all_data() -> None:
    st.session_state["courses"] = []
    st.session_state["semester_plans"] = []
    st.session_state["prediction_cards"] = [_new_empty_prediction_card("card-1")]
    st.session_state["active_prediction_card_idx"] = 0
    st.session_state["prediction_save_notice"] = None
    st.session_state["current_semester"] = None


def main() -> None:
    st.set_page_config(
        page_title="Gradly",
        page_icon=None,
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    _init_empty_state()
    inject_global_styles()
    adapter = AcademicIntegrationAdapter()

    course_stats = adapter.summarize_courses(st.session_state["courses"])
    grad_res = adapter.plan_graduation(
        st.session_state["courses"],
        st.session_state["semester_plans"],
        int(st.session_state["required_sks"]),
    )
    cards = st.session_state["prediction_cards"]
    active_idx = min(int(st.session_state.get("active_prediction_card_idx", 0)), max(0, len(cards) - 1))
    active_card = cards[active_idx] if cards else _new_empty_prediction_card("card-1")
    pred_res = adapter.predict_final_score(
        active_card["components"],
        active_card.get("target_grade", "A"),
    )

    sel_course_idx = active_card.get("selected_course_idx")
    courses_list = st.session_state["courses"]
    if sel_course_idx is not None and 0 <= sel_course_idx < len(courses_list):
        active_course_name = str(courses_list[sel_course_idx].get("nama") or "").strip() or None
    else:
        active_course_name = str(active_card.get("custom_name") or "").strip() or None

    est_years_primary, _ = compute_graduation_years_estimate(
        courses_list,
        st.session_state["semester_plans"],
        grad_res,
        int(st.session_state["required_sks"]),
        st.session_state.get("current_semester"),
    )

    render_hero_section(
        ipk_display=format_metric(grad_res["projected_ipk"]) if grad_res["has_data"] else EMPTY_DISPLAY,
        remaining_sks_display=format_metric(grad_res["remaining_sks"], 0, " SKS") if grad_res["has_data"] else EMPTY_DISPLAY,
        prediction_display=(
            f"{format_metric(pred_res['final_score'])} ({pred_res['letter_grade']})"
            if pred_res["has_data"]
            else EMPTY_DISPLAY
        ),
        graduation_display=est_years_primary,
        prediction_course_name=active_course_name,
    )

    render_mascot_spotlight()

    st.markdown('<div id="workspace-section" style="height:12px;"></div>', unsafe_allow_html=True)
    selected_tab = st.radio(
        "Navigasi Workspace",
        options=TAB_NAMES,
        index=TAB_NAMES.index(st.session_state["active_tab"]),
        horizontal=True,
        label_visibility="collapsed",
    )
    st.session_state["active_tab"] = selected_tab

    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

    if selected_tab == "Dashboard":
        render_dashboard_tab(pred_res, grad_res, course_stats)
    elif selected_tab == "Prediksi Nilai Akhir":
        render_prediction_tab(adapter)
    elif selected_tab == "Perencana Kelulusan":
        render_planner_tab(adapter)
    elif selected_tab == "Data Mata Kuliah":
        render_courses_tab(adapter)
    elif selected_tab == "Kelola Data & Target":
        render_manage_tab(adapter, _new_empty_prediction_card, _reset_all_data)


if __name__ == "__main__":
    main()
