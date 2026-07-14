import type { CoverageResponse } from '../types/coverage';
import { API_BASE_URL, parseJsonOrThrow } from './http';

/**
 * GET /api/coverage — real, live-queried Act titles from the backend's
 * documents table (see backend/app/routers/coverage.py's docstring for
 * why this exists: this project has repeatedly drifted when an Act list
 * was hardcoded somewhere other than the ingestion data itself). This
 * client has no fallback list of its own on purpose — there is nothing
 * else it could show that wouldn't risk becoming exactly the kind of
 * stale, hardcoded reference this endpoint was built to avoid.
 */
export async function fetchCoverage(): Promise<CoverageResponse> {
  const response = await fetch(`${API_BASE_URL}/api/coverage`, { credentials: 'include' });
  return parseJsonOrThrow<CoverageResponse>(response);
}
