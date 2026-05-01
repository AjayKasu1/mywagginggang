import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import type { SettingsResp } from "../types";

export default function Settings() {
  const qc = useQueryClient();
  const s = useQuery({ queryKey: ["settings"], queryFn: () => api.get<SettingsResp>("/api/settings") });

  const importPreview = useMutation({
    mutationFn: () => api.get<any[]>("/api/calendar/preview-import"),
  });
  const commit = useMutation({
    mutationFn: (rows: any[]) => api.post<{ created: number }>("/api/calendar/commit-import", rows),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["walks"] }),
  });

  return (
    <div className="p-6 space-y-6 max-w-3xl">
      <h1 className="text-2xl font-semibold">Settings</h1>

      <div className="card p-5">
        <h2 className="font-semibold mb-3">Business</h2>
        <div className="text-sm space-y-1">
          <div><span className="text-slate-500">Name:</span> <span className="font-medium">{s.data?.business.name}</span></div>
          <div><span className="text-slate-500">Phone:</span> {s.data?.business.phone}</div>
          <div><span className="text-slate-500">Email:</span> {s.data?.business.email}</div>
          <div><span className="text-slate-500">Timezone:</span> {s.data?.timezone}</div>
        </div>
      </div>

      <div className="card p-5">
        <h2 className="font-semibold mb-3">Integrations</h2>
        <table className="w-full text-sm">
          <thead className="text-slate-500"><tr><th className="text-left py-2">Service</th><th className="text-left">Adapter</th><th className="text-left">Configured</th></tr></thead>
          <tbody>
            {s.data && Object.entries(s.data.adapters).map(([k, v]) => {
              const intMap: Record<string, string> = {
                ai_parser: "gemini", routing: "google_maps", notification: "twilio",
                payments: "stripe", calendar: "google_calendar",
              };
              const cfg = s.data!.integrations_configured[intMap[k]] ?? false;
              return (
                <tr key={k} className="border-t">
                  <td className="py-2">{k.replace("_", " ")}</td>
                  <td><span className={`badge ${v === "real" ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-600"}`}>{v}</span></td>
                  <td>{cfg ? "✅" : "—"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
        <p className="text-xs text-slate-500 mt-3">Edit <code>.env</code> and restart to switch adapters or add API keys.</p>
      </div>

      <div className="card p-5">
        <h2 className="font-semibold mb-3">Google Calendar — legacy import</h2>
        <p className="text-sm text-slate-600 mb-3">
          Pull all events from the owner's calendar, parse each one with AI, then review and confirm
          before they become structured walks.
        </p>
        <button className="btn-primary" onClick={() => importPreview.mutate()} disabled={importPreview.isPending}>
          {importPreview.isPending ? "Loading…" : "Preview import"}
        </button>
        {importPreview.data && (
          <div className="mt-4 space-y-2">
            <div className="text-xs text-slate-500">{importPreview.data.length} events parsed. Review and confirm:</div>
            <div className="card max-h-96 overflow-y-auto">
              {importPreview.data.map((r: any, i: number) => (
                <div key={i} className="p-3 border-b text-sm">
                  <div className="font-medium">{r.raw_title}</div>
                  <div className="text-xs text-slate-500">{r.raw_location} · {new Date(r.start).toLocaleString()}</div>
                  <div className="text-xs text-slate-700 mt-1">→ dog: <b>{r.parsed.dog_name}</b> · {r.parsed.duration_min}m · {r.parsed.service_type}</div>
                </div>
              ))}
            </div>
            <button className="btn-primary" onClick={() => commit.mutate(importPreview.data)} disabled={commit.isPending}>
              {commit.isPending ? "Saving…" : `Confirm & import ${importPreview.data.length} walks`}
            </button>
            {commit.data && <div className="text-sm text-emerald-700">Imported {commit.data.created} walks.</div>}
          </div>
        )}
      </div>
    </div>
  );
}
