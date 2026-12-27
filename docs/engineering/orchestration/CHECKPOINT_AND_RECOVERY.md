# Checkpoint and Recovery

Checkpoint records preserve:

- completed execution IDs;
- pending execution IDs;
- failed execution IDs;
- retry history;
- partial outputs;
- provenance.

Recovery preserves successful records and does not repeat them. Live retry requires future authorization; offline recovery remains BLOCKED.
