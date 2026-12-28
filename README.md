# Parsimony

[![Tests](https://github.com/avazqudratovv-k/Parsimony/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/avazqudratovv-k/Parsimony/actions/workflows/ci.yml)
[![Browser tests](https://github.com/avazqudratovv-k/Parsimony/actions/workflows/e2e.yml/badge.svg?branch=main)](https://github.com/avazqudratovv-k/Parsimony/actions/workflows/e2e.yml)

**AI expense tracker.** Type a line, say it, or photograph a receipt, and a language model turns it into one structured, editable entry. English, Korean and Uzbek. Installable PWA, light and dark themes, built for phones first.

**Live:** https://parsimony.duckdns.org (use "Try it as a guest": sample data, no sign-up, wiped after 7 days)

> **한국어 요약**  
> Parsimony는 텍스트 한 줄, 음성, 영수증 사진을 수정할 수 있는 지출 기록으로 바꿔 주는 AI 가계부입니다. 영어, 한국어, 우즈베크어를 지원하며 앱처럼 설치할 수 있는 PWA입니다.  
> 세 가지 입력을 모두 하나의 텍스트-JSON 파서로 처리하고, AI의 신뢰도가 낮은 항목은 따로 모아 바로 수정할 수 있게 했습니다.  
> 직접 라벨링한 테스트 100건에서 Gemini API는 85건, LoRA로 미세 조정한 Qwen2.5-1.5B는 73건을 모든 항목까지 정확히 맞혔고, 이 결과를 바탕으로 운영 모델은 Gemini를 선택했습니다.  
> 기술 스택: React 18, TypeScript, Vite, MUI, FastAPI, PostgreSQL 16, Google Gemini, Docker Compose, Nginx  
> 배포 주소: https://parsimony.duckdns.org

| English | Korean |
|---|---|
| ![Dashboard in English](docs/screenshots/dashboard-en.jpg) | ![Dashboard in Korean](docs/screenshots/dashboard-ko.jpg) |

<p>
  <img src="docs/screenshots/mobile-dashboard-ko.jpg" width="250" alt="Mobile dashboard in Korean">
  <img src="docs/screenshots/mobile-list-en.jpg" width="250" alt="Mobile entry list in English">
  <img src="docs/screenshots/mobile-month-receipt-ko.jpg" width="250" alt="Month-end receipt in Korean on mobile">
</p>

`어제 스타벅스 5500원 카드` becomes: merchant 스타벅스, ₩5,500, card, yesterday's date, category food & drink, with a logo.

## Highlights

- **One flow, three inputs.** Text, voice and receipt photo all end in the same text-to-JSON parser, which returns a schema-constrained answer (date, amount, currency, category, payment method, merchant, items, confidence).
- **Built for imperfect AI.** Low-confidence entries go to a "Needs a check" box, every entry has a one-tap "Fix this", voice is transcribed first and confirmed before saving, and a manual form works even when the AI fails or the daily limit is used up.
- **Cost and abuse controls.** Per-account and global daily AI-call caps, rate limits on auth, file size and type checks (magic bytes, not file names), photos and audio held in memory and never stored.
- **Multi-currency without guessing.** KRW / USD / EUR / UZS are totalled per currency, never converted. A month-end receipt (saveable as an image) closes each month.
- **Phone-quality UX.** Swipe to delete with an undo window, optimistic updates, reduced-motion support, installable PWA.
- **Evaluated, not assumed.** The parser is scored on a hand-labeled test set, and a fine-tuned small model was compared against the API (see below).

## Architecture

```
React 18 + Vite + TypeScript (TanStack Router/Query, MUI)
        |
     FastAPI  ->  routers (HTTP only) -> services (logic) -> models (SQLAlchemy 2) -> Postgres 16
        |
   AI adapters behind Protocols (ai/base.py) -> Gemini: text, receipt vision, voice transcription
```

Services never import a concrete AI class, so the model can be swapped (this is how the fine-tuned model was benchmarked). Deployed with Docker Compose and Nginx over HTTPS; Alembic migrations; CI runs lint, unit tests and Playwright end-to-end tests.

**Tests:** 152 backend tests (pytest), 121 frontend unit tests (Vitest), Playwright smoke tests in CI.

## Model evaluation: API vs fine-tuned small model (`ml/`)

Question: can a small open model replace the API for this task? I built a 100-case hand-labeled test set (34 English, 33 Korean, 33 Uzbek), froze the labels, and scored every model on it. A case counts only if **every field** is right.

| Model | Fully right (of 100) |
|---|---|
| Gemini API, the app's production prompt | **85** |
| Qwen2.5-1.5B, untuned | 0 |
| + LoRA, round 1 (template data) | 45 |
| + LoRA, round 2 (Gemini-worded, code-labeled data) | 67 |
| + LoRA, round 3 (date codes resolved in code, mixed-currency items) | **73** |

LoRA r=16 on all attention and MLP layers, 2 epochs, a free Colab T4, ~25 minutes per run. The jump from 45 to 67 came from diagnosing why round 1 failed (the model memorized my templates) and rebuilding the data so labels are decided in code and a model only writes the wording. Round 3 moved date arithmetic out of the model into plain code, a design choice rather than extra model skill.

**Decision:** production stays on Gemini, because it is better on this test (85 vs 73). The experiment gives a measured fallback and a repeatable evaluation harness.

Test set is 100 cases (a few points is noise) and the training data is mostly synthetic. Full table, per-field breakdown and caveats: [`ml/RESULTS.md`](ml/RESULTS.md).

## Run locally

```bash
cp .env.example .env        # add your own GEMINI_API_KEY
docker compose up --build
curl http://localhost:8000/api/health   # -> {"status":"ok"}
```

Tests: `docker compose exec backend pytest -q`. Never commit `.env`. Use made-up receipts only; this is a demo and should not receive real personal data.

## Repository

`backend/` FastAPI API · `frontend/` React app · `ml/` test set, data generators, training notebook, scorer, results · `docs/` design notes, decisions log, honest limitations, deploy guide · `deploy/` production setup
