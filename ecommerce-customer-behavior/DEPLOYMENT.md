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
  `productionBranch: main`, `rootDirectory: ecommerce-customer-behavior/frontend`), and a
  push test was verified: commit `5c2c2b9` produced a git-triggered production deployment
  (`dpl_FYmqGFM2SJPwV7yCvAf8Cr3fzsnY`, READY) that took over the
  `ecommerce-customer-behavior-web.vercel.app` alias. Every push to `main` now rebuilds and
  promotes the SPA automatically.
- **Railway** — service config is ready: `source.repo` = `mashood-ahmed20/Stats-Ecommerce-Project`
  and `rootDirectory` = `ecommerce-customer-behavior`. One browser step is still required
  because the Railway GitHub App is not installed on the repo yet (Railway API:
  `Cannot create deployment trigger ... because no one in the project has access to it`;
  CLI: `User does not have access to the repo`):

  1. Railway dashboard -> project `ecommerce-customer-behavior` -> service ->
     **Settings -> Source -> Connect Repo**, authorize the Railway GitHub App for
     `mashood-ahmed20/Stats-Ecommerce-Project` (GitHub may also ask to approve the app
     installation for the repo/account).
  2. That flow (or the CLI below) creates the `main` branch deployment trigger; until a
     trigger exists, pushes do not deploy:
     `railway service source connect --repo mashood-ahmed20/Stats-Ecommerce-Project --branch main --service ecommerce-customer-behavior`

  Once the trigger exists, every push to `main` rebuilds the FastAPI service from
  `ecommerce-customer-behavior/`.

## Manual redeploy (fallback)

Run from `ecommerce-customer-behavior/` (on Windows PowerShell use `railway.cmd` / `vercel.cmd`):

```powershell
# backend (uploads local tree, ignores .gitignore)
railway up -y

# frontend (from ecommerce-customer-behavior/frontend)
vercel --prod --yes
```
