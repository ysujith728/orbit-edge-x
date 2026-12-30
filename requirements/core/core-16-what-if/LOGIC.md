# CORE-16 — Processing logic

1. Remove the chosen laptop from a copy of the current state.
2. Mark built-in cameras and files as lost, because no other laptop can open them.
3. Ask the CORE-07 scheduler to place each remaining camera.
4. Count each placed camera as extra load before placing the next one.
5. Return a result marked `simulated`. Nothing live changes.
