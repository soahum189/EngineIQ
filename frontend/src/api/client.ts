import { type ZodType } from 'zod';

export const API_BASE =
  import.meta.env.VITE_API_BASE ||
  (import.meta.env.MODE === 'test' ||
  (typeof window !== 'undefined' && window.location.port === '5173')
    ? 'http://127.0.0.1:8000'
    : '');

export class ApiError extends Error {
  status: number;
  endpoint: string;
  detail: string;

  constructor(status: number, endpoint: string, detail: string) {
    super(`${endpoint} failed (${status}): ${detail}`);
    this.status = status;
    this.endpoint = endpoint;
    this.detail = detail;
  }
}

async function requestJson<T>(
  method: 'GET' | 'POST' | 'PUT',
  path: string,
  schema: ZodType<T>,
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const url = `${API_BASE}${path}`;
  let res: Response;
  try {
    const isJsdom = typeof navigator !== 'undefined' && /jsdom/i.test(navigator.userAgent);
    res = await fetch(url, {
      method,
      headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal: signal && !isJsdom ? signal : undefined,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw err;
    }
    throw new ApiError(0, path, err instanceof Error ? err.message : 'Network error');
  }

  let parsedBody: unknown = null;
  try {
    parsedBody = await res.json();
  } catch {
    parsedBody = null;
  }

  if (!res.ok) {
    const detail =
      parsedBody && typeof parsedBody === 'object' && 'detail' in parsedBody
        ? String((parsedBody as { detail: unknown }).detail)
        : res.statusText || 'Request failed';
    throw new ApiError(res.status, path, detail);
  }

  return schema.parse(parsedBody);
}

export function apiGet<T>(path: string, schema: ZodType<T>, signal?: AbortSignal): Promise<T> {
  return requestJson('GET', path, schema, undefined, signal);
}

export function apiPost<T>(
  path: string,
  body: unknown,
  schema: ZodType<T>,
  signal?: AbortSignal,
): Promise<T> {
  return requestJson('POST', path, schema, body, signal);
}

export function apiPut<T>(
  path: string,
  body: unknown,
  schema: ZodType<T>,
  signal?: AbortSignal,
): Promise<T> {
  return requestJson('PUT', path, schema, body, signal);
}
