# ADR 0004 — Applications are light, with no identity or financial documents

**Status:** accepted

**Context:** Rental applications and purchase offers often involve IDs, payslips or bank statements. Storing them makes the platform responsible for sensitive personal data.

**Decision:** An `Application` holds a message, an offer/budget, an optional move-in date and number of occupants. The form tells users not to share ID or bank details.
Deals continue by message, visit or the owner's own channels.

**Consequences:** Low privacy risk and simple to run. If document upload is needed later, add it with encryption at rest, retention limits and a legal review first.
