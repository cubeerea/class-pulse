# Deploying Class Pulse

**Backend: live** at `https://k6z11azfad.execute-api.us-east-1.amazonaws.com` (stack `class-pulse`, us-east-1, deployed 2026-12-18).
**Frontend: live** at https://class-pulse-zeta.vercel.app (Vercel project `class-pulse`). CORS on the API is locked to the two stable Vercel aliases.

Measured on the live API: the summary takes 0.3–0.5 s warm and about 2 s cold. Uncached AI explanations take 1.9–4.1 s warm; reloads take about 0.3 s from the cache. A scheduled warm-up ping every 5 minutes keeps a container warm with the Anthropic SDK loaded, because importing it costs several seconds on a cold container.

## 1. Backend → AWS Lambda (SAM)

Prerequisites: AWS CLI signed in (`aws login` or `aws configure`), SAM CLI, Python 3.11 (`uv`), `pip3`.

```bash
cd class-pulse
sam build                       # uses backend/Makefile: app + data + Linux arm64 wheels (~69 MB)
sam deploy --guided             # first time: stack name e.g. class-pulse, region e.g. us-east-1
# or non-interactive, reading the key from backend/.env without echoing it:
KEY="$(grep -E '^ANTHROPIC_API_KEY=' backend/.env | cut -d= -f2-)"
sam deploy --stack-name class-pulse --region us-east-1 --resolve-s3 --capabilities CAPABILITY_IAM \
  --no-confirm-changeset --parameter-overrides "AnthropicApiKey=$KEY" "AllowedOrigins=*" "DailyCapUsd=1.00"
```

`--guided` asks for three parameters:

| Parameter | What to enter |
|---|---|
| `AnthropicApiKey` | Your Anthropic API key (NoEcho, stored as a Lambda env var). Leave empty to run on template explanations only. |
| `AllowedOrigins` | Your Vercel URL, e.g. `https://class-pulse.vercel.app` (use `*` until you know it). |
| `DailyCapUsd` | Hard daily LLM spend cap per warm container. Default `1.00`. |

The stack prints `ApiUrl`. Check it:

```bash
curl "$API_URL/api/health"
curl "$API_URL/api/classes/4B/summary?scenario=all_green" | head -c 300
```

Notes:
- The API key lives only in the Lambda environment. For production, move it to AWS Secrets Manager or SSM.
- New AWS accounts can't reserve Lambda concurrency (limit 10), so the cost guard is API Gateway throttling (10 req/s, burst 20) plus the per-container daily cap.
- The explanation cache lives in `/tmp` per container; reloads within a container never re-call the model.
- Lambda is stateless, so the frontend sends `?scenario=` on every GET after the Demo menu switches.

To test the built function locally without AWS (needs Docker). This was verified: a cold start answered in
0.46 s and a warm call in 8 ms, returning the template explanation with no key set.

```bash
docker run --rm -p 9000:8080 -v "$PWD/.aws-sam/build/ClassPulseApi:/var/task:ro" \
  public.ecr.aws/lambda/python:3.11-arm64 app.main.handler
# in another terminal, send an API Gateway v2 event:
curl -X POST localhost:9000/2015-03-31/functions/function/invocations \
  -d '{"version":"2.0","rawPath":"/api/health","rawQueryString":"","headers":{},"requestContext":{"http":{"method":"GET","path":"/api/health","sourceIp":"1.1.1.1"}},"isBase64Encoded":false}'
```

`sam local invoke` / `sam local start-api` work too once your AWS login is fresh. If `docker pull` hangs on
"Error getting credentials", your Docker credential helper is stuck; public images pull fine with
`DOCKER_CONFIG=$(mktemp -d)`.

## 2. Frontend → Vercel

Prerequisites: a Vercel account and the CLI (`npm i -g vercel`), or import the GitHub repo in the Vercel dashboard.

```bash
cd class-pulse/frontend
vercel link                                   # links the project and connects the GitHub repo
vercel project update class-pulse --root-directory frontend   # required: package.json lives in frontend/
vercel env add VITE_API_BASE production       # paste the ApiUrl from step 1 (no trailing slash)
```

After that, **every push to `main` deploys production automatically.** To deploy by hand, run
`npx vercel deploy --prod` from the **repo root** (the project's Root Directory is already `frontend`).

The first push-triggered build failed with `Could not read package.json` because the Root Directory was
still `.`; setting it to `frontend` fixed it.

Dashboard route: New Project → import `class-pulse` → Root Directory `frontend` → Framework Vite →
add env var `VITE_API_BASE` → Deploy.

Then set `AllowedOrigins` on the SAM stack to the Vercel URL(s), comma-separated, and run `sam deploy` again so CORS is no longer `*`.
Per-deployment hash URLs (`class-pulse-<hash>-….vercel.app`) are not allowed by CORS; use the stable aliases.

## 3. Done-when check (PRD Phase 5)

Open the live URL and switch through every scenario in the Demo menu. Each should load in under 2 s,
with the explanation in under 4 s (S5). To check S6, deploy once with an empty `AnthropicApiKey`
and confirm the "Auto-summary" template explanation appears.
