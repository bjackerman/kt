const backendBaseUrl = process.env.SCRAPER_BACKEND_URL ?? 'http://127.0.0.1:8001';

type ProxyOptions = {
  method: 'GET' | 'POST';
  path: string;
  body?: unknown;
};

export async function proxyToBackend({ method, path, body }: ProxyOptions): Promise<Response> {
  const response = await fetch(`${backendBaseUrl}${path}`, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: 'no-store',
  });

  const raw = await response.text();
  return new Response(raw, {
    status: response.status,
    headers: { 'Content-Type': response.headers.get('Content-Type') ?? 'application/json' },
  });
}
