# Going live — the full setup (for the demo)

Tremor runs offline by default. To make it **live** (real Groq summaries + real
Orbit + auto-posting to GitLab), fill in `.env` and restart. Everything below is the
complete checklist your partner needs.

```bash
cp .env.example .env        # then edit the values described here
```

---

## 1. Groq (the LLM) — free, 2 minutes

The AI executive summary on the MR comment uses Groq.

1. Go to **https://console.groq.com/keys** → sign in → **Create API Key**.
2. Copy it into `.env`:
   ```ini
   LLM_PROVIDER=groq
   LLM_MODEL=llama-3.3-70b-versatile
   GROQ_API_KEY=gsk_xxxxxxxx
   ```
3. Restart the backend. `GET /health` will show `"llm_enabled": true`, and MR
   comments gain a `🤖` summary line. No key → it silently falls back (no summary).

---

## 2. GitLab token + Orbit

### Get the token
1. GitLab → top-right avatar → **Edit profile** → **Access tokens** → **Add new token**.
2. Scopes: **`api`** (needed to read Orbit *and* post comments). Set an expiry past
   June 24, 2026.
3. Copy the token (starts with `glpat-`).

### Enable Orbit on your group
Orbit must be turned on for the group/project you point at (it indexes your SDLC into
the knowledge graph). Use the **hackathon-provided project** where Orbit is already
provisioned, or enable it on your group per
<https://docs.gitlab.com/orbit/remote/getting-started/>.

### Put it in `.env`
```ini
ORBIT_TRANSPORT=rest
ORBIT_BASE_URL=https://gitlab.com          # or your self-managed host
ORBIT_TOKEN=glpat-xxxxxxxx
GITLAB_PROJECT_ID=123456                    # Project → Settings → General
ORBIT_PATH_PREFIX=your-group/your-project/  # optional, scopes the traversal
```

### Verify the live connection
```bash
make orbit-check T=rest
```
You should see real definitions/edges come back (transport=rest). The dashboard chip
then reads **“GitLab Orbit · Orbit REST API”**.

> No account / can't enable Orbit in time? Use `ORBIT_TRANSPORT=glab`
> (`glab orbit local --install && glab orbit local index .`) — real Orbit, no account.

---

## 3. Auto-trigger webhook (opening an MR → Tremor comments)

Tremor exposes `POST /webhook/mr`. On an MR open/update it runs the flow and **posts
the report as an MR comment** (or files an issue if confidence is low).

### a) Make the backend reachable
GitLab must reach your server. For a laptop demo, tunnel it:
```bash
# pick one
ngrok http 8000
cloudflared tunnel --url http://localhost:8000
```
Copy the public URL (e.g. `https://abc123.ngrok.app`).

### b) Set the write token + secret in `.env`
```ini
WEBHOOK_SECRET=some-long-random-string
GITLAB_TOKEN=glpat-xxxxxxxx     # api scope; falls back to ORBIT_TOKEN if blank
```

### c) Add the webhook in GitLab
Project → **Settings → Webhooks → Add new webhook**:
- **URL:** `https://<your-tunnel>/webhook/mr`
- **Secret token:** the same `WEBHOOK_SECRET`
- **Trigger:** check **Merge request events**
- Save → **Test → Merge request events** (or just open a real MR).

Tremor verifies the secret, analyzes the MR, and posts the comment. The webhook
response includes `"posted_to_gitlab": "comment"` on success.

---

## 4. Run it

```bash
make demo            # dashboard :3000 + API :8000
# open an MR in the GitLab project → watch Tremor comment on it
```

## Live checklist
- [ ] `GROQ_API_KEY` set → `/health` shows `llm_enabled: true`
- [ ] `ORBIT_TRANSPORT=rest` (or `glab`) → `make orbit-check` returns a real graph
- [ ] `GITLAB_TOKEN` (api scope) + `GITLAB_PROJECT_ID` set
- [ ] Backend reachable via tunnel; webhook added with matching `WEBHOOK_SECRET`
- [ ] Open a test MR → comment appears
