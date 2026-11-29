import io
import pytest

from db.csv_loader import baca_csv_riwayat, impor_csv_ke_db
from db.database import (
    ambil_riwayat_ipk,
    ambil_semua_matkul,
    hapus_matkul,
    init_db,
    simpan_matkul,
    update_nilai_komponen,
)
from models.matkul import Komponen, MataKuliah


def test_simpan_dan_ambil_matkul(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(db_file)

    m = MataKuliah(
        "DDP1",
        4,
        [Komponen("UTS", 50, 80), Komponen("UAS", 50)],
    )
    matkul_id = simpan_matkul(m, semester=1, status="aktif", db_path=db_file)
    assert matkul_id > 0

    data = ambil_semua_matkul(db_path=db_file)
    assert len(data) == 1
    assert data[0]["matkul"].nama == "DDP1"
    assert data[0]["matkul"].sks == 4
    assert len(data[0]["matkul"].komponen) == 2
    assert data[0]["matkul"].komponen[0].nilai == 80
    assert data[0]["matkul"].komponen[1].nilai is None


def test_update_nilai_komponen(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(db_file)

    m = MataKuliah("DDP1", 4, [Komponen("UTS", 50, 80), Komponen("UAS", 50)])
    matkul_id = simpan_matkul(m, db_path=db_file)

    berhasil = update_nilai_komponen(matkul_id, "UAS", 92, db_path=db_file)
    assert berhasil is True

    data = ambil_semua_matkul(db_path=db_file)
    assert data[0]["matkul"].komponen[1].nilai == 92


def test_hapus_matkul_cascade(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(db_file)

    m = MataKuliah("Kalkulus", 3, [Komponen("Kuis", 100, 85)])
    matkul_id = simpan_matkul(m, db_path=db_file)

    assert hapus_matkul(matkul_id, db_path=db_file) is True
    assert ambil_semua_matkul(db_path=db_file) == []


def test_ambil_riwayat_ipk(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(db_file)

    simpan_matkul(MataKuliah("DDP1", 4), semester=1,
                  status="lulus", nilai_huruf="A", db_path=db_file)
    simpan_matkul(MataKuliah("Matdis", 3), semester=2,
                  status="aktif", db_path=db_file)

    assert ambil_riwayat_ipk(db_path=db_file) == [(4, "A")]


def test_impor_csv_valid(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(db_file)

    isi_csv = io.StringIO(
        "nama,sks,semester,nilai_huruf\n"
        "DDP1,4,1,A\n"
        "Kalkulus 1,3,1,b+\n"
        "PSD,4,2,\n"
    )
    jumlah = impor_csv_ke_db(isi_csv, db_path=db_file)
    assert jumlah == 3
    assert ambil_riwayat_ipk(db_path=db_file) == [(4, "A"), (3, "B+")]
    assert len(ambil_semua_matkul(status="aktif", db_path=db_file)) == 1


def test_csv_kolom_kurang():
    isi_csv = io.StringIO("nama,sks\nDDP1,4\n")
    with pytest.raises(ValueError):
        baca_csv_riwayat(isi_csv)


def test_csv_huruf_tidak_valid():
    isi_csv = io.StringIO("nama,sks,nilai_huruf\nDDP1,4,Z\n")
    with pytest.raises(ValueError):
        baca_csv_riwayat(isi_csv)
