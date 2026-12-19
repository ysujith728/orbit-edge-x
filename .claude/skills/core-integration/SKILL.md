---
name: core-integration
description: Integrate ORBIT-EDGE X cores once their component acceptance checks pass and verify failure behavior across interfaces.
---

Read the assigned INT specification and its prerequisite core cases. Check envelope version, IDs, time units, delivery/retry behavior and ownership semantics before wiring modules. Run against fixtures first, then real endpoints; label each test mode. Verify a normal exchange and loss, duplicate or timeout behavior applicable to the interface. Record end-to-end evidence with both component commits and configuration. Keep component-specific changes in their owner PRs.
