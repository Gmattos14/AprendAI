"use client";

import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import type { ErrorDistribution } from "@/types/report";
import { categoryLabel } from "@/lib/utils";

const COLORS = ["#ef4444", "#f97316", "#eab308", "#a855f7", "#22c55e"];

interface Props {
  distribution: ErrorDistribution;
}

export function ErrorDistributionChart({ distribution }: Props) {
  const data = [
    { name: categoryLabel("conceitual"), value: distribution.conceitual },
    { name: categoryLabel("calculo_operacional"), value: distribution.calculo_operacional },
    { name: categoryLabel("interpretacao_leitura"), value: distribution.interpretacao_leitura },
    { name: categoryLabel("desatencao"), value: distribution.desatencao },
    { name: categoryLabel("correto"), value: distribution.correto },
  ].filter((d) => d.value > 0);

  if (data.length === 0) {
    return <p className="text-gray-500 text-center py-8">Sem dados disponíveis</p>;
  }

  return (
    <ResponsiveContainer width="100%" height={300}>
      <PieChart>
        <Pie
          data={data}
          cx="50%"
          cy="50%"
          outerRadius={100}
          dataKey="value"
          label={({ name, value }) => `${name}: ${value}`}
        >
          {data.map((_, index) => (
            <Cell key={index} fill={COLORS[index % COLORS.length]} />
          ))}
        </Pie>
        <Tooltip />
        <Legend />
      </PieChart>
    </ResponsiveContainer>
  );
}
