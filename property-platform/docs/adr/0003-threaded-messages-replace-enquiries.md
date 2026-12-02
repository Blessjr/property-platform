# ADR 0003 — Enquiries and messages are one thing: conversation threads

**Status:** accepted

**Context:** The first version only had a one-way "enquiry" form. Clients could not see replies and owners could not answer in the app.

**Decision:** Logged-in users start a `Conversation` (one per listing + client) and exchange `Message`s. Visitors who are not logged in still use the
guest `Inquiry` form (emailed to the owner, listed under "Guest inquiries"). Owners also keep WhatsApp/Facebook/… buttons for off-platform contact.

**Consequences:** One inbox for everyone; unread counts and notifications come for free. Private threads are visible to the two participants only
(not to admins). Messages are plain text, limited to 2000 characters and 30 per hour per sender. Live chat (websockets) is not needed: the page refreshes
and the navbar badge shows unread messages.
