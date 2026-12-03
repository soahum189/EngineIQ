import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { apiGet, apiPost, apiPut } from '../client';
import * as S from '../zod';

const STATIC_STALE_MS = 10 * 60 * 1000;

function qParam(pairs: Record<string, string | number | undefined | null>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(pairs)) {
    if (v !== undefined && v !== null && v !== '') {
      sp.set(k, String(v));
    }
  }
  const s = sp.toString();
  return s ? `?${s}` : '';
}

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: ({ signal }) => apiGet('/v1/health', S.HealthSchema, signal),
    refetchInterval: 15_000,
    retry: 1,
    staleTime: 5_000,
  });
}

export function useMeta() {
  return useQuery({
    queryKey: ['meta'],
    queryFn: ({ signal }) => apiGet('/v1/meta', S.MetaSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useEngines(dataset: string) {
  return useQuery({
    queryKey: ['engines', dataset],
    queryFn: ({ signal }) => apiGet(`/v1/engines${qParam({ dataset })}`, S.EnginesSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useOverview() {
  return useQuery({
    queryKey: ['overview'],
    queryFn: ({ signal }) => apiGet('/v1/results/overview', S.OverviewSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useReport() {
  return useQuery({
    queryKey: ['report'],
    queryFn: ({ signal }) => apiGet('/v1/results/report', S.ReportSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useAccuracy(dataset?: string, label?: 'raw' | 'capped') {
  return useQuery({
    queryKey: ['accuracy', dataset, label],
    queryFn: ({ signal }) =>
      apiGet(`/v1/results/accuracy${qParam({ dataset, label })}`, S.AccuracySchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function usePairwise(dataset?: string, split?: string) {
  return useQuery({
    queryKey: ['pairwise', dataset, split],
    queryFn: ({ signal }) =>
      apiGet(
        `/v1/results/accuracy/pairwise${qParam({ dataset, split })}`,
        S.PairwiseSchema,
        signal,
      ),
    staleTime: STATIC_STALE_MS,
  });
}

export function usePredictions(
  dataset: string,
  model: string,
  seed: number,
  split: 'val' | 'test',
) {
  return useQuery({
    queryKey: ['predictions', dataset, model, seed, split],
    queryFn: ({ signal }) =>
      apiGet(
        `/v1/results/predictions/${dataset}/${model}/${seed}?split=${split}`,
        S.PredictionsSchema,
        signal,
      ),
    staleTime: STATIC_STALE_MS,
  });
}

export function useWorstEngines(dataset?: string) {
  return useQuery({
    queryKey: ['worst-engines', dataset],
    queryFn: ({ signal }) =>
      apiGet(`/v1/results/worst-engines${qParam({ dataset })}`, S.WorstEnginesSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useUncertainty(dataset?: string, model?: string, split?: string, level?: number) {
  return useQuery({
    queryKey: ['uncertainty', dataset, model, split, level],
    queryFn: ({ signal }) =>
      apiGet(
        `/v1/results/uncertainty${qParam({ dataset, model, split, level })}`,
        S.UncertaintySchema,
        signal,
      ),
    staleTime: STATIC_STALE_MS,
  });
}

export function useRawByBucket(dataset?: string) {
  return useQuery({
    queryKey: ['raw-by-bucket', dataset],
    queryFn: ({ signal }) =>
      apiGet(
        `/v1/results/uncertainty/raw-by-bucket${qParam({ dataset })}`,
        S.RawByBucketSchema,
        signal,
      ),
    staleTime: STATIC_STALE_MS,
  });
}

export function useUnitIntervals(
  dataset: string,
  model: string,
  seed: number,
  unit: number,
  split: 'val' | 'test' = 'val',
) {
  return useQuery({
    queryKey: ['unit-intervals', dataset, model, seed, unit, split],
    queryFn: ({ signal }) =>
      apiGet(
        `/v1/results/intervals/${dataset}/${model}/${seed}/${unit}?split=${split}`,
        S.UnitIntervalsSchema,
        signal,
      ),
    staleTime: STATIC_STALE_MS,
  });
}

export function useAttributionGlobal(dataset?: string, model?: string, seed?: number) {
  return useQuery({
    queryKey: ['attribution-global', dataset, model, seed],
    queryFn: ({ signal }) =>
      apiGet(
        `/v1/results/attribution/global${qParam({ dataset, model, seed })}`,
        S.AttributionGlobalSchema,
        signal,
      ),
    staleTime: STATIC_STALE_MS,
  });
}

export function useAttributionStability(dataset?: string) {
  return useQuery({
    queryKey: ['attribution-stability', dataset],
    queryFn: ({ signal }) =>
      apiGet(
        `/v1/results/attribution/stability${qParam({ dataset })}`,
        S.AttributionStabilitySchema,
        signal,
      ),
    staleTime: STATIC_STALE_MS,
  });
}

export function useAttributionComponents(dataset?: string, model?: string) {
  return useQuery({
    queryKey: ['attribution-components', dataset, model],
    queryFn: ({ signal }) =>
      apiGet(
        `/v1/results/attribution/components${qParam({ dataset, model })}`,
        S.AttributionComponentsSchema,
        signal,
      ),
    staleTime: STATIC_STALE_MS,
  });
}

export function useAttributionLocal(dataset?: string, model?: string) {
  return useQuery({
    queryKey: ['attribution-local', dataset, model],
    queryFn: ({ signal }) =>
      apiGet(
        `/v1/results/attribution/local${qParam({ dataset, model })}`,
        S.AttributionLocalSchema,
        signal,
      ),
    staleTime: STATIC_STALE_MS,
  });
}

export function useSensors() {
  return useQuery({
    queryKey: ['sensors'],
    queryFn: ({ signal }) => apiGet('/v1/sensors', S.SensorsSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useKbStats() {
  return useQuery({
    queryKey: ['kb-stats'],
    queryFn: ({ signal }) => apiGet('/v1/kb/stats', S.KbStatsSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useKbDocuments() {
  return useQuery({
    queryKey: ['kb-documents'],
    queryFn: ({ signal }) => apiGet('/v1/kb/documents', S.KbDocumentsSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useChunks(q?: string, doc_id?: string) {
  return useQuery({
    queryKey: ['chunks', q, doc_id],
    queryFn: ({ signal }) =>
      apiGet(`/v1/chunks${qParam({ q, doc_id })}`, S.ChunksListSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useChunk(chunkId: string | null) {
  return useQuery({
    queryKey: ['chunk', chunkId],
    queryFn: ({ signal }) =>
      apiGet(`/v1/chunks/${encodeURIComponent(chunkId!)}`, S.ChunkSchema, signal),
    enabled: Boolean(chunkId),
    staleTime: STATIC_STALE_MS,
  });
}

export function useRetrievalMetrics() {
  return useQuery({
    queryKey: ['retrieval-metrics'],
    queryFn: ({ signal }) =>
      apiGet('/v1/results/retrieval/metrics', S.RetrievalMetricsSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useRetrievalExamples() {
  return useQuery({
    queryKey: ['retrieval-examples'],
    queryFn: ({ signal }) =>
      apiGet('/v1/results/retrieval/examples', S.RetrievalExamplesSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useRetrievalGold() {
  return useQuery({
    queryKey: ['retrieval-gold'],
    queryFn: ({ signal }) => apiGet('/v1/results/retrieval/gold', S.RetrievalGoldSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function usePredict(dataset: string, model: string, unitId: number, seed = 42) {
  return useQuery({
    queryKey: ['predict', dataset, model, seed, unitId],
    queryFn: ({ signal }) =>
      apiPost(
        '/v1/predict',
        { dataset, model, unit_id: unitId, seed },
        S.PredictResponseSchema,
        signal,
      ),
    staleTime: 0,
  });
}

export function useExplanationsList() {
  return useQuery({
    queryKey: ['explanations-list'],
    queryFn: ({ signal }) => apiGet('/v1/explanations', S.ExplanationsListSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useExplanationsSummary() {
  return useQuery({
    queryKey: ['explanations-summary'],
    queryFn: ({ signal }) =>
      apiGet('/v1/results/explanations/summary', S.ExplanationsSummarySchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useAxis3(dataset?: string) {
  return useQuery({
    queryKey: ['axis3', dataset],
    queryFn: ({ signal }) =>
      apiGet(`/v1/results/axis3${qParam({ dataset })}`, S.Axis3Schema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useRelevance() {
  return useQuery({
    queryKey: ['relevance'],
    queryFn: ({ signal }) => apiGet('/v1/results/relevance', S.RelevanceSchema, signal),
    staleTime: 0,
  });
}

export function useRelevanceLabels() {
  return useQuery({
    queryKey: ['relevance-labels'],
    queryFn: ({ signal }) => apiGet('/v1/relevance-labels', S.RelevanceLabelsListSchema, signal),
    staleTime: 0,
  });
}

export function useSaveRelevanceLabel() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      dataset: 'FD001' | 'FD003';
      model: 'lstm' | 'gru' | 'cnn_lstm' | 'lightgbm';
      unit: number;
      chunk_id: string;
      label_0_1_2: 0 | 1 | 2;
      notes: string;
    }) => apiPut('/v1/relevance-labels', payload, S.RelevanceLabelUpdateSchema),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['relevance-labels'] });
      void qc.invalidateQueries({ queryKey: ['relevance'] });
    },
  });
}

export function useRerunRelevance() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => apiPost('/v1/relevance/rerun', {}, S.RelevanceSchema),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['relevance'] });
      void qc.invalidateQueries({ queryKey: ['relevance-labels'] });
    },
  });
}

export function useSpotCheck() {
  return useQuery({
    queryKey: ['spot-check'],
    queryFn: ({ signal }) => apiGet('/v1/spot-check', S.SpotCheckListSchema, signal),
    staleTime: 0,
  });
}

export function useSaveSpotCheck() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: {
      file: string;
      reasoning_acceptable: '' | 'yes' | 'no';
      notes: string;
    }) => apiPut('/v1/spot-check', payload, S.SpotCheckUpdateSchema),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['spot-check'] });
    },
  });
}

export function useRuns() {
  return useQuery({
    queryKey: ['runs'],
    queryFn: ({ signal }) => apiGet('/v1/results/runs', S.RunsSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useTrainingCurve(dataset: string, model: string, seed: number) {
  return useQuery({
    queryKey: ['training-curve', dataset, model, seed],
    queryFn: ({ signal }) =>
      apiGet(
        `/v1/results/training-curves/${dataset}/${model}/${seed}`,
        S.TrainingCurveSchema,
        signal,
      ),
    staleTime: STATIC_STALE_MS,
  });
}

export function useConfig() {
  return useQuery({
    queryKey: ['config'],
    queryFn: ({ signal }) => apiGet('/v1/config', S.ConfigSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}

export function useVerify() {
  return useQuery({
    queryKey: ['verify'],
    queryFn: ({ signal }) => apiGet('/v1/verify', S.VerifySchema, signal),
    staleTime: 0,
  });
}

export function useFigures() {
  return useQuery({
    queryKey: ['figures'],
    queryFn: ({ signal }) => apiGet('/v1/figures', S.FiguresSchema, signal),
    staleTime: STATIC_STALE_MS,
  });
}
