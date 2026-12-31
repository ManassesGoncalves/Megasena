declare module 'plotly.js-dist-min' {
  import type { Config, Data, Layout } from 'plotly.js';
  const PlotlyDist: {
    react: (root: HTMLElement | string, data: Data[], layout?: Partial<Layout>, config?: Partial<Config>) => Promise<HTMLElement>;
    Plots: {
      resize: (root: HTMLElement | string) => Promise<HTMLElement>;
    };
  };
  export default PlotlyDist;
}
