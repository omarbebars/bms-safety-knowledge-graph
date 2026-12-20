# Design decisions

## Keep the evidence behind each coverage result

One requirement can have several tests. REQ-022 has two passing examples and one failing example. Counting a single pass as complete coverage hides the missed temperature drop. The graph therefore records each test run separately and marks the latest run for each test.

The [reference queries](../src/bdt/graph/queries.py) distinguish requirements without any passing test from requirements with incomplete verification. Both reports consider ASIL B through D requirements assigned to simulation testing. Hardware tests and engineering analyses need separate evidence.

## Separate unusual readings from suspected causes

Isolation Forest flags unusual cycles for each cell. It uses deviations from a recent baseline to reduce the influence of gradual aging. A separate set of rules ranks candidate failure modes using the direction and magnitude of those changes. Each match records a rank and a score so a reviewer can inspect competing explanations.

The rules often confuse a temperature spike caused by a simulated internal short with a cooling fault. A high score alone cannot confirm the cause. The [saved evaluation](../eval/results/anomaly_matching.json) includes a breakdown by fault type.

## Keep the second injection run separate

The detector was selected using injections with seed 7. A second run uses seed 2024 on the same underlying NASA cells with the detector settings and rules fixed. Only the development run is imported into Neo4j. The second run tests sensitivity to different injections. It leaves performance on new cells unmeasured.

## Let users inspect retrieved evidence

The assistant can query graph relationships, retrieve document text or follow an anomaly to its candidate causes. The interface shows the tools, Cypher and record IDs so a reader can check an answer against its sources. Retrieval alone does not guarantee that every sentence is supported.

The default simulated provider makes local experiments possible without an API key. Use a real provider for language model comparisons and record which model and embedding method were used.
