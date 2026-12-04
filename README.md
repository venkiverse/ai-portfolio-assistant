# AI Portfolio Assistant

An "ask me anything" page for a candidate's portfolio. Recruiters and hiring managers ask questions in plain English ("Has he built RAG systems?") and get short answers drawn only from the candidate's profile. Each answer quotes the profile sentence it came from. Every question and answer is logged to a Notion database, so the candidate can see what recruiters want to know.

## How it works

1. **Profile as documents:**
   - The profile is a handful of Markdown files in `profile/` (about, skills, experience, projects, certifications).
   - It is small, so every question gets the whole profile instead of a retrieval step. Nothing can be missed by a bad search.
2. **Cited answers from Claude:**
   - Each profile file goes to Claude (`claude-opus-5-5`, set with `PORTFOLIO_MODEL`) as a `document` block with **citations enabled**.
   - The system prompt limits answers to the profile, in the third person, with no exaggeration. Questions the profile can't answer (salary, notice period) get a fixed "ask him directly" reply. Off-topic requests ("write my code") are declined, so the page can't be used as a free chatbot.
3. **Prompt caching:**
   - The profile documents are a stable prefix with a cache breakpoint, so repeated questions reuse them instead of paying for them again.
   - This kicks in once the profile passes the model's minimum cacheable length.
4. **Guardrails for a public endpoint:**
   - Obvious jailbreak and prompt-extraction attempts are blocked before any LLM call.
   - Emails and phone numbers a visitor types are masked before they reach the LLM or the log.
   - Questions are capped at 500 characters.
   - Rate limits: 10 questions per visitor per 10 minutes, and 300 per day overall (configurable).
   - Security headers (CSP, frame-deny) are set. The page renders model output with `textContent`, never `innerHTML`.
5. **Q&A log to Notion:**
   - Each Q&A becomes a page in a Notion database, written after the response is sent.
   - A Notion outage never breaks an answer.
   - Visitor IP addresses are never stored.
   - Without Notion credentials it logs to `logs/qa.jsonl` instead.

## Run it

```bash
pip install -r requirements.txt
ant auth login                      # or set ANTHROPIC_API_KEY
uvicorn portfolio.api:app --reload  # open http://localhost:8000
python -m pytest -q
```

To use it for someone else, edit the files in `profile/` and set `PORTFOLIO_CANDIDATE`.

### Notion logging (optional)

1. Create a Notion integration and copy its token.
2. Create a database with these properties:
   - **Question** (title)
   - **Answer** (text)
   - **Grounded** (checkbox)
   - **Status** (text)
3. Share the database with the integration.
4. Set `NOTION_TOKEN` and `NOTION_DATABASE_ID`. Set `NOTION_VERSION` to override the API version; the default is `2022-06-28`.

### Deploy

The `Dockerfile` runs as a non-root user with `TRUST_PROXY=1`, so per-visitor rate limits use the real client IP behind a reverse proxy such as Azure Container Apps. The rate limiter is in-memory, so run a single replica, or move the limiter to Redis.

## Tests

The 14 pytest tests use a fake Claude client and a mocked Notion API. They cover:
- Profile loading, including a check that no email or phone number is published.
- The request sent to Claude: citations on every document and the cache breakpoint.
- Citation parsing.
- Visitor PII redaction.
- Injection blocking.
- Rate limits.
- The Notion payload, and a Notion failure that doesn't break the answer.
- The API end to end, including a 503 when the LLM is down.
