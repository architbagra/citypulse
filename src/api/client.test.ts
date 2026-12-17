import { describe, it, expect, vi, afterEach } from 'vitest';
import { CityPulseAPI } from './client';

describe('CityPulseAPI', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('fetches civic events from /api/events', async () => {
    const mockEvents = [{ id: 'JPR-2024-0819-B', title: 'Test Event' }];
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockEvents,
    });
    vi.stubGlobal('fetch', fetchMock);

    const events = await CityPulseAPI.getEvents();
    expect(fetchMock).toHaveBeenCalledWith('/api/events', undefined);
    expect(events).toEqual(mockEvents);
  });

  it('posts evidence payload to /api/explain', async () => {
    const mockReply = {
      eventId: 'E-1',
      explanation: 'Grounded test synthesis',
      confidence: 0.94,
      groundedInEvidence: true,
      source: 'Grounded Evidence Synthesizer',
    };
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => mockReply,
    });
    vi.stubGlobal('fetch', fetchMock);

    const res = await CityPulseAPI.explainEvent('E-1', 'sector-a', { concordance_score: 90 });
    expect(fetchMock).toHaveBeenCalledWith('/api/explain', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        eventId: 'E-1',
        zoneId: 'sector-a',
        evidence: { concordance_score: 90 },
      }),
    });
    expect(res.groundedInEvidence).toBe(true);
  });

  it('throws descriptive error with HTTP status on non-OK response', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 503,
      statusText: 'Service Unavailable',
    });
    vi.stubGlobal('fetch', fetchMock);

    await expect(CityPulseAPI.getZones()).rejects.toThrow(
      'CityPulse API request failed (503 Service Unavailable) for /zones'
    );
  });
});
