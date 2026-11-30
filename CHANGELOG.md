# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed
- Extraction: invalid character range in the bill-number regex raised `re.error` and silently dropped all bill fields when the LLM was unavailable. Field accuracy on the benchmark went from 75% to 99.5%. Regression tests added.

### Added
- `Python-Service/benchmarks/`: synthetic claim generator and scoring script; results in the README.

### Added
- README: origin note (built at Aseuro Technologies; improvements continued in this showcase).

### Changed
- Frontend: replaced every `any` with typed backend DTOs (`BackendClaim`, `BackendDocument`), MUI `SelectChangeEvent` and React `ElementType`; `no-explicit-any` is enforced again.

## [1.0.0] - 2026-11-25

### Added
- Unified TPA + carrier portal (React, TypeScript, MUI) with role-based routes.
- Spring Boot API: claim lifecycle, 10-rule policy engine, carrier hand-off, audit trail, PDF export.
- FastAPI extraction service: OCR (pdfplumber, Tesseract), LLM structuring, regex fallback, confidence score.
- Pytest suite for the extraction service; GitHub Actions CI for all three services.
- README with architecture diagrams, setup and roadmap; contributing, security and conduct docs.

### Fixed
- Restored the missing `storage` package (`StorageService`) that the old `.gitignore` rule `storage/` had excluded, so the backend compiles; added path-traversal checks and JUnit tests.

### Changed
- All credentials now come from environment variables (`.env.example`).
- Removed two superseded frontends; `frontend-tpa/` is the single portal.
