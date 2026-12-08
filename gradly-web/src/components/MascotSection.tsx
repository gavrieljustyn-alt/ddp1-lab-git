import { useState } from "react";
import { ArrowRight } from "lucide-react";

interface MascotSectionProps {
  onStartPlanning: () => void;
}

export function MascotSection({ onStartPlanning }: MascotSectionProps) {
  const [imgError, setImgError] = useState(false);

  return (
    <section
      aria-labelledby="graduate-smarter-heading"
      className="relative z-10 mx-auto max-w-[1440px] px-6 pt-4 pb-10 lg:px-10 lg:pb-12"
    >
      <div className="glass-card rounded-3xl p-7 md:p-10 lg:p-12">
        <div className="grid grid-cols-1 items-center gap-8 lg:grid-cols-12 lg:gap-12">
          {/* Left Copy */}
          <div className="lg:col-span-7">
            <p className="text-xs font-semibold tracking-wide text-[#3B82F6]">
              Pendamping Akademik Gradly
            </p>
            <h2
              id="graduate-smarter-heading"
              className="mt-2 font-display text-[clamp(1.85rem,3.2vw,2.75rem)] font-extrabold leading-[1.12] tracking-tight text-[#0F172A] [text-wrap:balance]"
            >
              Graduate Smarter with Gradly
            </h2>
            <p className="mt-4 max-w-[58ch] text-base leading-relaxed text-[#64748B]">
              Kenalan dengan{" "}
              <span className="font-semibold text-[#0F172A]">Pandy — The Study Buddy</span>,
              maskot Gradly yang menemani setiap langkahmu menghitung target nilai ujian, menata
              beban SKS per semester, dan memantau kelulusan secara terstruktur.
            </p>

            <div className="mt-7">
              <button
                type="button"
                onClick={onStartPlanning}
                className="btn-micro inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-[#3B82F6] to-[#4F86F7] px-6 py-3 text-sm font-semibold text-white shadow-[0_10px_24px_rgba(59,130,246,0.28)] hover:brightness-105 active:scale-[0.96] cursor-pointer whitespace-nowrap"
              >
                Rencanakan Bersama Pandy
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Right Mascot Card */}
          <div className="lg:col-span-5 flex justify-center lg:justify-end">
            <div className="w-full max-w-[340px] rounded-2xl border border-white/90 bg-white/75 p-5 text-center shadow-[0_14px_34px_rgba(59,130,246,0.08)]">
              <div className="mx-auto aspect-square w-full max-w-[240px] overflow-hidden rounded-2xl border border-slate-200/70 bg-[#F8FAFC]">
                {!imgError ? (
                  <img
                    src="/src/assets/images/mascot_pandy_buddy_1796478678857.jpg"
                    alt="Pandy — The Study Buddy, maskot panda Gradly berkacamata biru memegang buku catatan akademik"
                    referrerPolicy="no-referrer"
                    onError={() => setImgError(true)}
                    className="h-full w-full object-cover"
                  />
                ) : (
                  <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#BAE6FD]/40 to-[#DDD6FE]/40 p-6">
                    <svg viewBox="0 0 120 120" className="h-32 w-32" fill="none">
                      <circle cx="34" cy="34" r="14" fill="#0F172A" />
                      <circle cx="86" cy="34" r="14" fill="#0F172A" />
                      <circle cx="60" cy="64" r="36" fill="#FFFFFF" stroke="#E2E8F0" strokeWidth="2" />
                      <ellipse cx="46" cy="60" rx="9" ry="11" fill="#0F172A" />
                      <ellipse cx="74" cy="60" rx="9" ry="11" fill="#0F172A" />
                      <circle cx="46" cy="59" r="3" fill="#FFFFFF" />
                      <circle cx="74" cy="59" r="3" fill="#FFFFFF" />
                      <rect x="34" y="49" width="24" height="20" rx="8" stroke="#3B82F6" strokeWidth="2.5" />
                      <rect x="62" y="49" width="24" height="20" rx="8" stroke="#3B82F6" strokeWidth="2.5" />
                      <line x1="58" y1="59" x2="62" y2="59" stroke="#3B82F6" strokeWidth="2.5" />
                      <ellipse cx="60" cy="72" rx="5" ry="3.5" fill="#0F172A" />
                    </svg>
                  </div>
                )}
              </div>

              <h3 className="mt-4 font-display text-base font-bold text-[#0F172A]">
                Pandy — The Study Buddy
              </h3>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
