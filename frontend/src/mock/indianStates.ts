import { INDIAN_STATES } from '../data/indianStates';

export { INDIAN_STATES };

/** Mock heuristic only — the real app path uses the backend's own state detection (generation/state.py). */
const CITY_TO_STATE: Record<string, string> = {
  mumbai: 'Maharashtra',
  pune: 'Maharashtra',
  nagpur: 'Maharashtra',
  bengaluru: 'Karnataka',
  bangalore: 'Karnataka',
  mysuru: 'Karnataka',
  chennai: 'Tamil Nadu',
  coimbatore: 'Tamil Nadu',
  kolkata: 'West Bengal',
  hyderabad: 'Telangana',
  ahmedabad: 'Gujarat',
  surat: 'Gujarat',
  jaipur: 'Rajasthan',
  lucknow: 'Uttar Pradesh',
  noida: 'Uttar Pradesh',
  kanpur: 'Uttar Pradesh',
  gurgaon: 'Haryana',
  gurugram: 'Haryana',
  faridabad: 'Haryana',
  kochi: 'Kerala',
  thiruvananthapuram: 'Kerala',
  bhopal: 'Madhya Pradesh',
  indore: 'Madhya Pradesh',
  patna: 'Bihar',
  chandigarh: 'Chandigarh',
  delhi: 'Delhi',
  'new delhi': 'Delhi',
};

/** Returns the state a query names (directly or via a known city), else null. */
export function detectState(query: string): string | null {
  const q = query.toLowerCase();
  for (const state of INDIAN_STATES) {
    if (q.includes(state.toLowerCase())) return state;
  }
  for (const [city, state] of Object.entries(CITY_TO_STATE)) {
    if (q.includes(city)) return state;
  }
  return null;
}
