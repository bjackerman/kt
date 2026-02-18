import { proxyToBackend } from '@/lib/backendProxy';

export async function GET() {
  return proxyToBackend({ method: 'GET', path: '/scrape/status' });
}
