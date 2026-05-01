import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { AssignmentSuggestion, Customer, Dog, ParsedBooking, Walker } from "../types";

interface Props { onClose: () => void; }

type Mode = "form" | "free-text";

export default function BookingDialog({ onClose }: Props) {
  const qc = useQueryClient();
  const [mode, setMode] = useState<Mode>("form");
  const [text, setText] = useState("");
  const [parsing, setParsing] = useState(false);

  const customers = useQuery({ queryKey: ["customers"], queryFn: () => api.get<Customer[]>("/api/customers") });
  const dogs = useQuery({ queryKey: ["dogs"], queryFn: () => api.get<Dog[]>("/api/dogs") });
  const walkers = useQuery({ queryKey: ["walkers"], queryFn: () => api.get<Walker[]>("/api/walkers") });

  const [customerId, setCustomerId] = useState<number | "">("");
  const [dogId, setDogId] = useState<number | "">("");
  const [walkerId, setWalkerId] = useState<number | "">("");
  const [start, setStart] = useState<string>(() => {
    const d = new Date(Date.now() + 60 * 60 * 1000);
    d.setMinutes(0, 0, 0);
    return d.toISOString().slice(0, 16);
  });
  const [duration, setDuration] = useState(30);
  const [price, setPrice] = useState(25);
  const [notes, setNotes] = useState("");
  const [suggestions, setSuggestions] = useState<AssignmentSuggestion[]>([]);

  // pick first dog of selected customer
  useEffect(() => {
    if (!customerId) return;
    const first = dogs.data?.find((d) => d.customer_id === customerId);
    if (first) setDogId(first.id);
  }, [customerId, dogs.data]);

  const create = useMutation({
    mutationFn: (body: any) => api.post("/api/walks", body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["walks"] });
      qc.invalidateQueries({ queryKey: ["walks-today"] });
      qc.invalidateQueries({ queryKey: ["kpis"] });
      onClose();
    },
  });

  async function parseFreeText() {
    setParsing(true);
    try {
      const parsed = await api.post<ParsedBooking>("/api/walks/parse", { text });
      const dog = dogs.data?.find((d) => parsed.dog_name && d.name.toLowerCase() === parsed.dog_name.toLowerCase());
      if (dog) {
        setDogId(dog.id);
        setCustomerId(dog.customer_id);
      }
      const walker = walkers.data?.find((w) => parsed.walker_name && w.display_name === parsed.walker_name);
      if (walker) setWalkerId(walker.id);
      if (parsed.when) setStart(parsed.when.slice(0, 16));
      if (parsed.duration_min) setDuration(parsed.duration_min);
      setNotes(parsed.notes ?? "");
      setMode("form");
    } finally {
      setParsing(false);
    }
  }

  async function suggest() {
    if (!customerId || !dogId) return;
    // create draft to get suggestions then delete? Simpler: just call POST then suggestions endpoint
    // For now, suggest based on a temp not saved. Reuse: backend requires walk to exist for /suggestions.
    // So: skip suggestions until after save, OR mock suggestions client-side.
    // Quick path: post body without walker, call suggestions, let user accept.
    const body = {
      customer_id: customerId, dog_id: dogId, walker_id: null,
      scheduled_start: new Date(start).toISOString(), duration_min: duration, price, notes,
    };
    const w = await api.post<{ id: number }>("/api/walks", body);
    const sugg = await api.get<AssignmentSuggestion[]>(`/api/walks/${w.id}/suggestions`);
    setSuggestions(sugg);
    // remove draft if user wants to start over? Keep it — they can accept a suggestion.
    qc.invalidateQueries({ queryKey: ["walks"] });
  }

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!customerId || !dogId) return;
    create.mutate({
      customer_id: customerId,
      dog_id: dogId,
      walker_id: walkerId || null,
      scheduled_start: new Date(start).toISOString(),
      duration_min: duration,
      price,
      notes,
    });
  }

  const filteredDogs = dogs.data?.filter((d) => !customerId || d.customer_id === customerId) ?? [];

  return (
    <div className="fixed inset-0 bg-slate-900/40 flex items-center justify-center p-4 z-50" onClick={onClose}>
      <div className="card max-w-2xl w-full p-6" onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">New walk</h2>
          <div className="flex gap-1 rounded-lg bg-slate-100 p-1 text-xs">
            <button onClick={() => setMode("form")} className={`px-3 py-1 rounded ${mode === "form" ? "bg-white shadow" : ""}`}>Form</button>
            <button onClick={() => setMode("free-text")} className={`px-3 py-1 rounded ${mode === "free-text" ? "bg-white shadow" : ""}`}>Paste text</button>
          </div>
        </div>

        {mode === "free-text" ? (
          <div className="space-y-3">
            <textarea
              className="input min-h-[120px]"
              placeholder='e.g. "Sarah just texted, she needs Bella walked Tues around 3 for 30 min"'
              value={text}
              onChange={(e) => setText(e.target.value)}
            />
            <button className="btn-primary" disabled={!text || parsing} onClick={parseFreeText}>
              {parsing ? "Parsing…" : "Parse → fill form"}
            </button>
          </div>
        ) : (
          <form onSubmit={submit} className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="label">Customer</label>
                <select className="input" value={customerId} onChange={(e) => setCustomerId(Number(e.target.value) || "")} required>
                  <option value="">—</option>
                  {customers.data?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>
              <div>
                <label className="label">Dog</label>
                <select className="input" value={dogId} onChange={(e) => setDogId(Number(e.target.value) || "")} required>
                  <option value="">—</option>
                  {filteredDogs.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                </select>
              </div>
              <div>
                <label className="label">Start</label>
                <input className="input" type="datetime-local" value={start} onChange={(e) => setStart(e.target.value)} required />
              </div>
              <div>
                <label className="label">Duration (min)</label>
                <input className="input" type="number" value={duration} onChange={(e) => setDuration(Number(e.target.value))} />
              </div>
              <div>
                <label className="label">Walker (optional)</label>
                <select className="input" value={walkerId} onChange={(e) => setWalkerId(Number(e.target.value) || "")}>
                  <option value="">— let admin assign —</option>
                  {walkers.data?.map((w) => <option key={w.id} value={w.id}>{w.display_name}</option>)}
                </select>
              </div>
              <div>
                <label className="label">Price ($)</label>
                <input className="input" type="number" step="0.01" value={price} onChange={(e) => setPrice(Number(e.target.value))} />
              </div>
            </div>
            <div>
              <label className="label">Notes</label>
              <textarea className="input" value={notes} onChange={(e) => setNotes(e.target.value)} />
            </div>
            <div className="flex justify-between items-start">
              <button type="button" className="btn-secondary text-xs" onClick={suggest}>
                Suggest walker (top 3)
              </button>
              <div className="space-x-2">
                <button type="button" className="btn-secondary" onClick={onClose}>Cancel</button>
                <button type="submit" className="btn-primary" disabled={create.isPending}>
                  {create.isPending ? "Saving…" : "Save walk"}
                </button>
              </div>
            </div>
            {suggestions.length > 0 && (
              <div className="card p-3 bg-slate-50 space-y-2">
                <div className="text-xs font-medium text-slate-600">Suggested walkers:</div>
                {suggestions.map((s) => (
                  <div key={s.walker_id} className="flex items-center justify-between text-sm">
                    <div>
                      <div className="font-medium">{s.walker_name}</div>
                      <div className="text-xs text-slate-500">{s.reasons.join(" · ")}</div>
                    </div>
                    <button type="button" className="btn-secondary text-xs" onClick={() => setWalkerId(s.walker_id)}>
                      Assign
                    </button>
                  </div>
                ))}
              </div>
            )}
          </form>
        )}
      </div>
    </div>
  );
}
