# OAuth Brief

Live demo: https://oauth-brief.onrender.com (the first load can take up to a minute while the free server wakes up).

## Run it

macOS / Linux:

```bash
cd oauth-brief
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Windows (PowerShell):

```powershell
cd oauth-brief
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000.

To have the agent write full guides, set a free Groq key before starting the server:

```bash
export LLM_API_KEY=your-groq-key
export LLM_BASE_URL=https://api.groq.com/openai/v1
export LLM_MODEL=openai/gpt-oss-120b
export LLM_SOURCE_CHARS=14000
```

On Windows, use `$env:LLM_API_KEY = "your-groq-key"` and the same pattern for the other three. Any OpenAI-compatible endpoint works.

## What you get

- **Library guides** for GitHub, Slack, Gmail and Spotify. Each one covers:
  - difficulty and why
  - hands-on time and the provider's approval wait
  - whether test users and production users can connect
  - whether Composio's managed OAuth is an alternative
  - prerequisites and setup steps
  - approval requirements, marked required or optional
  - what an agent can do and what you must do
  - sources with their verification status
- **Lookup.** Type an app name or website. A known app opens its guide.
- **Live investigation.** For an unfamiliar app, you watch an agent:
  1. find the official developer docs
  2. read the OAuth and app-review pages
  3. check Composio's catalog
  4. follow up on gaps
  5. write a guide in the same format, with each citation checked against the pages it read
- **Shareable links.** Every guide has its own URL and a Copy link button.
- **Without a key:** the library and live research still work. A new app gets quoted passages from its official docs instead of a written guide.
- **"How this was checked"** page: what was verified, what was corrected, and what remains uncertain.
