import { CivicEvent, SectorZone, CivicFeed, ReplayMilestone } from '../types';

export interface ExplainEvidence {
  precipitation_mm_h?: number;
  traffic_speed_km_h?: number;
  citizen_calls?: number;
  time_window?: string;
  concordance_score?: number;
  [key: string]: unknown;
}

export interface ExplainResponse {
  eventId: string;
  explanation: string;
  confidence: number;
  groundedInEvidence: boolean;
  source: string;
}

export interface IngestResponse {
  status: string;
  timestamp: string;
  normalizedSignals: Record<string, unknown>;
  detectedEvent: CivicEvent | null;
}

export interface RelationshipRecord {
  [key: string]: unknown;
}

export function getApiBaseUrl(): string {
  const configured = import.meta.env?.VITE_API_BASE_URL;
  if (typeof configured === 'string' && configured.trim().length > 0) {
    return configured.trim().replace(/\/+$/, '');
  }
  return '/api';
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${getApiBaseUrl()}${path}`, init);
  if (!res.ok) {
    throw new Error(`CityPulse API request failed (${res.status} ${res.statusText}) for ${path}`);
  }
  return (await res.json()) as T;
}

export const CityPulseAPI = {
  getEvents: (): Promise<CivicEvent[]> => requestJson<CivicEvent[]>('/events'),

  getZones: (): Promise<SectorZone[]> => requestJson<SectorZone[]>('/zones'),

  getFeeds: (): Promise<CivicFeed[]> => requestJson<CivicFeed[]>('/feeds'),

  getReplay: (): Promise<ReplayMilestone[]> => requestJson<ReplayMilestone[]>('/replay'),

  getRelationshipsCauses: (): Promise<RelationshipRecord[]> =>
    requestJson<RelationshipRecord[]>('/relationships/causes'),

  getRelationshipsEmpirical: (): Promise<RelationshipRecord[]> =>
    requestJson<RelationshipRecord[]>('/relationships/empirical'),

  getRelationshipsHistorical: (): Promise<RelationshipRecord[]> =>
    requestJson<RelationshipRecord[]>('/relationships/historical'),

  getRelationshipsRecovery: (): Promise<RelationshipRecord[]> =>
    requestJson<RelationshipRecord[]>('/relationships/recovery'),

  getFeedsDegradation: (): Promise<RelationshipRecord[]> =>
    requestJson<RelationshipRecord[]>('/feeds/degradation'),

  explainEvent: (
    eventId?: string,
    zoneId?: string,
    evidence?: ExplainEvidence
  ): Promise<ExplainResponse> =>
    requestJson<ExplainResponse>('/explain', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ eventId, zoneId, evidence }),
    }),

  triggerIngest: (): Promise<IngestResponse> =>
    requestJson<IngestResponse>('/ingest/trigger', {
      method: 'POST',
    }),
};
