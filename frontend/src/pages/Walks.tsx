import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { api } from "../api/client";
import BookingDialog from "../components/BookingDialog";
import { cls, fmtDateTime, fmtMoney } from "../lib/format";
import type { Walk } from "../types";

const STATUS_BADGE: Record<string, string> = {
  scheduled: "bg-slate-200 text-slate-700",
  en_route: "bg-amber-100 text-amber-800",
  in_progress: "bg-blue-100 text-blue-800",
  completed: "bg-emerald-100 text-emerald-800",
  problem: "bg-red-100 text-red-800",
  cancelled: "bg-slate-100 text-slate-500",
  draft: "bg-purple-100 text-purple-800",
};

export default function Walks() {
  const qc = useQueryClient();
  const [filter, setFilter] = useState("");
  const [open, setOpen] = useState(false);
  const walks = useQuery({ queryKey: ["walks"], queryFn: () => api.get<Walk[]>("/api/walks") });

  const del = useMutation({
    mutationFn: (id: number) => api.del(`/api/walks/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["walks"] }),
  });

  const filtered = useMemo(() => {
    if (!walks.data) return [];
    const q = filter.trim().toLowerCase();
    if (!q) return walks.data;
    return walks.data.filter(
      (w) =>
        w.dog_name?.toLowerCase().includes(q) ||
        w.customer_name?.toLowerCase().includes(q) ||
        w.walker_name?.toLowerCase().includes(q) ||
        w.address?.toLowerCase().includes(q),
    );
  }, [walks.data, filter]);

  return (
    <div className="p-6">
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-semibold">Walks</h1>
        <button className="btn-primary" onClick={() => setOpen(true)}>+ New walk</button>
      </div>
      <input
        className="input mb-4 max-w-md"
        placeholder="Search dog, customer, walker, address…"
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
      />
      <div className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-slate-600">
            <tr>
              <th className="text-left p-3">When</th>
              <th className="text-left p-3">Dog</th>
              <th className="text-left p-3">Walker</th>
              <th className="text-left p-3">Address</th>
              <th className="text-left p-3">Duration</th>
              <th className="text-right p-3">Price</th>
              <th className="text-left p-3">Status</th>
              <th className="text-left p-3">Pay</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((w) => (
              <tr key={w.id} className="border-t border-slate-100 hover:bg-slate-50">
                <td className="p-3 whitespace-nowrap">{fmtDateTime(w.scheduled_start)}</td>
                <td className="p-3 font-medium">{w.dog_name}</td>
                <td className="p-3">{w.walker_name ?? <span className="text-amber-700">unassigned</span>}</td>
                <td className="p-3 text-slate-600">{w.address} {w.apt}</td>
                <td className="p-3">{w.duration_min}m</td>
                <td className="p-3 text-right">{fmtMoney(w.price)}</td>
                <td className="p-3"><span className={cls("badge", STATUS_BADGE[w.status])}>{w.status.replace("_", " ")}</span></td>
                <td className="p-3"><span className={cls("badge", w.payment_status === "paid" ? "bg-emerald-100 text-emerald-800" : "bg-slate-200 text-slate-700")}>{w.payment_status}</span></td>
                <td className="p-3 text-right">
                  <button className="text-red-600 text-xs hover:underline" onClick={() => confirm("Delete walk?") && del.mutate(w.id)}>delete</button>
                </td>
              </tr>
            ))}
            {filtered.length === 0 && (
              <tr><td colSpan={9} className="p-8 text-center text-slate-500">No walks match.</td></tr>
            )}
          </tbody>
        </table>
      </div>
      {open && <BookingDialog onClose={() => setOpen(false)} />}
    </div>
  );
}
