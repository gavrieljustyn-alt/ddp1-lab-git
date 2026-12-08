declare module "vanta/dist/vanta.waves.min" {
  interface VantaWavesOptions {
    el: HTMLElement | string;
    THREE?: unknown;
    mouseControls?: boolean;
    touchControls?: boolean;
    gyroControls?: boolean;
    minHeight?: number;
    minWidth?: number;
    scale?: number;
    scaleMobile?: number;
    color?: number;
    shininess?: number;
    waveHeight?: number;
    waveSpeed?: number;
    zoom?: number;
  }

  interface VantaEffect {
    destroy: () => void;
    resize?: () => void;
  }

  const VantaWaves: (options: VantaWavesOptions) => VantaEffect;
  export default VantaWaves;
}

declare module "plotly.js-dist-min" {
  import type { Config, Data, Layout } from "plotly.js";

  const PlotlyDist: {
    react: (
      root: HTMLElement | string,
      data: Data[],
      layout?: Partial<Layout>,
      config?: Partial<Config>,
    ) => Promise<HTMLElement>;
    newPlot: (
      root: HTMLElement | string,
      data: Data[],
      layout?: Partial<Layout>,
      config?: Partial<Config>,
    ) => Promise<HTMLElement>;
    Plots: {
      resize: (root: HTMLElement | string) => void;
    };
  };

  export default PlotlyDist;
}
