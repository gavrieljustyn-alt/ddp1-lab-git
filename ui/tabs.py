"""Komponen tampilan 4 tab utama aplikasi Streamlit."""

from __future__ import annotations

from pathlib import Path
import streamlit as st
import pandas as pd

from integration.team_adapter import AcademicIntegrationAdapter, EMPTY_DISPLAY, format_metric
from ui.charts import (
    build_course_distribution_chart,
    build_grade_threshold_chart,
    build_graduation_projection_chart,
)
from ui.lottie_assets import render_slow_lottie

ASSETS_DIR = Path(__file__).resolve().parent.parent / "src" / "assets" / "images"
FEATURE_ICON_FILES = {
    "prediction": ASSETS_DIR / "icon_grade_prediction_1796477857418.jpg",
    "planner": ASSETS_DIR / "icon_graduation_planner_1796477859437.jpg",
    "courses": ASSETS_DIR / "icon_course_catalog_1796477859159.jpg",
}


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
    """Tab 1: Khusus ringkasan 3 fitur website dalam 3 kartu glassmorphism + ikon gambar & Lottie slow-loop."""
    st.markdown("### Ringkasan Workspace Akademik")
    st.caption("Pilih salah satu fitur di bawah untuk mulai menghitung prediksi nilai, merencanakan kelulusan, atau mengelola data mata kuliah.")

    col1, col2, col3 = st.columns(3, gap="large")

    pred_status = (
        f"{format_metric(prediction_res['final_score'])} ({prediction_res['letter_grade']})"
        if prediction_res.get("has_data")
        else EMPTY_DISPLAY
    )
    grad_status = (
        f"{format_metric(graduation_res['remaining_sks'], 0, ' SKS')} · {graduation_res['estimated_graduation_semester']}"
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
        st.metric("Sisa SKS & Estimasi", grad_status)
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


def render_prediction_tab(adapter: AcademicIntegrationAdapter) -> None:
    """Tab 2: Area kerja Prediksi Nilai Akhir + pilihan mata kuliah + tepat 1 grafik Plotly."""
    st.markdown("### Prediksi Nilai Akhir & Target Minimal Ujian")
    components_list = st.session_state["prediction_components"]
    courses = st.session_state["courses"]
    grade_scale = adapter.get_grade_scale()

    # Pilihan Mata Kuliah yang Ingin Diprediksi
    course_options = ["Input Manual / Simulasi Baru"] + [
        f"{idx}::{(c['kode'] + ' — ') if c['kode'] != EMPTY_DISPLAY else ''}{c['nama']} ({c['sks']} SKS · Sem {c['semester']})"
        for idx, c in enumerate(courses)
    ]
    sel_col1, sel_col2 = st.columns([1.3, 1.0])
    selected_option = sel_col1.selectbox(
        "Pilih Mata Kuliah yang Diprediksi",
        options=course_options,
        format_func=lambda opt: opt.split("::", 1)[1] if "::" in opt else opt,
        key="prediction_selected_course",
    )
    selected_idx = int(selected_option.split("::", 1)[0]) if "::" in selected_option else None
    selected_course = courses[selected_idx] if selected_idx is not None and selected_idx < len(courses) else None

    if selected_course is None:
        custom_name = sel_col2.text_input("Nama Mata Kuliah (Opsional)", placeholder="Misal: Kecerdasan Buatan", key="prediction_custom_course")
        active_course_label = custom_name.strip() or None
    else:
        saved_score = (
            f"{format_metric(selected_course['nilai_angka'])} ({selected_course['huruf_mutu'] or EMPTY_DISPLAY})"
            if selected_course.get("nilai_angka") is not None
            else EMPTY_DISPLAY
        )
        sel_col2.info(f"Mata kuliah terpilih: {selected_course['nama']} · {selected_course['sks']} SKS · Nilai tersimpan: {saved_score}")
        active_course_label = selected_course["nama"]

    left_col, right_col = st.columns([1.05, 1.15], gap="large")

    with left_col:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("##### Komponen Penilaian")
        st.caption("Kosongkan nilai ujian bila ingin menghitung skor minimal ujian untuk mencapai Target Indeks.")

        updated_components = []
        for idx, comp in enumerate(components_list):
            c1, c2, c3, c4 = st.columns([1.4, 0.9, 1.1, 0.45])
            nama = c1.text_input("Komponen", value=str(comp.get("nama", "")), key=f"comp_name_{idx}", label_visibility="collapsed")
            bobot = c2.number_input("Bobot %", min_value=0.0, max_value=100.0, value=float(comp.get("bobot") or 0.0), step=5.0, key=f"comp_w_{idx}", label_visibility="collapsed")
            raw_val = "" if comp.get("nilai") is None else str(comp.get("nilai"))
            nilai_txt = c3.text_input("Nilai (0-100)", value=raw_val, placeholder="Kosong (—)", key=f"comp_v_{idx}", label_visibility="collapsed")

            parsed_score = None
            if nilai_txt.strip() != "":
                try:
                    parsed_score = float(nilai_txt)
                except ValueError:
                    st.warning(f"Nilai komponen '{nama}' harus berupa angka.")
            if not c4.button("✕", key=f"del_comp_{idx}", help="Hapus komponen"):
                updated_components.append({"nama": nama, "bobot": bobot, "nilai": parsed_score})
            else:
                st.session_state["prediction_components"] = [
                    c for i, c in enumerate(components_list) if i != idx
                ]
                st.rerun()

        st.session_state["prediction_components"] = updated_components

        b1, b2 = st.columns(2)
        if b1.button("Tambah Komponen", use_container_width=True):
            st.session_state["prediction_components"].append({"nama": f"Komponen {len(updated_components)+1}", "bobot": 0.0, "nilai": None})
            st.rerun()
        target_grade = b2.selectbox(
            "Target Indeks",
            options=[str(item["huruf"]) for item in grade_scale],
            index=0,
            key="target_grade_select",
        )
        st.markdown("</div>", unsafe_allow_html=True)

    result = adapter.predict_final_score(st.session_state["prediction_components"], target_grade)

    with right_col:
        m1, m2, m3 = st.columns(3)
        m1.metric("Nilai Akhir Proyeksi", format_metric(result["final_score"]) if result["has_data"] else EMPTY_DISPLAY)
        m2.metric("Huruf Mutu", result["letter_grade"] if result["has_data"] else EMPTY_DISPLAY)
        min_uas_str = (
            EMPTY_DISPLAY
            if not result["has_data"] or result["min_uas_needed"] is None
            else ("Sudah Tercapai" if result["uas_status"] == "already_met" else format_metric(result["min_uas_needed"]))
        )
        m3.metric(f"Min. Ujian ({target_grade})", min_uas_str)

        if (
            selected_course is not None
            and selected_idx is not None
            and result["has_data"]
            and result["final_score"] is not None
        ):
            if st.button("Simpan Prediksi ke Mata Kuliah Ini", type="primary"):
                st.session_state["courses"][selected_idx]["nilai_angka"] = result["final_score"]
                st.session_state["courses"][selected_idx]["huruf_mutu"] = result["letter_grade"]
                st.session_state["courses"][selected_idx]["bobot_mutu"] = result["grade_point"]
                st.session_state["courses"][selected_idx]["status"] = "Mengulang" if result["letter_grade"] == "E" else "Lulus"
                st.rerun()

        for warn in result.get("warnings", []):
            st.warning(warn)

        if result.get("uas_status") == "unreachable":
            st.info(f"Untuk target {target_grade}, kebutuhan nilai ujian melebihi 100 ({result['min_uas_needed']:.2f}). Pertimbangkan Target Indeks di bawahnya.")

        fig = build_grade_threshold_chart(grade_scale, result["final_score"], target_grade)
        if fig is not None:
            if active_course_label:
                fig.update_layout(title_text=f"Ambang Huruf Mutu · {active_course_label}")
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            _render_empty_chart_panel(
                "Grafik Ambang Batas Huruf Mutu",
                "Belum ada nilai komponen yang diisi. Masukkan minimal satu nilai komponen untuk melihat posisi prediksi terhadap skala A–E.",
            )


def render_planner_tab(adapter: AcademicIntegrationAdapter) -> None:
    """Tab 3: Area kerja Perencana Kelulusan + tepat 1 grafik Plotly terpadu."""
    st.markdown("### Perencana SKS & Proyeksi Kelulusan")
    required_sks = int(st.session_state.get("required_sks", 144))
    plans = st.session_state["semester_plans"]
    courses = st.session_state["courses"]

    left_col, right_col = st.columns([0.95, 1.25], gap="large")

    with left_col:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("##### Rencana Semester Mendatang")
        with st.form("add_plan_form", clear_on_submit=True):
            sem_name = st.text_input("Label Semester", placeholder="Contoh: Semester 5")
            c1, c2 = st.columns(2)
            sks_plan = c1.number_input("Rencana SKS", min_value=1, max_value=24, value=20, step=1)
            target_ips = c2.number_input("Target IPS (0.00–4.00)", min_value=0.0, max_value=4.0, value=3.50, step=0.05)
            if st.form_submit_button("Tambah Rencana Semester", type="primary", use_container_width=True):
                label = sem_name.strip() or f"Semester +{len(plans) + 1}"
                st.session_state["semester_plans"].append(
                    {"semester": label, "rencana_sks": int(sks_plan), "target_ips": float(target_ips)}
                )
                st.rerun()

        if plans:
            for idx, item in enumerate(plans):
                r1, r2, r3, r4 = st.columns([1.4, 0.8, 0.9, 0.45])
                r1.write(item["semester"])
                r2.write(f"{item['rencana_sks']} SKS")
                r3.write(f"IPS {item['target_ips']:.2f}")
                if r4.button("✕", key=f"del_plan_{idx}"):
                    st.session_state["semester_plans"] = [p for i, p in enumerate(plans) if i != idx]
                    st.rerun()
        else:
            st.caption("Belum ada rencana semester yang ditambahkan.")
        st.markdown("</div>", unsafe_allow_html=True)

    grad_res = adapter.plan_graduation(courses, st.session_state["semester_plans"], required_sks)

    with right_col:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("SKS Lulus", format_metric(grad_res["completed_sks"], 0) if grad_res["has_data"] else EMPTY_DISPLAY)
        m2.metric("Sisa SKS", format_metric(grad_res["remaining_sks"], 0) if grad_res["has_data"] else EMPTY_DISPLAY)
        m3.metric("Proyeksi IPK", format_metric(grad_res["projected_ipk"]) if grad_res["has_data"] else EMPTY_DISPLAY)
        m4.metric("Estimasi Lulus", grad_res["estimated_graduation_semester"] or EMPTY_DISPLAY)

        fig = build_graduation_projection_chart(grad_res["timeline"], required_sks)
        if fig is not None:
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            _render_empty_chart_panel(
                "Grafik Progres SKS & Proyeksi IPS/IPK",
                "Belum ada data mata kuliah maupun rencana semester. Tambahkan rencana semester atau unggah daftar mata kuliah di sidebar.",
            )


def render_courses_tab(adapter: AcademicIntegrationAdapter) -> None:
    """Tab 4: Area kerja Data Mata Kuliah + tepat 1 grafik Plotly distribusi huruf & SKS."""
    st.markdown("### Data & Distribusi Mata Kuliah")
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
        display_df = df.rename(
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
            "Belum ada mata kuliah yang tersimpan atau sesuai filter. Tambahkan manual di atas atau unggah berkas Excel/Docs melalui sidebar.",
        )

    stats = adapter.summarize_courses(filtered)
    fig = build_course_distribution_chart(stats["grade_distribution"])
    if fig is not None:
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        _render_empty_chart_panel(
            "Grafik Sebaran SKS & Huruf Mutu",
            "Grafik distribusi huruf mutu dan total SKS akan muncul otomatis setelah minimal satu mata kuliah memiliki nilai.",
        )
