---
name: x-article-demo-pipeline
description: >-
  When asked to make a long-form X article that demos an AI tool or new feature:
  research, have Muse do a live demo, take redacted screenshots, write the
  outline with Antigravity and the body with Claude Code, make images with
  Codex, and save an X article draft without publishing.
---
# X article from a live demo (research to draft)

This can run on its own while the user is away. Don't ask the user anything during production. Make provisional decisions, log them, and ask all the check items at once after the draft is saved. Never publish, post, send, delete, or pay.

## Roles (keep them)
- Research, API tests and request texts: the bot itself (with an executor), using WebSearch/WebFetch and box CLIs.
- Live demo: Muse. Address it by the user's name for it, and say who is giving the instruction. A computerUse subagent sends the requests.
- Outline: Antigravity on the box (`agy`).
- Body text and a new Google Doc: box Claude Code. The bot never writes the body itself.
- Thumbnail and diagrams: Codex (the user's ChatGPT account). Cover image is 2500x1000 with large, thick text.
- X draft: X connector `media_upload` + `article_create_draft`, saved as a new draft.

## Steps
1. **Read rules.** Check the user's judgment-rule DB and core materials first.
2. **Research.** Recheck what the feature can and can't do in the official docs, dated today. Write `brief_v1.md` with sources. If a safe test is possible, create only a NEW test resource; touch no existing data. Record results in `api_test_<date>.md` with no tokens, emails, IDs or resource names.
3. **Muse request texts.** Write `emi_prompts.md` with staged requests: (1) connection check, read-only; (2) the core action on a new test resource only; (3) the output (e.g. a script or report); (4) automation/scheduling as options only, never turned on. Add a redaction list.
4. **Live demo.** computerUse sends each request in a new Muse thread, one at a time, waiting for each full reply. It uses Allow once only, does no new sign-ins, changes no existing schedules and deletes nothing. It saves raw shots to `shots_raw/`, redacted crops to `shots_clean/`, and a transcript to a file.
5. **Outline.** Run `agy` to update the outline from the demo results (`outline_v2.md`). Image slots match the real screenshots only.
6. **Body.** Claude Code writes 5,000 characters or less (4,000–4,500 ideal) in the user's voice. Start from the reader's problem and keep it exciting. Make up no facts and date every number. End with the follow prompt only. Save to a NEW Google Doc and never overwrite.
7. **Images.** Codex makes 2–3 thumbnail ideas at 2500x1000, plus optional diagrams. No paid generation.
8. **X draft.** Upload images with `media_upload`, then call `article_create_draft` once (convert the Markdown with a content-state script). If it fails with `billing-scope-missing` / `developer.billing.write`, the X connector must be reconnected with that permission. Ask the user before re-authenticating, then retry once. Never publish.
9. **Report.** Send the draft ID, Doc link, character count, title, image and thumbnail paths, the provisional decisions, and the full list of check items in one message.

## Pitfalls seen
- Muse may change requested names (e.g. drop a 【テスト】 prefix). Report it, don't fix silently.
- A resource Muse creates may sit under a different Google account, so the bot's browser can't open it for screenshots.
- Only one computerUse can run at a time. Queue the demo behind other browser work.
