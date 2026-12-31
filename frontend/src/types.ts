export interface OverviewData {
  metadata: {
    total_concursos: number;
    total_regulares: number;
    total_mega_da_virada: number;
    primeiro_concurso: number;
    ultimo_concurso: number;
    primeira_data: string;
    ultima_data: string;
    combinacoes_possiveis: number;
    probabilidade_aposta_simples: string;
  };
  validation: {
    is_valid: boolean;
    missing_count: number;
    anomaly_count: number;
    virada_count: number;
    borderline_audit: Array<Record<string, unknown>>;
  };
  uniformity: {
    expected_per_ball: number;
    adjusted_chi2: number;
    df: number;
    p_value: number;
    is_uniform_at_05: boolean;
  };
  sum_summary: {
    mean: number;
    theoretical_mean: number;
    std: number;
    theoretical_std: number;
  };
  latest_sync: {
    finished_at?: string;
    status?: string;
    latest_remote?: number;
  } | null;
  recent_contests: ContestItem[];
  disclaimer: string;
}

export interface ContestItem {
  numero: number;
  data_apuracao: string;
  dezenas: number[];
  soma: number;
  pares: number;
  impares: number;
  ganhadores_sena: number;
  premio_sena: number;
  valor_arrecadado: number;
  acumulado: boolean;
  is_mega_da_virada: boolean;
  virada_year: number | null;
}

export interface BallFreq {
  dezena: number;
  frequencia: number;
  frequencia_relativa: number;
  percentual_concursos: number;
  esperado: number;
  desvio: number;
  z_score: number;
  ic95_inf_pct: number;
  ic95_sup_pct: number;
  ultimos_50?: number;
  ultimos_100?: number;
  ultimos_200?: number;
  ultimos_500?: number;
}

export interface BallDelay {
  dezena: number;
  atraso_atual: number;
  maior_atraso_historico: number | null;
  intervalo_medio: number | null;
  intervalo_mediano: number | null;
  intervalo_teorico_esperado: number;
  total_aparicoes: number;
  nunca_sorteada: boolean;
}

export interface FullStatsData {
  metadata: OverviewData['metadata'];
  frequencies: {
    n_concursos: number;
    uniformity_test: OverviewData['uniformity'];
    top_10: BallFreq[];
    bottom_10: BallFreq[];
    all_balls: BallFreq[];
  };
  delays: {
    expected_gap_theoretical: number;
    warning: string;
    top_10_delayed: BallDelay[];
    all_balls: BallDelay[];
  };
  parity: {
    distribution: Array<{
      pares: number;
      impares: number;
      observado: number;
      percentual_observado: number;
      probabilidade_teorica_pct: number;
      esperado: number;
      desvio: number;
    }>;
    chi2_test: { chi2: number; df: number; p_value: number };
  };
  ranges: {
    decade_bands: Array<{
      faixa: string;
      observado: number;
      percentual_bolas: number;
      esperado: number;
      desvio: number;
    }>;
    profiles: Array<{
      perfil: string;
      observado: number;
      percentual_observado: number;
      probabilidade_teorica_pct: number;
      esperado: number;
    }>;
    low_mid_high: Record<string, number>;
  };
  sums: {
    min: number;
    max: number;
    mean: number;
    median: number;
    mode: number;
    mode_count: number;
    std: number;
    q1: number;
    q3: number;
    skewness: number;
    excess_kurtosis: number;
    theoretical_mean: number;
    theoretical_std: number;
    ks_test_vs_exact_combinatorial: { d_statistic: number; p_value_asymptotic_conservative: number };
  };
  sum_theoretical_curve: { sums: number[]; probabilities_pct: number[] };
  sum_observed_values: number[];
  sequences: {
    mean_consecutive_pairs_observed: number;
    mean_consecutive_pairs_theoretical: number;
    draws_with_at_least_one_consecutive_pair: number;
    draws_with_at_least_one_consecutive_pair_pct: number;
    draws_with_triple_or_more_consecutive: number;
    mean_internal_gap: number;
    median_internal_gap: number;
    max_internal_gap: number;
    distribution: Array<{
      pares_consecutivos: number;
      observado: number;
      percentual_observado: number;
      probabilidade_teorica_pct: number;
      esperado: number;
    }>;
  };
  pairs_and_triples: {
    pairs: PairTripleGroup;
    triples: PairTripleGroup;
  };
  repetitions: {
    n_pares_consecutivos: number;
    mean_overlap_consecutive: number;
    mean_overlap_theoretical: number;
    combinacoes_identicas_na_historia: number[][];
    pares_de_concursos_com_5_dezenas_em_comum: number;
    distribution: Array<{
      repetidas: number;
      observado: number;
      percentual_observado: number;
      probabilidade_teorica_pct: number;
      esperado: number;
    }>;
  };
  positions: {
    positions: Array<{
      posicao: number;
      media_observada: number;
      media_teorica: number;
      mediana: number;
      desvio_padrao: number;
      min: number;
      max: number;
    }>;
  };
  temporal_independence: {
    autocorrelacao_soma_lag1: number;
    p_valor_soma_lag1: number;
    autocorrelacao_pares_lag1: number;
    p_valor_pares_lag1: number;
    runs_test_soma_vs_183: {
      runs_observados: number;
      runs_esperados: number;
      z_score: number;
      p_value: number;
    };
  };
  periods: Array<{
    inicio_concurso: number;
    fim_concurso: number;
    inicio_data: string;
    fim_data: string;
    n_concursos: number;
    soma_media: number;
    pares_medio: number;
    chi2_ajustado_uniformidade: number;
    p_valor_uniformidade: number;
  }>;
  mega_da_virada: ViradaData;
}

export interface PairTripleGroup {
  total_combinacoes_testadas: number;
  esperado_por_combinacao: number;
  significativas_p_bruto_05: number;
  esperado_falsos_positivos_bruto_05: number;
  significativas_fdr_bh_05: number;
  significativas_bonferroni_05: number;
  top: Array<{
    combinacao: number[];
    observado: number;
    esperado: number;
    desvio: number;
    p_valor_bruto: number;
    q_valor_fdr_bh: number;
    p_valor_bonferroni: number;
    significativo_fdr_05: boolean;
  }>;
}

export interface ViradaData {
  n_edicoes: number;
  small_sample_warning: string;
  editions: Array<{
    ano: number;
    concurso: number;
    data: string;
    dezenas: number[];
    soma: number;
    pares: number;
    impares: number;
    ganhadores_sena: number;
    valor_arrecadado: number;
  }>;
  expected_frequency_per_ball: number;
  most_frequent_balls: Array<{ dezena: number; frequencia: number }>;
  never_drawn_balls: number[];
  expected_never_drawn_theoretical: number;
  uniformity_test: OverviewData['uniformity'];
  comparison_vs_regular: {
    soma_media_virada: number;
    soma_media_regular: number;
    soma_mannwhitney_p: number;
    pares_medio_virada: number;
    pares_medio_regular: number;
    pares_mannwhitney_p: number;
    dezenas_com_diferenca_fisher_bruto_05: number;
    dezenas_com_diferenca_fisher_fdr_05: number;
    menor_q_valor_fdr_dezenas: number;
  };
  parity: FullStatsData['parity'];
  ranges: FullStatsData['ranges'];
}

export interface CooccurrenceData {
  n_concursos: number;
  expected_pair: number;
  labels: string[];
  counts: number[][];
  deviation_off_diagonal: number[][];
}

export interface ClustersData {
  disclaimer: string;
  n_total: number;
  n_plotted: number;
  explained_variance_ratio: number[];
  clusters: Array<{
    cluster: number;
    count: number;
    soma_media: number;
    pares_medio: number;
    amplitude_media: number;
    consecutivos_medio: number;
  }>;
  points: Array<{
    numero: number;
    data: string;
    dezenas: number[];
    soma: number;
    pares: number;
    is_virada: boolean;
    cluster: number;
    pc1: number;
    pc2: number;
  }>;
}

export interface MonteCarloResult {
  is_simulated: boolean;
  source_label: string;
  n_draws: number;
  seed: number;
  sum_stats: {
    min: number;
    max: number;
    mean: number;
    std: number;
    theoretical_mean: number;
    theoretical_std: number;
  };
  sum_histogram: Array<{ faixa: string; centro: number; count: number; pct: number }>;
  parity: Array<{ pares: number; impares: number; pct_simulado: number; pct_teorico: number; pct_real: number | null }>;
  ranges: Array<{ faixa: string; pct_simulado: number; pct_teorico: number; pct_real: number | null }>;
  consecutive_pairs: Array<{ pares_consecutivos: number; pct_simulado: number; pct_teorico: number; pct_real: number | null }>;
  repetitions: Array<{ repetidas: number; pct_simulado: number; pct_teorico: number; pct_real: number | null }>;
}

export interface GameDescription {
  dezenas: number[];
  soma: number;
  soma_percentil_teorico: number;
  pares: number;
  impares: number;
  paridade_prob_teorica_pct: number;
  pares_consecutivos: number;
  consecutivos_prob_teorica_pct: number;
  distribuicao_faixas: Record<string, number>;
  perfil_faixas: string;
  perfil_prob_teorica_pct: number;
  probabilidade_individual: string;
  historico?: {
    total_concursos_comparados: number;
    contagem_acertos: Record<string, number>;
    ja_saiu_sena: boolean;
    quinas: number;
    quadras: number;
    ternos: number;
    melhores_ocorrencias: Array<{
      concurso: number;
      data: string;
      dezenas: number[];
      acertos: number;
      comuns: number[];
      is_mega_da_virada: boolean;
    }>;
    mega_da_virada: {
      total_edicoes: number;
      contagem_acertos: Record<string, number>;
      melhores_ocorrencias: Array<{
        ano: number;
        concurso: number;
        data: string;
        dezenas: number[];
        acertos: number;
        comuns: number[];
      }>;
    };
  };
}

export interface GeneratorResult {
  mode: string;
  seed: number | null;
  requested_quantity: number;
  generated_quantity: number;
  attempts: number;
  reached_limit: boolean;
  warning: string;
  coverage: {
    apostas_distintas: number;
    prob_sena_exata: number;
    prob_sena_pct: string;
    odds_sena: string;
    prob_quina_limite_superior: number;
    prob_quadra_limite_superior: number;
    nota_cobertura: string;
  };
  games: GameDescription[];
}

export interface HistoryResponse {
  analyses: Array<{
    id: number;
    created_at: string;
    kind: string;
    is_simulated: boolean;
    summary: string;
    params: Record<string, unknown>;
  }>;
  sync_runs: Array<{
    id: number;
    started_at: string;
    finished_at: string | null;
    source: string;
    latest_remote: number | null;
    total_fetched: number;
    total_errors: number;
    status: string;
    notes: string;
  }>;
}
