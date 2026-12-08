interface TopNavProps {
  onJumpToWorkspace: () => void;
  isInWorkspace?: boolean;
}

export function GradlyLogoMark() {
  return (
    <svg
      width="30"
      height="30"
      viewBox="0 0 36 36"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
      className="shrink-0"
    >
      <defs>
        <linearGradient id="gradlyBg" x1="0" y1="0" x2="36" y2="36" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#1E3A8A" />
          <stop offset="55%" stopColor="#3B82F6" />
          <stop offset="100%" stopColor="#7DD3FC" />
        </linearGradient>
        <linearGradient id="gradlyStroke" x1="8" y1="26" x2="28" y2="10" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#BAE6FD" />
          <stop offset="100%" stopColor="#FFFFFF" />
        </linearGradient>
      </defs>
      <rect x="2" y="2" width="32" height="32" rx="10" fill="url(#gradlyBg)" />
      <path
        d="M10 23.5L16.2 17.5L20 20.5L26 13"
        stroke="url(#gradlyStroke)"
        strokeWidth="2.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M21.5 13H26V17.5"
        stroke="#FFFFFF"
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="10" cy="23.5" r="2" fill="#BAE6FD" />
    </svg>
  );
}

export function TopNav({ onJumpToWorkspace, isInWorkspace = false }: TopNavProps) {
  return (
    <header className="sticky top-[3px] z-40 glass-topbar">
      <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-8 px-6 py-3.5 lg:px-10">
        {/* Zone 1: Logo + Wordmark Gradly di sebelah atas kiri */}
        <a
          href="#hero-section"
          className="inline-flex items-center gap-2.5 font-display text-lg font-extrabold tracking-tight text-[#0F172A] whitespace-nowrap shrink-0"
        >
          <GradlyLogoMark />
          <span>Gradly</span>
        </a>

        {/* Zone 2: Concise single-line anchor links */}
        <nav
          aria-label="Navigasi Halaman"
          className="hidden md:flex items-center gap-7 text-sm font-medium text-[#64748B]"
        >
          <a
            href="#hero-section"
            className="hover:text-[#0F172A] transition-colors whitespace-nowrap shrink-0"
          >
            Beranda
          </a>
          <a
            href="#workspace-section"
            onClick={onJumpToWorkspace}
            className="hover:text-[#0F172A] transition-colors whitespace-nowrap shrink-0"
          >
            Ringkasan
          </a>
          <a
            href="#workspace-section"
            onClick={onJumpToWorkspace}
            className="hover:text-[#0F172A] transition-colors whitespace-nowrap shrink-0"
          >
            Workspace
          </a>
        </nav>

        {/* Zone 3: Single Primary Pill CTA (disembunyikan saat di dalam Workspace) */}
        <div className="flex items-center shrink-0">
          <a
            href="#workspace-section"
            onClick={onJumpToWorkspace}
            aria-hidden={isInWorkspace}
            tabIndex={isInWorkspace ? -1 : 0}
            className={`btn-micro rounded-full bg-[#3B82F6] hover:bg-[#2563EB] px-5 py-2 text-sm font-semibold text-white shadow-[0_6px_18px_rgba(59,130,246,0.28)] transition-all duration-200 whitespace-nowrap shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#3B82F6] ${
              isInWorkspace ? "opacity-0 invisible pointer-events-none scale-95" : "opacity-100 visible scale-100"
            }`}
          >
            Mulai Simulasi
          </a>
        </div>
      </div>
    </header>
  );
}
