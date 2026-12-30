# CORE-15 — Ask the cameras

Owner **Sujith** · suggested reviewer Vignesh · due 2027-01-04 · SORs SOR-20

**Review 1** · [Milestone M03](https://github.com/ysujith728/orbit-edge-x/milestone/3) · [Issue #44](https://github.com/ysujith728/orbit-edge-x/issues/44) · Merged. Real colour check pending

## Outcome

An operator asks a short question. Every laptop searches its own records and only text answers return.

**Example.** `red backpack last 10 minutes` is sent to three laptops. One finds a match, one has none and one is offline. The dashboard shows the match and says the result is incomplete.

- Input: A short question, and `TrackEvent` records with a colour name.
- Output: `Sighting` list, laptops that answered, laptops that did not, and words that were not used.
- Used by: CORE-09 question box, INT-01.

[Design](DESIGN.md) · [Logic](LOGIC.md) · [Test cases](TEST-CASES.md) · [Build notes](BUILD-NOTES.md)
