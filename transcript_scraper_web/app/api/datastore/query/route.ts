import { proxyToBackend } from '@/lib/backendProxy';

export async function POST(request: Request) {
  const body = await request.json();
  return proxyToBackend({ method: 'POST', path: '/datastore/query', body });
}
