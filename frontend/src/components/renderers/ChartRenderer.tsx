import { lazy, Suspense } from "react";

// Plotly is large; lazy-load it
const Plot = lazy(() => import("react-plotly.js"));

interface Props {
  plotlyJson: string;
}

export function ChartRenderer({ plotlyJson }: Props) {
  let figure: { data: unknown[]; layout?: unknown } = { data: [] };
  try {
    figure = JSON.parse(plotlyJson);
  } catch {
    return <div className="text-red-400 text-sm">Invalid chart data</div>;
  }

  return (
    <Suspense fallback={<div className="h-64 bg-gray-800 animate-pulse rounded" />}>
      <Plot
        data={figure.data as Plotly.Data[]}
        layout={{
          ...(figure.layout as Partial<Plotly.Layout>),
          autosize: true,
          paper_bgcolor: "transparent",
          plot_bgcolor: "rgba(0,0,0,0.1)",
          font: { color: "#e2e8f0" },
          margin: { l: 40, r: 20, t: 40, b: 40 },
        }}
        style={{ width: "100%", minHeight: 350 }}
        config={{ responsive: true, displayModeBar: true }}
        useResizeHandler
      />
    </Suspense>
  );
}
