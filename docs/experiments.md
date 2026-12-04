# Experiment Plan

## Baselines

- Centralized video processing on one machine.
- Independent local tracking on each worker.
- Head/Worker cluster with static or round-robin scheduling.
- Resource-aware scheduling without prediction or adaptive inference.
- ORBIT-EDGE X proposed configuration.

## Network conditions

Start with a controlled test matrix: normal connectivity, added latency, bandwidth restriction, packet loss, short disconnection, and longer disconnection. Record the exact configuration for every run.

## Metrics

- Tracking: HOTA, IDF1, identity switches.
- Inference: FPS and inference latency.
- Scheduling: queue delay, task completion time, makespan, deadline misses.
- Resources: CPU, RAM, GPU where available, load imbalance.
- Network: bandwidth, latency, packet loss, bytes transferred.
- Reliability: worker recovery time, leader-election time, recovered tasks.
- Synchronization: backlog size and reconciliation time.

## Reproducibility

For every experiment, record the commit hash, node hardware/software profiles, dataset name and licence, model version, configuration, network impairment settings, random seed where applicable, and raw result location.

Do not put large video datasets or model weights in Git. Keep download instructions and dataset metadata in the repository.
