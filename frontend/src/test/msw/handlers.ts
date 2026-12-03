import { http, HttpResponse } from 'msw';
import health from '../fixtures/health.json';
import meta from '../fixtures/meta.json';
import overview from '../fixtures/overview.json';
import report from '../fixtures/report.json';
import accuracyFd001 from '../fixtures/accuracy_fd001_raw.json';
import accuracyFd003 from '../fixtures/accuracy_fd003_raw.json';
import pairwise from '../fixtures/pairwise.json';
import predictions from '../fixtures/predictions_fd001_gru_42_test.json';
import worstEngines from '../fixtures/worst_engines.json';
import uncertainty from '../fixtures/uncertainty.json';
import rawByBucket from '../fixtures/raw_by_bucket.json';
import intervals from '../fixtures/intervals_fd001_gru_42_1.json';
import attrGlobal from '../fixtures/attribution_global.json';
import attrStability from '../fixtures/attribution_stability.json';
import attrComp from '../fixtures/attribution_components.json';
import attrLocal from '../fixtures/attribution_local.json';
import sensors from '../fixtures/sensors.json';
import kbStats from '../fixtures/kb_stats.json';
import kbDocs from '../fixtures/kb_documents.json';
import chunks from '../fixtures/chunks.json';
import retrievalMetrics from '../fixtures/retrieval_metrics.json';
import retrievalExamples from '../fixtures/retrieval_examples.json';
import retrievalGold from '../fixtures/retrieval_gold.json';
import expList from '../fixtures/explanations_list.json';
import expSummary from '../fixtures/explanations_summary.json';
import expOne from '../fixtures/explanation_fd001_gru_42_10.json';
import predictOne from '../fixtures/predict_fd001_gru_42_10.json';
import axis3 from '../fixtures/axis3.json';
import relevance from '../fixtures/relevance.json';
import relevanceLabels from '../fixtures/relevance_labels.json';
import spotCheck from '../fixtures/spot_check.json';
import runs from '../fixtures/runs.json';
import trainingCurve from '../fixtures/training_curve_fd001_gru_42.json';
import config from '../fixtures/config.json';
import verify from '../fixtures/verify.json';
import figures from '../fixtures/figures.json';
import enginesFd001 from '../fixtures/engines_fd001.json';
import enginesFd003 from '../fixtures/engines_fd003.json';

const API = 'http://127.0.0.1:8000';

export const realApiHandlers = [
  http.get(`${API}/v1/health`, () => HttpResponse.json(health)),
  http.get(`${API}/v1/meta`, () => HttpResponse.json(meta)),
  http.get(`${API}/v1/results/overview`, () => HttpResponse.json(overview)),
  http.get(`${API}/v1/results/report`, () => HttpResponse.json(report)),
  http.get(`${API}/v1/results/accuracy`, ({ request }) => {
    const url = new URL(request.url);
    return HttpResponse.json(
      url.searchParams.get('dataset') === 'FD003' ? accuracyFd003 : accuracyFd001,
    );
  }),
  http.get(`${API}/v1/results/accuracy/pairwise`, () => HttpResponse.json(pairwise)),
  http.get(`${API}/v1/results/predictions/:ds/:model/:seed`, () => HttpResponse.json(predictions)),
  http.get(`${API}/v1/results/worst-engines`, () => HttpResponse.json(worstEngines)),
  http.get(`${API}/v1/results/uncertainty`, () => HttpResponse.json(uncertainty)),
  http.get(`${API}/v1/results/uncertainty/raw-by-bucket`, () => HttpResponse.json(rawByBucket)),
  http.get(`${API}/v1/results/intervals/:ds/:model/:seed/:unit`, () =>
    HttpResponse.json(intervals),
  ),
  http.get(`${API}/v1/results/attribution/global`, () => HttpResponse.json(attrGlobal)),
  http.get(`${API}/v1/results/attribution/stability`, () => HttpResponse.json(attrStability)),
  http.get(`${API}/v1/results/attribution/components`, () => HttpResponse.json(attrComp)),
  http.get(`${API}/v1/results/attribution/local`, () => HttpResponse.json(attrLocal)),
  http.get(`${API}/v1/sensors`, () => HttpResponse.json(sensors)),
  http.get(`${API}/v1/kb/stats`, () => HttpResponse.json(kbStats)),
  http.get(`${API}/v1/kb/documents`, () => HttpResponse.json(kbDocs)),
  http.get(`${API}/v1/chunks`, () => HttpResponse.json(chunks)),
  http.get(`${API}/v1/chunks/:chunkId`, ({ params }) => {
    const found = chunks.chunks.find((c) => c.chunk_id === params.chunkId) ?? chunks.chunks[0];
    return HttpResponse.json(found);
  }),
  http.get(`${API}/v1/results/retrieval/metrics`, () => HttpResponse.json(retrievalMetrics)),
  http.get(`${API}/v1/results/retrieval/examples`, () => HttpResponse.json(retrievalExamples)),
  http.get(`${API}/v1/results/retrieval/gold`, () => HttpResponse.json(retrievalGold)),
  http.get(`${API}/v1/explanations`, () => HttpResponse.json(expList)),
  http.get(`${API}/v1/explanations/:ds/:model/:seed/:unit`, () => HttpResponse.json(expOne)),
  http.post(`${API}/v1/predict`, () => HttpResponse.json(predictOne)),
  http.post(`${API}/v1/explain`, () => HttpResponse.json(expOne)),
  http.get(`${API}/v1/results/explanations/summary`, () => HttpResponse.json(expSummary)),
  http.get(`${API}/v1/results/axis3`, () => HttpResponse.json(axis3)),
  http.get(`${API}/v1/results/relevance`, () => HttpResponse.json(relevance)),
  http.get(`${API}/v1/relevance-labels`, () => HttpResponse.json(relevanceLabels)),
  http.get(`${API}/v1/spot-check`, () => HttpResponse.json(spotCheck)),
  http.get(`${API}/v1/results/runs`, () => HttpResponse.json(runs)),
  http.get(`${API}/v1/results/training-curves/:ds/:model/:seed`, () =>
    HttpResponse.json(trainingCurve),
  ),
  http.get(`${API}/v1/config`, () => HttpResponse.json(config)),
  http.get(`${API}/v1/verify`, () => HttpResponse.json(verify)),
  http.get(`${API}/v1/figures`, () => HttpResponse.json(figures)),
  http.get(`${API}/v1/engines`, ({ request }) => {
    const ds = new URL(request.url).searchParams.get('dataset');
    return HttpResponse.json(ds === 'FD003' ? enginesFd003 : enginesFd001);
  }),
];
