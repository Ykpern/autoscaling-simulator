# Autoscaling Simulator

[![Tests](https://github.com/Ykpern/autoscaling-simulator/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/autoscaling-simulator/actions/workflows/tests.yml)

A scaling policy has to react to load without constantly changing replica counts. This simulator separates demand estimates from cooldown and scale-down decisions.

## How it works

The replica model estimates the count from utilization and a target, respecting configured bounds. The main report replays utilization samples with cooldown. The hysteresis controller additionally requires repeated scale-down requests while allowing eligible scale-up on the next cooldown opportunity.

### Cooldown and scale-down stabilization

The independent scaling policy calculates a bounded demand estimate; actual replica changes are gated by cooldown and consecutive scale-down requests.

```mermaid
flowchart TD
    A["Initial replicas, bounds and target"] --> B["Next utilization sample"]
    B --> C["Calculate requested replica count and clamp"]
    C --> D{"Requested count lower than current?"}
    D -->|Yes| E["Increment pending scale-down count"]
    D -->|No| F["Reset pending scale-down count"]
    E --> G{"Cooldown elapsed?"}
    F --> G
    G -->|No| H["Keep current replicas"]
    G -->|Yes| I{"Scale up or two consecutive down requests?"}
    I -->|Yes| J["Change replicas and reset cooldown"]
    I -->|No| H
    J --> K["Record tick and replica count"]
    H --> K
    K --> L{"Samples remain?"}
    L -->|Yes| B
    L -->|No| M["Report final replicas and replica-ticks"]
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/autoscaling-simulator.git
cd autoscaling-simulator
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`initial`, `target`, `minimum`, `maximum`, `cooldown` and `utilizations` configure synthetic load steps.

| Field | Shape in the fixture |
| --- | --- |
| `initial` | integer |
| `target` | integer |
| `minimum` | integer |
| `maximum` | integer |
| `cooldown` | integer |
| `utilizations` | array (4 items; integer) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "initial": 2,
  "target": 60,
  "minimum": 1,
  "maximum": 8,
  "cooldown": 2,
  "utilizations": [
    120,
    120,
    30,
    20
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `final` | Core final replica count | `2` |
| `suppressed` | Core suppressed changes | `2` |
| `engineering_analysis.replica_ticks` | Sum of scheduled replica counts over ticks | `14` |

The `engineering_analysis` section comes from `hysteresis_controller.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Alternate high and low utilization around the target and inspect suppressed or delayed scaling decisions.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`scaling_policy.py`](scaling_policy.py) | Replay scaling and cooldown. |
| [`scaling_report.py`](scaling_report.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`hysteresis_controller.py`](hysteresis_controller.py) | Apply scale-down stabilization. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `hysteresis_controller.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_hysteresis_controller.py`](test_hysteresis_controller.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['timeline'][0]['replicas'], 4)
self.assertEqual(len(report['timeline']), 4)
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_scaling_policy.py
python test_scaling_report.py
python test_server.py
python test_hysteresis_controller.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

The simulator does not manage a cluster, predict real traffic or measure application latency. Its controller is illustrative.
