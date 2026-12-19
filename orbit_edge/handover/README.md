# CORE-05 — Camera handover

This standalone core consumes topology and track-event fixtures and emits optional typed HandoverHint messages. It requires no detector, tracker, registry or scheduler implementation.

```sh
python -m pytest -q tests/handover
python -m orbit_edge.handover
```

The caller describes directed edges with normalized exit zones, direction (right/left/up/down with y increasing downward), measured or provisional transit time range in milliseconds, reference normalized image speed and historical transition count. Inputs use the TrackEvent contract with normalized xyxy boxes; an adapter converts pixel coordinates using frame dimensions. Node/camera/track IDs scope state independently.

A hint is considered when an object moves from outside into an exit zone in the configured direction. The predictor estimates transit from observed motion speed against a reference speed, clamps to the configured time range, and ranks direction-compatible, unexpired edges by directional alignment, time plausibility and smoothed transition history (0.55/0.25/0.20 initially). An expired alternative cannot suppress one still within its validity window. Confidence combines the leading score with its share of all admissible candidate scores; a minimum score and separation threshold allow abstention when routes are ambiguous. This is a heuristic score requiring calibration with actual camera journeys.

Example topology A→B right exit and A→C bottom exit; a track moving from (0.65,0.45) to (0.85,0.45) over 1 s enters A's right exit. The predicted target is B. Hints include source identity, UUID, confidence, estimated arrival and expiry. Duplicate, stale and future-skewed events do not produce new hints. Track/event caches and active hints are bounded; expired hints are pruned when consuming or querying events. The adapter serializes access in the later integration core.

The demo runs five labeled synthetic journeys including one unmapped route. It reports correct predictions, abstentions, top-1 accuracy including abstention and coverage. It is an algorithm fixture; actual camera handovers and scheduling benefit will be measured in INT-03 and INT-04.
