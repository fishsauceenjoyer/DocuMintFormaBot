## Summary

<!-- One-liner: what does this PR do and why? -->

Closes: https://github.com/fishsauceenjoyer/ai-pipeline-board/issues/ISSUE_NUMBER

## What's Changed

<!-- Bullet list of the main changes. For prompt/docs changes, be explicit. -->

- [ ] Feature / fix implementation
- [ ] Tests added / updated (name the files)
- [ ] Documentation / rules updates (`README.md`, `docs/`, `.clinerules`)
- [ ] CI / infra changes (`.github/workflows/`, `.pre-commit-config.yaml`)

## Checklist

- [ ] `.venv\Scripts\python.exe -m pytest -q` passes (GREEN)
- [ ] `.venv\Scripts\python.exe -m black --check .` passes
- [ ] `.venv\Scripts\python.exe -m isort --check-only .` passes
- [ ] `.venv\Scripts\python.exe -m flake8 .` passes
- [ ] `.venv\Scripts\python.exe -m mypy --explicit-package-bases --exclude '^tests/' .` passes
- [ ] `.venv\Scripts\python.exe -m bandit -r handlers/ db/ utils/ data/ services/ fsm/ keyboards/ templates/ -f txt` reports no issues
- [ ] `.venv\Scripts\python.exe scripts/generate_project_map.py --check` passes (`.project-map/` is up to date)
- [ ] Docs updated (`README.md`, `docs/`) if structure or behavior changed

## Notes for Reviewers

<!-- Anything reviewers should know: intentional trade-offs, known limitations, follow-ups. -->
