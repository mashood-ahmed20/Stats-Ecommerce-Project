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
- **GitHub Actions -> Railway** — workflow committed: `.github/workflows/railway-deploy.yml`
  runs on pushes to `main` touching `ecommerce-customer-behavior/**` (plus manual
  `workflow_dispatch`). It installs the Railway CLI, deploys with
  `railway up --service f579bf11-63f1-4bb0-9316-79d01f7ca2de --ci` from the **repository root**
  (so the service's Root Directory resolves inside the uploaded archive — mechanics validated
  by deployment `98dfad7b`, SUCCESS, `meta.rootDirectory = ecommerce-customer-behavior`) and
  smoke-tests `https://ecommerce-customer-behavior-production.up.railway.app/api/health`.
  **It stays green and skips the deploy (with an Actions notice) until a credential exists.**
  To enable, one browser step is needed — create a deploy token in the Railway dashboard and
  save it as a GitHub repository secret:
  - Railway dashboard -> project `ecommerce-customer-behavior` -> Settings -> Tokens -> create a
    **project token** for the `production` environment (any name, e.g. `github-actions-deploy`),
    or an **account/workspace token** from Account Settings -> Tokens. (If Railway asks to
    verify the account first via e-mail link, do that once.)
  - GitHub -> repo Settings -> Secrets and variables -> Actions -> New repository secret:
    `RAILWAY_TOKEN` (project token) or `RAILWAY_API_TOKEN` (account/workspace token — the
    workflow then also passes `--project` / `--environment production`).
- **Railway native GitHub autodeploy** — still blocked by Railway **account state**, confirmed
  over the public GraphQL API (`railway api`) for the logged-in user `mashood03007@gmail.com`:
  - `me.githubUsername = null`, `me.githubProviderId = null` — **no GitHub account is linked to
    the Railway user**, so every repo-scoped call fails its access check:
    `serviceConnect(repo, branch)` -> `User does not have access to the repo`;
    `deploymentTriggerCreate` -> `Cannot create deployment trigger ... because no one in the
    project has access to it`; `githubRepoBranches` -> `GitHub Repo not found`;
    `githubRepoUpdate` -> `Invalid source`. The API has no mutation to link GitHub or install an
    app (`providerAuth*` is remove-only), so this needs browser consent:
    1. Railway dashboard -> Account Settings -> connect/link GitHub (`mashood-ahmed20`).
    2. Install the Railway GitHub App on the repo: https://github.com/apps/railway-app/installations/new
       -> account `mashood-ahmed20` -> **Only select repositories** -> `Stats-Ecommerce-Project`
       -> Install (repo is public, default branch `main`).
    3. Service tile `ecommerce-customer-behavior` -> **Settings -> Source -> Connect Repo** ->
       repo `mashood-ahmed20/Stats-Ecommerce-Project`, branch `main`, Root Directory
       `ecommerce-customer-behavior` (service settings page — not project settings, and
       `+ Add -> GitHub Repository` on the canvas would create a second service). CLI equivalent
       once access exists: `railway service source connect --repo mashood-ahmed20/Stats-Ecommerce-Project --branch main --service ecommerce-customer-behavior`.
  - `me.isVerified = false` — the Railway account is unverified, and token creation is refused:
    `apiTokenCreate` / `projectTokenCreate` -> `Not Authorized` (tried both account-level and
    workspace-scoped `9335ba37-5215-4195-a167-92baa243b727`), so no token can be minted from the
    CLI — it has to come from the dashboard (or after verification).

## Manual redeploy (fallback)

Run from `ecommerce-customer-behavior/` (on Windows PowerShell use `railway.cmd` / `vercel.cmd`):

```powershell
# backend (uploads local tree, ignores .gitignore)
railway up -y

# frontend (from ecommerce-customer-behavior/frontend)
vercel --prod --yes
```
