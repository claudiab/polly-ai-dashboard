"use client";

import type { ClientSummary } from "@/lib/types";

interface Props {
  clients: ClientSummary[];
  selectedId: number | null;
  onSelect: (id: number) => void;
}

export function ClientPicker({ clients, selectedId, onSelect }: Props) {
  return (
    <label className="flex items-center gap-2 text-sm">
      <span className="text-[var(--viz-muted)]">Viewing as</span>
      <select
        className="rounded-md border border-black/10 bg-[var(--viz-surface)] px-3 py-1.5 text-sm font-medium shadow-sm dark:border-white/10"
        value={selectedId ?? ""}
        onChange={(e) => onSelect(Number(e.target.value))}
      >
        <option value="" disabled>
          Select a client…
        </option>
        {clients.map((c) => (
          <option key={c.id} value={c.id}>
            {c.first_name} {c.last_name} ({c.sex}, {c.age})
          </option>
        ))}
      </select>
    </label>
  );
}
