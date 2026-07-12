"""
State-ambiguity pre-flight check — a direct port of
frontend/src/mock/indianStates.ts's detectState, same state list, same
city-to-state map, same lowercase-substring-match logic. This is
deliberately the same heuristic, not a "smarter" backend replacement:
Phase 3's frontend already built its state-capture UI against this exact
detection behavior, and diverging here would mean the real backend
disagrees with the UI about when a state is "clear from the query" —
confusing for users and hard to debug.

Unlike the frontend mock's STATE_DEPENDENT map (which only gated the
single "deposit" scenario), this pipeline requires jurisdiction.state on
every in-scope answer, all 3 practice areas — jurisdiction.state is a
required schema field, and even for the 3 currently-ingested central Acts
(which apply uniformly across India, not state-specific in their
substantive text), the actual forum a consumer would use — e.g. which
District Consumer Commission — is genuinely state/location-dependent.
"""

from __future__ import annotations

INDIAN_STATES: tuple[str, ...] = (
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chhattisgarh",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
    "Andaman and Nicobar Islands",
    "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi",
    "Jammu and Kashmir",
    "Ladakh",
    "Lakshadweep",
    "Puducherry",
)

CITY_TO_STATE: dict[str, str] = {
    "mumbai": "Maharashtra",
    "pune": "Maharashtra",
    "nagpur": "Maharashtra",
    "bengaluru": "Karnataka",
    "bangalore": "Karnataka",
    "mysuru": "Karnataka",
    "chennai": "Tamil Nadu",
    "coimbatore": "Tamil Nadu",
    "kolkata": "West Bengal",
    "hyderabad": "Telangana",
    "ahmedabad": "Gujarat",
    "surat": "Gujarat",
    "jaipur": "Rajasthan",
    "lucknow": "Uttar Pradesh",
    "noida": "Uttar Pradesh",
    "kanpur": "Uttar Pradesh",
    "gurgaon": "Haryana",
    "gurugram": "Haryana",
    "faridabad": "Haryana",
    "kochi": "Kerala",
    "thiruvananthapuram": "Kerala",
    "bhopal": "Madhya Pradesh",
    "indore": "Madhya Pradesh",
    "patna": "Bihar",
    "chandigarh": "Chandigarh",
    "delhi": "Delhi",
    "new delhi": "Delhi",
}


def detect_state(query: str) -> str | None:
    q = query.lower()
    for state in INDIAN_STATES:
        if state.lower() in q:
            return state
    for city, state in CITY_TO_STATE.items():
        if city in q:
            return state
    return None
