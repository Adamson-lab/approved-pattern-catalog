# Executive brief: why a pattern catalog

**Problem.** In a large bank or agency, every team building its own infrastructure means thousands of unreviewed configurations. Reviews do not scale, so organizations either slow delivery (long queues) or accept risk (findings in the next audit).

**Decision requested.** Fund a platform team to publish 10 to 20 approved patterns and make them the only supported path to production, enforced by cloud-native backstops.

| Metric | Typical before | Target at 12 months |
|---|---|---|
| Time to compliant infrastructure | 3-6 weeks | under 1 hour |
| Share of resources built from approved patterns | under 20% | over 90% for covered services |
| Audit findings on covered services (S3, DB, network) | recurring | near zero |
| Evidence collection per audit | weeks of screenshots | one ledger export |

**Risks and honest limits.**
* A catalog covers only what you publish. Start with the top 5 resource types by incident and finding volume.
* Patterns become stale. Each has a named owner and a lifecycle; unowned patterns cannot reach GA (enforced by `engine.cli lint`).
* The SCP/Policy backstop must roll out in audit mode first or you will break legitimate teams.
* The sample ledger is file-based. Production needs immutable storage (see architecture doc).

**What the board should ask for quarterly:** adoption %, median provisioning time, denial reasons (tells you which patterns are missing), exceptions granted and their age.
