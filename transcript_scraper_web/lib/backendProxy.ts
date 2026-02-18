const backendBaseUrl = process.env.SCRAPER_BACKEND_URL ?? 'http://127.0.0.1:8001';

type ProxyOptions = {
  method: 'GET' | 'POST';
  path: string;
  body?: unknown;
};

function buildErrorResponse(message: string, status = 502) {
  return Response.json({ error: message }, { status });
}

export async function proxyToBackend({ method, path, body }: ProxyOptions): Promise<Response> {
  try {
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
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Unknown backend proxy error';
    return buildErrorResponse(`Could not reach scraper backend at ${backendBaseUrl}: ${message}`);
  }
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
