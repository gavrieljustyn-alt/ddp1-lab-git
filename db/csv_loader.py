from pathlib import Path
from typing import IO

import pandas as pd

from db.database import DEFAULT_DB_PATH, simpan_matkul
from models.matkul import MataKuliah
from services.skala import huruf_ke_bobot

KOLOM_WAJIB = {"nama", "sks", "nilai_huruf"}


def baca_csv_riwayat(sumber_csv: str | Path | IO) -> list[dict]:
    """Membaca dan memvalidasi file CSV riwayat mata kuliah menggunakan pandas.

    Format kolom CSV:
        - Wajib: nama, sks, nilai_huruf
        - Opsional: semester (default 1)

    Raises:
        ValueError: jika kolom wajib kurang atau ada data baris yang tidak valid.
    """
    df = pd.read_csv(sumber_csv)
    df.columns = [str(col).strip().lower() for col in df.columns]

    if not KOLOM_WAJIB.issubset(df.columns):
        kurang = sorted(KOLOM_WAJIB - set(df.columns))
        raise ValueError(f"Kolom wajib tidak ditemukan di CSV: {kurang}")

    hasil = []
    for idx, row in df.iterrows():
        nomor_baris = idx + 2  # +1 header, +1 indeks mulai dari 0

        if pd.isna(row["nama"]) or str(row["nama"]).strip() == "":
            raise ValueError(
                f"Baris {nomor_baris}: nama mata kuliah tidak boleh kosong")
        if pd.isna(row["sks"]):
            raise ValueError(f"Baris {nomor_baris}: SKS tidak boleh kosong")

        nama = str(row["nama"]).strip()
        try:
            sks = int(row["sks"])
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"Baris {nomor_baris}: SKS harus berupa bilangan bulat") from exc

        semester = 1
        if "semester" in df.columns and not pd.isna(row["semester"]):
            try:
                semester = int(row["semester"])
            except (ValueError, TypeError) as exc:
                raise ValueError(
                    f"Baris {nomor_baris}: semester harus berupa bilangan bulat") from exc
        if semester <= 0:
            raise ValueError(
                f"Baris {nomor_baris}: semester harus lebih dari 0")

        if pd.isna(row["nilai_huruf"]) or str(row["nilai_huruf"]).strip() == "":
            nilai_huruf = None
            status = "aktif"
        else:
            nilai_huruf = str(row["nilai_huruf"]).strip().upper()
            huruf_ke_bobot(nilai_huruf)
            status = "lulus"

        matkul = MataKuliah(nama=nama, sks=sks)
        hasil.append(
            {
                "matkul": matkul,
                "semester": semester,
                "status": status,
                "nilai_huruf": nilai_huruf,
            }
        )

    return hasil


def impor_csv_ke_db(
    sumber_csv: str | Path | IO,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    """Memvalidasi CSV lalu menyimpan seluruh isinya ke database SQLite.

    Returns:
        Jumlah mata kuliah yang berhasil disimpan.
    """
    daftar_data = baca_csv_riwayat(sumber_csv)
    for item in daftar_data:
        simpan_matkul(
            matkul=item["matkul"],
            semester=item["semester"],
            status=item["status"],
            nilai_huruf=item["nilai_huruf"],
            db_path=db_path,
        )
    return len(daftar_data)
