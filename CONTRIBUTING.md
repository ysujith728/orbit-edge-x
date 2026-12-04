# Contributing to ORBIT-EDGE X

Thank you for contributing. This repository is developed as a team Edge Computing project.

## Before making changes

1. Read `README.md` and the relevant design notes in `docs/`.
2. Check existing GitHub Issues and Project board tasks.
3. Discuss significant architecture or dependency changes before implementation.
4. Never commit credentials, private data, raw video datasets, model weights, or local environment files.

## Branch naming

Use descriptive branches:

- `feat/<short-description>` — new functionality
- `fix/<short-description>` — bug fixes
- `docs/<short-description>` — documentation
- `research/<short-description>` — experiments and evaluation
- `refactor/<short-description>` — code restructuring
- `test/<short-description>` — tests

Examples: `feat/worker-heartbeats`, `research/predictive-scheduler`.

## Commit messages

Use Conventional Commit-style messages:

- `feat(worker): add resource telemetry`
- `fix(sync): handle duplicate event records`
- `docs(readme): clarify local cluster setup`
- `test(scheduler): cover node selection cases`

## Pull requests

1. Create a feature branch from the latest `main`.
2. Make focused changes and add or update tests.
3. Run the relevant checks locally.
4. Open a pull request into `main`.
5. Explain the problem, solution, test evidence, and any impact on other nodes.
6. Request at least one teammate review.
7. Resolve review conversations before merging.

## Engineering rules

- Keep Head Node control-plane code separate from Worker Node execution code.
- Workers must be able to continue safe local processing when the Head is unreachable.
- Do not assume a GPU is present; provide CPU-compatible paths where practical.
- Record timestamps and node IDs for distributed events.
- Make message handlers idempotent where retries are possible.
- Use timeouts and bounded retries for inter-node communication.
- Do not silently discard buffered tracking events.
- Add tests for network interruption, node restart, duplicate messages, and task recovery when changing those areas.
- Document new configuration variables in `.env.example` and `docs/`.

## Dataset and model handling

Do not commit large datasets or pretrained model files unless the team has confirmed the licence and repository storage approach. Add download instructions, dataset citations, checksums where useful, and expected directory layout instead.

## Pull request quality checklist

- [ ] The change has a clear purpose and limited scope.
- [ ] Tests were added or updated.
- [ ] Relevant tests and lint checks pass.
- [ ] Documentation and configuration examples are updated.
- [ ] No secrets, credentials, private videos, or large generated files are included.
- [ ] Network and failure behaviour has been considered where relevant.
- [ ] Screenshots or experiment results are attached when they help review.
