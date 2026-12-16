# Changelog

All notable changes to **ResitSync.MY** are documented in this file.

## [Unreleased]
### Planned
- Guard invoice settlement against concurrent double-matching (`Phase 1`).
- Enforce strict environment guard on database fallback (`Phase 1`).

## [v1.0.0-demo] - 2026-12-16
### Added
- Pre-flight LHDN CSV validator checking TIN formats, 5-digit MSIC industry codes, buyer fields, and `Decimal` SST math.
- `PAID`-invoice protection during CSV re-uploads (`UPSERT` skips already-settled invoices).
- Gemini Vision bank receipt extractor (`gemini-3.5-flash-lite` with `gemini-3.5-flash` fallback) and `APP_ENV=development` guard for offline mock mode.
- Receipt upload size (`5 MB` max) and image MIME-type guards (`JPEG`, `PNG`, `WEBP`), plus `SHA-256` and normalized reference deduplication (`HTTP 409`).
- PostgreSQL DDL (`backend/schema.sql`), `.env.example`, MIT `LICENSE`, and `UAT_TEST_REPORT.md`.
- Automated GitHub Actions CI pipeline running 25 `pytest` checks and React/TypeScript frontend build verification.
