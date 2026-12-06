# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A measured RAG pipeline for financial questions over SEC filings, evaluated on FinanceBench at the answer level. Code comments, docs and commit messages are in Turkish (ASCII-only in code: no Turkish diacritics in `src/` comments/strings). Keep that convention.

Pipeline: question → document routing (company + year) → e5-base-v2 dense search (top 100) → bge-reranker-v2-m3 (depth 50) → first 1000 words of context → Gemini reader (prompt v3) → answer + citations. Data: PDF → page → 200-word chunks (page-bounded). Every system gets the same 1000-word context budget so comparisons stay fair.

## Commands

- Install: `pip install -r requirements.txt` (versions pinned deliberately; reproducibility)
- Reader/judge need `GEMINI_API_KEY` in the environment.
- Fetch data locally: `python src/veri_indir.py` (`--pdf yok` to skip PDFs). `data/ham/` and `data/islenmis/` are gitignored (FinanceBench is CC-BY-NC-4.0, must not be redistributed).
- Tests: no pytest. Each test file is a standalone script: `python tests/test_okuyucu.py`. Run all with `python tests/calistir_hepsi.py` (optional name filter, e.g. `... yargic`). Tests use fake clients; they never touch the API or need a key. Prerequisites: the `requirements.txt` packages and the data from `python src/veri_indir.py`. If either is missing, the runner reports `SKIP (ortam)` (detected from the exception type name on the last stderr line: `ModuleNotFoundError`, or `FileNotFoundError` for a `data/ham` path); assertion errors stay `FAIL`. Exit code is 1 only on FAIL; SKIP-only exits 0. In CI a SKIP does not count as success (the environment must be set up; expect 0 SKIPs).
- Scripts live in `src/` and are run as `python src/<name>.py`; they import siblings directly (no package), tests add `src/` to `sys.path`.

## Architecture

- `src/degerlendir.py`: the single retrieval-evaluation library (recall@k, MRR, word-budget recall, clustered bootstrap CIs). All methods (BM25, dense, hybrid, reranker, routing) must be measured through it. Also owns question loading, including the locked-test guard.
- Retrieval stages: `chunk.py` → `dense_baseline.py` / `bm25_baseline.py` / `hibrit.py` → `rerank.py`, `yonlendirme.py` (routing), `vektor_deposu.py` (Chroma), `baglam_hazirla.py` (builds reader requests per condition).
- Reader/judge: `okuyucu_gemini.py` (conditions `k0` closed-book, `k1_*` retrieved context, `k2` oracle page) and `yargic_gemini.py` (judge, calibrated against human scores). `cevap_metrik.py` scores answers in layers: deterministic rules first (numeric, yes/no, multi-number), judge model only for free text.
- Experiments: `deney6_*`, `deney7_*`, `deney8_olc.py`, `deney9_olc.py` etc. write results to `sonuclar/olcumler/*.json` (committed). `KARAR_GUNLUGU.md` is the source of truth for decisions, pre-registered criteria and results; numbers in README come from it.
- Locked test (51 questions / 11 companies, split by company from 99 dev): `kilitli_hazirla.py` → `kilitli_calistir.py` → `kilitli_olc.py`. It is a one-shot measurement.

## Rules that matter

- **Never use the locked test set** (`kilitli=True` in `degerlendir.yukle_sorular`) outside the final measurement; the guard exists on purpose and the measurement is already done.
- **API spend guard**: reader/judge scripts are dry-run by default; real calls need `--onayla`. Every call is cached (changing a request re-sends it), and a hard spend cap exists (total budget 350 TL). Do not bypass the cache or the cap, and do not run `--onayla` without the user's go-ahead.
- Pre-registration discipline: criteria are written in `KARAR_GUNLUGU.md` before results; negative results are reported, and revised decisions get a "revize edildi" note rather than being deleted.
- `CV_OZETI.md` is gitignored personal material; do not commit it.
