# Documentation Index — DocuMintFormaBot

This directory contains architectural notes, database guides, security audits, and workflow conventions for the **DocuMintFormaBot** QA & DevOps sandbox.

---

## Available Guides & Reports

| Document | Description |
| :--- | :--- |
| [`AI_GIT_WORKFLOW.md`](./AI_GIT_WORKFLOW.md) | Branching strategy, atomic commit conventions, and Squash-and-Merge rules for AI agents. |
| [`BUSINESS_CONFIG_GUIDE.md`](./BUSINESS_CONFIG_GUIDE.md) | Structure of `data/business_config.py`, pricing rules, and validation patterns. |
| [`DB_SCHEMA.md`](./DB_SCHEMA.md) | Async SQLAlchemy models and database schema overview. |
| [`DB_TESTING.md`](./DB_TESTING.md) | Database isolation patterns and Alembic migration testing setup. |
| [`PD_AUDIT.md`](./PD_AUDIT.md) | Personal data (PD) audit report and data minimization checks. |
| [`TEST_COVERAGE_PLAN.md`](./TEST_COVERAGE_PLAN.md) | Test suite design, negative path assertions, and coverage priorities. |
| [`TECHNICAL_DEBT_REPORT.md`](./TECHNICAL_DEBT_REPORT.md) | Audit of service layer debt and refactoring candidates. |

---

## Quality Pipeline Overview

Every Pull Request into `main` must pass automated Quality Gates defined in `.github/workflows/ci.yml` and `.pre-commit-config.yaml`:

1. **Static Analysis & Formatting:** `black --check`, `isort --check-only`, `flake8`, and `mypy --explicit-package-bases --exclude '^tests/'`.
2. **SAST Security Audit:** `bandit` scan across application packages (`handlers/`, `db/`, `utils/`, `data/`, `services/`, `fsm/`, `keyboards/`, `templates/`).
3. **Repository Map Verification:** `scripts/generate_project_map.py --check` ensures `.project-map/` stays synchronized with the codebase.
4. **Automated Tests & Reporting:** `pytest` suite (440+ unit and integration tests) with Allure reporting deployed to GitHub Pages.
5. **Mutation Testing:** Custom AST mutator (`scripts/run_mutations.py`) verifies test resilience against business rule mutations.
