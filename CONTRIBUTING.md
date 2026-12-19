# Contributing

## Branches and core ownership

- `main` is the shared runnable baseline. Start implementation from its latest commit.
- `documentation` holds the project specification and team plan. Use `docs/core-XX-topic` branches from it for changes to those records.
- `feature/core-XX-topic` implements one core. `integration/int-XX-topic` joins completed modules.
- Each core has one accountable owner and a peer reviewer. Pairing and support are welcome. Keep changes inside the core's owned module unless a shared contract change is reviewed.
- Reference the relevant core ID, SOR IDs and acceptance cases in the PR body. Commit by coherent change using examples such as `feat(cluster): validate node registration` and `test(scheduler): cover stale telemetry`.

## Local checks

```sh
python -m unittest discover -s tests -v
python -m orbit_edge demo
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Add tests for new or changed behavior. Use fixtures for independent development. Shared schema changes require backward-compatible additions or a version bump agreed by all affected core owners. If your module needs a peer interface still being implemented, use its fixture and document the substitution.

## Review and finish

A PR is ready when its acceptance checks pass, its outputs and limitations are documented, credentials and raw private footage are absent, and a reviewer can reproduce its evidence. Integration must prove both the normal path and an applicable failure path. Record actual measurements with configuration, date and raw evidence location. Open academic questions remain in the documentation branch.

Daily check-in: completed work, next action, blockers, interface changes and evidence. Discuss blocking contract changes early in the team channel.
