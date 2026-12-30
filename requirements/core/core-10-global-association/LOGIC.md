# CORE-10 — Processing logic

1. Build the description from the five sharpest pictures of a track. Ignore boxes cut off by the picture edge.
2. For a new track at a camera, list only the arrivals that could reach it in time.
3. Score every pair and assign them together, so that one track matches at most one arrival.
4. Accept a match only if the score is high enough and clearly better than the second choice.
5. If two choices are close, return "not sure" and keep every wait open.
6. Send the decision to CORE-14, which completes only the matched arrival.
