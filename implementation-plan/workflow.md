# Team workflow and onboarding

**New here?** Read the [project guide](../docs/GUIDE.md), run the [demo](../README.md#try-it-on-one-computer), then open your next specification from the [task board](task-board.md).

**Until Review 1,** send problems to Sujith as an issue, with the full error message. From 8 January, everyone works on branches in their own area as described below.

1. Clone main, run tests and demo. Fetch documentation, read your core PRD and shared contracts.
2. Create a feature branch for your core. Agree the fixture and expected output with reviewer before implementation. Use local mock input and an injected peer adapter to keep branches independent.
3. Work in core-owned paths, avoid unrelated churn. Use coherent commits. Open a PR against main with acceptance checks, reproduction command and exact evidence.
4. Review component tests and contract compatibility. Merge when acceptance is met, then let the integration lead create a separate integration branch from main.
5. Update the documentation branch through documentation PRs, marking reviewed evidence and code commit references. Keep branch history and avoid force pushes.
6. Meet for 15 minutes every working day. Handle blockers and shared interfaces first. Check agreed deadlines on Dec 24, Dec 27, Jan 2 and Jan 4.

## Accountability

Each member owns the implementation, literature notes, relevant design, experimentation and documentation for their assigned area. Each person reviews at least one peer's PR. Integration lead identifies component regressions and asks owners for fixes. Evidence should record who ran the test, who verified it and the raw evidence location. Follow college submission rules and identify individual contributions honestly.

## Review allocation

Sujith introduces problem and architecture (sections 1,4,7). Bhavith presents related camera research and local detection/tracking demo (2,8). Vignesh explains services/metrics and resource analysis (3,6). Harshith explains deployment, LF Edge choice, network demo and failure scenarios (5,9). Everyone should understand all sections and answer follow-up questions.
