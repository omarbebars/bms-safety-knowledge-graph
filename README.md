# Battery safety knowledge graph

**Can a battery safety check pass two tests and still miss a fault?** This project traces an electric vehicle's battery management system (BMS) from safety goals to Python code and test results. A Neo4j knowledge graph also connects unusual readings in NASA battery data to possible failure modes.

[Workflow](#project-workflow) | [Explore Neo4j](#view-the-knowledge-graph) | [Design decisions](docs/design-decisions.md) | [Architecture](docs/architecture.md) | [Graph schema](docs/schema.md) | [Reference queries](src/bdt/graph/queries.py) | [Run locally](#run-locally)

![Graph linking thermal safety to REQ-022 and three tests. The check catches a 15-degree rise but misses the same drop.](docs/temperature-trace.svg)

Two adjacent sensors read **40 °C and 25 °C**. [REQ-022](data/seed/requirements.yaml) says to flag a difference greater than 10 degrees in either direction. The [simulation](src/bdt/bms_sim/temperature.py) subtracts the first reading from the second. It sees −15, so it misses the warning. Reverse the sensors and the warning works.

This deliberate bug shows why the graph keeps [each test result](tests/bms/test_temperature.py). A single green check beside the requirement would hide the failure.

## Project workflow

Three sources feed the graph. When you ask a question in Streamlit, the assistant can query Neo4j, search engineering documents or use both.

```mermaid
flowchart TD
    Safety["Safety goals, requirements and FMEA"] --> Graph[("Neo4j knowledge graph")]
    Tests["BMS simulation and test results"] --> Graph
    Data["Battery cycles"] --> Detect["Detect anomalies and rank possible causes"]
    Detect --> Graph
    Safety --> Docs["Engineering documents"]
    Graph -->|Graph results| Agent["LangGraph assistant"]
    Docs -->|Relevant passages| Agent
    Question["Your question in Streamlit"] --> Agent
    Agent --> Answer["Answer with tools, queries and record IDs"]

    classDef store fill:#143754,stroke:#60a5fa,color:#ffffff
    classDef chat fill:#11483f,stroke:#34d399,color:#ffffff
    class Graph,Docs store
    class Agent,Answer chat
```

## Explore the demo

The graph connects **4 safety goals**, **32 requirements**, **20 failure modes** and **27 simulation tests**. The safety records are synthetic. The anomaly experiment uses 636 real discharge cycles from four NASA cells with simulated faults added.

| Question | Expected result on the demo data |
| --- | --- |
| Which failure modes lack a detection measure? | FM-10 (balancing switch stuck on) and FM-16 (latent internal cell short) |
| Which ASIL B or higher simulation requirements have no passing test? | REQ-011, REQ-015 and REQ-023 have no tests |
| Which requirements have both passing and failing tests? | REQ-009 (fault latch) and REQ-022 (temperature check) |
| Which requirement has no code implementation? | REQ-032 (CAN message timeout) |

See [all planted gaps](docs/seeded_gaps.md). The Streamlit assistant can show the graph queries and records behind an answer. Its default provider is a simulator, so the bundled runs establish no LLM accuracy score.

## View the knowledge graph

After [loading the demo](#run-locally), open [Neo4j Browser](http://localhost:7474). Sign in as `neo4j` with the password you set in `.env`. Paste one query at a time into the editor, click **Run** and select **Graph** in the results.

### Follow a temperature fault to its tests

This 10-node example starts with the sensor that reads too low (FM-04). Follow the links to the safety goal, the detection measure and the requirement it checks. The path then branches into three tests. Click each **TestRun** node to inspect its `status`.

```cypher
MATCH path = (:SafetyGoal)<-[:VIOLATES]-(:FailureMode {id: 'FM-04'})
             <-[:MITIGATES]-(:DetectionMeasure)-[:SPECIFIED_BY]->(:Requirement)
             -[:VERIFIED_BY]->(:TestCase)-[:HAS_RUN]->(:TestRun {latest: true})
RETURN path
```

### Compare the three latest results

Use this shorter view to isolate REQ-022. In the demo, two tests pass and one fails.

```cypher
MATCH path = (:Requirement {id: 'REQ-022'})-[:VERIFIED_BY]->(:TestCase)
             -[:HAS_RUN]->(:TestRun {latest: true})
RETURN path
```

### Explore a battery anomaly

This view shows up to five flagged cycles on B0006 and the leading candidate cause for each. A match is a hypothesis. Click a relationship to inspect its score, or double-click a node to expand its neighbors.

```cypher
MATCH path = (:BatteryPack {id: 'B0006'})<-[:IN_PACK]-(a:Anomaly)
             -[:MATCHES {rank: 1}]->(:FailureMode)-[:VIOLATES]->(:SafetyGoal)
RETURN path ORDER BY a.cycle LIMIT 5
```

**Why does the chat trace sometimes show a table?** A query that returns names and scores gives you values. Returning a path gives Neo4j the nodes and relationships it needs to draw the graph.

## Run locally

**Try the simulation first** with Python 3.11 or 3.12 and pytest installed. From the repository root, run the following command in PowerShell or Bash.

```sh
python scripts/run_bms.py
```

Expect 25 passes and two deliberate failures. This step works without Neo4j or an API key.

**For the full pipeline**, use Bash, Make, uv and Docker with Compose. Copy `.env.example` to `.env` and set `NEO4J_PASSWORD` before starting Neo4j.

```bash
make setup          # Install dependencies with Python 3.11
make data           # Download NASA battery data (about 240 MB)
make up             # Wait for Neo4j to accept connections before importing
make ingest-all     # Import safety records, test results and anomalies
make docs           # Render documents for retrieval
make test           # Run the remaining tests
make app            # Start Streamlit
```

For a real model, set `LLM_PROVIDER` and its matching API key in `.env`. Run `make eval` to compare the three question-answering methods.

## From a battery reading to a safety goal

**What could explain a temperature excursion on pack B0006, and which checks need attention?**

The `lookup_anomaly` tool follows the graph from the reading to possible causes. For anomaly ANM-032 (B0006, cycle 151) the best rule match is FM-11 Coolant pump failure (confidence 0.92). That failure mode violates SG-3. The requirements under SG-3 are REQ-018 to REQ-026. On the latest run REQ-021, REQ-025 and REQ-026 pass, REQ-022 has a failing test, REQ-023 has no test, and REQ-018, REQ-019, REQ-020 and REQ-024 are verified by analysis only.

The temperature excursion on B0006 is injected by a script into a real cycle (`inject_faults.py`). The NASA data has no labeled faults of this kind. The graph marks such anomalies with `injected: true`.

## Anomaly detection and matching results

From `eval/results/anomaly_matching.json`, 48 faults injected into 636 real cycles (6 fault types, random magnitudes and noise):

| Metric | Dev (seed 7) | Held-out test (seed 2024) |
|---|---|---|
| Injected faults detected (recall) | 0.83 (40 of 48) | 0.85 (41 of 48) |
| Cycles flagged | 87, of which 47 natural | 84, of which 43 natural |
| Precision against injected faults | 0.46 | 0.49 |
| Rule matching precision at 1 | 0.75 | 0.71 |
| Rule matching precision at 3 | 0.93 | 0.88 |

The detector variant was chosen on the dev set. The test set uses a separate seed and was not used for tuning.

The rule table was written before the injection parameters were set. Temperature spikes from an internal cell short are mostly matched to coolant pump failure (1 of 8 correct at rank 1 on dev, 0 of 8 on the test run), because the two signatures overlap. The full confusion matrix is in the JSON file. The saved benchmark covers rule-based matching. LLM-assisted matching has no published score.

## Evaluation

`make eval` runs 3 systems (vector RAG, text-to-Cypher, agent) on 86 questions: 71 core questions across lookup, coverage, impact, fmea, closed_loop and rationale, plus 15 paraphrases. Gold answers are computed by running `gold_cypher` on the graph. Metrics: set F1 over ids, Cypher validity and result match, paraphrase consistency, latency and tokens.

The simulated provider reuses reference queries. Evaluation with a real provider is pending for all three methods.

## Limitations

- Requirements, hazards and FMEA are synthetic and illustrative. This is not a certified safety process. The structure follows ISO 26262 and FMEA ideas from public knowledge. No text is copied from a standard.
- Action Priority is a self-written approximation, not the AIAG-VDA table.
- Faults are injected. Detection on natural cycles is noisy: 47 natural cycles were flagged, and some are real capacity regeneration events in the NASA data.
- The BMS simulation is a few small functions, not production code.
- The evaluation uses a single question set. The simulated provider reuses reference queries, so its scores cannot establish model accuracy.
- The rationale text is stored in the graph as a property, so graph methods can answer rationale questions too.

## Data and development

The [download script](scripts/download_nasa.sh) retrieves the [cleaned NASA battery dataset](https://www.kaggle.com/datasets/patrickfleith/nasa-battery-dataset) separately. Raw measurements are excluded from this repository. When the files are missing, the pipeline generates synthetic cycles. Check the `data_source` field before comparing runs.

AI coding assistants contributed to implementation, documentation and testing. The [design decisions](docs/design-decisions.md) explain the assumptions behind the demo and how to interpret its results.

## Next steps

1. Run `make eval` with a real provider and publish the scores. Add an LLM judge for free-text answers.
2. Run LLM-assisted anomaly matching and compare with the rules.
3. Replace the injected demo with a labeled fault dataset, or add an LSTM autoencoder.
4. Add a Neo4j vector index to replace the in-memory one.
