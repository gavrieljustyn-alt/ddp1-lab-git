import React, { useEffect, useRef, useState } from "react";
import { Download, FileSpreadsheet, RotateCcw, Sparkles, Target, Upload } from "lucide-react";
import { safeNumber } from "../adapters/teamAdapter";

interface ManageDataTabProps {
  requiredSks: number;
  targetIpk: number;
  courseCount: number;
  uploadNotice: { type: "success" | "error"; text: string } | null;
  onRequiredSksChange: (val: number) => void;
  onTargetIpkChange: (val: number) => void;
  onUploadFile: (file: File) => void;
  onDownloadTemplate: () => void;
  onExportExcel: () => void;
  onExportDocs: () => void;
  onLoadSample: () => void;
  onResetAll: () => void;
}

export function ManageDataTab({
  requiredSks,
  targetIpk,
  courseCount,
  uploadNotice,
  onRequiredSksChange,
  onTargetIpkChange,
  onUploadFile,
  onDownloadTemplate,
  onExportExcel,
  onExportDocs,
  onLoadSample,
  onResetAll,
}: ManageDataTabProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [targetIpkStr, setTargetIpkStr] = useState(() => targetIpk.toFixed(2));

  useEffect(() => {
    setTargetIpkStr(targetIpk.toFixed(2));
  }, [targetIpk]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      onUploadFile(file);
      e.target.value = "";
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display text-xl font-bold text-[#0F172A] md:text-2xl">
          Kelola Data &amp; Target
        </h2>
        <p className="mt-1 text-sm text-[#64748B]">
          Unggah berkas Excel (.xlsx) atau Docs (.docx), atur parameter target kelulusan, dan ekspor seluruh ringkasan akademik agar tersinkronisasi di seluruh tab.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Kartu 1: Impor & Prasetel Data */}
        <div className="glass-card rounded-2xl p-6 lg:col-span-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-100 text-[#3B82F6]">
              <FileSpreadsheet className="h-4.5 w-4.5" />
            </div>
            <div>
              <h3 className="font-display text-base font-bold text-[#0F172A]">
                Impor &amp; Prasetel Data
              </h3>
              <p className="text-xs text-[#64748B]">
                Muat daftar mata kuliah dari file atau reset workspace.
              </p>
            </div>
          </div>

          <div className="mt-5 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-[#0F172A]">
                Unggah Excel / Docs Mata Kuliah
              </label>
              <input
                ref={fileInputRef}
                type="file"
                accept=".xlsx,.xls,.docx"
                onChange={handleFileChange}
                className="hidden"
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="btn-micro mt-2 flex w-full items-center justify-center gap-2 rounded-xl border border-dashed border-[#3B82F6]/45 bg-white/70 px-4 py-3 text-xs font-semibold text-[#0F172A] hover:bg-white transition-colors cursor-pointer"
              >
                <Upload className="h-4 w-4 text-[#3B82F6]" />
                Pilih Berkas Excel / Docs (.xlsx, .xls, .docx)
              </button>
              <button
                type="button"
                onClick={onDownloadTemplate}
                className="mt-2 inline-flex items-center gap-1.5 text-xs font-medium text-[#3B82F6] underline decoration-[#3B82F6]/40 underline-offset-4 hover:text-[#1D4ED8] hover:decoration-[#1D4ED8] cursor-pointer"
              >
                <Download className="h-3.5 w-3.5" />
                Unduh contoh format Excel (.xlsx)
              </button>
              {uploadNotice && (
                <p
                  className={`mt-2 text-xs font-medium ${
                    uploadNotice.type === "error" ? "text-red-600" : "text-[#0F172A]"
                  }`}
                >
                  {uploadNotice.text}
                </p>
              )}
            </div>

            <div className="grid grid-cols-1 gap-2.5 border-t border-slate-200/80 pt-4 sm:grid-cols-2">
              <button
                type="button"
                onClick={onLoadSample}
                className="btn-micro flex w-full items-center justify-center gap-2 rounded-full border border-[#3B82F6]/30 bg-[#BAE6FD]/25 px-4 py-2.5 text-xs font-semibold text-[#0F172A] hover:bg-[#BAE6FD]/45 transition-colors cursor-pointer whitespace-nowrap"
              >
                <Sparkles className="h-3.5 w-3.5 text-[#3B82F6]" />
                Muat Contoh Data
              </button>

              <button
                type="button"
                onClick={onResetAll}
                className="btn-micro flex w-full items-center justify-center gap-2 rounded-full border border-slate-200 bg-white/75 px-4 py-2.5 text-xs font-semibold text-[#64748B] hover:text-[#0F172A] hover:bg-white transition-colors cursor-pointer whitespace-nowrap"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Reset ke Kosong (—)
              </button>
            </div>
          </div>
        </div>

        {/* Kartu 2: Target Kelulusan */}
        <div className="glass-card rounded-2xl p-6 lg:col-span-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-100 text-[#4F86F7]">
              <Target className="h-4.5 w-4.5" />
            </div>
            <div>
              <h3 className="font-display text-base font-bold text-[#0F172A]">
                Target Kelulusan
              </h3>
              <p className="text-xs text-[#64748B]">
                Parameter acuan untuk perhitungan sisa SKS dan proyeksi lulus.
              </p>
            </div>
          </div>

          <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-1">
            <div>
              <label htmlFor="manage-req-sks" className="block text-xs font-semibold text-[#0F172A]">
                Target SKS Kelulusan
              </label>
              <input
                id="manage-req-sks"
                type="number"
                min={1}
                max={240}
                value={requiredSks}
                onChange={(e) => onRequiredSksChange(Math.max(1, Number(e.target.value) || 144))}
                className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white/85 px-3.5 py-2.5 text-sm tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="manage-target-ipk" className="block text-xs font-semibold text-[#0F172A]">
                Target IPK Kelulusan
              </label>
              <input
                id="manage-target-ipk"
                type="text"
                inputMode="decimal"
                value={targetIpkStr}
                onChange={(e) => {
                  const normalized = e.target.value.replace(",", ".");
                  setTargetIpkStr(normalized);
                  const parsed = safeNumber(normalized);
                  if (parsed !== null) {
                    onTargetIpkChange(Math.min(4, Math.max(0, Number(parsed.toFixed(2)))));
                  }
                }}
                onBlur={() => {
                  const parsed = safeNumber(targetIpkStr);
                  const clamped = Math.min(4, Math.max(0, parsed ?? targetIpk));
                  const fixed = Number(clamped.toFixed(2));
                  onTargetIpkChange(fixed);
                  setTargetIpkStr(fixed.toFixed(2));
                }}
                placeholder="3.50"
                className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white/85 px-3.5 py-2.5 text-sm tabular-nums text-[#0F172A] focus:border-[#3B82F6] focus:outline-none"
              />
            </div>
          </div>
        </div>

        {/* Kartu 3: Ekspor Dokumen */}
        <div className="glass-card rounded-2xl p-6 lg:col-span-3 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-100 text-[#3B82F6]">
                <Download className="h-4.5 w-4.5" />
              </div>
              <div>
                <h3 className="font-display text-base font-bold text-[#0F172A]">
                  Ekspor Dokumen
                </h3>
                <p className="text-xs text-[#64748B]">
                  Unduh daftar mata kuliah dan rencana semester.
                </p>
              </div>
            </div>
          </div>

          <div className="mt-5 space-y-2.5">
            <button
              type="button"
              onClick={onExportExcel}
              className="btn-micro flex w-full items-center justify-center gap-2 rounded-full bg-gradient-to-r from-[#3B82F6] to-[#4F86F7] px-4 py-2.5 text-xs font-semibold text-white shadow-[0_6px_16px_rgba(59,130,246,0.22)] hover:brightness-105 transition-all cursor-pointer whitespace-nowrap"
            >
              <Download className="h-3.5 w-3.5" />
              Ekspor Excel ({courseCount} MK)
            </button>

            <button
              type="button"
              onClick={onExportDocs}
              className="btn-micro flex w-full items-center justify-center gap-2 rounded-full border border-slate-200 bg-white/85 px-4 py-2.5 text-xs font-semibold text-[#0F172A] hover:bg-white transition-colors cursor-pointer whitespace-nowrap"
            >
              <Download className="h-3.5 w-3.5 text-[#4F86F7]" />
              Ekspor Docs (.docx)
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
