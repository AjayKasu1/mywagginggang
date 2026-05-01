import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { api } from "../api/client";
import type { Customer, Dog } from "../types";

export default function Customers() {
  const [q, setQ] = useState("");
  const customers = useQuery({ queryKey: ["customers", q], queryFn: () => api.get<Customer[]>(`/api/customers${q ? `?q=${encodeURIComponent(q)}` : ""}`) });
  const dogs = useQuery({ queryKey: ["dogs"], queryFn: () => api.get<Dog[]>("/api/dogs") });

  const dogsByCustomer = useMemo(() => {
    const m = new Map<number, Dog[]>();
    dogs.data?.forEach((d) => {
      const list = m.get(d.customer_id) ?? [];
      list.push(d);
      m.set(d.customer_id, list);
    });
    return m;
  }, [dogs.data]);

  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold mb-4">Customers & Dogs</h1>
      <input className="input mb-4 max-w-md" placeholder="Search customer name…" value={q} onChange={(e) => setQ(e.target.value)} />
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {customers.data?.map((c) => (
          <div key={c.id} className="card p-4">
            <div className="flex justify-between items-start">
              <div>
                <div className="font-semibold">{c.name}</div>
                <div className="text-xs text-slate-500">{c.address} {c.apt}</div>
              </div>
              <span className="badge bg-slate-100 text-slate-600">{c.zone || "—"}</span>
            </div>
            <div className="mt-2 text-xs text-slate-500 space-y-0.5">
              <div>📞 {c.phone || "—"}</div>
              <div>✉️ {c.email || "—"}</div>
              <div>💳 default: {c.payment_method_default}</div>
            </div>
            <div className="mt-3 border-t pt-2">
              <div className="text-xs font-medium text-slate-500 mb-1">Dogs</div>
              <div className="flex flex-wrap gap-2">
                {(dogsByCustomer.get(c.id) ?? []).map((d) => (
                  <div key={d.id} className="text-sm bg-slate-50 rounded-md px-2 py-1">
                    🐕 <span className="font-medium">{d.name}</span>
                    {d.behavior_flags.length > 0 && (
                      <span className="ml-2 text-xs text-amber-700">⚠ {d.behavior_flags.join(", ")}</span>
                    )}
                    {d.notes && <div className="text-xs text-slate-500 mt-0.5">{d.notes}</div>}
                  </div>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
