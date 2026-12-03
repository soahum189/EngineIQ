export type HealthState = 'Healthy' | 'Warning' | 'Critical';

/**
 * Section 3.1:
 * Healthy: RUL > 100
 * Warning: 30 <= RUL <= 100 (boundaries 30 and 100 belong to Warning)
 * Critical: RUL < 30
 */
export function classifyHealth(rul: number): HealthState {
  if (rul > 100) return 'Healthy';
  if (rul >= 30) return 'Warning';
  return 'Critical';
}
