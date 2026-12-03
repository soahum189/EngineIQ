export type ModelId = 'lstm' | 'gru' | 'cnn_lstm' | 'lightgbm';

export const MODEL_ORDER: readonly ModelId[] = ['lstm', 'gru', 'cnn_lstm', 'lightgbm'];

export const MODEL_NAMES: Record<string, string> = {
  lstm: 'LSTM',
  gru: 'GRU',
  cnn_lstm: 'CNN-LSTM',
  lightgbm: 'LightGBM',
};

/** Fixed Okabe-Ito colorblind-safe colors (model identity only, NEVER quality). */
export const MODEL_COLORS_LIGHT: Record<string, string> = {
  lstm: '#0072B2',
  gru: '#D55E00',
  cnn_lstm: '#009E73',
  lightgbm: '#CC79A7',
};

export const MODEL_COLORS_DARK: Record<string, string> = {
  lstm: '#56B4E9',
  gru: '#E69F00',
  cnn_lstm: '#2EC4B6',
  lightgbm: '#E091BC',
};

export function getModelColor(model: string, theme: 'light' | 'dark' = 'light'): string {
  const palette = theme === 'dark' ? MODEL_COLORS_DARK : MODEL_COLORS_LIGHT;
  return palette[model] ?? '#64748b';
}

export function getModelLabel(model: string): string {
  return MODEL_NAMES[model] ?? model;
}
