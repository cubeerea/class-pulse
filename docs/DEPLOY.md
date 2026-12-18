# Deploying Class Pulse

Everything below is ready to run; nothing has been deployed yet. It needs your AWS and Vercel accounts.

## 1. Backend → AWS Lambda (SAM)

Prerequisites: AWS CLI signed in (`aws login` or `aws configure`), SAM CLI, Python 3.11 (`uv`), `pip3`.

```bash
cd class-pulse
sam build                       # uses backend/Makefile: app + data + Linux arm64 wheels (~69 MB)
sam deploy --guided             # first time: stack name e.g. class-pulse, region e.g. us-east-1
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
- `ReservedConcurrentExecutions: 5` keeps the per-container cost cap meaningful (worst case 5 × cap per day).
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
vercel link                                   # set root directory: frontend
vercel env add VITE_API_BASE production       # paste the ApiUrl from step 1 (no trailing slash)
vercel deploy --prod
```

Dashboard route: New Project → import `class-pulse` → Root Directory `frontend` → Framework Vite →
add env var `VITE_API_BASE` → Deploy.

Then set `AllowedOrigins` on the SAM stack to the Vercel URL (`sam deploy` again) so CORS is no longer `*`.

## 3. Done-when check (PRD Phase 5)

Open the live URL and switch through every scenario in the Demo menu. Each should load in under 2 s,
with the explanation in under 4 s (S5). To check S6, deploy once with an empty `AnthropicApiKey`
and confirm the "Auto-summary" template explanation appears.
