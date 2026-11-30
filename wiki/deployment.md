# Deployment (Railway)

Sources: `frontend/Dockerfile`, `frontend/.dockerignore`, `deploy/smoke.sh`, the Railway project `HOME DESIGN`
(read with `railway environment config --json`). Decisions: [decisions.md](decisions.md). Gaps:
[open-items.md](open-items.md).

## Layout

One Railway project, `HOME DESIGN`, with two environments. Each has the same two services, built from the
owner's fork `thedoberman-tech/OwnDesign` on GitHub. A push to the branch deploys that environment.

| Environment | Branch | Frontend | Backend |
|---|---|---|---|
| `dev` | `dev` | https://frontend-dev-be121131.up.railway.app | https://backend-dev-a2040203.up.railway.app |
| `production` | `main` | https://frontend-production-e0a0e22b.up.railway.app | https://backend-production-9902c3d4.up.railway.app |

The fork is the source, not the upstream repository. Changes reach Railway only when they are pushed to the
fork's `dev` or `main`.

## Services

**backend**: root directory `/backend`, built by Railpack from `pyproject.toml` and `uv.lock`.
Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Health check: `/health`.

**frontend**: root directory `/frontend`, built from `frontend/Dockerfile` (Caddy). Railway finds the Dockerfile in the root directory by itself; the
builder setting still reads `RAILPACK` and did not keep `DOCKERFILE`, so renaming or moving the file breaks the build. `js/config.js` is
git-ignored, so the container writes it at start from three variables. If one is missing, the container
does not start, so a site with an empty configuration is never served. `.dockerignore` keeps tests,
`node_modules`, `package*.json` and any local `js/config.js` out of the image.

## Variables (names only)

| Service | Variable | Value |
|---|---|---|
| backend | `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY` | from `backend/.env`, see below |
| backend | `OPENAI_API_KEY` | not set: the consultant answers 503 until it is |
| backend | `ALLOWED_ORIGINS` | `https://${{frontend.RAILWAY_PUBLIC_DOMAIN}}` |
| frontend | `API_URL` | `https://${{backend.RAILWAY_PUBLIC_DOMAIN}}` |
| frontend | `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | references to the backend's variables |

The values come from the owner's Supabase project `home-design` (organisation "Doron Bareket ADV.", region
eu-central-1). They were piped from the git-ignored `backend/.env` into `railway variable set --stdin`, so they
were never printed. Both environments, local runs and the tests use that one project for now.

## Checking a deployment

```sh
deploy/smoke.sh https://frontend-dev-be121131.up.railway.app https://backend-dev-a2040203.up.railway.app
```

It checks the health route, that `config.js` names this backend and holds a publishable key but no secret
key, that CORS allows the frontend and refuses another origin, that a protected route without a token
answers 401, and that the frontend does not serve its Dockerfile, package files or tests. It exits non-zero
on any failure. The fetched `config.js` is only passed to `grep` on stdin, never to a shell.

```sh
cd backend && PYTHONPATH=. uv run python ../deploy/journey.py https://backend-dev-a2040203.up.railway.app
```

It needs `backend/.env` for the same Supabase project as the target backend.

## State on 2026-11-30

Both environments run commit `4f32cd1`, and each service has a GitHub deploy trigger on its branch.
`deploy/smoke.sh`: 14 of 14 on each. `deploy/journey.py` (a signed-in API journey with throwaway test users,
deleted afterwards): 6 of 6 on each.

Before the Supabase values were set, the backend failed its health check and the frontend refused to
start on an empty `SUPABASE_URL`, as designed. A frontend does not redeploy when a backend variable it
references changes: redeploy it by hand.

## GitHub access

Railway deploys through the Railway GitHub app, installed on the owner's GitHub account with access to
`OwnDesign` only. Without it `deploymentTriggerCreate` fails with "no one in the project has access to it",
and setting `source.repo` alone deploys once but never on a push. Triggers are created per environment with
`deploymentTriggerCreate` through `railway api`; `serviceConnect` has no environment scope.

## CLI notes

With Railway CLI 5.75.0, `railway environment edit --service-config <svc> <path> <value>` exits 0 and changes
nothing. Send a JSON patch on stdin instead (`{"services":{"<service-id>":{...}}}`) and read the result back
with `railway environment config --environment <env> --json`. The CLI has no project rename; it is a
`projectUpdate` mutation through `railway api`.

## Redeploying

Push to the fork's branch, or `railway redeploy --service <svc> --environment <env>`. Follow the deployment
with `railway deployment list --service <svc> --environment <env> --json` until it reads `SUCCESS`.
