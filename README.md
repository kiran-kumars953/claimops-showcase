<div align="center">

# CLAIMops

**AI-assisted insurance claims processing for a Third-Party Administrator (TPA), with a carrier portal.**

OCR + LLM extraction → human review → a 10-rule policy engine → carrier hand-off, all tracked on one dashboard.

[![CI](https://github.com/kiran-kumars953/claimops-showcase/actions/workflows/ci.yml/badge.svg)](https://github.com/kiran-kumars953/claimops-showcase/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Java](https://img.shields.io/badge/Java_17-Spring_Boot_3.2-6DB33F?logo=springboot&logoColor=white)
![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)
![Python](https://img.shields.io/badge/Python-FastAPI-009688?logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

</div>

---

> **Origin:** I built CLAIMops at **Aseuro Technologies**, where I was a Junior Software Engineer on the AI team (Sep 2025 – Jun 2026). This public showcase is where I carry the improvements forward: typed frontend, tests, CI and docs. It contains no client data or credentials.

![CLAIMops TPA dashboard](docs/screenshots/dashboard.png)

<details>
<summary>Login screen</summary>

![CLAIMops login](docs/screenshots/login.png)

</details>

<sub>Screenshots use sample data.</sub>

## Why

A TPA agent typically re-keys every claim form and hospital bill by hand, then checks it against the policy. CLAIMops reads both documents, pre-fills the claim, flags mismatches, and only asks a human to decide the cases that genuinely need judgement.

## Features

- **Two-document intake**: claim form plus combined discharge summary and final bill (PDF or image).
- **OCR + LLM extraction**: `pdfplumber` / Tesseract text, structured into JSON by an LLM on Hugging Face, with a **regex fallback** when the LLM is unavailable.
- **Confidence score** (0 to 1) built from OCR success, field coverage and cross-document consistency.
- **Human-in-the-loop review**: the agent edits extracted fields before any rule runs.
- **Rule engine**: 10 mandatory rules (missing documents, inactive policy, name, hospital and date mismatches, over-billing, high-value and possible duplicate claims) decide *Approved*, *Rejected* or *Needs Manual Review*.
- **Carrier portal**: role-based login, carrier review queue, approve or reject with reason, full audit trail.
- **Exports**: decision report PDF per claim.
- **Security**: JWT auth, role-based routes, BCrypt passwords, Flyway-managed schema.

## Architecture

```mermaid
flowchart LR
    U[TPA agent / Carrier] --> F[React + TS portal<br/>MUI, Vite]
    F -->|REST + JWT| B[Spring Boot API<br/>rules engine, audit, PDF export]
    B --> DB[(MySQL<br/>Flyway migrations)]
    B -->|POST /extract| P[FastAPI extraction service]
    P --> O[OCR<br/>pdfplumber + Tesseract]
    P --> L[LLM on Hugging Face<br/>JSON structuring]
    P -. LLM down .-> R[Regex fallback]
```

Claim lifecycle:

```mermaid
sequenceDiagram
    participant Agent
    participant Portal
    participant API as Spring Boot API
    participant AI as Extraction service
    Agent->>Portal: Upload claim form + bill
    Portal->>API: POST /api/claims
    API->>AI: POST /extract
    AI-->>API: fields + confidence
    API-->>Portal: pre-filled claim
    Agent->>Portal: Review and confirm
    Portal->>API: POST /api/claims/{id}/confirm
    API->>API: Run 10 rules
    API-->>Portal: Approved / Rejected / Manual review
    Agent->>API: Submit to carrier
```

More detail: [architecture](docs/ARCHITECTURE.md) · [business rules](docs/BUSINESS_LOGIC.md) · [technical notes](docs/TECHNICAL_DOCUMENTATION.md)

## Tech stack

| Layer | Tech |
|---|---|
| Frontend | React 19, TypeScript, Vite, Material UI, React Router |
| Backend | Java 17, Spring Boot 3.2, Spring Security (JWT), JPA/Hibernate, Flyway, iText / PDFBox |
| AI service | Python, FastAPI, pdfplumber, pytesseract, Hugging Face Inference |
| Data | MySQL 8 |
| Delivery | Docker Compose, GitHub Actions |

## Project structure

```
Backend/          Spring Boot API (claims, rules, carrier, auth, PDF export)
frontend-tpa/     Unified TPA + carrier portal (React + TypeScript)
Python-Service/   OCR + LLM extraction service (FastAPI) and its tests
docs/             Architecture, business rules, technical notes
docker-compose.yml
```

## Run it

**Prerequisites:** Docker and Docker Compose. A free Hugging Face token is optional: without one, extraction falls back to regex.

```bash
git clone https://github.com/kiran-kumars953/claimops-showcase.git
cd claimops-showcase
cp .env.example .env      # then fill in your own values
docker compose up --build
```

| Service | URL |
|---|---|
| Portal | http://localhost:5173 |
| API + Swagger UI | http://localhost:8080/swagger-ui.html |
| Extraction service | http://localhost:5000 |

On first start the backend seeds **local demo users** (for example `admin` and `carrier`, see `DataInitializer.java`). They exist only for local development; change them before deploying anywhere.

### Run services individually

```bash
# Extraction service
cd Python-Service && pip install -r requirements.txt && uvicorn main:app --port 5000

# Backend (needs a local MySQL; reads DB_USER, DB_PASSWORD, JWT_SECRET from the environment)
cd Backend && mvn spring-boot:run

# Frontend
cd frontend-tpa && npm ci && npm run dev
```

## Tests and checks

```bash
cd Python-Service && pip install -r requirements.txt pytest ruff && ruff check . && pytest -q
cd frontend-tpa && npm ci && npm run lint && npm run build
cd Backend && mvn -B verify
```

The Python suite covers LLM JSON cleanup, date normalisation, the regex fallback, field merging, confidence scoring and the end-to-end extraction flow with OCR and the LLM mocked. CI runs all three on every push and pull request.

## Measured results

I ran the extraction service on 25 synthetic claims. Each claim had a typed claim-form PDF and a scanned-style bill image (rotated, noisy, blurred), and 5 of them had a different patient name planted on the bill. The LLM was switched off, so this is the worst case: OCR plus the regex fallback.

| Metric | Result |
|---|---|
| Fields extracted correctly | **199 / 200 (99.5%)** |
| Time per claim (2 documents) | **0.3 s median**, 0.4 s max |
| Planted name mismatches sent to manual review (RULE_005 logic) | **5 / 5** |
| Clean claims sent to manual review | 1 / 20 (an OCR misread of a surname; errs toward a human check) |

Before this fix it scored 75%: an invalid character range in the bill-number regex raised an error and dropped every bill field whenever the LLM was down. That is fixed, and there is a regression test for it.

Reproduce: `cd Python-Service/benchmarks && python generate_samples.py && python run_benchmark.py` (start the service with `HF_API_KEY=` first; needs `reportlab` and `httpx`).

## Roadmap

- [ ] Unit tests for the Java rule engine (storage layer covered)
- [x] Replace `any` types in the frontend API layer with typed DTOs
- [ ] Async extraction queue for large batches
- [ ] Carrier callback webhooks with signature verification

## License

[MIT](LICENSE) © Kiran Kumar S
