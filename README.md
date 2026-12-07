# OAuth Brief

OAuth setup and approval guides for developers building AI agents.

**Live demo:** https://oauth-brief.onrender.com (the first load can take up to a minute while the free server wakes up).

> **To see full written guides for new apps, add an LLM API key.** The demo and a fresh local run have no key. The four library guides work fully, and looking up a new app runs the live research agent, but the result is a *source digest*: quoted passages from the provider's official docs rather than a written guide. To get the full guide (difficulty, time, steps, requirements, validated citations), run locally with `LLM_API_KEY` set. Any OpenAI-compatible endpoint works, including free tiers; see [Run it](#run-it).

## The problem

Creating an OAuth client usually takes an afternoon. The hard part is knowing what comes after: whether real users can connect the same day or only after weeks of provider review, which steps are mandatory and which are optional, and whether a managed OAuth app (Composio) lets you skip registering your own. Each guide answers these questions on one page:

- How difficult is it, and why?
- How much hands-on work (an estimate), and how long is the provider's published wait?
- Can test users connect now? Can external production users connect?
- Is managed OAuth an alternative?
- What are the prerequisites, the 4–6 setup steps, and the approval requirements (each marked required or optional)?
- What can an agent prepare, and what must a human do while logged in?
- Which sources support each claim, and what is still unverified?

## Approach and key decisions

- **A small, verified library plus a live research agent**, instead of 100 thin guides.
- **Optional is not the same as mandatory.** Slack's Marketplace review is optional; Gmail's restricted-scope verification is not. The guide marks each requirement.
- **No claim without a source.** Evidence shows whether a claim comes from official docs, a connector directory or a secondary page. Anything unsupported is listed as unverified.
- **An honest result beats a confident one.** With no model, the agent still researches live and saves a *source digest*: for each setup question, verbatim passages from the official pages it read, plus the Composio check. It is labelled incomplete and never presented as a written guide.
- **No paid accounts needed.** The library, live research and digest need no key. Any OpenAI-compatible endpoint can write full guides, including free tiers such as Groq or Google Gemini.
- **An agent prepares; a human submits.** Review forms, legal attestations, secrets and payments stay on the human side.

### Why these four apps

| App | Shape of the work |
| --- | --- |
| GitHub | Same day, no provider review. Only a customer org's policy can block. |
| Slack | Unlisted install needs no review. The 10-week Marketplace review is optional, but some customers require it. |
| Gmail | Test users now. Production means verification plus an annual CASA assessment. Managed OAuth is the way to ship meanwhile. |
| Spotify | 5-user development mode. Extended quota is a partner program (organizations, 250k MAUs). No managed alternative. |

## Run it

macOS / Linux:

```bash
cd oauth-brief
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export LLM_API_KEY=your-key          # optional; without it live runs save a source digest
uvicorn app.main:app --reload
```

Windows (PowerShell):

```powershell
cd oauth-brief
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:LLM_API_KEY = "your-key"        # optional
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. No key is committed. Without one, the library works fully and live runs save a source digest. For full written guides, set `LLM_API_KEY`, plus `LLM_BASE_URL` and `LLM_MODEL` for any OpenAI-compatible endpoint (default: OpenAI `gpt-4o-mini`). Free options with no card:

| Provider | `LLM_BASE_URL` | `LLM_MODEL` | Also set |
| --- | --- | --- | --- |
| Groq (tested) | `https://api.groq.com/openai/v1` | `openai/gpt-oss-120b` | `LLM_SOURCE_CHARS=14000` (free tier allows 8k tokens/minute) |
| Google Gemini (untested) | `https://generativelanguage.googleapis.com/v1beta/openai` | `gemini-2.5-flash` | |

Model names change; check the provider's current list. Generated guides are stored in `data/guides.db`.

### Deploy

`render.yaml` deploys the app on Render's free tier: New → Blueprint → select this repo, then set `LLM_API_KEY` in the service's environment. On the free tier the SQLite file resets when the service restarts, so generated guides are temporary there.

Live demo: https://oauth-brief.onrender.com. It runs without a model key, so live investigations there produce a source digest rather than a written guide. The free tier sleeps when idle, so the first request can take up to a minute.

## How the research agent works

Type an app name or website on the home page. If it matches a library or previously generated guide (by name, alias or domain), that guide opens. Otherwise one bounded agent runs (`app/investigate.py`):

1. **Identify** the official website: from the input, from a model suggestion, or from a `name.com/.io/.app` guess. Every candidate is verified by fetching it.
2. **Discover docs** without a search engine: `developers.`/`developer.`/`docs.` subdomains, links the provider's homepage labels as docs, then `llms.txt` or the sitemap. Only the provider's own domains, its redirects, and docs links on its homepage count as official.
3. **Read** the top-ranked registration pages and production/review pages.
4. **Check Composio's managed-OAuth catalog** by code (managed, bring-your-own, or not listed).
5. **Draft** with the model, which also lists open questions. Up to **two follow-up rounds** search the official docs index for those gaps.
6. **Validate.** Each citation must be a fetched URL and its quote must appear on that page; otherwise the claim is downgraded. Difficulty becomes "needs verification" unless an official page confirms what gates production. An unconfirmed "published" wait is relabelled.

The progress page shows each step as it completes. Limits per run: 30 HTTP requests, 10 source pages, 1.5 MB per response, 4 model calls, 150 seconds. Across the demo: 3 concurrent runs, 6 new runs per client per hour. Inputs that look like credentials are rejected before anything is stored. Localhost, private IPs, non-http schemes, odd ports and unsafe redirects are refused.

## What was actually verified

- Every claim in the four library guides was re-fetched from the cited provider page on 2026-12-07, and the Composio catalog was re-read the same day.
- Smoke test against the running server (29 checks, all passed):
  - Library guides open; lookup by name, alias and website finds them.
  - Credential, IP, scheme and markup inputs are rejected.
  - A live run for Xero discovered developer.xero.com and read five official pages; Composio showed Xero as bring-your-own.
  - The result persisted across a server restart and reopened by name and by domain.
  - A nonsense name gave a clear error and saved nothing.
- Real model runs on Groq's free tier (`openai/gpt-oss-120b`) on 2026-12-07:
  - **Zoom → hard:** external users need Marketplace review, internal-only apps do not.
  - **Asana → easy:** backed by Asana's sentence "Submitting your app for review is not required to obtain a token"; directory listing marked optional.
  - **Xero → needs verification:** a follow-up round read an extra limits page, and all 10 citations matched fetched pages, but no page read states what gates production users, so the agent did not guess.
  - Citations that did not match were downgraded (for example 4 of 8 on Zoom).
- Validator edge cases were also tested with a **simulated** OpenAI-compatible endpoint:
  - A fabricated citation was marked unverified and an invented quote uncertain.
  - The follow-up round triggered.
  - Malformed JSON, HTTP 500 and an unreachable endpoint each produced an incomplete result.
- Without a key, live runs for Xero, Linear, Asana and Zoom produced source digests with the relevant official passages.
- No logged-in setup, OAuth client or approval submission was performed for any provider.

## Known limitations

- Four library guides, not 100. Live guides depend on the configured model and on how readable the provider's docs are. JavaScript-only docs sites (e.g. Dropbox) yield few pages.
- Name-only lookup without a model relies on guessing `name.com/.io/.app`. Entering the website is more reliable.
- Jobs and rate limits live in memory and reset on restart. DNS is checked before each request but not pinned.
- Managed availability covers Composio's catalog only.
- This tool does not implement OAuth, store tokens, or complete approvals.
