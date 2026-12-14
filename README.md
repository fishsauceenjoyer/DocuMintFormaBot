# DocuMintFormaBot 🗺

> ⚠️ **R&D Sandbox / QA Automation Showcase (PoC)** — This repository is a
> research-and-development sandbox and QA automation showcase. It is a proof of
> concept, not a production service. Do not use for processing real personal
> data or in production environments.

**Telegram bot for poster printing services** — a complete order-processing FSM
(Finite State Machine) with multi-language support, inline keyboards, cart
management, delivery/payment options, and a manager/admin panel.

> ⚖️ **Legal notice:** this project does **not** collect, store or process
> personal data (ID numbers, dates of birth, residential addresses,
> demo_document, demo_service data, etc.). All data used in code, configuration
> and tests is **demonstration-only** and generated for local development
> purposes.

---

## Purpose of This Repository

DocuMintFormaBot is an R&D sandbox for managing **AI-driven code generation**
(using Cline / VS Code agents) while fighting the **pesticide paradox** — the
phenomenon where tests pass but fail to catch regressions because they never
evolve.

Key principles:

- **Prompt-as-Code** — AI interaction prompts are version-controlled alongside
  the code they govern; see `docs/ai/` for the prompt templates and agent
  orchestration rules.
- **Custom AST-mutator** (`scripts/run_mutations.py`) — generates mutated
  variants of the source code to validate that the test suite actually detects
  regressions, directly addressing the pesticide paradox.
- **Self-Healing CI** — quality gates (`black`, `flake8`, `mypy`, `bandit`,
  `pytest`) run on every push and PR; failures block merge until fixed.
- **Single monorepo** — application code, tests, migrations, configs, and
  quality tooling live together to avoid fragile cross-repository coupling.

---

## Quality Gates & Architecture

| Area | Technology | Details |
|------|-----------|---------|
| Language | Python 3.12+ | Managed with `uv` (see `pyproject.toml`, `uv.lock`) |
| Database | async SQLAlchemy 2.0 + Alembic | Models in `db/models.py`, migrations in `migrations/`, config in `alembic.ini` |
| FSM | Hybrid `RedisStorage` + `MemoryStorage` fallback | Production uses Redis; local/dev falls back to in-memory storage |
| Formatting | `black`, `isort` | line-length 88, `profile = black` |
| Linting | `flake8` | max-line-length 88, ignores in `.flake8` |
| Type checking | `mypy` | `--explicit-package-bases --exclude '^tests/' .` |
| Security audit | `bandit` | `bandit -r . -f txt` |
| Tests | 440+ tests | `pytest`, `pytest-asyncio`, `pytest-cov`; offline mocks by default |
| PD audit | `docs/PD_AUDIT.md` | Personal-data audit per 152-ФЗ "О персональных данных" |
| Repository map | `.project-map/`, `scripts/generate_project_map.py` | Auto-generated tree, symbols, and JSON map; regenerated on each commit |
| Allure reports | `allure-pytest` | Test reports generated after each CI run |

---

## Repository Structure

```
DocuMintFormaBot/
├── .clinerules                 # Cline agent operating rules
├── .flake8                     # Flake8 lint configuration
├── .github/
│   ├── workflows/
│   │   ├── ci.yml              # CI pipeline: quality gates + tests
│   │   └── pr_management.yml
│   └── PULL_REQUEST_TEMPLATE.md
├── .mypy.ini                   # mypy type-checking configuration
├── .pre-commit-config.yaml     # Pre-commit hooks (format, lint, project map)
├── alembic.ini                 # Alembic database migration configuration
├── conftest.py                 # Pytest root fixtures
├── config_runtime.py           # Runtime configuration from environment variables
├── data/
│   ├── __init__.py
│   ├── business_config.py      # Active business config (YAML-backed)
│   └── business_config_demo.py # Reference demo poster config (not imported)
├── db/
│   ├── __init__.py
│   ├── crud.py                 # Async CRUD layer and init_db
│   └── models.py               # SQLAlchemy models (User, DocumentType, Order, OrderItem)
├── docs/
│   ├── ai/                     # AI orchestration: PROJECT_FACTS, workflow rules
│   ├── PD_AUDIT.md             # Personal-data audit (152-ФЗ)
│   ├── README.md
│   ├── DB_SCHEMA.md
│   ├── DB_TESTING.md
│   └── ...
├── fsm/
│   └── states.py               # aiogram FSM state groups (OrderState, AdminState)
├── handlers/
│   ├── admin.py                # Manager/admin commands
│   ├── fast_order.py           # Fast order free-form flow
│   ├── order.py                # Main order FSM flow
│   └── start.py                # /start, main menu
├── keyboards/
│   └── buttons.py              # Inline keyboard builders
├── locales/
│   ├── en.json
│   ├── ru.json
│   └── uk.json
├── migrations/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/               # Alembic migration versions
├── scripts/
│   ├── generate_project_map.py # Repository map generator (--check mode)
│   ├── run_mutations.py        # Custom AST-mutator for pesticide-paradox testing
│   ├── check_db.py
│   └── pd_audit_search.py
├── services/
│   ├── order_builder.py
│   ├── order_manager.py
│   └── pricing.py
├── templates/
│   ├── documents.py
│   └── fields.py
├── tests/                      # 440+ pytest tests (mocks by default)
├── utils/
│   ├── auth.py
│   ├── i18n.py
│   ├── middleware.py
│   ├── polling_retry.py
│   ├── router.py
│   ├── sanitizer.py
│   └── validation.py
├── .env.example                # Environment variable template
├── Dockerfile                  # Multi-stage build
├── docker-compose.yml          # Bot + optional Redis
├── Makefile
├── main.py                     # Application entry point
├── pyproject.toml              # Project metadata, dependencies, tool config
├── README.md
└── uv.lock                     # Locked dependency tree
```

> Note: the `prompts/` directory does **not** exist in this repository — prompt
> templates live under `docs/ai/` instead.

---

## Quick Start (Local Verification)

These commands mirror `.github/workflows/ci.yml` and
`.pre-commit-config.yaml` exactly. Run them from the repository root.

### 1. Clone & setup environment

```powershell
# Clone the repository
git clone https://github.com/fishsauceenjoyer/DocuMintFormaBot.git
cd DocuMintFormaBot

# Create virtual environment and install dependencies (Python 3.12)
.venv\Scripts\python.exe -m uv sync --python 3.12
```

### 2. Configure `.env`

```powershell
cp .env.example .env
```

Edit `.env` — set at minimum `BOT_TOKEN` and `ADMIN_USERNAME`.

### 3. Run quality gates (CI-equivalent)

```powershell
# Format check
.venv\Scripts\python.exe -m black --check .

# Lint
.venv\Scripts\python.exe -m flake8 .

# Type checking
.venv\Scripts\python.exe -m mypy --explicit-package-bases --exclude '^tests/' .

# Security audit
.venv\Scripts\python.exe -m bandit -r . -f txt

# Project map check
.venv\Scripts\python.exe scripts/generate_project_map.py --check

# Mutation testing (pesticide paradox)
.venv\Scripts\python.exe scripts/run_mutations.py

# Tests (no real API)
.venv\Scripts\python.exe -m pytest
```

### 4. Run the bot

```powershell
.venv\Scripts\python.exe main.py
```

Or with Docker:

```powershell
docker compose up --build -d
docker compose logs -f
docker compose down
```

## AI Orchestration & Git Flow Rules

### Agent operating rules

All AI agents (Cline, VS Code Copilot, etc.) must follow the rules defined in
[`.clinerules`](.clinerules) and [`docs/ai/`](docs/ai/). These documents define
how agents should plan, implement, test, and commit changes to this repository.

### Git workflow

- Work in **isolated feature branches** (e.g. `docs/update-readme-*`, `feat/*`,
  `fix/*`) created from `main`.
- Never commit directly to `main`.
- Open a **Pull Request** from the feature branch into `main`.
- PRs are merged using **Squash and Merge** to keep `main` history linear and
  clean.
- Reference the related issue in the PR description (e.g.
  `https://github.com/fishsauceenjoyer/ai-pipeline-board/issues/22`).

### Sterility requirements

No commits may contain:

- Local machine paths (e.g. `C:\...`)
- Secrets, tokens, or API keys
- Personal data subject to 152-ФЗ "О персональных данных"
- References to deleted or non-existent directories (e.g. `prompts/`)

---

## License

MIT

