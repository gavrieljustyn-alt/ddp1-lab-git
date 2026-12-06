"""
Mesin referensi cadangan (Fallback Reference Engine).

CATATAN INTEGRASI TIM:
Modul ini hanya berfungsi sebagai cadangan agar antarmuka Streamlit tetap dapat
dijalankan dan diuji secara mandiri sebelum modul backend anggota tim dihubungkan.
Seluruh aturan perhitungan (skala huruf mutu, pembulatan, rumus IPK, dan proyeksi
kelulusan) dapat diganti langsung melalui `integration/team_adapter.py` tanpa
mengubah komponen UI maupun grafik Plotly.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

DEFAULT_GRADE_SCALE: List[Dict[str, Any]] = [
    {"huruf": "A", "min_nilai": 85.0, "bobot": 4.00},
    {"huruf": "A-", "min_nilai": 80.0, "bobot": 3.70},
    {"huruf": "B+", "min_nilai": 75.0, "bobot": 3.30},
    {"huruf": "B", "min_nilai": 70.0, "bobot": 3.00},
    {"huruf": "B-", "min_nilai": 65.0, "bobot": 2.70},
    {"huruf": "C+", "min_nilai": 60.0, "bobot": 2.30},
    {"huruf": "C", "min_nilai": 55.0, "bobot": 2.00},
    {"huruf": "D", "min_nilai": 45.0, "bobot": 1.00},
    {"huruf": "E", "min_nilai": 0.0, "bobot": 0.00},
]


def score_to_grade(score: float, grade_scale: Optional[List[Dict[str, Any]]] = None) -> Tuple[str, float]:
    scale = grade_scale or DEFAULT_GRADE_SCALE
    ordered = sorted(scale, key=lambda item: float(item["min_nilai"]), reverse=True)
    for row in ordered:
        if score >= float(row["min_nilai"]):
            return str(row["huruf"]), float(row["bobot"])
    last = ordered[-1]
    return str(last["huruf"]), float(last["bobot"])


def grade_to_point(letter: str, grade_scale: Optional[List[Dict[str, Any]]] = None) -> Optional[float]:
    scale = grade_scale or DEFAULT_GRADE_SCALE
    target = letter.strip().upper()
    for row in scale:
        if str(row["huruf"]).strip().upper() == target:
            return float(row["bobot"])
    return None


def compute_final_score_prediction(
    components: List[Dict[str, Any]],
    target_grade: str,
    uas_component_name: str = "Ujian",
    grade_scale: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    scale = grade_scale or DEFAULT_GRADE_SCALE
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

    warnings: List[str] = []
    total_weight = 0.0
    filled_count = 0
    weighted_sum = 0.0
    uas_weight = 0.0
    non_uas_contribution = 0.0

    for comp in components:
        name = str(comp.get("nama", "")).strip()
        weight = comp.get("bobot")
        score = comp.get("nilai")

        w = float(weight) if weight is not None else 0.0
        total_weight += w

        is_uas = name.lower() in {uas_component_name.strip().lower(), "ujian", "uas"}
        if is_uas:
            uas_weight += w

        if score is not None:
            s = float(score)
            if s < 0 or s > 100:
                warnings.append(f"Nilai '{name or 'Komponen'}' harus berada di rentang 0–100.")
            filled_count += 1
            weighted_sum += (s * w) / 100.0
            if not is_uas:
                non_uas_contribution += (s * w) / 100.0

    if abs(total_weight - 100.0) > 0.01:
        warnings.append(f"Total bobot saat ini {total_weight:.1f}% (harus tepat 100%).")

    if filled_count == 0:
        return {
            "has_data": False,
            "final_score": None,
            "letter_grade": None,
            "grade_point": None,
            "total_weight": total_weight,
            "min_uas_needed": None,
            "uas_status": "empty",
            "warnings": warnings,
        }

    final_score = round(weighted_sum, 2)
    letter_grade, grade_point = score_to_grade(final_score, scale)

    target_row = next(
        (r for r in scale if str(r["huruf"]).upper() == target_grade.strip().upper()),
        None,
    )
    min_uas_needed: Optional[float] = None
    uas_status = "unavailable"
    if target_row is not None and uas_weight > 0:
        threshold = float(target_row["min_nilai"])
        needed = ((threshold - non_uas_contribution) * 100.0) / uas_weight
        min_uas_needed = round(needed, 2)
        if needed <= 0:
            uas_status = "already_met"
        elif needed > 100:
            uas_status = "unreachable"
        else:
            uas_status = "achievable"

    return {
        "has_data": True,
        "final_score": final_score,
        "letter_grade": letter_grade,
        "grade_point": grade_point,
        "total_weight": round(total_weight, 2),
        "min_uas_needed": min_uas_needed,
        "uas_status": uas_status,
        "warnings": warnings,
    }


def compute_course_statistics(
    courses: List[Dict[str, Any]],
    grade_scale: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    scale = grade_scale or DEFAULT_GRADE_SCALE
    if not courses:
        return {
            "has_data": False,
            "total_courses": 0,
            "total_sks": 0,
            "passed_sks": 0,
            "current_ipk": None,
            "grade_distribution": [],
        }

    total_sks = 0
    passed_sks = 0
    graded_sks = 0
    total_quality_points = 0.0
    dist_map: Dict[str, Dict[str, Any]] = {
        str(item["huruf"]): {"huruf": str(item["huruf"]), "jumlah_mk": 0, "total_sks": 0}
        for item in scale
    }

    for course in courses:
        sks = int(course.get("sks") or 0)
        total_sks += sks
        status = str(course.get("status") or "").strip().lower()
        letter = course.get("huruf_mutu")
        point = course.get("bobot_mutu")

        if letter and str(letter) in dist_map:
            dist_map[str(letter)]["jumlah_mk"] += 1
            dist_map[str(letter)]["total_sks"] += sks

        if status in {"lulus", "selesai", "passed"} or (letter and str(letter).upper() != "E"):
            if status != "rencana" and status != "sedang diambil":
                passed_sks += sks

        if point is not None and sks > 0:
            graded_sks += sks
            total_quality_points += float(point) * sks

    current_ipk = round(total_quality_points / graded_sks, 2) if graded_sks > 0 else None

    return {
        "has_data": True,
        "total_courses": len(courses),
        "total_sks": total_sks,
        "passed_sks": passed_sks,
        "current_ipk": current_ipk,
        "grade_distribution": list(dist_map.values()),
    }


def compute_graduation_plan(
    courses: List[Dict[str, Any]],
    semester_plans: List[Dict[str, Any]],
    required_sks: int = 144,
    grade_scale: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    course_stats = compute_course_statistics(courses, grade_scale)
    has_courses = course_stats["has_data"]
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

    completed_sks = int(course_stats["passed_sks"]) if has_courses else 0
    base_points = 0.0
    base_graded_sks = 0
    for course in courses:
        sks = int(course.get("sks") or 0)
        point = course.get("bobot_mutu")
        if point is not None and sks > 0:
            base_graded_sks += sks
            base_points += float(point) * sks

    cumulative_sks = completed_sks
    cumulative_points = base_points
    cumulative_graded_sks = base_graded_sks
    timeline: List[Dict[str, Any]] = []

    if has_courses:
        timeline.append(
            {
                "label": "Saat Ini",
                "sks_semester": completed_sks,
                "akumulasi_sks": cumulative_sks,
                "ips": course_stats["current_ipk"],
                "ipk_proyeksi": course_stats["current_ipk"],
            }
        )

    planned_sks = 0
    est_grad_label: Optional[str] = None
    if required_sks > 0 and cumulative_sks >= required_sks:
        est_grad_label = "Memenuhi Syarat SKS"

    for idx, plan in enumerate(semester_plans, start=1):
        sem_label = str(plan.get("semester") or f"Semester +{idx}")
        sks_sem = int(plan.get("rencana_sks") or 0)
        ips_val = plan.get("target_ips")
        ips_float = float(ips_val) if ips_val is not None else None

        planned_sks += sks_sem
        cumulative_sks += sks_sem

        if ips_float is not None and sks_sem > 0:
            cumulative_points += ips_float * sks_sem
            cumulative_graded_sks += sks_sem

        ipk_proj = (
            round(cumulative_points / cumulative_graded_sks, 2)
            if cumulative_graded_sks > 0
            else None
        )

        timeline.append(
            {
                "label": sem_label,
                "sks_semester": sks_sem,
                "akumulasi_sks": cumulative_sks,
                "ips": round(ips_float, 2) if ips_float is not None else None,
                "ipk_proyeksi": ipk_proj,
            }
        )

        if est_grad_label is None and required_sks > 0 and cumulative_sks >= required_sks:
            est_grad_label = sem_label

    remaining_sks = max(0, required_sks - cumulative_sks)
    if est_grad_label is None and remaining_sks > 0:
        est_grad_label = f"Belum tercukupi (-{remaining_sks} SKS)"

    projected_ipk = (
        round(cumulative_points / cumulative_graded_sks, 2)
        if cumulative_graded_sks > 0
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
