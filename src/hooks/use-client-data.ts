"use client";

import { useEffect, useState } from "react";
import type { ClientSummary, HydroTest, NormBand } from "@/lib/types";

async function fetchJson<T>(url: string): Promise<T> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url} -> ${res.status}`);
  return res.json();
}

export function useClients() {
  const [clients, setClients] = useState<ClientSummary[]>([]);
  useEffect(() => {
    let cancelled = false;
    fetchJson<ClientSummary[]>("/api/data/clients")
      .then((c) => {
        if (!cancelled) setClients(c);
      })
      .catch(console.error);
    return () => {
      cancelled = true;
    };
  }, []);
  return clients;
}

export function useClientTests(clientId: number | null) {
  // Keyed by clientId so switching clients never shows the previous
  // client's data while the fetch is in flight.
  const [data, setData] = useState<{ clientId: number; tests: HydroTest[] } | null>(null);
  useEffect(() => {
    if (clientId === null) return;
    let cancelled = false;
    fetchJson<HydroTest[]>(`/api/data/clients/${clientId}/tests`)
      .then((tests) => {
        if (!cancelled) setData({ clientId, tests });
      })
      .catch(console.error);
    return () => {
      cancelled = true;
    };
  }, [clientId]);
  return data?.clientId === clientId ? data.tests : [];
}

export function useNormBand(client: ClientSummary | null) {
  const [data, setData] = useState<{ clientId: number; band: NormBand } | null>(null);
  useEffect(() => {
    if (!client) return;
    let cancelled = false;
    fetchJson<NormBand>(`/api/data/norms?sex=${client.sex}&age=${client.age}`)
      .then((band) => {
        if (!cancelled) setData({ clientId: client.id, band });
      })
      .catch(console.error);
    return () => {
      cancelled = true;
    };
  }, [client]);
  return client && data?.clientId === client.id ? data.band : null;
}
