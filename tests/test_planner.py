import pytest

from services.planner import (
    estimasi_semester_lulus,
    hitung_sisa_sks,
    ringkasan_kelulusan,
    simulasi_ipk,
    target_ips_dibutuhkan,
)


def test_hitung_sisa_sks_normal():
    riwayat = [(4, "A"), (3, "B+"), (3, "E")]
    hasil = hitung_sisa_sks(riwayat, target_sks=144)
    assert hasil["sks_lulus"] == 7
    assert hasil["sisa_sks"] == 137
    assert hasil["persentase"] == pytest.approx(4.86, abs=0.01)


def test_hitung_sisa_sks_sudah_lulus():
    hasil = hitung_sisa_sks([(144, "A")], target_sks=144)
    assert hasil["sisa_sks"] == 0
    assert hasil["persentase"] == 100.0


def test_simulasi_ipk():
    riwayat = [(4, "B")]
    rencana = [(4, "A")]
    hasil = simulasi_ipk(riwayat, rencana)
    assert hasil["ipk_sekarang"] == pytest.approx(3.0)
    assert hasil["ipk_proyeksi"] == pytest.approx(3.5)
    assert hasil["selisih"] == pytest.approx(0.5)


def test_target_ips_dibutuhkan_normal():
    assert target_ips_dibutuhkan([(10, "B")], 10, 3.5) == pytest.approx(4.0)


def test_target_ips_dibutuhkan_mustahil():
    assert target_ips_dibutuhkan([(10, "C")], 10, 3.5) is None


def test_target_ips_dibutuhkan_sudah_tercapai():
    assert target_ips_dibutuhkan([(20, "A")], 10, 2.0) == 0.0


def test_estimasi_semester_lulus():
    assert estimasi_semester_lulus(45, 20) == 3
    assert estimasi_semester_lulus(0, 20) == 0


def test_estimasi_semester_sks_tidak_valid():
    with pytest.raises(ValueError):
        estimasi_semester_lulus(20, 25)
    with pytest.raises(ValueError):
        estimasi_semester_lulus(-5, 20)


def test_ringkasan_kelulusan():
    hasil = ringkasan_kelulusan(
        [(4, "A"), (3, "B")], target_sks=144, sks_per_semester=20)
    assert hasil["ipk_sekarang"] == pytest.approx(3.571, abs=0.001)
    assert hasil["sks_lulus"] == 7
    assert hasil["sisa_sks"] == 137
    assert hasil["estimasi_semester"] == 7
