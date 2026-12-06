"""
Titik masuk utama aplikasi Streamlit:
Sistem Prediksi Nilai Akhir dan Perencana Kelulusan Mahasiswa.
"""

from __future__ import annotations

import streamlit as st

from integration.team_adapter import AcademicIntegrationAdapter, EMPTY_DISPLAY, format_metric
from ui.hero import render_hero_section, render_mascot_spotlight
from ui.styles import inject_global_styles
from ui.tabs import (
    render_courses_tab,
    render_dashboard_tab,
    render_planner_tab,
    render_prediction_tab,
)

TAB_NAMES = [
    "Dashboard",
    "Prediksi Nilai Akhir",
    "Perencana Kelulusan",
    "Data Mata Kuliah",
]


def _init_empty_state() -> None:
    """Menginisialisasi state dalam kondisi kosong bersih tanpa data simulasi/dummy."""
    if "courses" not in st.session_state:
        st.session_state["courses"] = []
    if "semester_plans" not in st.session_state:
        st.session_state["semester_plans"] = []
    if "prediction_components" not in st.session_state:
        st.session_state["prediction_components"] = [
            {"nama": "Tugas", "bobot": 25.0, "nilai": None},
            {"nama": "Kuis", "bobot": 15.0, "nilai": None},
            {"nama": "UTS", "bobot": 30.0, "nilai": None},
            {"nama": "Ujian", "bobot": 30.0, "nilai": None},
        ]
    if "required_sks" not in st.session_state:
        st.session_state["required_sks"] = 144
    if "target_ipk" not in st.session_state:
        st.session_state["target_ipk"] = 3.50
    if "active_tab" not in st.session_state:
        st.session_state["active_tab"] = "Dashboard"


def _reset_all_data() -> None:
    st.session_state["courses"] = []
    st.session_state["semester_plans"] = []
    st.session_state["prediction_components"] = [
        {"nama": "Tugas", "bobot": 25.0, "nilai": None},
        {"nama": "Kuis", "bobot": 15.0, "nilai": None},
        {"nama": "UTS", "bobot": 30.0, "nilai": None},
        {"nama": "Ujian", "bobot": 30.0, "nilai": None},
    ]


def main() -> None:
    st.set_page_config(
        page_title="Gradly — Prediksi Nilai Akhir & Perencana Kelulusan",
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    _init_empty_state()
    inject_global_styles()
    adapter = AcademicIntegrationAdapter()

    # ------------------------------------------------------------------
    # Sidebar: Kontrol Global, Muat/Reset Data, dan Parameter Cepat
    # ------------------------------------------------------------------
    with st.sidebar:
        st.markdown("### Kontrol Global")
        st.caption("Unggah berkas Excel (.xlsx) atau Docs (.docx), atau atur parameter kelulusan agar seluruh tab tersinkronisasi.")

        uploaded = st.file_uploader("Unggah Excel / Docs Mata Kuliah", type=["xlsx", "xls", "docx"])
        if uploaded is not None:
            try:
                loaded_courses = adapter.parse_uploaded_courses(uploaded.name, uploaded.getvalue())
                if loaded_courses:
                    st.session_state["courses"] = loaded_courses
                    st.success(f"Berhasil memuat {len(loaded_courses)} mata kuliah.")
                else:
                    st.warning("Tidak ada baris mata kuliah valid yang ditemukan di berkas Excel/Docs.")
            except Exception as exc:
                st.error(f"Gagal membaca berkas: {exc}")

        st.session_state["required_sks"] = st.number_input(
            "Target SKS Kelulusan",
            min_value=1,
            max_value=220,
            value=int(st.session_state["required_sks"]),
            step=1,
        )
        st.session_state["target_ipk"] = st.number_input(
            "Target IPK Kelulusan",
            min_value=0.0,
            max_value=4.0,
            value=float(st.session_state["target_ipk"]),
            step=0.05,
        )

        st.divider()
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

        if st.button("Muat Prasetel Contoh (Opsional)", use_container_width=True):
            sample = adapter.get_optional_sample_data()
            st.session_state["courses"] = sample["courses"]
            st.session_state["semester_plans"] = sample["semester_plans"]
            st.session_state["prediction_components"] = sample["prediction_components"]
            st.rerun()

        if st.button("Reset ke Kosong (—)", type="secondary", use_container_width=True):
            _reset_all_data()
            st.rerun()

    # Hitung agregasi ringkas untuk Hero & Dashboard
    course_stats = adapter.summarize_courses(st.session_state["courses"])
    grad_res = adapter.plan_graduation(
        st.session_state["courses"],
        st.session_state["semester_plans"],
        int(st.session_state["required_sks"]),
    )
    pred_res = adapter.predict_final_score(
        st.session_state["prediction_components"],
        st.session_state.get("target_grade_select", "A"),
    )

    # ------------------------------------------------------------------
    # Hero Section Diperlebar
    # ------------------------------------------------------------------
    render_hero_section(
        ipk_display=format_metric(grad_res["projected_ipk"]) if grad_res["has_data"] else EMPTY_DISPLAY,
        remaining_sks_display=format_metric(grad_res["remaining_sks"], 0, " SKS") if grad_res["has_data"] else EMPTY_DISPLAY,
        prediction_display=(
            f"{format_metric(pred_res['final_score'])} ({pred_res['letter_grade']})"
            if pred_res["has_data"]
            else EMPTY_DISPLAY
        ),
        graduation_display=grad_res["estimated_graduation_semester"] or EMPTY_DISPLAY,
    )

    render_mascot_spotlight()

    # ------------------------------------------------------------------
    # Main Workspace & Navigasi 4 Tab Utama
    # ------------------------------------------------------------------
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


if __name__ == "__main__":
    main()
