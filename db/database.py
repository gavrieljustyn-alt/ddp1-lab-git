from contextlib import contextmanager
from pathlib import Path
import sqlite3

from models.matkul import Komponen, MataKuliah
from services.skala import huruf_ke_bobot

DEFAULT_DB_PATH = Path("akademik.db")


@contextmanager
def get_connection(db_path: str | Path = DEFAULT_DB_PATH):
    """Membuka koneksi SQLite dengan foreign key aktif, auto-commit, dan auto-close."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Membuat tabel mata_kuliah dan komponen jika belum ada."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS mata_kuliah (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                sks INTEGER NOT NULL CHECK(sks > 0),
                semester INTEGER NOT NULL DEFAULT 1 CHECK(semester > 0),
                status TEXT NOT NULL DEFAULT 'aktif' CHECK(status IN ('aktif', 'lulus')),
                nilai_huruf TEXT
            );

            CREATE TABLE IF NOT EXISTS komponen (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                matkul_id INTEGER NOT NULL,
                nama TEXT NOT NULL,
                bobot REAL NOT NULL CHECK(bobot > 0 AND bobot <= 100),
                nilai REAL CHECK(nilai IS NULL OR (nilai >= 0 AND nilai <= 100)),
                FOREIGN KEY (matkul_id) REFERENCES mata_kuliah(id) ON DELETE CASCADE
            );
            """
        )


def simpan_matkul(
    matkul: MataKuliah,
    semester: int = 1,
    status: str = "aktif",
    nilai_huruf: str | None = None,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> int:
    """Menyimpan satu MataKuliah beserta daftar Komponen-nya dan mengembalikan ID-nya."""
    if semester <= 0:
        raise ValueError("Semester harus lebih dari 0")
    if status not in ("aktif", "lulus"):
        raise ValueError("Status harus 'aktif' atau 'lulus'")
    if nilai_huruf is not None:
        huruf_ke_bobot(nilai_huruf)

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO mata_kuliah (nama, sks, semester, status, nilai_huruf)
            VALUES (?, ?, ?, ?, ?)
            """,
            (matkul.nama, matkul.sks, semester, status, nilai_huruf),
        )
        matkul_id = cursor.lastrowid

        for k in matkul.komponen:
            conn.execute(
                """
                INSERT INTO komponen (matkul_id, nama, bobot, nilai)
                VALUES (?, ?, ?, ?)
                """,
                (matkul_id, k.nama, k.bobot, k.nilai),
            )

    return matkul_id


def ambil_semua_matkul(
    status: str | None = None,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict]:
    """Mengambil semua mata kuliah lengkap dengan objek MataKuliah dan metadatanya."""
    with get_connection(db_path) as conn:
        if status is not None:
            rows = conn.execute(
                "SELECT * FROM mata_kuliah WHERE status = ? ORDER BY semester, id",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM mata_kuliah ORDER BY semester, id"
            ).fetchall()

        hasil = []
        for row in rows:
            komp_rows = conn.execute(
                "SELECT nama, bobot, nilai FROM komponen WHERE matkul_id = ? ORDER BY id",
                (row["id"],),
            ).fetchall()

            daftar_komponen = [
                Komponen(nama=kr["nama"], bobot=kr["bobot"], nilai=kr["nilai"])
                for kr in komp_rows
            ]
            obj_matkul = MataKuliah(
                nama=row["nama"],
                sks=row["sks"],
                komponen=daftar_komponen,
            )

            hasil.append(
                {
                    "id": row["id"],
                    "semester": row["semester"],
                    "status": row["status"],
                    "nilai_huruf": row["nilai_huruf"],
                    "matkul": obj_matkul,
                }
            )

    return hasil


def ambil_riwayat_ipk(db_path: str | Path = DEFAULT_DB_PATH) -> list[tuple[int, str]]:
    """Mengembalikan list tuple (sks, huruf) dari matkul 'lulus' untuk services.grading.hitung_ipk()."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT sks, nilai_huruf
            FROM mata_kuliah
            WHERE status = 'lulus' AND nilai_huruf IS NOT NULL
            """
        ).fetchall()

    return [(row["sks"], row["nilai_huruf"]) for row in rows]


def update_nilai_komponen(
    matkul_id: int,
    nama_komponen: str,
    nilai_baru: float | None,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> bool:
    """Memperbarui nilai satu komponen pada mata kuliah tertentu."""
    if nilai_baru is not None and not (0 <= nilai_baru <= 100):
        raise ValueError("Nilai harus 0 sampai 100")

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE komponen
            SET nilai = ?
            WHERE matkul_id = ? AND nama = ?
            """,
            (nilai_baru, matkul_id, nama_komponen),
        )
        return cursor.rowcount > 0


def hapus_matkul(matkul_id: int, db_path: str | Path = DEFAULT_DB_PATH) -> bool:
    """Menghapus mata kuliah berdasarkan ID (komponen terkait ikut terhapus otomatis)."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM mata_kuliah WHERE id = ?", (matkul_id,))
        return cursor.rowcount > 0
