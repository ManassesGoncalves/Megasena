import { useEffect, useRef } from 'react';
import Plotly from 'plotly.js-dist-min';
import type { Config, Data, Layout } from 'plotly.js';

interface Props {
  data: Data[];
  layout?: Partial<Layout>;
  config?: Partial<Config>;
  height?: number;
}

const DARK_LAYOUT: Partial<Layout> = {
  paper_bgcolor: 'rgba(0,0,0,0)',
  plot_bgcolor: 'rgba(11,17,32,0.55)',
  font: { family: 'Inter, system-ui, sans-serif', color: '#cbd5e1', size: 12 },
  margin: { l: 48, r: 22, t: 28, b: 44 },
  xaxis: { gridcolor: 'rgba(51,65,85,0.45)', zerolinecolor: '#334155' },
  yaxis: { gridcolor: 'rgba(51,65,85,0.45)', zerolinecolor: '#334155' },
  legend: { orientation: 'h', y: 1.13, x: 0, bgcolor: 'rgba(0,0,0,0)' },
};

export function PlotChart({ data, layout, config, height = 340 }: Props) {
  const ref = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    const merged: Partial<Layout> = {
      ...DARK_LAYOUT,
      ...layout,
      height,
      xaxis: { ...DARK_LAYOUT.xaxis, ...(layout?.xaxis ?? {}) },
      yaxis: { ...DARK_LAYOUT.yaxis, ...(layout?.yaxis ?? {}) },
      margin: { ...DARK_LAYOUT.margin, ...(layout?.margin ?? {}) },
      legend: { ...DARK_LAYOUT.legend, ...(layout?.legend ?? {}) },
    };

    const mergedConfig: Partial<Config> = {
      responsive: true,
      displaylogo: false,
      modeBarButtonsToRemove: ['lasso2d', 'select2d'],
      ...config,
    };

    Plotly.react(el, data, merged, mergedConfig);

    const observer = new ResizeObserver(() => {
      Plotly.Plots.resize(el);
    });
    observer.observe(el);

    return () => {
      observer.disconnect();
    };
  }, [data, layout, config, height]);

  return <div ref={ref} style={{ width: '100%', minHeight: height }} />;
}
