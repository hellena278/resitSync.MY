# ResitSync.MY — Engineering Roadmap

This roadmap outlines the planned upgrades to evolve **ResitSync.MY** from a single-user portfolio demo into a multi-user, pilot-ready system.

```mermaid
flowchart LR
    P0["Phase 0: Baseline<br/>(v1.0.0-demo)"] --> P1["Phase 1: Data & Concurrency<br/>(Correctness)"]
    P1 --> P2["Phase 2: Security & Atomic DB<br/>(Auth & RLS)"]
    P2 --> P3["Phase 3: Live Ops & Eval<br/>(Benchmarks & Deploy)"]
    P3 --> P4["Phase 4: LHDN Sandbox<br/>(MyInvois Integration)"]
```

## Upgrade Phases

| Phase | Focus | Key Engineering Upgrades | Target Files |
| :--- | :--- | :--- | :--- |
| **Phase 0: Baseline** | **Release & CI** | Tag `v1.0.0-demo` release, confirm green CI (`25` backend tests + frontend build), and branch off `main`. | `ci.yml`, `requirements.txt` |
| **Phase 1: Correctness** | **Concurrency & Precision** | Guard against double-settlement (`status == UNPAID`), fail loudly if DB credentials are missing outside dev, remove `float` from money, match sender/date, and add `try/finally` temp cleanup. | `reconciler.py`, `db.py`, `main.py` |
| **Phase 2: Security & Atomic DB** | **Transactions & Auth** | Combine settlement + append-only `audit_logs` into one Postgres RPC (`FOR UPDATE`), add Supabase Auth JWT roles (Clerk vs. Manager), enable RLS, and add Gemini timeouts/retries. | `schema.sql`, `main.py`, `extractor.py`, `App.tsx` |
| **Phase 3: Evidence & Ops** | **Testing & Deployment** | Run Postgres service container + `ruff`/`mypy`/`gitleaks` in CI, benchmark accuracy on 50 labeled receipts, and deploy containerized demo (Render + Vercel). | `ci.yml`, `Dockerfile`, `eval/` |
| **Phase 4: Domain Depth** | **MyInvois Standard** | Support multi-line invoice items, versioned MSIC/SST reference tables, official LHDN TIN verification, and MyInvois Sandbox API submission. | `validator.py`, `schemas.py`, `msic_codes.json` |

## Working Rules
* Work on feature branches (`phase-1-correctness`), open a pull request, and merge into `main` only when CI passes.
* Add regression tests for every fix and update `CHANGELOG.md` and `UAT_TEST_REPORT.md` at the end of each phase.
* Never commit `.env` or real customer PII; use synthetic fixtures only.
