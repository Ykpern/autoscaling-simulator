# Autoscaling Simulator

A scaling policy has to react to load without constantly changing replica counts. This simulator separates demand estimates from cooldown and scale-down decisions.

[![Tests](https://github.com/Ykpern/autoscaling-simulator/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/autoscaling-simulator/actions/workflows/tests.yml)

## A scale-down delay is a design policy

The replica model estimates the count from utilization and a target, respecting configured bounds. The main report replays utilization samples with cooldown. The hysteresis controller additionally requires repeated scale-down requests while allowing eligible scale-up on the next cooldown opportunity.

A desired replica estimate is only a proposal. Cooldown bounds action frequency, while repeated low-utilization observations gate scale-down in the secondary controller; replica-ticks reflect provisioned capacity over simulated time.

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

### Source paths

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`scaling_policy.py`](scaling_policy.py) | Replay scaling and cooldown | `replicas` |
| [`scaling_report.py`](scaling_report.py) | Replica timeline report (scenario orchestration) | `base_run`, `run` |
| [`hysteresis_controller.py`](hysteresis_controller.py) | Apply scale-down stabilization | `analyze` |

## A spike, cooldown and falling load

Starting from two replicas, the fixture replays utilizations 120, 120, 30 and 20 against a target of 60. The core ends at two and suppresses two actions; the stabilization replay separately counts 14 replica-ticks.

`initial`, `target`, `minimum`, `maximum`, `cooldown` and `utilizations` configure synthetic load steps.

Input from [`examples/scenario.json`](examples/scenario.json):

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

| Measurement | Result | Report field |
| --- | --- | --- |
| Core final replica count | `2` | `final` |
| Core suppressed changes | `2` | `suppressed` |
| Sum of scheduled replica counts over ticks | `14` | `engineering_analysis.replica_ticks` |

## Reproduce the simulation

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/autoscaling-simulator.git
cd autoscaling-simulator
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Explore a different input

Alternate high and low utilization around the target and inspect suppressed or delayed scaling decisions.

## Model assumptions and limits

The simulator does not manage a cluster, predict real traffic or measure application latency. Its controller is illustrative.

## Algorithm verification

[`test_hysteresis_controller.py`](test_hysteresis_controller.py) checks the sample invariants, including:

```python
self.assertEqual(report['timeline'][0]['replicas'], 4)
self.assertEqual(len(report['timeline']), 4)
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_scaling_policy.py
python test_scaling_report.py
python test_server.py
python test_hysteresis_controller.py
python test_client.py
python test_batch_runner.py
```

<details>
<summary>Interactive replay — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
