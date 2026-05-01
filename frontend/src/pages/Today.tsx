import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { cls, fmtMoney, fmtTime } from "../lib/format";
import type { DashboardKpis, Walk, Walker } from "../types";

const STATUS_BADGE: Record<string, string> = {
  scheduled: "bg-slate-200 text-slate-700",
  en_route: "bg-amber-100 text-amber-800",
  in_progress: "bg-blue-100 text-blue-800",
  completed: "bg-emerald-100 text-emerald-800",
  problem: "bg-red-100 text-red-800",
  cancelled: "bg-slate-100 text-slate-500 line-through",
  draft: "bg-purple-100 text-purple-800",
};

function Kpi({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <div className="card p-4">
      <div className="text-xs uppercase tracking-wide text-slate-500">{label}</div>
      <div className="text-2xl font-semibold mt-1">{value}</div>
      {sub && <div className="text-xs text-slate-500 mt-1">{sub}</div>}
    </div>
  );
}

export default function Today() {
  const kpis = useQuery({ queryKey: ["kpis"], queryFn: () => api.get<DashboardKpis>("/api/dashboard/today") });
  const walks = useQuery({ queryKey: ["walks-today"], queryFn: () => api.get<Walk[]>("/api/walks/today") });
  const walkers = useQuery({ queryKey: ["walkers"], queryFn: () => api.get<Walker[]>("/api/walkers") });

  const byWalker = new Map<number | null, Walk[]>();
  walks.data?.forEach((w) => {
    const k = w.walker_id;
    const list = byWalker.get(k) ?? [];
    list.push(w);
    byWalker.set(k, list);
  });

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Today</h1>
          <p className="text-sm text-slate-500">{new Date().toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })}</p>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <Kpi label="Walks today" value={kpis.data?.walks_today ?? "—"} sub={`${kpis.data?.completed_today ?? 0} completed`} />
        <Kpi label="Walkers on duty" value={kpis.data?.walkers_on_duty ?? "—"} />
        <Kpi label="Revenue today" value={fmtMoney(kpis.data?.revenue_today ?? 0)} />
        <Kpi label="Unpaid balance" value={fmtMoney(kpis.data?.unpaid_amount ?? 0)} sub={`${kpis.data?.unpaid_count ?? 0} walks`} />
      </div>

      {(kpis.data?.unassigned_today ?? 0) > 0 && (
        <div className="card p-4 border-amber-300 bg-amber-50">
          <div className="font-medium text-amber-800">⚠ {kpis.data?.unassigned_today} walk(s) today still need a walker.</div>
        </div>
      )}

      <div>
        <h2 className="text-lg font-semibold mb-3">Schedule by walker</h2>
        <div className="space-y-3">
          {walkers.data?.map((w) => {
            const list = (byWalker.get(w.id) ?? []).sort((a, b) => a.scheduled_start.localeCompare(b.scheduled_start));
            if (list.length === 0) return null;
            return (
              <div key={w.id} className="card p-4">
                <div className="flex items-center gap-2 mb-3">
                  <span className="w-3 h-3 rounded-full" style={{ backgroundColor: w.color }} />
                  <span className="font-medium">{w.display_name}</span>
                  <span className="text-xs text-slate-500">{list.length} walks</span>
                </div>
                <div className="grid gap-2">
                  {list.map((walk) => (
                    <div key={walk.id} className="flex items-center justify-between gap-3 text-sm border-l-4 pl-3 py-1" style={{ borderColor: w.color }}>
                      <div className="flex items-center gap-3">
                        <span className="font-mono text-slate-600 w-16">{fmtTime(walk.scheduled_start)}</span>
                        <span className="font-medium">{walk.dog_name}</span>
                        <span className="text-slate-500">{walk.duration_min}m</span>
                        <span className="text-slate-500">{walk.address} {walk.apt}</span>
                      </div>
                      <span className={cls("badge", STATUS_BADGE[walk.status])}>{walk.status.replace("_", " ")}</span>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
          {byWalker.has(null) && (
            <div className="card p-4 border-amber-300">
              <div className="font-medium text-amber-800 mb-2">Unassigned</div>
              {(byWalker.get(null) ?? []).map((walk) => (
                <div key={walk.id} className="text-sm py-1">
                  {fmtTime(walk.scheduled_start)} — {walk.dog_name} — {walk.address}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
