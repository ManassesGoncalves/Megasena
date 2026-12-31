
import type {
  ClustersData,
  CooccurrenceData,
  FullStatsData,
  GameDescription,
  GeneratorResult,
  HistoryResponse,
  MonteCarloResult,
  OverviewData,
} from './types';

// Em produção, utiliza /megasena/api.
// Localmente, utiliza /api, preservando o proxy do Vite.
const API_BASE = import.meta.env.PROD
  ? '/megasena/api'
  : '/api';

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${url.replace(/^\/api/, '')}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  });

  if (!res.ok) {
    let msg = `Erro HTTP ${res.status}`;

    try {
      const body = await res.json();
      if (body.detail) msg = body.detail;
    } catch {
      /* ignore */
    }

    throw new Error(msg);
  }

  return res.json() as Promise<T>;
}

export const api = {
  overview: () => request<OverviewData>('/api/overview'),

  fullStats: () => request<FullStatsData>('/api/stats/full'),

  cooccurrence: () => request<CooccurrenceData>('/api/stats/cooccurrence'),

  clusters: () => request<ClustersData>('/api/stats/clusters'),

  history: () => request<HistoryResponse>('/api/history/analyses'),

  sync: () =>
    request<{
      sync: Record<string, unknown>;
      validation: {
        is_valid: boolean;
        total_contests: number;
      };
    }>('/api/sync', {
      method: 'POST',
    }),

  runMonteCarlo: (n_draws: number, seed: number) =>
    request<MonteCarloResult>('/api/simulation/monte-carlo', {
      method: 'POST',
      body: JSON.stringify({ n_draws, seed }),
    }),

  generateGames: (payload: Record<string, unknown>) =>
    request<GeneratorResult>('/api/generator/games', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  compare: (dezenas: number[]) =>
    request<GameDescription>('/api/compare', {
      method: 'POST',
      body: JSON.stringify({ dezenas }),
    }),
};
