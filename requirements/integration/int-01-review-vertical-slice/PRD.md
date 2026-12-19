# INT-01 — Two laptops, actual source/fixture, worker metadata and telemetry via real transport

Owner **Sujith** · reviewer Harshith · due 2027-01-04 · SORs SOR-01,02,04,09,17

Prerequisites: C01 + C02 + C03 + C04. Start fixtures immediately, connect actual modules after component acceptance. Connect registry, event adapter and capture pipeline; verify enrollment, heartbeat and Head receipt on two authorized LAN devices. Keep starter as fallback if component unready.

Acceptance: Start Head and worker, send 20 events, inspect identities and telemetry; reject wrong token; capture timing, exact topology and actual camera vs fixture mode.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
