"use client";

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

interface DataPoint {
  exam_title: string;
  date: string;
  avg_score: number | null;
}

interface Props {
  data: DataPoint[];
}

export function PerformanceOverTimeChart({ data }: Props) {
  if (data.length === 0) {
    return <p className="text-gray-500 text-center py-8">Sem dados disponíveis</p>;
  }

  return (
    <ResponsiveContainer width="100%" height={300}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="exam_title" />
        <YAxis domain={[0, 10]} />
        <Tooltip />
        <Line
          type="monotone"
          dataKey="avg_score"
          stroke="#3b82f6"
          strokeWidth={2}
          dot={{ r: 4 }}
          name="Média"
        />
      </LineChart>
    </ResponsiveContainer>
  );
}
