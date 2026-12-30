# CORE-15 — Processing logic

1. Each laptop stores one row per track: label, colour, first and last time seen.
2. Old rows are removed after 24 hours or above 10,000 rows.
3. The question is read with fixed rules for object, colour and time. Unused words are reported.
4. The Head sends the same query to all laptops at once.
5. Answers are merged, newest first. A laptop that fails, or answers for another laptop, is listed as unavailable.
