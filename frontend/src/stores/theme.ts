import { defineStore } from 'pinia';

export type ThemeMode = 'dark' | 'light';
export type ChartMotionMode = 'reduced' | 'standard';

interface ThemeState {
  mode: ThemeMode;
  chartMotion: ChartMotionMode;
}

function readTheme(): ThemeMode {
  const saved = localStorage.getItem('sqa_theme');
  if (saved === 'light' || saved === 'dark') return saved;
  return window.matchMedia?.('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
}

export const useThemeStore = defineStore('theme', {
  state: (): ThemeState => ({
    mode: readTheme(),
    chartMotion: (localStorage.getItem('sqa_chart_motion') as ChartMotionMode) || 'reduced',
  }),
  actions: {
    apply() {
      document.documentElement.dataset.theme = this.mode;
      document.documentElement.dataset.chartMotion = this.chartMotion;
      document.documentElement.style.colorScheme = this.mode;
      localStorage.setItem('sqa_theme', this.mode);
      localStorage.setItem('sqa_chart_motion', this.chartMotion);
    },
    setMode(mode: ThemeMode) {
      this.mode = mode;
      this.apply();
    },
    toggleMode() {
      this.setMode(this.mode === 'dark' ? 'light' : 'dark');
    },
    setChartMotion(mode: ChartMotionMode) {
      this.chartMotion = mode;
      this.apply();
    },
  },
});
