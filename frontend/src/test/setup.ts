import '@testing-library/jest-dom';

// Mock plotly.js for test environment (react-plotly.js has ESM resolution issues in jsdom)
vi.mock('plotly.js/dist/plotly', () => ({
  default: {
    newPlot: vi.fn(),
    react: vi.fn(),
    purge: vi.fn(),
  },
}));

