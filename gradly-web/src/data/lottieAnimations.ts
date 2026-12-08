// Animasi Lottie lokal berpalet biru spektrum untuk masing-masing 3 fitur utama
// Dirancang menggunakan grup Bodymovin standar (gr + tr) agar selalu dirender mulus oleh lottie-web

function rectGroup(
  name: string,
  pos: [number, number],
  size: [number, number],
  radius: number,
  fillRgb: [number, number, number],
  opacity = 100,
  scaleAnim?: unknown,
  posAnim?: unknown,
) {
  return {
    ty: "gr",
    nm: name,
    it: [
      {
        ty: "rc",
        d: 1,
        s: { a: 0, k: size },
        p: { a: 0, k: [0, 0] },
        r: { a: 0, k: radius },
      },
      {
        ty: "fl",
        c: { a: 0, k: [...fillRgb, 1] },
        o: { a: 0, k: opacity },
      },
      {
        ty: "tr",
        p: posAnim ?? { a: 0, k: pos },
        a: { a: 0, k: [0, 0] },
        s: scaleAnim ?? { a: 0, k: [100, 100] },
        r: { a: 0, k: 0 },
        o: { a: 0, k: 100 },
      },
    ],
  };
}

function ellipseStrokeGroup(
  name: string,
  pos: [number, number],
  size: [number, number],
  strokeRgb: [number, number, number],
  strokeWidth: number,
  dash?: number,
) {
  return {
    ty: "gr",
    nm: name,
    it: [
      {
        ty: "el",
        d: 1,
        s: { a: 0, k: size },
        p: { a: 0, k: [0, 0] },
      },
      {
        ty: "st",
        c: { a: 0, k: [...strokeRgb, 1] },
        o: { a: 0, k: 90 },
        w: { a: 0, k: strokeWidth },
        ...(dash ? { d: [{ n: "d", nm: "dash", v: { a: 0, k: dash } }, { n: "g", nm: "gap", v: { a: 0, k: 8 } }] } : {}),
      },
      {
        ty: "tr",
        p: { a: 0, k: pos },
        a: { a: 0, k: [0, 0] },
        s: { a: 0, k: [100, 100] },
        r: { a: 0, k: 0 },
        o: { a: 0, k: 100 },
      },
    ],
  };
}

// 1. Prediksi Nilai Akhir: Target gauge & indikator nilai naik turun
const predictionLottie = {
  v: "5.7.4",
  fr: 30,
  ip: 0,
  op: 120,
  w: 180,
  h: 112,
  nm: "GradePredictionLottie",
  ddd: 0,
  assets: [],
  layers: [
    {
      ddd: 0,
      ind: 1,
      ty: 4,
      nm: "OrbitTarget",
      sr: 1,
      ks: {
        o: { a: 0, k: 100 },
        r: { a: 1, k: [{ t: 0, s: [0] }, { t: 120, s: [360] }] },
        p: { a: 0, k: [52, 56, 0] },
        a: { a: 0, k: [0, 0, 0] },
        s: { a: 0, k: [100, 100, 100] },
      },
      shapes: [ellipseStrokeGroup("RingOuter", [0, 0], [64, 64], [0.23, 0.51, 0.96], 3.5, 14)],
      ip: 0,
      op: 120,
      st: 0,
    },
    {
      ddd: 0,
      ind: 2,
      ty: 4,
      nm: "PulseCore",
      sr: 1,
      ks: {
        o: { a: 1, k: [{ t: 0, s: [45] }, { t: 60, s: [95] }, { t: 120, s: [45] }] },
        r: { a: 0, k: 0 },
        p: { a: 0, k: [52, 56, 0] },
        a: { a: 0, k: [0, 0, 0] },
        s: {
          a: 1,
          k: [
            { t: 0, s: [85, 85, 100] },
            { t: 60, s: [110, 110, 100] },
            { t: 120, s: [85, 85, 100] },
          ],
        },
      },
      shapes: [
        {
          ty: "gr",
          nm: "CoreDot",
          it: [
            { ty: "el", d: 1, s: { a: 0, k: [28, 28] }, p: { a: 0, k: [0, 0] } },
            { ty: "fl", c: { a: 0, k: [0.49, 0.83, 0.99, 1] }, o: { a: 0, k: 60 } },
            { ty: "tr", p: { a: 0, k: [0, 0] }, a: { a: 0, k: [0, 0] }, s: { a: 0, k: [100, 100] }, r: { a: 0, k: 0 }, o: { a: 0, k: 100 } },
          ],
        },
      ],
      ip: 0,
      op: 120,
      st: 0,
    },
    {
      ddd: 0,
      ind: 3,
      ty: 4,
      nm: "ScoreBars",
      sr: 1,
      ks: {
        o: { a: 0, k: 100 },
        r: { a: 0, k: 0 },
        p: { a: 0, k: [122, 56, 0] },
        a: { a: 0, k: [0, 0, 0] },
        s: { a: 0, k: [100, 100, 100] },
      },
      shapes: [
        rectGroup("Bar1", [-18, 10], [12, 30], 4, [0.73, 0.9, 0.99], 95, {
          a: 1,
          k: [
            { t: 0, s: [100, 75] },
            { t: 60, s: [100, 105] },
            { t: 120, s: [100, 75] },
          ],
        }),
        rectGroup("Bar2", [0, 2], [12, 46], 4, [0.31, 0.53, 0.97], 95, {
          a: 1,
          k: [
            { t: 0, s: [100, 105] },
            { t: 60, s: [100, 78] },
            { t: 120, s: [100, 105] },
          ],
        }),
        rectGroup("Bar3", [18, -5], [12, 60], 4, [0.23, 0.51, 0.96], 100, {
          a: 1,
          k: [
            { t: 0, s: [100, 82] },
            { t: 60, s: [100, 108] },
            { t: 120, s: [100, 82] },
          ],
        }),
      ],
      ip: 0,
      op: 120,
      st: 0,
    },
  ],
};

// 2. Perencana Kelulusan: Tangga akumulasi SKS bertahap & titik target kelulusan
const plannerLottie = {
  v: "5.7.4",
  fr: 30,
  ip: 0,
  op: 120,
  w: 180,
  h: 112,
  nm: "GraduationPlannerLottie",
  ddd: 0,
  assets: [],
  layers: [
    {
      ddd: 0,
      ind: 1,
      ty: 4,
      nm: "StepStairs",
      sr: 1,
      ks: {
        o: { a: 0, k: 100 },
        r: { a: 0, k: 0 },
        p: { a: 0, k: [90, 58, 0] },
        a: { a: 0, k: [0, 0, 0] },
        s: { a: 0, k: [100, 100, 100] },
      },
      shapes: [
        rectGroup("Step1", [-42, 18], [18, 22], 5, [0.73, 0.9, 0.99], 95, {
          a: 1,
          k: [{ t: 0, s: [100, 90] }, { t: 40, s: [100, 108] }, { t: 120, s: [100, 90] }],
        }),
        rectGroup("Step2", [-14, 10], [18, 38], 5, [0.49, 0.83, 0.99], 95, {
          a: 1,
          k: [{ t: 0, s: [100, 95] }, { t: 60, s: [100, 110] }, { t: 120, s: [100, 95] }],
        }),
        rectGroup("Step3", [14, 1], [18, 56], 5, [0.23, 0.51, 0.96], 100, {
          a: 1,
          k: [{ t: 0, s: [100, 90] }, { t: 80, s: [100, 108] }, { t: 120, s: [100, 90] }],
        }),
        rectGroup("Step4", [42, -7], [18, 72], 5, [0.51, 0.55, 0.97], 95, {
          a: 1,
          k: [{ t: 0, s: [100, 88] }, { t: 95, s: [100, 106] }, { t: 120, s: [100, 88] }],
        }),
      ],
      ip: 0,
      op: 120,
      st: 0,
    },
    {
      ddd: 0,
      ind: 2,
      ty: 4,
      nm: "MilestoneBeacon",
      sr: 1,
      ks: {
        o: { a: 1, k: [{ t: 0, s: [55] }, { t: 60, s: [100] }, { t: 120, s: [55] }] },
        r: { a: 0, k: 0 },
        p: {
          a: 1,
          k: [
            { t: 0, s: [48, 28, 0] },
            { t: 60, s: [132, 18, 0] },
            { t: 120, s: [48, 28, 0] },
          ],
        },
        a: { a: 0, k: [0, 0, 0] },
        s: { a: 0, k: [100, 100, 100] },
      },
      shapes: [
        {
          ty: "gr",
          nm: "BeaconOrb",
          it: [
            { ty: "el", d: 1, s: { a: 0, k: [14, 14] }, p: { a: 0, k: [0, 0] } },
            { ty: "fl", c: { a: 0, k: [0.23, 0.51, 0.96, 1] }, o: { a: 0, k: 95 } },
            { ty: "tr", p: { a: 0, k: [0, 0] }, a: { a: 0, k: [0, 0] }, s: { a: 0, k: [100, 100] }, r: { a: 0, k: 0 }, o: { a: 0, k: 100 } },
          ],
        },
      ],
      ip: 0,
      op: 120,
      st: 0,
    },
  ],
};

// 3. Data Mata Kuliah: Kartu transkrip & baris mata kuliah bergerak halus
const coursesLottie = {
  v: "5.7.4",
  fr: 30,
  ip: 0,
  op: 120,
  w: 180,
  h: 112,
  nm: "CourseCatalogLottie",
  ddd: 0,
  assets: [],
  layers: [
    {
      ddd: 0,
      ind: 1,
      ty: 4,
      nm: "CardFrame",
      sr: 1,
      ks: {
        o: { a: 0, k: 100 },
        r: { a: 0, k: 0 },
        p: { a: 0, k: [90, 56, 0] },
        a: { a: 0, k: [0, 0, 0] },
        s: { a: 0, k: [100, 100, 100] },
      },
      shapes: [
        rectGroup("SheetBg", [0, 0], [116, 76], 12, [0.73, 0.9, 0.99], 32),
        rectGroup("Row1", [-6, -18], [84, 10], 5, [0.23, 0.51, 0.96], 95, {
          a: 1,
          k: [{ t: 0, s: [90, 100] }, { t: 60, s: [104, 100] }, { t: 120, s: [90, 100] }],
        }),
        rectGroup("Row2", [-12, 0], [72, 10], 5, [0.49, 0.83, 0.99], 95, {
          a: 1,
          k: [{ t: 0, s: [104, 100] }, { t: 60, s: [86, 100] }, { t: 120, s: [104, 100] }],
        }),
        rectGroup("Row3", [-8, 18], [80, 10], 5, [0.51, 0.55, 0.97], 90, {
          a: 1,
          k: [{ t: 0, s: [88, 100] }, { t: 60, s: [102, 100] }, { t: 120, s: [88, 100] }],
        }),
      ],
      ip: 0,
      op: 120,
      st: 0,
    },
  ],
};

export const LOTTIE_DATA = {
  prediction: predictionLottie,
  planner: plannerLottie,
  courses: coursesLottie,
} as const;
