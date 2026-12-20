# Architecture

```mermaid
graph TD
  Seed[YAML seed: safety goals, requirements, FMEA] --> Neo[(Neo4j)]
  Sim[BMS simulation + pytest with requirement markers] -->|JUnit XML| Neo
  NASA[NASA battery cycles] --> ML[Features, fault injection, Isolation Forest]
  ML --> Match[Rule matching to failure modes]
  Match --> Neo
  Seed --> Docs[Rendered markdown docs]
  Docs --> Vec[Vector index]
  Neo --> T2C[text2cypher]
  Neo --> Look[lookup_anomaly]
  Vec --> Search[search_docs]
  T2C --> Agent[LangGraph agent]
  Look --> Agent
  Search --> Agent
  Agent --> Out[Answer + trace]
```

## Data flow

1. `data/seed/*.yaml` holds the synthetic safety goals, hazards, components, requirements, failure modes and detection measures. `bdt.models` validates them, including cross references and the RPN and Action Priority values.
2. `bdt.graph.ingest_seed` writes them to Neo4j with `MERGE`, so running it twice gives the same graph.
3. `bdt.docs.render_docs` writes one markdown file per safety goal and one FMEA file per component into `data/docs/`. These files feed the vector baseline.
4. `tests/bms/` tests the code in `src/bdt/bms_sim/`. Each test carries `@pytest.mark.req("REQ-xxx")`. A plugin in `tests/bms/conftest.py` writes the marker map. `bdt.graph.ingest_tests` reads the JUnit XML and the map and creates `TestCase`, `TestRun`, `VERIFIED_BY` and `TESTS` edges. The newest run of each test has `latest = true`.
5. `bdt.anomaly.pipeline` loads NASA discharge cycles, computes features, injects labeled faults, detects anomalies with an Isolation Forest and matches them to failure modes with rules. `bdt.graph.ingest_anomalies` writes `Anomaly`, `BatteryPack`, `MATCHES` and `MaintenanceAction`.
6. `bdt.llm` holds the provider interface, text-to-Cypher, vector RAG and the agent.

## Anomaly pipeline

- Features per discharge cycle: capacity from integrated current, maximum temperature, temperature rise rate, voltage at fixed times, duration, mean current.
- Each feature is turned into a robust z-score against the median of the previous 5 cycles of the same pack. This removes slow aging, so only sudden changes remain.
- Isolation Forest is trained per pack on the first 40 cycles. Injection starts after that.
- Matching uses a signature table (`match.py`) over the z-scores. Each failure mode has conditions such as "temperature strongly negative and voltage normal". Confidence is the weighted membership of the conditions.

## Agent

`bdt.llm.agent.Agent` is a LangGraph state graph with three nodes: plan, act, answer. The plan node asks the LLM for a JSON object naming a tool, the act node runs it, and the loop ends after 3 steps or when the LLM says it is done. Tools:

- `query_graph`: text-to-Cypher. The prompt has the schema from `docs/schema.md` and 10 examples from `queries.py`. Queries are checked for write keywords, validated with `EXPLAIN`, retried once with the error, and run in a read transaction.
- `lookup_anomaly`: finds anomalies by id or by pack and quantity and follows them to failure modes, safety goals, requirements and test status.
- `search_docs`: top 3 chunks from the vector index (MiniLM through fastembed, in memory).

Every answer carries a trace: tools called, Cypher run and node ids seen.

## Providers

`LLM_PROVIDER` is one of `anthropic`, `openai`, `ollama`, `fake`. Without a key the default is `fake`. `FakeLLM` is deterministic: it returns the Cypher of the closest reference query and routes with keyword rules. It exists for tests and for checking the pipeline.
