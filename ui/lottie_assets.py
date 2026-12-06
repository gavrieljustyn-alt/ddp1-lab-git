"""Aset animasi Lottie slow-loop (~0.45x) dalam spektrum biru beserta cadangan SVG untuk 3 fitur utama."""

from __future__ import annotations

import json
import streamlit.components.v1 as components


def _rect_group(
    name: str,
    pos: list[int],
    size: list[int],
    radius: int,
    fill_rgb: list[float],
    opacity: int = 100,
    scale_anim: dict | None = None,
) -> dict:
    return {
        "ty": "gr",
        "nm": name,
        "it": [
            {"ty": "rc", "d": 1, "s": {"a": 0, "k": size}, "p": {"a": 0, "k": [0, 0]}, "r": {"a": 0, "k": radius}},
            {"ty": "fl", "c": {"a": 0, "k": fill_rgb + [1]}, "o": {"a": 0, "k": opacity}},
            {
                "ty": "tr",
                "p": {"a": 0, "k": pos},
                "a": {"a": 0, "k": [0, 0]},
                "s": scale_anim or {"a": 0, "k": [100, 100]},
                "r": {"a": 0, "k": 0},
                "o": {"a": 0, "k": 100},
            },
        ],
    }


def _make_prediction_lottie() -> dict:
    return {
        "v": "5.7.4",
        "fr": 30,
        "ip": 0,
        "op": 120,
        "w": 180,
        "h": 112,
        "nm": "GradePredictionLottie",
        "ddd": 0,
        "assets": [],
        "layers": [
            {
                "ddd": 0,
                "ind": 1,
                "ty": 4,
                "nm": "OrbitTarget",
                "sr": 1,
                "ks": {
                    "o": {"a": 0, "k": 100},
                    "r": {"a": 1, "k": [{"t": 0, "s": [0]}, {"t": 120, "s": [360]}]},
                    "p": {"a": 0, "k": [52, 56, 0]},
                    "a": {"a": 0, "k": [0, 0, 0]},
                    "s": {"a": 0, "k": [100, 100, 100]},
                },
                "shapes": [
                    {
                        "ty": "gr",
                        "nm": "RingOuter",
                        "it": [
                            {"ty": "el", "d": 1, "s": {"a": 0, "k": [64, 64]}, "p": {"a": 0, "k": [0, 0]}},
                            {
                                "ty": "st",
                                "c": {"a": 0, "k": [0.23, 0.51, 0.96, 1]},
                                "o": {"a": 0, "k": 90},
                                "w": {"a": 0, "k": 3.5},
                                "d": [{"n": "d", "nm": "dash", "v": {"a": 0, "k": 14}}, {"n": "g", "nm": "gap", "v": {"a": 0, "k": 8}}],
                            },
                            {"ty": "tr", "p": {"a": 0, "k": [0, 0]}, "a": {"a": 0, "k": [0, 0]}, "s": {"a": 0, "k": [100, 100]}, "r": {"a": 0, "k": 0}, "o": {"a": 0, "k": 100}},
                        ],
                    }
                ],
                "ip": 0,
                "op": 120,
                "st": 0,
            },
            {
                "ddd": 0,
                "ind": 2,
                "ty": 4,
                "nm": "PulseCore",
                "sr": 1,
                "ks": {
                    "o": {"a": 1, "k": [{"t": 0, "s": [45]}, {"t": 60, "s": [95]}, {"t": 120, "s": [45]}]},
                    "r": {"a": 0, "k": 0},
                    "p": {"a": 0, "k": [52, 56, 0]},
                    "a": {"a": 0, "k": [0, 0, 0]},
                    "s": {"a": 1, "k": [{"t": 0, "s": [85, 85, 100]}, {"t": 60, "s": [110, 110, 100]}, {"t": 120, "s": [85, 85, 100]}]},
                },
                "shapes": [
                    {
                        "ty": "gr",
                        "nm": "CoreDot",
                        "it": [
                            {"ty": "el", "d": 1, "s": {"a": 0, "k": [28, 28]}, "p": {"a": 0, "k": [0, 0]}},
                            {"ty": "fl", "c": {"a": 0, "k": [0.49, 0.83, 0.99, 1]}, "o": {"a": 0, "k": 60}},
                            {"ty": "tr", "p": {"a": 0, "k": [0, 0]}, "a": {"a": 0, "k": [0, 0]}, "s": {"a": 0, "k": [100, 100]}, "r": {"a": 0, "k": 0}, "o": {"a": 0, "k": 100}},
                        ],
                    }
                ],
                "ip": 0,
                "op": 120,
                "st": 0,
            },
            {
                "ddd": 0,
                "ind": 3,
                "ty": 4,
                "nm": "ScoreBars",
                "sr": 1,
                "ks": {"o": {"a": 0, "k": 100}, "r": {"a": 0, "k": 0}, "p": {"a": 0, "k": [122, 56, 0]}, "a": {"a": 0, "k": [0, 0, 0]}, "s": {"a": 0, "k": [100, 100, 100]}},
                "shapes": [
                    _rect_group("Bar1", [-18, 10], [12, 30], 4, [0.73, 0.9, 0.99], 95, {"a": 1, "k": [{"t": 0, "s": [100, 75]}, {"t": 60, "s": [100, 105]}, {"t": 120, "s": [100, 75]}]}),
                    _rect_group("Bar2", [0, 2], [12, 46], 4, [0.31, 0.53, 0.97], 95, {"a": 1, "k": [{"t": 0, "s": [100, 105]}, {"t": 60, "s": [100, 78]}, {"t": 120, "s": [100, 105]}]}),
                    _rect_group("Bar3", [18, -5], [12, 60], 4, [0.23, 0.51, 0.96], 100, {"a": 1, "k": [{"t": 0, "s": [100, 82]}, {"t": 60, "s": [100, 108]}, {"t": 120, "s": [100, 82]}]}),
                ],
                "ip": 0,
                "op": 120,
                "st": 0,
            },
        ],
    }


def _make_planner_lottie() -> dict:
    return {
        "v": "5.7.4",
        "fr": 30,
        "ip": 0,
        "op": 120,
        "w": 180,
        "h": 112,
        "nm": "GraduationPlannerLottie",
        "ddd": 0,
        "assets": [],
        "layers": [
            {
                "ddd": 0,
                "ind": 1,
                "ty": 4,
                "nm": "StepStairs",
                "sr": 1,
                "ks": {"o": {"a": 0, "k": 100}, "r": {"a": 0, "k": 0}, "p": {"a": 0, "k": [90, 58, 0]}, "a": {"a": 0, "k": [0, 0, 0]}, "s": {"a": 0, "k": [100, 100, 100]}},
                "shapes": [
                    _rect_group("Step1", [-42, 18], [18, 22], 5, [0.73, 0.9, 0.99], 95, {"a": 1, "k": [{"t": 0, "s": [100, 90]}, {"t": 40, "s": [100, 108]}, {"t": 120, "s": [100, 90]}]}),
                    _rect_group("Step2", [-14, 10], [18, 38], 5, [0.49, 0.83, 0.99], 95, {"a": 1, "k": [{"t": 0, "s": [100, 95]}, {"t": 60, "s": [100, 110]}, {"t": 120, "s": [100, 95]}]}),
                    _rect_group("Step3", [14, 1], [18, 56], 5, [0.23, 0.51, 0.96], 100, {"a": 1, "k": [{"t": 0, "s": [100, 90]}, {"t": 80, "s": [100, 108]}, {"t": 120, "s": [100, 90]}]}),
                    _rect_group("Step4", [42, -7], [18, 72], 5, [0.51, 0.55, 0.97], 95, {"a": 1, "k": [{"t": 0, "s": [100, 88]}, {"t": 95, "s": [100, 106]}, {"t": 120, "s": [100, 88]}]}),
                ],
                "ip": 0,
                "op": 120,
                "st": 0,
            },
            {
                "ddd": 0,
                "ind": 2,
                "ty": 4,
                "nm": "MilestoneBeacon",
                "sr": 1,
                "ks": {
                    "o": {"a": 1, "k": [{"t": 0, "s": [55]}, {"t": 60, "s": [100]}, {"t": 120, "s": [55]}]},
                    "r": {"a": 0, "k": 0},
                    "p": {"a": 1, "k": [{"t": 0, "s": [48, 28, 0]}, {"t": 60, "s": [132, 18, 0]}, {"t": 120, "s": [48, 28, 0]}]},
                    "a": {"a": 0, "k": [0, 0, 0]},
                    "s": {"a": 0, "k": [100, 100, 100]},
                },
                "shapes": [
                    {
                        "ty": "gr",
                        "nm": "BeaconOrb",
                        "it": [
                            {"ty": "el", "d": 1, "s": {"a": 0, "k": [14, 14]}, "p": {"a": 0, "k": [0, 0]}},
                            {"ty": "fl", "c": {"a": 0, "k": [0.23, 0.51, 0.96, 1]}, "o": {"a": 0, "k": 95}},
                            {"ty": "tr", "p": {"a": 0, "k": [0, 0]}, "a": {"a": 0, "k": [0, 0]}, "s": {"a": 0, "k": [100, 100]}, "r": {"a": 0, "k": 0}, "o": {"a": 0, "k": 100}},
                        ],
                    }
                ],
                "ip": 0,
                "op": 120,
                "st": 0,
            },
        ],
    }


def _make_courses_lottie() -> dict:
    return {
        "v": "5.7.4",
        "fr": 30,
        "ip": 0,
        "op": 120,
        "w": 180,
        "h": 112,
        "nm": "CourseCatalogLottie",
        "ddd": 0,
        "assets": [],
        "layers": [
            {
                "ddd": 0,
                "ind": 1,
                "ty": 4,
                "nm": "CardFrame",
                "sr": 1,
                "ks": {"o": {"a": 0, "k": 100}, "r": {"a": 0, "k": 0}, "p": {"a": 0, "k": [90, 56, 0]}, "a": {"a": 0, "k": [0, 0, 0]}, "s": {"a": 0, "k": [100, 100, 100]}},
                "shapes": [
                    _rect_group("SheetBg", [0, 0], [116, 76], 12, [0.73, 0.9, 0.99], 32),
                    _rect_group("Row1", [-6, -18], [84, 10], 5, [0.23, 0.51, 0.96], 95, {"a": 1, "k": [{"t": 0, "s": [90, 100]}, {"t": 60, "s": [104, 100]}, {"t": 120, "s": [90, 100]}]}),
                    _rect_group("Row2", [-12, 0], [72, 10], 5, [0.49, 0.83, 0.99], 95, {"a": 1, "k": [{"t": 0, "s": [104, 100]}, {"t": 60, "s": [86, 100]}, {"t": 120, "s": [104, 100]}]}),
                    _rect_group("Row3", [-8, 18], [80, 10], 5, [0.51, 0.55, 0.97], 90, {"a": 1, "k": [{"t": 0, "s": [88, 100]}, {"t": 60, "s": [102, 100]}, {"t": 120, "s": [88, 100]}]}),
                ],
                "ip": 0,
                "op": 120,
                "st": 0,
            }
        ],
    }


LOTTIE_PRESETS = {
    "prediction": _make_prediction_lottie(),
    "planner": _make_planner_lottie(),
    "courses": _make_courses_lottie(),
}

SVG_FALLBACKS = {
    "prediction": """
        <svg viewBox="0 0 180 112" width="100%" height="104" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="26" y="14" width="128" height="84" rx="16" fill="rgba(59,130,246,0.08)" stroke="#3B82F6" stroke-width="1.5"/>
          <path d="M46 74 L74 50 L96 60 L128 34" stroke="#3B82F6" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
          <circle cx="128" cy="34" r="5" fill="#7DD3FC" stroke="#3B82F6" stroke-width="2"/>
        </svg>
    """,
    "planner": """
        <svg viewBox="0 0 180 112" width="100%" height="104" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="26" y="14" width="128" height="84" rx="16" fill="rgba(79,134,247,0.08)" stroke="#4F86F7" stroke-width="1.5"/>
          <rect x="46" y="60" width="14" height="24" rx="4" fill="#BAE6FD"/>
          <rect x="68" y="46" width="14" height="38" rx="4" fill="#7DD3FC"/>
          <rect x="90" y="34" width="14" height="50" rx="4" fill="#3B82F6"/>
          <rect x="112" y="26" width="14" height="58" rx="4" fill="#818CF8"/>
        </svg>
    """,
    "courses": """
        <svg viewBox="0 0 180 112" width="100%" height="104" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="26" y="14" width="128" height="84" rx="16" fill="rgba(125,211,252,0.12)" stroke="#7DD3FC" stroke-width="1.5"/>
          <line x1="48" y1="38" x2="128" y2="38" stroke="#3B82F6" stroke-width="3" stroke-linecap="round"/>
          <line x1="48" y1="56" x2="114" y2="56" stroke="#64748B" stroke-width="2.5" stroke-linecap="round" opacity="0.6"/>
          <line x1="48" y1="74" x2="100" y2="74" stroke="#818CF8" stroke-width="2.5" stroke-linecap="round"/>
        </svg>
    """,
}


def render_slow_lottie(preset_key: str, height: int = 112) -> None:
    """Menjalankan Lottie dalam slow loop (~0.45x) dengan fallback ilustrasi SVG."""
    payload = json.dumps(LOTTIE_PRESETS.get(preset_key, LOTTIE_PRESETS["prediction"]))
    fallback_svg = SVG_FALLBACKS.get(preset_key, SVG_FALLBACKS["prediction"])
    elem_id = f"lottie-{preset_key}"

    html = f"""
    <div style="display:flex;align-items:center;justify-content:center;width:100%;height:{height}px;overflow:hidden;">
      <div id="{elem_id}" style="width:176px;height:{height}px;"></div>
      <div id="{elem_id}-fallback" style="display:none;width:176px;height:{height}px;">{fallback_svg}</div>
    </div>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/lottie-web/5.12.2/lottie.min.js"></script>
    <script>
      (function() {{
        const container = document.getElementById("{elem_id}");
        const fallback = document.getElementById("{elem_id}-fallback");
        const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        try {{
          if (window.lottie && container) {{
            const anim = window.lottie.loadAnimation({{
              container: container,
              renderer: "svg",
              loop: !reduced,
              autoplay: !reduced,
              animationData: {payload}
            }});
            anim.setSpeed(0.45);
          }} else {{
            throw new Error("Lottie unavailable");
          }}
        }} catch (err) {{
          if (container) container.style.display = "none";
          if (fallback) fallback.style.display = "block";
        }}
      }})();
    </script>
    """
    components.html(html, height=height + 8)
