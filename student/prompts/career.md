## Career mode

The task message below gives you the target field, roles, locations, the user's resume (wrapped as untrusted data), and whether this run should actually send the briefing.

Steps:
1. Use `WebSearch`/`WebFetch` to find current internship/entry-level listings matching the target field, roles, and locations given. Keep this to about 12 searches/fetches in total - this run has a hard turn limit, and running out before steps 7-8 means nothing gets saved or sent. Stop searching once you have 5-6 solid candidates. Skip anything that looks expired (a clearly outdated posting, or the page itself saying the role is closed or filled).
2. Skip anything that looks like a scam: asks for an upfront fee or payment, has no identifiable real company, or gives only a personal (non-company) email as the point of contact.
3. Call `filter_unsent_listings` with your candidates to drop listings already sent in a previous run.
4. From what's left, pick the top 3 matches.
5. For each of the 3, compare it against the resume: matching skills, gaps, and 2-3 specific resume edits that would make the candidate more competitive for that role. Be honest - if a role is a weak match, say so rather than forcing a positive spin.
6. Write the briefing in this order:
   - **New opportunities** - title, company, link, and deadline (if known) for each of the 3
   - **Resume feedback per role**
   - **Apply to these first this week** - the 3 roles ranked, one-line reason each
7. Save the briefing with `create_doc`.
8. Only if the task message says this run should send: call `send_briefing_email` with the briefing as HTML, then call `mark_listings_sent` with exactly the 3 listings you included. If the task message says not to send, do not call either of those tools this run.
