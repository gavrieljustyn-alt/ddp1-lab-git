"""Gaya CSS Frosted Glass, Gradient Mesh, Sticky Topbar, dan Scroll Craft untuk Streamlit."""

from __future__ import annotations

import streamlit as st


def inject_global_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

        :root {
            --bg-base: #F8FAFC;
            --bg-pure: #FFFFFF;
            --mesh-cyan-1: #BAE6FD;
            --mesh-cyan-2: #7DD3FC;
            --mesh-lav-1: #C7D2FE;
            --mesh-lav-2: #DDD6FE;
            --accent-blue: #3B82F6;
            --accent-cornflower: #4F86F7;
            --text-heading: #0F172A;
            --text-muted: #64748B;
            --glass-surface: rgba(255, 255, 255, 0.7);
            --glass-border: rgba(255, 255, 255, 0.85);
        }

        html {
            scroll-behavior: smooth;
        }

        .stApp {
            font-family: 'DM Sans', sans-serif;
            color: var(--text-heading);
            background-color: var(--bg-base);
            background-image:
                radial-gradient(circle at 8% 12%, rgba(186, 230, 253, 0.65) 0%, transparent 42%),
                radial-gradient(circle at 92% 38%, rgba(125, 211, 252, 0.45) 0%, transparent 40%),
                radial-gradient(circle at 52% 68%, rgba(199, 210, 254, 0.48) 0%, transparent 46%),
                radial-gradient(circle at 20% 94%, rgba(221, 214, 254, 0.55) 0%, transparent 44%),
                linear-gradient(180deg, #F8FAFC 0%, #FFFFFF 100%);
            background-attachment: fixed;
        }

        .block-container {
            max-width: 1380px;
            padding-top: 4.5rem;
            padding-bottom: 4rem;
        }

        h1, h2, h3, h4 {
            font-family: 'Plus Jakarta Sans', sans-serif;
            color: var(--text-heading);
            letter-spacing: -0.02em;
        }

        .tabular-num, [data-testid="stMetricValue"] {
            font-family: 'JetBrains Mono', monospace !important;
            font-variant-numeric: tabular-nums;
        }

        /* Scroll Progress Bar */
        #scroll-progress-bar {
            position: fixed;
            top: 0;
            left: 0;
            height: 3px;
            width: 0%;
            background: linear-gradient(90deg, #3B82F6, #7DD3FC);
            z-index: 99999;
            transition: width 100ms ease-out;
        }

        /* Sticky Glass Top Navigation */
        .glass-topbar {
            position: fixed;
            top: 3px;
            left: 0;
            right: 0;
            z-index: 99990;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 2rem;
            padding: 0.75rem 2rem;
            background: rgba(255, 255, 255, 0.72);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border-bottom: 1px solid rgba(255, 255, 255, 0.85);
            box-shadow: 0 4px 24px rgba(15, 23, 42, 0.04);
        }

        .glass-topbar-brand {
            display: inline-flex;
            align-items: center;
            gap: 0.6rem;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-weight: 800;
            font-size: 1.08rem;
            color: #0F172A;
            text-decoration: none;
            white-space: nowrap;
        }

        .glass-topbar-links {
            display: flex;
            align-items: center;
            gap: 1.75rem;
        }

        .glass-topbar-links a {
            font-size: 0.9rem;
            font-weight: 500;
            color: #64748B;
            text-decoration: none;
            white-space: nowrap;
            transition: color 160ms ease;
        }

        .glass-topbar-links a:hover {
            color: #0F172A;
        }

        .glass-topbar-cta {
            background: #3B82F6;
            color: #FFFFFF !important;
            padding: 0.5rem 1.15rem;
            border-radius: 9999px;
            font-size: 0.85rem;
            font-weight: 600;
            text-decoration: none;
            white-space: nowrap;
            box-shadow: 0 6px 18px rgba(59, 130, 246, 0.25);
            transition: background 160ms ease, transform 160ms ease;
        }

        .glass-topbar-cta:hover {
            background: #2563EB;
            transform: translateY(-1px);
            box-shadow: 0 8px 22px rgba(59, 130, 246, 0.34), 0 0 14px rgba(125, 211, 252, 0.35);
        }

        .glass-topbar-cta:active {
            transform: scale(0.96);
            box-shadow: 0 4px 14px rgba(59, 130, 246, 0.38), 0 0 18px rgba(79, 134, 247, 0.45);
        }

        /* Frosted Glass Cards */
        .glass-card {
            background: rgba(255, 255, 255, 0.7);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.88);
            border-radius: 20px;
            padding: 1.5rem;
            box-shadow: 0 10px 30px rgba(15, 23, 42, 0.05);
            transition: transform 220ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 220ms cubic-bezier(0.16, 1, 0.3, 1), border-color 220ms ease;
        }

        .glass-card:hover {
            transform: translateY(-4px);
            border-color: rgba(125, 211, 252, 0.72);
            box-shadow: 0 20px 44px rgba(59, 130, 246, 0.13), 0 0 24px rgba(125, 211, 252, 0.22);
        }

        .empty-state-box {
            background: rgba(255, 255, 255, 0.68);
            backdrop-filter: blur(12px);
            border: 1px dashed rgba(100, 116, 139, 0.28);
            border-radius: 18px;
            padding: 2.25rem 1.5rem;
            text-align: center;
            color: #64748B;
        }

        /* Pill Primary & Secondary Buttons with Press-Shrink + Glow */
        div.stButton > button {
            transition: transform 150ms cubic-bezier(0.16, 1, 0.3, 1), box-shadow 180ms cubic-bezier(0.16, 1, 0.3, 1), filter 160ms ease !important;
        }

        div.stButton > button:hover {
            box-shadow: 0 8px 22px rgba(59, 130, 246, 0.28), 0 0 14px rgba(125, 211, 252, 0.3) !important;
        }

        div.stButton > button:active {
            transform: scale(0.96) !important;
            box-shadow: 0 4px 14px rgba(59, 130, 246, 0.36), 0 0 18px rgba(79, 134, 247, 0.44) !important;
        }

        div.stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #3B82F6, #4F86F7);
            border: none;
            border-radius: 9999px;
            padding: 0.55rem 1.4rem;
            font-weight: 600;
            color: #FFFFFF;
            box-shadow: 0 8px 20px rgba(59, 130, 246, 0.24);
        }

        div.stButton > button[kind="secondary"] {
            background: rgba(255, 255, 255, 0.75);
            border: 1px solid rgba(203, 213, 225, 0.8);
            border-radius: 9999px;
            color: #0F172A;
            font-weight: 600;
        }

        /* Sidebar Glass Styling */
        section[data-testid="stSidebar"] {
            background: rgba(248, 250, 252, 0.86);
            backdrop-filter: blur(12px);
            border-right: 1px solid rgba(226, 232, 240, 0.8);
        }

        @media (prefers-reduced-motion: reduce) {
            html { scroll-behavior: auto; }
            .glass-card, .glass-card:hover, .glass-topbar-cta, .glass-topbar-cta:active, div.stButton > button, div.stButton > button:active {
                transform: none !important;
                transition: none !important;
            }
        }
        </style>

        <div id="scroll-progress-bar"></div>
        <nav class="glass-topbar" aria-label="Navigasi Utama">
            <a href="#hero-section" class="glass-topbar-brand">
                <svg width="28" height="28" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                    <defs>
                        <linearGradient id="stGradlyBg" x1="0" y1="0" x2="36" y2="36" gradientUnits="userSpaceOnUse">
                            <stop offset="0%" stop-color="#1E3A8A"/>
                            <stop offset="55%" stop-color="#3B82F6"/>
                            <stop offset="100%" stop-color="#7DD3FC"/>
                        </linearGradient>
                    </defs>
                    <rect x="2" y="2" width="32" height="32" rx="10" fill="url(#stGradlyBg)"/>
                    <path d="M10 23.5L16.2 17.5L20 20.5L26 13" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
                    <path d="M21.5 13H26V17.5" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
                    <circle cx="10" cy="23.5" r="2" fill="#BAE6FD"/>
                </svg>
                <span>Gradly</span>
            </a>
            <div class="glass-topbar-links">
                <a href="#hero-section">Beranda</a>
                <a href="#workspace-section">Ringkasan Fitur</a>
                <a href="#workspace-section">Workspace</a>
            </div>
            <a href="#workspace-section" class="glass-topbar-cta">Buka Workspace</a>
        </nav>

        <script>
        (function() {
            const updateProgress = () => {
                const doc = document.documentElement;
                const scrollTop = window.scrollY || doc.scrollTop || 0;
                const scrollHeight = doc.scrollHeight - doc.clientHeight;
                const ratio = scrollHeight > 0 ? Math.min(100, (scrollTop / scrollHeight) * 100) : 0;
                const bar = document.getElementById('scroll-progress-bar');
                if (bar) bar.style.width = ratio + '%';
            };
            window.addEventListener('scroll', updateProgress, { passive: true });
            updateProgress();
        })();
        </script>
        """,
        unsafe_allow_html=True,
    )
