# Deployment

Hybrid cloud setup: **Vercel** serves the React SPA, **Railway** runs the FastAPI backend.
The SPA calls `/api/*` on its own origin and `frontend/vercel.json` rewrites those paths to
the Railway host, so there are no CORS changes and no 500 MB Python function on Vercel.

| Piece | Platform | URL |
| --- | --- | --- |
| SPA | Vercel (`ecommerce-customer-behavior-web`, team `mashood-ahmeds-projects`) | https://ecommerce-customer-behavior-web.vercel.app |
| API | Railway (`ecommerce-customer-behavior`, region `ams`) | https://ecommerce-customer-behavior-production.up.railway.app |

Health check: `GET https://ecommerce-customer-behavior-web.vercel.app/api/health`

## Monorepo layout

Repository: `mashood-ahmed20/Stats-Ecommerce-Project`, production branch `main`.
Both platforms are pointed at the app subfolder:

- `ecommerce-customer-behavior/frontend` — Vercel Root Directory (Vite preset: `vite build` -> `dist`)
- `ecommerce-customer-behavior` — Railway Root Directory (Railpack builder, Python pinned to 3.14
  by `.python-version`, root `main.py` shim exposes `app`, start `uvicorn main:app`)

`frontend/vercel.json` keeps the API rewrite `/api/:path*` **before** the SPA catch-all
`/:path((?!api/).*)`; otherwise unknown API routes would be swallowed by `index.html`.

## Auto-deploy on push to `main`

- **Vercel** — fully live. Git connected (`repository: mashood-ahmed20/Stats-Ecommerce-Project`,
  `productionBranch: main`, `rootDirectory: ecommerce-customer-behavior/frontend`); push tests
  verified: commits `5c2c2b9`, `2f7b85d` and `7692686` each produced a git-triggered production
  deployment (e.g. `dpl_4aFvNMvCPh6WKMQooqkbjxJA9i28e`, READY) that took over the
  `ecommerce-customer-behavior-web.vercel.app` alias. Every push to `main` rebuilds and promotes
  the SPA automatically.
- **Railway native GitHub autodeploy** — **live**. On 2026-12-29 the Railway account was verified
  (`me.isVerified = true`) and linked to GitHub (`githubUsername = mashood-ahmed20`,
  `githubProviderId = github-259045352`), which unblocked the native repo-link path (previously
  `serviceConnect` -> `User does not have access to the repo`, `deploymentTriggerCreate` ->
  `... no one in the project has access to it`). Then
  `serviceConnect(id: f579bf11-63f1-4bb0-9316-79d01f7ca2de, input: {repo: "mashood-ahmed20/Stats-Ecommerce-Project", branch: "main"})`
  succeeded and **auto-created** the branch deployment trigger
  `4db11d23-9ca9-4c30-9621-5085784855d2` (`provider: github`, `branch: main`,
  `checkSuites: false`) on service `ecommerce-customer-behavior`
  (`serviceInstance.rootDirectory = ecommerce-customer-behavior`, kept). Every push to `main`
  deploys the backend from `ecommerce-customer-behavior/`. The dashboard equivalents are
  Account Settings -> connect GitHub, service tile -> Settings -> Source -> Connect Repo; the
  CLI equivalent is
  `railway service source connect --repo mashood-ahmed20/Stats-Ecommerce-Project --branch main --service ecommerce-customer-behavior`.
  API token minting is still refused over the API (`apiTokenCreate` and `projectTokenCreate` ->
  `Not Authorized`, verified after account verification), so tokens can only be created in the
  Railway dashboard.
  Verified end-to-end on push `bbfdaa3`: the push webhook produced deployment
  `86018d4a-8184-4e3f-a4f3-71a0691f92f7` (`reason: deploy`, `commitHash: bbfdaa32…`,
  `rootDirectory: ecommerce-customer-behavior`, **SUCCESS**, ~30 s after the push); the same push
  built Vercel production deployment `dpl_6vsbH5ToShKnXAFhc6xxhYVxxedp` (READY) and the Actions
  run completed `success` with the deploy step skipped. `/api/health` stayed
  `{"status":"ok","ready":true}` both directly and through the Vercel proxy.
- **GitHub Actions -> Railway** — optional fallback, kept in the repo as
  `.github/workflows/railway-deploy.yml`: on pushes to `main` touching
  `ecommerce-customer-behavior/**` (plus manual `workflow_dispatch`) it installs the Railway CLI,
  deploys with `railway up --service f579bf11-63f1-4bb0-9316-79d01f7ca2de --ci` from the
  repository root (mechanics validated by deployment `98dfad7b`, SUCCESS,
  `meta.rootDirectory = ecommerce-customer-behavior`) and smoke-tests
  `https://ecommerce-customer-behavior-production.up.railway.app/api/health`. It stays green and
  skips (with an Actions notice) until the repository secret `RAILWAY_TOKEN` exists — create a
  **project token** in the Railway dashboard (project `ecommerce-customer-behavior` ->
  Settings -> Tokens, `production` environment), or supply an account token as
  `RAILWAY_API_TOKEN`. (Note `railway up` does not record a commit SHA, so the native trigger is
  the primary path.)

## Manual redeploy (fallback)

Run from `ecommerce-customer-behavior/` (on Windows PowerShell use `railway.cmd` / `vercel.cmd`):

```powershell
# backend (uploads local tree, ignores .gitignore)
railway up -y

# frontend (from ecommerce-customer-behavior/frontend)
vercel --prod --yes
```
