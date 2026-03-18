"use client";

import { Button } from "@/components/ui/Button";

interface Props {
  reportType: "exam" | "student" | "class";
  id: string;
  format?: "pdf" | "csv";
}

export function ExportButton({ reportType, id, format = "pdf" }: Props) {
  const handleExport = () => {
    const url = `${process.env.NEXT_PUBLIC_API_URL}/reports/export/${reportType}/${id}?format=${format}`;
    window.open(url, "_blank");
  };

  return (
    <Button variant="secondary" onClick={handleExport}>
      Exportar {format.toUpperCase()}
    </Button>
  );
}
