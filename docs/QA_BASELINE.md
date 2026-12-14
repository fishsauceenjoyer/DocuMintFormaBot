# QA Baseline Snapshot

**Date:** 2026-12-14  
**Base commit:** `f1fe031`  
**Branch:** `chore/qa-baseline-snapshot`

## 🧪 Test Metrics

| Metric | Value |
|--------|-------|
| **Passed** | 446 |
| **Failed** | 0 |
| **Skipped** | 4 |
| **XFail** | 0 |
| **Warnings** | 7 |

## 🛠 Code Quality Checks

| Tool | Result |
|------|--------|
| **black --check** | ✅ All 73 files unchanged (already formatted) |
| **flake8** | ✅ No issues found |
| **mypy** | ✅ No issues found in 42 source files |
| **bandit -r handlers/ db/ utils/ data/ services/** | ✅ No issues identified (3588 lines scanned) |

## 🧬 Mutation Testing

| Result | Details |
|--------|---------|
| **Status** | ⚠️ Script encountered errors (mutation anchors not found) |
| **Error** | `RuntimeError: Mutation anchor not found: DELIVERY_PRICE_PLN: int = 20` |
| **Note** | Mutation script requires codebase stabilization before full run |

## ⚠️ Known Warnings (7 total)

*(Collected from `uv run pytest -v` output)*

1. `UserWarning: Field name "bot" in "MockCallback" shadows an attribute in parent "CallbackQuery"` - tests/test_e2e_order_flow.py
2. `RuntimeWarning: coroutine 'AsyncMockMixin._execute_mock_call' was never awaited` - handlers/order.py:959
3. `tracemalloc` related warnings (details in test output)
4. [Additional warnings from test coverage report]

## 📦 Coverage Summary

- **Total coverage:** 74% (450 of 1740 statements missed)
- **HTML report:** `htmlcov/`

## 🔗 Related Issues

- **Creates baseline for:** #23
- **Blocks/precedes:** #8, #10, #14
- **Related to:** #16

## 📝 Definition of Done Checklist

- [x] Switched to `main` branch
- [x] Pulled latest changes from `origin/main`
- [x] Recorded commit hash: `f1fe031`
- [x] Created isolated branch: `chore/qa-baseline-snapshot`
- [x] Ran full test suite: 446 passed, 4 skipped, 7 warnings
- [x] Verified code formatting (black)
- [x] Verified linting (flake8)
- [x] Verified type checking (mypy)
- [x] Ran security audit (bandit) - no issues
- [x] Created QA baseline report in `docs/QA_BASELINE.md`
- [x] Committed changes to `chore/qa-baseline-snapshot` branch
- [ ] Push branch and create Pull Request
- [ ] After merge: annotate tag `v0.1.0-qa-baseline`