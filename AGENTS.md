# Repository instructions

Use the core ID from the documentation branch for every implementation task. Inspect its PRD, DESIGN, LOGIC and TEST-CASES before editing. When the documentation branch is available locally, use `git show documentation:requirements/README.md` without changing the active branch.

Keep modules independently testable with fixture inputs. Treat shared envelope version and IDs as contracts. Preserve local processing when transport is unavailable, bound buffers, distinguish unavailable values from zero, and reject stale ownership commands once epoch management is implemented.

Run relevant tests and the starter demo before returning work. State exactly what is implemented, what is simulated, and which evidence remains pending. Never commit secrets, model binaries, private footage or fabricated performance results.

Repository-specific playbooks live in `.claude/skills/` and can be used by any coding assistant or teammate. Load the relevant SKILL.md when implementing a core, integrating cores or preparing experimental evidence.
