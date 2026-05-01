import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { fmtTime } from "../lib/format";
import type { Walk, Walker } from "../types";

export default function Walkers() {
  const walkers = useQuery({ queryKey: ["walkers"], queryFn: () => api.get<Walker[]>("/api/walkers") });
  const walks = useQuery({ queryKey: ["walks-today"], queryFn: () => api.get<Walk[]>("/api/walks/today") });

  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold mb-4">Walkers</h1>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {walkers.data?.map((w) => {
          const today = walks.data?.filter((x) => x.walker_id === w.id) ?? [];
          return (
            <div key={w.id} className="card p-4">
              <div className="flex items-center gap-3 mb-2">
                <span className="w-4 h-4 rounded-full" style={{ backgroundColor: w.color }} />
                <div className="flex-1">
                  <div className="font-semibold">{w.display_name}</div>
                  <div className="text-xs text-slate-500">★ {w.rating}  ·  ${w.hourly_rate}/hr</div>
                </div>
                <span className={`badge ${w.active ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-500"}`}>
                  {w.active ? "active" : "inactive"}
                </span>
              </div>
              <div className="text-xs text-slate-500 mb-2">
                Zones: {w.zones?.join(", ") || "—"}
              </div>
              <div className="text-xs text-slate-500 mb-3">
                Capacity: {today.length} / {w.daily_capacity} today
              </div>
              <div className="border-t pt-2 space-y-1 text-sm">
                {today.length === 0 && <div className="text-xs text-slate-400">No walks scheduled today</div>}
                {today
                  .sort((a, b) => a.scheduled_start.localeCompare(b.scheduled_start))
                  .map((walk) => (
                    <div key={walk.id} className="flex justify-between">
                      <span>{fmtTime(walk.scheduled_start)} {walk.dog_name}</span>
                      <span className="text-xs text-slate-500">{walk.duration_min}m</span>
                    </div>
                  ))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
