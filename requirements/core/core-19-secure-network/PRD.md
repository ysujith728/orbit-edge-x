# CORE-19 — Encrypted connections and one key per laptop

Owner **Sujith** · reviewer Harshith · due 2027-01-16 · SORs SOR-24, NFR-07

**After Review 1** · [Milestone M04](https://github.com/ysujith728/orbit-edge-x/milestone/4) · [Issue #60](https://github.com/ysujith728/orbit-edge-x/issues/60) · Planned

## The problem

Records travel as readable text on the local network, and every laptop shares one join token. Anyone on the same Wi-Fi could read them, and one leaked token exposes the whole group.

## Example

A visitor on the same Wi-Fi records the traffic and sees only encrypted data. Laptop C is lost, so the organiser removes its key. A and B continue without any change.

## What already exists

- Join and node tokens.
- Limits on what each laptop may report.
- Dashboard routes that answer only on the Head computer.

## What to build

- HTTPS between workers and the Head, using a certificate made by our own setup command.
- A setup file for each laptop with its address, key and certificate, so nobody types long secrets.
- Remove and replace commands for one laptop.
- The same protection for searches from the Head to each laptop.

**Not included:** Internet access, user accounts and encrypting the phone app's own video.

## Done when

| Case | Situation | Expected result |
|---|---|---|
| C19-T01 | Capture traffic between two laptops | No record text is readable |
| C19-T02 | Wrong or expired certificate | Refused with a clear message |
| C19-T03 | Remove one laptop | It is refused within 6 s and the others are unaffected |
| C19-T04 | A setup file is used on a second laptop at the same time | Refused, and shown on the dashboard |
| C19-T05 | Compare HTTP and HTTPS | Added delay reported for 1,000 records |

Targets are starting goals. Report the measured value even when it misses the target.

## Plan

| Dates | Work |
|---|---|
| 8 to 10 January | Certificates and setup files |
| 11 to 13 January | Worker, Head and search connections |
| 14 to 16 January | Traffic capture, removal and delay tests |

## Risks

| Risk | What we do |
|---|---|
| Certificate errors on the demo day | `live check` tests the certificate, and the plain mode stays available for a private hotspot |
| Phone apps often support only HTTP | Say so clearly: phone video stays on the private network |

## Working rules

Build it alone first with test data, then connect it. Add tests for the normal case and for each failure listed. Label results as real or generated. Ask before changing a shared message in the [contracts](../../../architecture/contracts.md).

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
