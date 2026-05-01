import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { cls, fmtTime } from "../lib/format";
import type { Walk } from "../types";

const STATUS_BADGE: Record<string, string> = {
  scheduled: "bg-slate-200 text-slate-700",
  en_route: "bg-amber-100 text-amber-800",
  in_progress: "bg-blue-100 text-blue-800",
  completed: "bg-emerald-100 text-emerald-800",
  problem: "bg-red-100 text-red-800",
};

export default function MyDay() {
  const qc = useQueryClient();
  const walks = useQuery({ queryKey: ["walks-today-mine"], queryFn: () => api.get<Walk[]>("/api/walks/today") });
  const setStatus = useMutation({
    mutationFn: ({ id, status, walker_notes }: { id: number; status: string; walker_notes?: string }) =>
      api.post(`/api/walks/${id}/status`, { status, walker_notes }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["walks-today-mine"] }),
  });
  const cash = useMutation({
    mutationFn: (id: number) => api.post(`/api/payments/${id}/cash-received`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["walks-today-mine"] }),
  });

  const sorted = (walks.data ?? []).sort((a, b) =>
    (a.route_order ?? 999) - (b.route_order ?? 999) || a.scheduled_start.localeCompare(b.scheduled_start),
  );

  return (
    <div className="p-4 max-w-2xl mx-auto space-y-3">
      <h1 className="text-xl font-semibold">Today's route</h1>
      {sorted.length === 0 && <div className="card p-6 text-center text-slate-500">No walks today. 🎉</div>}
      {sorted.map((w, i) => {
        const addr = `${w.address ?? ""} ${w.apt ?? ""}`.trim();
        const mapsUrl = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(addr)}`;
        return (
          <div key={w.id} className="card p-4 space-y-2">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-xs text-slate-500">Stop {i + 1} · {fmtTime(w.scheduled_start)} · {w.duration_min}m</div>
                <div className="text-lg font-semibold">{w.dog_name}</div>
                <div className="text-sm text-slate-600">{addr}</div>
              </div>
              <span className={cls("badge", STATUS_BADGE[w.status])}>{w.status.replace("_", " ")}</span>
            </div>
            {w.notes && <div className="text-xs bg-amber-50 border border-amber-200 rounded p-2">{w.notes}</div>}
            <div className="flex flex-wrap gap-2 pt-1">
              <a href={mapsUrl} target="_blank" rel="noreferrer" className="btn-secondary text-xs">📍 Open in Maps</a>
              {w.status === "scheduled" && (
                <button className="btn-secondary text-xs" onClick={() => setStatus.mutate({ id: w.id, status: "en_route" })}>On the way</button>
              )}
              {(w.status === "scheduled" || w.status === "en_route") && (
                <button className="btn-primary text-xs" onClick={() => setStatus.mutate({ id: w.id, status: "in_progress" })}>Start</button>
              )}
              {w.status === "in_progress" && (
                <button className="btn-primary text-xs" onClick={() => setStatus.mutate({ id: w.id, status: "completed" })}>Complete</button>
              )}
              {w.payment_method === "cash" && w.payment_status !== "paid" && (
                <button className="btn-secondary text-xs" onClick={() => cash.mutate(w.id)}>💵 Cash collected</button>
              )}
              <button
                className="btn-danger text-xs"
                onClick={() => {
                  const note = prompt("What went wrong?");
                  if (note != null) setStatus.mutate({ id: w.id, status: "problem", walker_notes: note });
                }}
              >
                Report problem
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
}
