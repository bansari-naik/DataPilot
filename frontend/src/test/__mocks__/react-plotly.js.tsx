import React from 'react';

// Minimal mock for react-plotly.js for test environments
interface PlotProps {
  data: unknown[];
  layout?: Record<string, unknown>;
  config?: Record<string, unknown>;
  style?: React.CSSProperties;
  useResizeHandler?: boolean;
  [key: string]: unknown;
}

const Plot: React.FC<PlotProps> = ({ style, ...props }) => {
  return React.createElement('div', {
    className: 'js-plotly-plot',
    'data-testid': 'plotly-plot',
    style,
    'data-props': JSON.stringify(props),
  });
};

export default Plot;
