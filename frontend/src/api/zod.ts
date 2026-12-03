import { z } from 'zod';

const envFields = {
  source_file: z.string(),
  generated_at: z.string(),
};

export const HealthSchema = z.object({ status: z.string() });

export const EnginesSchema = z.object({
  dataset: z.string(),
  unit_ids: z.array(z.number()),
});

export const DatasetCountsSchema = z.object({
  dataset: z.string(),
  n_features: z.number(),
  n_train_windows: z.number(),
  frac_train_windows_at_cap: z.number(),
  n_test_engines: z.number(),
  n_test_above_cap: z.number(),
  n_test_eol_lt30: z.number(),
  max_test_rul: z.number(),
  n_val_engines: z.number(),
  n_val_windows: z.number(),
  frac_val_windows_at_cap: z.number(),
  binomial_se_coverage_p085: z.number(),
});

export const MetaSchema = z.object({
  ...envFields,
  project_name: z.string(),
  api_version: z.string(),
  datasets: z.array(z.string()),
  models: z.array(z.string()),
  model_labels: z.record(z.string()),
  seeds: z.array(z.number()),
  rul_cap: z.number(),
  window_size: z.number(),
  health_thresholds: z.record(z.number()),
  notices: z.object({
    notice_a: z.string(),
    notice_b: z.string(),
    notice_c: z.string(),
  }),
  limitations: z.array(z.string()),
  git_sha: z.string().nullable(),
  data_fingerprint: z.record(z.unknown()),
  counts: z.array(DatasetCountsSchema),
});

export const ThreeAxisRowSchema = z.object({
  dataset: z.string(),
  model: z.string(),
  rmse_test_raw: z.number(),
  rmse_test_raw_std: z.number(),
  rmse_test_raw_ci_lo: z.number(),
  rmse_test_raw_ci_hi: z.number(),
  nasa_test_raw: z.number(),
  rmse_test_capped: z.number(),
  rmse_test_capped_std: z.number(),
  rmse_test_capped_ci_lo: z.number(),
  rmse_test_capped_ci_hi: z.number(),
  nasa_test_capped: z.number(),
  picp_val_heldout: z.number(),
  picp_val_heldout_std: z.number(),
  picp_before_val_heldout: z.number(),
  picp_test_raw: z.number(),
  picp_test_raw_std: z.number(),
  picp_before_test_raw: z.number(),
  mpiw_after: z.number(),
  mpiw_before: z.number(),
  picp_test_capped: z.number(),
  picp_test_capped_std: z.number(),
  picp_before_test_capped: z.number(),
  sensor_hit: z.number(),
  sensor_hit_ci_lo: z.number(),
  sensor_hit_ci_hi: z.number(),
  evidence_overlap: z.number(),
  relevance_mean_label: z.number(),
  relevance_n_pairs: z.number(),
});

export const Axis1VerdictRowSchema = z.object({
  dataset: z.string(),
  split: z.string(),
  pairs: z.number(),
  distinguishable: z.number(),
});

export const OverviewSchema = z.object({
  ...envFields,
  headline: z.string(),
  subheadline: z.string(),
  three_axis: z.array(ThreeAxisRowSchema),
  axis1_verdicts: z.array(Axis1VerdictRowSchema),
  kpis: z.record(z.number()),
});

export const ReportSchema = z.object({
  ...envFields,
  markdown: z.string(),
  encoding_note: z.string(),
});

export const AccuracySchema = z.object({
  ...envFields,
  summary: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      split: z.string(),
      rmse_mean: z.number(),
      rmse_std: z.number(),
      mae_mean: z.number(),
      mae_std: z.number(),
      nasa_mean: z.number().nullable(),
      nasa_std: z.number().nullable(),
      rmse_0_30: z.number(),
      rmse_30_100: z.number(),
      rmse_100_125: z.number(),
      rmse_ci_lo: z.number(),
      rmse_ci_hi: z.number(),
      n_engines: z.number(),
    }),
  ),
  test_error_by_bucket: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      bucket: z.string(),
      n_engines: z.number(),
      mean_signed_error: z.number(),
      rmse: z.number(),
    }),
  ),
  val_residuals: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      val_resid_mean: z.number(),
      val_resid_std: z.number(),
    }),
  ),
  per_run: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      seed: z.number(),
      split: z.string(),
      rmse: z.number(),
      mae: z.number(),
      nasa: z.number().nullable(),
      rmse_0_30: z.number(),
      rmse_30_100: z.number(),
      rmse_100_125: z.number(),
    }),
  ),
  nasa_caveat: z.string(),
});

export const PairwiseSchema = z.object({
  ...envFields,
  rows: z.array(
    z.object({
      dataset: z.string(),
      split: z.string(),
      model_a: z.string(),
      model_b: z.string(),
      mean_diff_a_minus_b: z.number(),
      ci_lo: z.number(),
      ci_hi: z.number(),
      verdict: z.string(),
      distinguishable: z.boolean(),
    }),
  ),
  verdicts: z.array(Axis1VerdictRowSchema),
});

export const PredictionsSchema = z.object({
  ...envFields,
  dataset: z.string(),
  model: z.string(),
  seed: z.number(),
  split: z.enum(['val', 'test']),
  total_points: z.number(),
  returned_points: z.number(),
  downsampled: z.boolean(),
  points: z.array(
    z.object({
      index: z.number(),
      unit: z.number(),
      end_cycle: z.number().nullable(),
      y_true_raw: z.number(),
      y_true_capped: z.number(),
      y_pred: z.number(),
      error: z.number(),
    }),
  ),
});

export const WorstEnginesSchema = z.object({
  ...envFields,
  engines: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      rank: z.number(),
      engine: z.number(),
      true_rul: z.number(),
      pred_seed_mean: z.number(),
      error: z.number(),
    }),
  ),
  overlap: z.array(
    z.object({
      dataset: z.string(),
      top_k: z.number(),
      shared_by_all_4_models: z.array(z.number()),
      n_shared: z.number(),
    }),
  ),
});

export const UncertaintySchema = z.object({
  ...envFields,
  summary: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      split: z.string(),
      level: z.number(),
      q_cycles: z.number(),
      before_picp: z.number(),
      after_picp: z.number(),
      after_picp_std: z.number(),
      before_mpiw: z.number(),
      after_mpiw: z.number(),
      before_picp_crit: z.number(),
      after_picp_crit: z.number(),
      before_mpiw_crit: z.number(),
      after_mpiw_crit: z.number(),
    }),
  ),
  per_run: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      seed: z.number(),
      split: z.string(),
      level: z.number(),
      q_cycles: z.number(),
      before_picp: z.number(),
      before_mpiw: z.number(),
      before_picp_crit: z.number(),
      before_mpiw_crit: z.number(),
      after_picp: z.number(),
      after_mpiw: z.number(),
      after_picp_crit: z.number(),
      after_mpiw_crit: z.number(),
    }),
  ),
  calibration_curve: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      seed: z.number(),
      split: z.string(),
      nominal: z.number(),
      empirical: z.number(),
    }),
  ),
  lgbm_quantile_check: z.array(
    z.object({
      variant: z.string(),
      alpha: z.number(),
      best_iteration: z.number().nullable(),
      val_pinball: z.number(),
      val_share_below: z.number(),
      test_share_below: z.number(),
      n_distinct_val_predictions: z.number(),
      max_val_prediction: z.number(),
    }),
  ),
  above_cap: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      n_engines_above_cap: z.number(),
      after_coverage_above_cap: z.number(),
    }),
  ),
  upper_bounds: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      max_test_point: z.number(),
      max_test_upper_raw: z.number(),
      max_test_upper_after: z.number(),
    }),
  ),
  binomial_noise_note: z.string(),
});

export const RawByBucketSchema = z.object({
  ...envFields,
  raw_by_bucket: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      bucket: z.string(),
      n_windows: z.number(),
      raw_coverage: z.number(),
      raw_width: z.number(),
    }),
  ),
  val_engine_weighted: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      val_heldout_pooled_windows: z.number(),
      val_heldout_engine_weighted: z.number(),
    }),
  ),
});

export const UnitIntervalsSchema = z.object({
  ...envFields,
  dataset: z.string(),
  model: z.string(),
  seed: z.number(),
  unit: z.number(),
  split: z.enum(['val', 'test']),
  available_units: z.array(z.number()),
  points: z.array(
    z.object({
      index: z.number(),
      cycle: z.number().nullable(),
      y_true: z.number(),
      center: z.number(),
      std: z.number(),
      lo_80: z.number(),
      hi_80: z.number(),
      lo_90: z.number(),
      hi_90: z.number(),
      lo_95: z.number(),
      hi_95: z.number(),
    }),
  ),
});

export const AttributionGlobalSchema = z.object({
  ...envFields,
  per_seed: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      seed: z.number(),
      feature: z.string(),
      kind: z.string(),
      baseline_rmse: z.number(),
      importance_mean: z.number(),
      importance_std: z.number(),
    }),
  ),
  seed_aggregated: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      feature: z.string(),
      kind: z.string(),
      importance_mean: z.number(),
      seed_std: z.number(),
    }),
  ),
});

export const AttributionStabilitySchema = z.object({
  ...envFields,
  rows: z.array(
    z.object({
      dataset: z.string(),
      scope: z.string(),
      a: z.string(),
      b: z.string(),
      kendall_tau: z.number(),
      top5_overlap: z.number(),
    }),
  ),
  flags: z.record(z.unknown()),
  note: z.string(),
});

export const AttributionComponentsSchema = z.object({
  ...envFields,
  rows: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      component: z.string(),
      importance_mean: z.number(),
      std_over_seeds: z.number(),
    }),
  ),
  unreviewed_map: z.boolean(),
  low_confidence_sensors: z.array(z.string()),
  warning: z.string(),
});

export const AttributionLocalSchema = z.object({
  ...envFields,
  rows: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      seed: z.number(),
      example: z.string(),
      test_unit: z.number(),
      true_rul: z.number(),
      pred_rul: z.number(),
      rank: z.number(),
      feature: z.string(),
      kind: z.string(),
      delta_cycles: z.number(),
      in_top_k: z.boolean(),
      direction_text: z.string(),
    }),
  ),
  sign_convention: z.string(),
});

export const SensorsSchema = z.object({
  ...envFields,
  sensors: z.array(
    z.object({
      sensor_id: z.string(),
      symbol: z.string(),
      description: z.string(),
      unit: z.string(),
      used_by: z.string(),
      component: z.string().nullable(),
      mapping_confidence: z.string().nullable(),
      mapping_why: z.string().nullable(),
      trends: z.array(
        z.object({
          dataset: z.string(),
          spearman_vs_rul: z.number(),
          median_change: z.number(),
          frac_engines_rising: z.number(),
          n_engines: z.number(),
          direction_hint: z.string(),
        }),
      ),
    }),
  ),
  unreviewed_map: z.boolean(),
  low_confidence_sensors: z.array(z.string()),
});

export const KbStatsSchema = z.object({
  ...envFields,
  documents: z.number(),
  documents_local_only: z.number(),
  chunks: z.number(),
  chunks_shared: z.number(),
  chunks_local_only: z.number(),
  chunks_below_min_tokens: z.number(),
  chunks_above_max_tokens: z.number(),
  tokens_min: z.number(),
  tokens_median: z.number(),
  tokens_max: z.number(),
  chunk_tokens: z.record(z.number()),
  chunks_per_document: z.record(z.number()),
  tag_coverage: z.record(z.number()),
});

export const KbDocumentsSchema = z.object({
  ...envFields,
  documents: z.array(
    z.object({
      doc_id: z.string(),
      title: z.string(),
      authors: z.string(),
      url: z.string(),
      license: z.string(),
      date_retrieved: z.string(),
      local_path: z.string(),
      doc_type: z.string(),
      redistribute: z.boolean(),
      included: z.string(),
      notes: z.string(),
      local_only: z.boolean(),
    }),
  ),
});

export const ChunkSchema = z.object({
  chunk_id: z.string(),
  doc_id: z.string(),
  title: z.string(),
  doc_type: z.string(),
  page: z.number().nullable().optional(),
  section: z.string().nullable().optional(),
  text: z.string(),
  n_tokens: z.number(),
  license: z.string(),
  source_url: z.string(),
  local_only: z.boolean().default(false),
  component_tags: z.array(z.string()).default([]),
  fault_mode_tags: z.array(z.string()).default([]),
  sensor_tags: z.array(z.string()).default([]),
  tag_review_status: z.string().nullable().optional(),
});

export const ChunksListSchema = z.object({
  count: z.number(),
  chunks: z.array(ChunkSchema),
});

export const RetrievalMetricsSchema = z.object({
  ...envFields,
  metrics: z.array(
    z.object({
      mode: z.string(),
      metric: z.string(),
      mean: z.number(),
      ci_low: z.number(),
      ci_high: z.number(),
      n_queries: z.number(),
    }),
  ),
  paired: z.array(
    z.object({
      comparison: z.string(),
      metric: z.string(),
      mean_diff: z.number(),
      ci_low: z.number(),
      ci_high: z.number(),
      ci_excludes_zero: z.boolean(),
    }),
  ),
  run_info: z.record(z.unknown()),
  verdict: z.string(),
});

export const RetrievalExamplesSchema = z.object({
  ...envFields,
  examples: z.array(
    z.object({
      dataset: z.string(),
      example: z.string(),
      health_state: z.string(),
      mode: z.string(),
      model: z.string(),
      predicted_rul: z.number(),
      queries: z.array(z.string()),
      retrieved: z.array(
        z.object({
          chunk_id: z.string(),
          score: z.number(),
          dense_rank: z.number().nullable().optional(),
          bm25_rank: z.number().nullable().optional(),
        }),
      ),
      seed: z.number(),
      test_unit: z.number(),
      top_sensors: z.array(z.object({ feature: z.string(), delta_cycles: z.number() })),
      true_rul: z.number().nullable().optional(),
    }),
  ),
});

export const RetrievalGoldSchema = z.object({
  ...envFields,
  total_questions: z.number(),
  n_verified_by_human: z.number(),
  questions: z.array(
    z.object({
      qid: z.string(),
      query: z.string(),
      relevant: z.array(z.record(z.unknown())),
      status: z.string(),
      verified_by_human: z.boolean(),
    }),
  ),
  review_pool: z.array(
    z.object({
      qid: z.string(),
      query: z.string(),
      chunk_id: z.string(),
      found_by: z.string(),
      text_start: z.string(),
      relevant_yes_no: z.string().nullable().optional(),
    }),
  ),
  warning: z.string(),
});

export const PredictResponseSchema = z.object({
  dataset: z.string(),
  model: z.string(),
  seed: z.number(),
  unit_id: z.number(),
  rul_pred: z.number(),
  interval_level: z.number(),
  rul_lo: z.number(),
  rul_hi: z.number(),
  health_state: z.string(),
  top_sensors: z.array(
    z.object({
      feature: z.string(),
      kind: z.string(),
      delta_cycles: z.number(),
    }),
  ),
  official_true_rul: z.number(),
  notes: z.array(z.string()),
});

export const ExplainResponseSchema = PredictResponseSchema.extend({
  disclaimer: z.string(),
  explanation: z.object({
    status: z.string(),
    summary: z.string().nullable().optional(),
    findings: z.array(
      z.object({
        claim: z.string(),
        citations: z.array(z.string()),
      }),
    ),
    caveats: z.array(z.string()),
    citations: z.array(
      z.object({
        chunk_id: z.string(),
        doc_id: z.string(),
        title: z.string(),
        page: z.number().nullable().optional(),
        license: z.string(),
        source_url: z.string(),
      }),
    ),
    validator: z.object({
      passed: z.boolean(),
      errors: z.array(z.string()),
      attempts: z.number().nullable().optional(),
    }),
    llm: z.object({
      provider: z.string(),
      model: z.string(),
      prompt_version: z.string().nullable().optional(),
      generated_at: z.string().nullable().optional(),
      from_cache: z.boolean(),
      latency_s: z.number().nullable().optional(),
    }),
    retrieved: z.array(
      z.object({
        chunk_id: z.string(),
        score: z.number(),
        dense_rank: z.number().nullable().optional(),
        bm25_rank: z.number().nullable().optional(),
      }),
    ),
    queries: z.array(z.string()),
  }),
});

export const ExplanationsListSchema = z.object({
  items: z.array(
    z.object({
      file: z.string(),
      dataset: z.string(),
      model: z.string(),
      seed: z.number(),
      unit_id: z.number(),
      status: z.string(),
      prompt_version: z.string().nullable().optional(),
      validator_passed: z.boolean().nullable().optional(),
      rul_pred: z.number().nullable().optional(),
    }),
  ),
});

export const ExplanationsSummarySchema = z.object({
  ...envFields,
  total_saved: z.number(),
  counts_by_status: z.record(z.number()),
  counts_by_prompt_version: z.record(z.number()),
  rows: z.array(
    z.object({
      file: z.string(),
      dataset: z.string(),
      model: z.string(),
      seed: z.number(),
      unit_id: z.number(),
      status: z.string(),
      attempts: z.number(),
      validator_passed: z.boolean(),
      n_findings: z.number(),
      n_citations: z.number(),
      errors: z.string().nullable(),
      provider: z.string(),
      llm_model: z.string(),
      prompt_version: z.string(),
      latency_s: z.number(),
      summary: z.string(),
    }),
  ),
  failures: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      seed: z.number(),
      unit_id: z.number(),
      validator: z.record(z.unknown()),
      llm: z.record(z.unknown()),
    }),
  ),
  unseen_eval_note: z.string(),
});

export const Axis3Schema = z.object({
  ...envFields,
  summary: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      metric: z.string(),
      mean: z.number(),
      ci_low: z.number(),
      ci_high: z.number(),
      n_engines: z.number(),
    }),
  ),
  paired: z.array(
    z.object({
      dataset: z.string(),
      metric: z.string(),
      a: z.string(),
      b: z.string(),
      mean_diff: z.number(),
      ci_low: z.number(),
      ci_high: z.number(),
      ci_excludes_zero: z.boolean(),
    }),
  ),
  overlap: z.array(
    z.object({
      dataset: z.string(),
      a: z.string(),
      b: z.string(),
      jaccard: z.number(),
    }),
  ),
  circular_saturated_flag: z.boolean(),
  warning: z.string(),
});

export const RelevanceSchema = z.object({
  ...envFields,
  rows: z.array(
    z.object({
      dataset: z.string(),
      model: z.string(),
      metric: z.string(),
      mean: z.number(),
      ci_low: z.number(),
      ci_high: z.number(),
      n_pairs: z.number(),
    }),
  ),
  n_human_reviewed: z.number(),
  total_pairs: z.number(),
  statement: z.string(),
});

export const RunsSchema = z.object({
  ...envFields,
  runs: z.array(
    z.object({
      run_id: z.string(),
      dataset: z.string(),
      model: z.string(),
      seed: z.number(),
      n_features: z.number(),
      n_engineered_features: z.number().nullable().optional(),
      param_count: z.number().nullable().optional(),
      best_epoch: z.number().nullable().optional(),
      epochs_run: z.number().nullable().optional(),
      best_iteration_point: z.number().nullable().optional(),
      best_val_rmse_cycles: z.number().nullable().optional(),
      val_pred_std_cycles: z.number(),
      collapsed: z.boolean(),
      has_learning_curve: z.boolean(),
      git_sha: z.string().nullable(),
      config_hash: z.string().nullable(),
      data_checksum: z.string().nullable(),
      library_versions: z.record(z.unknown()),
    }),
  ),
  min_val_pred_std_cycles: z.number(),
  n_collapsed: z.number(),
  split_manifests: z.record(z.unknown()),
  train_seconds_note: z.string(),
});

export const TrainingCurveSchema = z.object({
  ...envFields,
  dataset: z.string(),
  model: z.string(),
  seed: z.number(),
  has_epochs: z.boolean(),
  epochs: z.array(
    z.object({
      epoch: z.number(),
      train_loss: z.number(),
      val_loss: z.number(),
      val_rmse_cycles: z.number(),
      val_pred_std_cycles: z.number(),
      lr: z.number(),
    }),
  ),
  note: z.string().nullable().optional(),
});

export const ConfigSchema = z.object({
  ...envFields,
  config: z.record(z.unknown()),
});

export const VerifySchema = z.object({
  ...envFields,
  files: z.array(
    z.object({
      label: z.string(),
      path: z.string(),
      status: z.enum(['OK', 'MISSING']),
      bytes: z.number(),
      mtime_utc: z.string().nullable().optional(),
    }),
  ),
  n_ok: z.number(),
  n_total: z.number(),
  kb_chunks: z.number(),
  kb_chunks_shared: z.number(),
  kb_chunks_local: z.number(),
  saved_explanations: z.number(),
  training_logs: z.number(),
  openapi_v4_present: z.boolean(),
  api_version: z.string(),
  api_status: z.string(),
  data_fingerprint: z.record(z.unknown()),
  test_suite_note: z.string(),
});

export const FiguresSchema = z.object({
  ...envFields,
  figures: z.array(
    z.object({
      id: z.string(),
      title: z.string(),
      source_file: z.string(),
      generated_at: z.string(),
    }),
  ),
});

export const SpotCheckRowSchema = z.object({
  file: z.string(),
  dataset: z.string(),
  model: z.string(),
  unit_id: z.number(),
  status: z.string(),
  summary: z.string(),
  citations_valid: z.string(),
  reasoning_acceptable: z.string(),
  notes: z.string(),
});

export const SpotCheckListSchema = z.object({
  ...envFields,
  n_rated: z.number(),
  total: z.number(),
  rows: z.array(SpotCheckRowSchema),
});

export const SpotCheckUpdateSchema = z.object({
  ...envFields,
  row: SpotCheckRowSchema,
  n_rated: z.number(),
  total: z.number(),
});

export const RelevanceLabelRowSchema = z.object({
  dataset: z.string(),
  model: z.string(),
  unit: z.number(),
  query: z.string(),
  chunk_id: z.string(),
  chunk_text: z.string(),
  label_0_1_2: z.number(),
  notes: z.string(),
});

export const RelevanceLabelsListSchema = z.object({
  ...envFields,
  n_human_reviewed: z.number(),
  total: z.number(),
  rows: z.array(RelevanceLabelRowSchema),
});

export const RelevanceLabelUpdateSchema = z.object({
  ...envFields,
  row: RelevanceLabelRowSchema,
  backup_file: z.string().nullable(),
  n_human_reviewed: z.number(),
  total: z.number(),
});

export type MetaData = z.infer<typeof MetaSchema>;
export type OverviewData = z.infer<typeof OverviewSchema>;
export type ThreeAxisRow = z.infer<typeof ThreeAxisRowSchema>;
export type AccuracyData = z.infer<typeof AccuracySchema>;
export type PairwiseData = z.infer<typeof PairwiseSchema>;
export type PredictionsData = z.infer<typeof PredictionsSchema>;
export type WorstEnginesData = z.infer<typeof WorstEnginesSchema>;
export type UncertaintyData = z.infer<typeof UncertaintySchema>;
export type RawByBucketData = z.infer<typeof RawByBucketSchema>;
export type UnitIntervalsData = z.infer<typeof UnitIntervalsSchema>;
export type AttributionGlobalData = z.infer<typeof AttributionGlobalSchema>;
export type AttributionStabilityData = z.infer<typeof AttributionStabilitySchema>;
export type AttributionComponentsData = z.infer<typeof AttributionComponentsSchema>;
export type AttributionLocalData = z.infer<typeof AttributionLocalSchema>;
export type SensorsData = z.infer<typeof SensorsSchema>;
export type KbStatsData = z.infer<typeof KbStatsSchema>;
export type KbDocumentsData = z.infer<typeof KbDocumentsSchema>;
export type ChunkData = z.infer<typeof ChunkSchema>;
export type RetrievalMetricsData = z.infer<typeof RetrievalMetricsSchema>;
export type RetrievalExamplesData = z.infer<typeof RetrievalExamplesSchema>;
export type RetrievalGoldData = z.infer<typeof RetrievalGoldSchema>;
export type PredictData = z.infer<typeof PredictResponseSchema>;
export type ExplainData = z.infer<typeof ExplainResponseSchema>;
export type ExplanationsListData = z.infer<typeof ExplanationsListSchema>;
export type ExplanationsSummaryData = z.infer<typeof ExplanationsSummarySchema>;
export type Axis3Data = z.infer<typeof Axis3Schema>;
export type RelevanceData = z.infer<typeof RelevanceSchema>;
export type RunsData = z.infer<typeof RunsSchema>;
export type TrainingCurveData = z.infer<typeof TrainingCurveSchema>;
export type ConfigData = z.infer<typeof ConfigSchema>;
export type VerifyData = z.infer<typeof VerifySchema>;
export type SpotCheckListData = z.infer<typeof SpotCheckListSchema>;
export type SpotCheckRow = z.infer<typeof SpotCheckRowSchema>;
export type RelevanceLabelsListData = z.infer<typeof RelevanceLabelsListSchema>;
export type RelevanceLabelRow = z.infer<typeof RelevanceLabelRowSchema>;
