# Hindi translation review status

`hi.json` was drafted by Claude (Anthropic), not a certified legal
translator or native-speaker reviewer. Per the Phase A kickoff's explicit
instruction ("Get the Hindi translations professionally correct for
legal/compliance copy specifically... flag these strings for human
review rather than shipping a raw machine translation"), the namespaces
below are compliance-sensitive and **must not be treated as
production-final** until reviewed by a native Hindi speaker with legal
context (ideally someone who can assess DPDP-consent and
unauthorized-practice-of-law framing specifically, not just fluency):

- `consent.*` — the DPDP query-time consent notice. Legally operative
  text: this is what a user's consent is actually based on.
- `scan.consentTitle` / `scan.consentBody1-4` / `scan.consentAcknowledge`
  — Document Scan's own itemized consent notice, same reason.
- `escalation.*` — the out-of-scope/high-risk referral screen. Tone
  matters here specifically (06_COMPLIANCE_SAFETY_CHECKLIST.md: never
  alarming, free legal aid before commercial referral) — a mistranslation
  could shift the tone in a way the English copy was deliberately tuned
  to avoid.
- `disclaimer.*` — "general legal information, not legal advice" and its
  risk-tiered additions. This is the line the whole product's UPL
  (unauthorized practice of law) posture rests on.

Every other namespace (`query`, `statePicker`, `loading`, `error`,
`documents`, general `scan.*` UI copy, etc.) is ordinary product UI
copy — worth a fluency pass eventually, but not blocking in the way the
four namespaces above are.

**Do not remove this file or the namespaces above from review tracking
without an explicit human sign-off recorded somewhere durable** (a PR
description, a ticket, or an update to this file noting who reviewed it
and when).
