import Link from "next/link";

type AlertTone = "critical" | "attention" | "info";

export interface DashboardAlertItem {
  id: string;
  title: string;
  description: string;
  ctaLabel: string;
  href: string;
  tone: AlertTone;
}

interface Props {
  alerts: DashboardAlertItem[];
}

const toneClass: Record<AlertTone, string> = {
  critical: "border-red-200 bg-red-50 text-red-900",
  attention: "border-amber-200 bg-amber-50 text-amber-900",
  info: "border-blue-200 bg-blue-50 text-blue-900",
};

export function DashboardAlerts({ alerts }: Props) {
  if (alerts.length === 0) {
    return (
      <div className="bg-white border border-gray-200 rounded-xl p-5">
        <h2 className="text-lg font-semibold text-gray-900 mb-2">Alertas e Prioridades</h2>
        <p className="text-sm text-gray-500">Sem alertas críticos no momento.</p>
      </div>
    );
  }

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5">
      <h2 className="text-lg font-semibold text-gray-900 mb-4">Alertas e Prioridades</h2>
      <div className="space-y-3">
        {alerts.map((alert) => (
          <div key={alert.id} className={`border rounded-lg p-3 ${toneClass[alert.tone]}`}>
            <p className="text-sm font-semibold">{alert.title}</p>
            <p className="text-sm opacity-90 mt-1">{alert.description}</p>
            <Link href={alert.href} className="inline-block text-sm underline mt-2 font-medium">
              {alert.ctaLabel}
            </Link>
          </div>
        ))}
      </div>
    </div>
  );
}
