import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { fmtMoney } from "../lib/format";
import type { OutstandingRow } from "../types";

export default function Payments() {
  const qc = useQueryClient();
  const out = useQuery({ queryKey: ["outstanding"], queryFn: () => api.get<OutstandingRow[]>("/api/payments/outstanding") });
  const monthly = useQuery({
    queryKey: ["revenue-monthly"],
    queryFn: () => api.get<{ month: string; amount: number; method: string }[]>("/api/dashboard/revenue-monthly"),
  });

  const resend = useMutation({
    mutationFn: (walkId: number) => api.post(`/api/payments/${walkId}/resend-link`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["outstanding"] }),
  });
  const cash = useMutation({
    mutationFn: (walkId: number) => api.post(`/api/payments/${walkId}/cash-received`, {}),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["outstanding"] }),
  });

  const totalOutstanding = out.data?.reduce((s, r) => s + r.amount, 0) ?? 0;

  // bucket monthly by month
  const monthsAgg = new Map<string, number>();
  monthly.data?.forEach((r) => monthsAgg.set(r.month, (monthsAgg.get(r.month) ?? 0) + r.amount));
  const months = [...monthsAgg.entries()].slice(-6);
  const max = Math.max(1, ...months.map(([, v]) => v));

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Payments</h1>
        <p className="text-sm text-slate-500">Outstanding: <span className="font-medium">{fmtMoney(totalOutstanding)}</span></p>
      </div>

      <div className="card p-4">
        <h2 className="font-semibold mb-3">Monthly revenue (last 6 months)</h2>
        <div className="grid grid-cols-6 gap-2 items-end h-40">
          {months.map(([m, v]) => (
            <div key={m} className="flex flex-col items-center">
              <div className="w-full bg-brand rounded-t" style={{ height: `${(v / max) * 100}%`, minHeight: 4 }} />
              <div className="text-xs text-slate-500 mt-2">{m.slice(0, 7)}</div>
              <div className="text-xs font-medium">{fmtMoney(v)}</div>
            </div>
          ))}
          {months.length === 0 && <div className="col-span-6 text-sm text-slate-400">No completed walks yet.</div>}
        </div>
      </div>

      <div className="card overflow-x-auto">
        <h2 className="p-4 font-semibold border-b">Outstanding balances</h2>
        <table className="w-full text-sm">
          <thead className="bg-slate-50 text-slate-600">
            <tr>
              <th className="text-left p-3">Customer</th>
              <th className="text-left p-3">Dog</th>
              <th className="text-right p-3">Amount</th>
              <th className="text-left p-3">Method</th>
              <th className="text-left p-3">Days overdue</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {out.data?.map((r) => (
              <tr key={r.walk_id} className="border-t border-slate-100">
                <td className="p-3 font-medium">{r.customer_name}</td>
                <td className="p-3">{r.dog_name}</td>
                <td className="p-3 text-right">{fmtMoney(r.amount)}</td>
                <td className="p-3">{r.method}</td>
                <td className="p-3">
                  <span className={`badge ${r.days_overdue > 7 ? "bg-red-100 text-red-800" : r.days_overdue > 3 ? "bg-amber-100 text-amber-800" : "bg-slate-100 text-slate-700"}`}>
                    {r.days_overdue} days
                  </span>
                </td>
                <td className="p-3 text-right space-x-2">
                  {r.method === "cash" ? (
                    <button className="btn-secondary text-xs" onClick={() => cash.mutate(r.walk_id)}>Mark cash received</button>
                  ) : (
                    <button className="btn-secondary text-xs" onClick={() => resend.mutate(r.walk_id)}>Resend link</button>
                  )}
                </td>
              </tr>
            ))}
            {out.data?.length === 0 && <tr><td colSpan={6} className="p-8 text-center text-slate-500">All paid up.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
