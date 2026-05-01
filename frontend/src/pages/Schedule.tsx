import { useQuery } from "@tanstack/react-query";
import { addDays, format, startOfWeek } from "date-fns";
import { useMemo, useState } from "react";
import { api } from "../api/client";
import { cls, fmtTime } from "../lib/format";
import type { Walk, Walker } from "../types";

export default function Schedule() {
  const [anchor, setAnchor] = useState(() => startOfWeek(new Date(), { weekStartsOn: 1 }));
  const days = Array.from({ length: 7 }, (_, i) => addDays(anchor, i));
  const start = days[0].toISOString();
  const end = addDays(days[6], 1).toISOString();

  const walks = useQuery({
    queryKey: ["walks-week", start, end],
    queryFn: () => api.get<Walk[]>(`/api/walks?start=${start}&end=${end}`),
  });
  const walkers = useQuery({ queryKey: ["walkers"], queryFn: () => api.get<Walker[]>("/api/walkers") });

  const walkerColor = useMemo(() => {
    const m = new Map<number, string>();
    walkers.data?.forEach((w) => m.set(w.id, w.color));
    return m;
  }, [walkers.data]);

  const byDay = useMemo(() => {
    const m = new Map<string, Walk[]>();
    walks.data?.forEach((w) => {
      const k = format(new Date(w.scheduled_start), "yyyy-MM-dd");
      const list = m.get(k) ?? [];
      list.push(w);
      m.set(k, list);
    });
    return m;
  }, [walks.data]);

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">Schedule</h1>
        <div className="flex gap-2 text-sm">
          <button className="btn-secondary" onClick={() => setAnchor((d) => addDays(d, -7))}>← Prev week</button>
          <button className="btn-secondary" onClick={() => setAnchor(startOfWeek(new Date(), { weekStartsOn: 1 }))}>This week</button>
          <button className="btn-secondary" onClick={() => setAnchor((d) => addDays(d, 7))}>Next week →</button>
        </div>
      </div>
      <div className="grid grid-cols-7 gap-2">
        {days.map((d) => {
          const k = format(d, "yyyy-MM-dd");
          const list = (byDay.get(k) ?? []).sort((a, b) => a.scheduled_start.localeCompare(b.scheduled_start));
          return (
            <div key={k} className="card p-2 min-h-[400px]">
              <div className="text-xs font-medium text-slate-500 mb-2">
                {format(d, "EEE")} <span className="text-slate-900">{format(d, "M/d")}</span>
              </div>
              <div className="space-y-1">
                {list.map((w) => (
                  <div
                    key={w.id}
                    className="rounded p-1.5 text-xs border-l-4 bg-slate-50 hover:bg-white"
                    style={{ borderColor: walkerColor.get(w.walker_id ?? -1) || "#94a3b8" }}
                  >
                    <div className="font-medium">{fmtTime(w.scheduled_start)} {w.dog_name}</div>
                    <div className="text-slate-500">{w.walker_name ?? "unassigned"} · {w.duration_min}m</div>
                  </div>
                ))}
                {list.length === 0 && <div className="text-xs text-slate-300 italic">no walks</div>}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
