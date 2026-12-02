# ADR 0002 — AI features work without an API key

**Status:** accepted

**Context:** AI search and the description writer should be useful on day one, offline, and never break a page if the API is down.

**Decision:** Every AI feature has a deterministic rule-based fallback (EN/FR keyword parser, template description). When
`ANTHROPIC_API_KEY` is set, Claude is tried first with a short timeout; its output is validated against an allow-list
(`_sanitize`) and any error falls back to the rules. Prompts live in `apps/assistant/prompts/`.

**Consequences:** Predictable behaviour and testability (tests never touch the network); slightly less flexible parsing without the key.
