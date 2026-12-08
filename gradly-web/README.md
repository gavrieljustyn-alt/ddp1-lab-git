# Gradly — Sistem Prediksi Nilai Akhir & Perencana Kelulusan Mahasiswa

Aplikasi web **React + TypeScript + Vite + Tailwind CSS + Plotly.js** dengan tampilan **Frosted Glass & Gradient Mesh**, latar belakang animasi **Vanta.js Waves**, dan visualisasi grafik interaktif.

## Fitur Utama

1. **Dashboard Ringkasan** — Ringkasan cepat status prediksi nilai akhir, sisa SKS wajib, serta total mata kuliah & SKS.
2. **Prediksi Nilai Akhir** — Simulasi multi-kartu mata kuliah, bobot komponen nilai, proyeksi nilai & indeks huruf mutu, serta perhitungan skor ujian minimal yang dibutuhkan.
3. **Perencana Kelulusan** — Pengaturan semester saat ini, target total SKS kelulusan, daftar rencana SKS & target IPS per semester, estimasi kelulusan (tahun), dan grafik proyeksi IPS.
4. **Data Mata Kuliah** — Tambah, edit langsung, cari, filter, dan hapus data mata kuliah dengan grafik sebaran SKS & jumlah mata kuliah per huruf mutu.
5. **Kelola Data & Target** — Impor/ekspor Excel (`.xlsx`) dan Docs (`.docx`), unduh template Excel, atur target SKS/IPK kelulusan, serta muat contoh data atau reset workspace.

## Cara Menjalankan di Komputer Lokal

Pastikan **Node.js 18+** sudah terpasang, lalu jalankan perintah berikut di dalam folder ini:

```bash
npm install
npm run dev
```

Aplikasi akan terbuka di `http://localhost:3000`.

Untuk mem-build versi produksi:

```bash
npm run build
```

## Cara Mengunggah Folder Ini ke GitHub

```bash
git init
git add .
git commit -m "Initial commit: Gradly web app"
git branch -M main
git remote add origin https://github.com/USERNAME/NAMA-REPO.git
git push -u origin main
```

## Menyesuaikan Logika Perhitungan / Kode Tim

Seluruh perhitungan inti (prediksi nilai akhir, statistik mata kuliah, dan simulasi kelulusan) dipisahkan di `src/adapters/teamAdapter.ts` pada objek `TEAM_BACKEND_HOOKS`, sehingga rumus bisnis atau pemetaan kolom Excel (`COURSE_FIELD_ALIASES`) dapat disesuaikan tanpa mengubah komponen tampilan di `src/components/`.
