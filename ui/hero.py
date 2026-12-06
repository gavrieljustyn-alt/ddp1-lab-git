"""Hero Section lebar penuh dengan Vanta.js spektrum biru dan pita cahaya melengkung berkilau."""

from __future__ import annotations

import html
import streamlit.components.v1 as components

from integration.team_adapter import EMPTY_DISPLAY


def render_hero_section(
    ipk_display: str = EMPTY_DISPLAY,
    remaining_sks_display: str = EMPTY_DISPLAY,
    prediction_display: str = EMPTY_DISPLAY,
    graduation_display: str = EMPTY_DISPLAY,
) -> None:
    """Merender Hero Section yang diperlebar beserta Glass Summary Preview Card."""
    ipk_safe = html.escape(ipk_display)
    sks_safe = html.escape(remaining_sks_display)
    pred_safe = html.escape(prediction_display)
    grad_safe = html.escape(graduation_display)

    hero_html = f"""
    <!doctype html>
    <html>
    <head>
      <meta charset="utf-8" />
      <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&family=Plus+Jakarta+Sans:wght@700;800&display=swap" rel="stylesheet" />
      <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{ font-family: 'DM Sans', sans-serif; background: transparent; overflow: hidden; }}
        .hero-wrap {{
          position: relative;
          width: 100%;
          min-height: 510px;
          border-radius: 28px 28px 0 0;
          overflow: hidden;
          background: radial-gradient(circle at 18% 20%, #1E3A8A 0%, #0F172A 68%);
          display: flex;
          align-items: center;
          padding: 3.25rem 3.75rem 5.5rem 3.75rem;
        }}
        #vanta-hero-bg {{
          position: absolute;
          inset: 0;
          z-index: 0;
        }}
        .ribbon-layer {{
          position: absolute;
          inset: 0;
          z-index: 1;
          pointer-events: none;
          opacity: 0.92;
        }}
        .contrast-overlay {{
          position: absolute;
          inset: 0;
          z-index: 2;
          background: linear-gradient(102deg, rgba(15, 23, 42, 0.78) 0%, rgba(15, 23, 42, 0.42) 55%, rgba(30, 58, 138, 0.35) 100%);
        }}
        .bottom-blend {{
          position: absolute;
          left: 0;
          right: 0;
          bottom: 0;
          height: 120px;
          z-index: 2;
          pointer-events: none;
          background: linear-gradient(to bottom, rgba(15, 23, 42, 0) 0%, rgba(186, 230, 253, 0.36) 55%, #F8FAFC 100%);
        }}
        .hero-grid {{
          position: relative;
          z-index: 3;
          width: 100%;
          display: grid;
          grid-template-columns: 1.28fr 0.92fr;
          gap: 3rem;
          align-items: center;
        }}
        .hero-badge {{
          display: inline-block;
          padding: 0.4rem 0.95rem;
          border-radius: 9999px;
          font-size: 0.8rem;
          font-weight: 600;
          color: #BAE6FD;
          background: rgba(59, 130, 246, 0.18);
          border: 1px solid rgba(125, 211, 252, 0.38);
          backdrop-filter: blur(8px);
          margin-bottom: 1.15rem;
        }}
        .hero-title {{
          font-family: 'Plus Jakarta Sans', sans-serif;
          font-size: clamp(2.25rem, 3.6vw, 3.5rem);
          font-weight: 800;
          line-height: 1.08;
          color: #FFFFFF;
          letter-spacing: -0.025em;
          margin-bottom: 1rem;
        }}
        .hero-sub {{
          font-size: 1.02rem;
          line-height: 1.65;
          color: #CBD5E1;
          max-width: 58ch;
          margin-bottom: 1.85rem;
        }}
        .cta-row {{
          display: flex;
          flex-wrap: wrap;
          gap: 0.9rem;
        }}
        .btn-pill-primary {{
          display: inline-block;
          background: linear-gradient(135deg, #3B82F6, #4F86F7);
          color: #FFFFFF;
          text-decoration: none;
          font-weight: 600;
          font-size: 0.95rem;
          padding: 0.8rem 1.65rem;
          border-radius: 9999px;
          box-shadow: 0 10px 26px rgba(59, 130, 246, 0.42);
          transition: transform 150ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 180ms ease, filter 160ms ease;
        }}
        .btn-pill-primary:hover {{
          filter: brightness(1.08);
          box-shadow: 0 12px 30px rgba(59, 130, 246, 0.5), 0 0 18px rgba(125, 211, 252, 0.35);
        }}
        .btn-pill-primary:active {{
          transform: scale(0.96);
          box-shadow: 0 6px 18px rgba(59, 130, 246, 0.45), 0 0 20px rgba(79, 134, 247, 0.45);
        }}
        .btn-pill-secondary {{
          display: inline-block;
          background: rgba(255, 255, 255, 0.12);
          color: #F8FAFC;
          text-decoration: none;
          font-weight: 600;
          font-size: 0.95rem;
          padding: 0.8rem 1.5rem;
          border-radius: 9999px;
          border: 1px solid rgba(186, 230, 253, 0.35);
          backdrop-filter: blur(8px);
          transition: transform 150ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 180ms ease, background 160ms ease;
        }}
        .btn-pill-secondary:hover {{
          background: rgba(255, 255, 255, 0.2);
          box-shadow: 0 8px 22px rgba(59, 130, 246, 0.24), 0 0 14px rgba(125, 211, 252, 0.28);
        }}
        .btn-pill-secondary:active {{
          transform: scale(0.96);
        }}
        .preview-glass {{
          background: rgba(15, 23, 42, 0.48);
          backdrop-filter: blur(16px);
          -webkit-backdrop-filter: blur(16px);
          border: 1px solid rgba(186, 230, 253, 0.28);
          border-radius: 22px;
          padding: 1.65rem;
          box-shadow: 0 20px 50px rgba(15, 23, 42, 0.4), inset 0 1px 0 rgba(255,255,255,0.22);
          transition: transform 240ms cubic-bezier(0.16, 1, 0.3, 1), border-color 220ms ease, box-shadow 240ms ease;
        }}
        .preview-glass:hover {{
          transform: translateY(-4px);
          border-color: rgba(125, 211, 252, 0.55);
          box-shadow: 0 26px 58px rgba(59, 130, 246, 0.24), inset 0 1px 0 rgba(255,255,255,0.28);
        }}
        .preview-title {{
          font-family: 'Plus Jakarta Sans', sans-serif;
          color: #F8FAFC;
          font-size: 1rem;
          font-weight: 700;
          margin-bottom: 0.3rem;
        }}
        .preview-caption {{
          color: #94A3B8;
          font-size: 0.82rem;
          margin-bottom: 1.15rem;
        }}
        .metric-grid {{
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 0.85rem;
        }}
        .metric-cell {{
          background: rgba(255, 255, 255, 0.08);
          border: 1px solid rgba(186, 230, 253, 0.16);
          border-radius: 14px;
          padding: 0.9rem 1rem;
        }}
        .metric-label {{
          font-size: 0.75rem;
          color: #BAE6FD;
          margin-bottom: 0.3rem;
        }}
        .metric-val {{
          font-family: 'JetBrains Mono', monospace;
          font-variant-numeric: tabular-nums;
          font-size: 1.3rem;
          font-weight: 600;
          color: #FFFFFF;
        }}
        @media (max-width: 900px) {{
          .hero-wrap {{ padding: 2rem 1.5rem; min-height: auto; }}
          .hero-grid {{ grid-template-columns: 1fr; gap: 1.5rem; }}
        }}
      </style>
    </head>
    <body>
      <div id="hero-section" class="hero-wrap">
        <div id="vanta-hero-bg"></div>
        <svg class="ribbon-layer" viewBox="0 0 1440 520" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <linearGradient id="rib1" x1="0%" y1="15%" x2="100%" y2="85%">
              <stop offset="0%" stop-color="#1E3A8A" stop-opacity="0.1"/>
              <stop offset="45%" stop-color="#3B82F6" stop-opacity="0.58"/>
              <stop offset="78%" stop-color="#7DD3FC" stop-opacity="0.72"/>
              <stop offset="100%" stop-color="#BAE6FD" stop-opacity="0.22"/>
            </linearGradient>
            <linearGradient id="rim1" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stop-color="#3B82F6" stop-opacity="0.15"/>
              <stop offset="55%" stop-color="#7DD3FC" stop-opacity="0.95"/>
              <stop offset="100%" stop-color="#BAE6FD" stop-opacity="0.5"/>
            </linearGradient>
          </defs>
          <path d="M-80,410 C220,250 480,470 840,260 C1120,95 1300,190 1520,65 L1520,220 C1280,315 1080,225 810,370 C470,550 210,360 -80,485 Z" fill="url(#rib1)"/>
          <path d="M-80,410 C220,250 480,470 840,260 C1120,95 1300,190 1520,65" fill="none" stroke="url(#rim1)" stroke-width="2.6"/>
          <path d="M-40,145 C290,30 580,260 940,115 C1190,15 1350,80 1500,25" fill="none" stroke="url(#rim1)" stroke-width="1.6" opacity="0.75"/>
        </svg>
        <div class="contrast-overlay"></div>
        <div class="bottom-blend"></div>
        <div class="hero-grid">
          <div>
            <span class="hero-badge">Perencanaan Akademik &amp; Proyeksi Kelulusan</span>
            <h1 class="hero-title">Plan Your Path, Shape Your Future</h1>
            <p class="hero-sub">
              Hitung prediksi nilai akhir beserta target minimal ujian, simulasikan strategi SKS hingga lulus, dan kelola transkrip mata kuliah dalam satu workspace analitik yang bersih.
            </p>
            <div class="cta-row">
              <a href="#workspace-section" target="_top" class="btn-pill-primary">Mulai Perencanaan</a>
              <a href="#workspace-section" target="_top" class="btn-pill-secondary">Jelajahi Ringkasan Fitur</a>
            </div>
          </div>
          <div class="preview-glass">
            <div class="preview-title" style="margin-bottom:1.05rem;">Pratinjau Status Akademik</div>
            <div class="metric-grid">
              <div class="metric-cell">
                <div class="metric-label">Proyeksi IPK</div>
                <div class="metric-val">{ipk_safe}</div>
              </div>
              <div class="metric-cell">
                <div class="metric-label">Sisa SKS Wajib</div>
                <div class="metric-val">{sks_safe}</div>
              </div>
              <div class="metric-cell">
                <div class="metric-label">Prediksi Nilai Akhir</div>
                <div class="metric-val">{pred_safe}</div>
              </div>
              <div class="metric-cell">
                <div class="metric-label">Estimasi Lulus</div>
                <div class="metric-val" style="font-size:1.05rem;">{grad_safe}</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r134/three.min.js"></script>
      <script src="https://cdn.jsdelivr.net/npm/vanta@latest/dist/vanta.waves.min.js"></script>
      <script>
        (function() {{
          const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
          if (!reduced && window.VANTA && window.VANTA.WAVES) {{
            try {{
              window.VANTA.WAVES({{
                el: "#vanta-hero-bg",
                mouseControls: true,
                touchControls: true,
                gyroControls: false,
                minHeight: 490.00,
                minWidth: 200.00,
                scale: 1.00,
                scaleMobile: 1.00,
                color: 0x1e3a8a,
                shininess: 36.00,
                waveHeight: 14.00,
                waveSpeed: 0.55,
                zoom: 0.85
              }});
            }} catch (e) {{}}
          }}
        }})();
      </script>
    </body>
    </html>
    """
    components.html(hero_html, height=530)


def render_mascot_spotlight() -> None:
    """Segmen setelah Hero: Graduate Smarter with Gradly + maskot Pandy — The Study Buddy."""
    from pathlib import Path
    import streamlit as st

    mascot_path = (
        Path(__file__).resolve().parent.parent
        / "src"
        / "assets"
        / "images"
        / "mascot_pandy_buddy_1796478678857.jpg"
    )

    st.markdown('<div class="glass-card" style="margin-top:0.5rem;margin-bottom:1.5rem;">', unsafe_allow_html=True)
    left_col, right_col = st.columns([1.45, 0.85], gap="large")
    with left_col:
        st.caption("Pendamping Akademik Gradly")
        st.markdown("## Graduate Smarter with Gradly")
        st.write(
            "Kenalan dengan **Pandy — The Study Buddy**, maskot panda Gradly yang menemani setiap langkahmu menghitung target nilai ujian, menata beban SKS per semester, dan memantau kelulusan secara terstruktur."
        )
        st.caption("Prediksi Nilai Terukur · Simulasi SKS & IPK · Visualisasi Transkrip Jelas")
    with right_col:
        if mascot_path.exists():
            st.image(str(mascot_path), width=230)
        st.markdown("**Pandy — The Study Buddy**")
        st.caption("Maskot resmi Gradly untuk target nilai & strategi lulus tepat waktu")
    st.markdown("</div>", unsafe_allow_html=True)
