# Repository Workflow

## Branches

- `main`: stable integrated version.
- `feat/<name>`: new features.
- `fix/<name>`: bug fixes.
- `research/<name>`: experiments and algorithm work.
- `docs/<name>`: documentation.

## Pull requests

All changes to `main` should go through pull requests. Require one teammate review, resolve review conversations, and keep CI checks passing once the checks are configured.

## Releases

Use tags such as `v0.1.0`, `v0.2.0` and `v1.0.0` for milestones. Do not call an experimental build production-ready.

## Data policy

Do not commit `.env`, passwords, API keys, private videos, raw datasets or large model files. Use `.env.example` and dataset download instructions.
