import math

from services.grading import hitung_ipk
from services.skala import huruf_ke_bobot

TARGET_SKS_DEFAULT = 144
MAX_SKS_PER_SEMESTER = 24


def hitung_sisa_sks(
    riwayat: list[tuple[int, str]],
    target_sks: int = TARGET_SKS_DEFAULT,
) -> dict:
    """Menghitung total SKS lulus, sisa SKS, dan persentase progres kelulusan.

    Mata kuliah bernilai 'E' tetap divalidasi tetapi tidak dihitung sebagai SKS lulus.
    """
    if target_sks <= 0:
        raise ValueError("Target SKS harus lebih dari 0")

    sks_lulus = 0
    for sks, huruf in riwayat:
        if sks <= 0:
            raise ValueError("SKS harus lebih dari 0")
        bobot = huruf_ke_bobot(huruf)
        if bobot > 0.0:
            sks_lulus += sks

    sisa_sks = max(0, target_sks - sks_lulus)
    persentase = min(100.0, round((sks_lulus / target_sks) * 100, 2))

    return {
        "sks_lulus": sks_lulus,
        "target_sks": target_sks,
        "sisa_sks": sisa_sks,
        "persentase": persentase,
    }


def simulasi_ipk(
    riwayat: list[tuple[int, str]],
    rencana: list[tuple[int, str]],
) -> dict:
    """Mensimulasikan perubahan IPK dengan menggabungkan riwayat dan rencana mata kuliah."""
    ipk_sekarang = hitung_ipk(riwayat)
    ipk_proyeksi = hitung_ipk(riwayat + rencana)
    return {
        "ipk_sekarang": ipk_sekarang,
        "ipk_proyeksi": ipk_proyeksi,
        "selisih": ipk_proyeksi - ipk_sekarang,
    }


def target_ips_dibutuhkan(
    riwayat: list[tuple[int, str]],
    sks_rencana: int,
    target_ipk: float,
) -> float | None:
    """Menghitung rata-rata IPS minimal pada sks_rencana agar IPK mencapai target_ipk.

    Returns:
        0.0 jika target sudah pasti tercapai.
        float (0.0-4.0) berupa IPS minimal yang dibutuhkan.
        None jika mustahil (butuh IPS > 4.0).
    """
    if sks_rencana <= 0:
        raise ValueError("SKS rencana harus lebih dari 0")
    if not (0.0 <= target_ipk <= 4.0):
        raise ValueError("Target IPK harus antara 0.0 dan 4.0")

    ipk_lama = hitung_ipk(riwayat)
    total_sks_lama = sum(sks for sks, _ in riwayat)
    total_poin_lama = ipk_lama * total_sks_lama

    total_poin_target = target_ipk * (total_sks_lama + sks_rencana)
    ips_dibutuhkan = (total_poin_target - total_poin_lama) / sks_rencana

    if ips_dibutuhkan <= 0:
        return 0.0
    if ips_dibutuhkan > 4.0:
        return None
    return ips_dibutuhkan


def estimasi_semester_lulus(
    sisa_sks: int,
    sks_per_semester: int = 20,
) -> int:
    """Menghitung estimasi jumlah semester yang dibutuhkan untuk menyelesaikan sisa SKS."""
    if sisa_sks < 0:
        raise ValueError("Sisa SKS tidak boleh negatif")
    if not (0 < sks_per_semester <= MAX_SKS_PER_SEMESTER):
        raise ValueError(
            f"SKS per semester harus antara 1 sampai {MAX_SKS_PER_SEMESTER}")
    if sisa_sks == 0:
        return 0

    return math.ceil(sisa_sks / sks_per_semester)


def ringkasan_kelulusan(
    riwayat: list[tuple[int, str]],
    target_sks: int = TARGET_SKS_DEFAULT,
    sks_per_semester: int = 20,
) -> dict:
    """Menghasilkan ringkasan lengkap IPK, progres SKS, dan estimasi semester lulus."""
    progres = hitung_sisa_sks(riwayat, target_sks=target_sks)
    estimasi = estimasi_semester_lulus(
        progres["sisa_sks"], sks_per_semester=sks_per_semester)
    return {
        "ipk_sekarang": hitung_ipk(riwayat),
        "sks_lulus": progres["sks_lulus"],
        "target_sks": progres["target_sks"],
        "sisa_sks": progres["sisa_sks"],
        "persentase_sks": progres["persentase"],
        "estimasi_semester": estimasi,
    }
