# Inside Orbit

[Back to Orbit](../README.md)

## Components

| Source | Responsibility |
| --- | --- |
| `run.py` | Host, join and demo commands, listener lifecycle and sampling |
| `orbit/cluster.py` | Job state, rotating queue, leases, SQLite transactions and activity events |
| `orbit/network.py` | LAN discovery, pinned TLS, worker requests and machine telemetry |
| `orbit/console.py` | Local browser API, worker process controls, reports and media downloads |
| `orbit/workloads.py` | Map functions, payload validation, reducers and GIF encoder |
| `orbit/web/` | Offline UI, Canvas renderer and replay controls |
| `native/julia.cpp` | Optional CPU kernel loaded explicitly by a worker |
| `tools/` | Benchmark, replay capture and reproducible model training |

## Scheduling and consistency

The coordinator runs one handler thread per connected worker. It serializes job transitions with a reentrant lock. A worker can hold one assignment. The next request takes the next job with available tasks, wrapping to the first eligible ID after the last one. Shorter tasks and faster workers allow more requests per second. The scheduler does not reserve capacity or estimate task cost.

Each assignment carries the job ID, zero-based task index, workload, task count and a random nonce. The nonce binds a reply to that connection's current assignment. During an interrupted task, a worker can be disconnected, its task requeued and the same index reassigned under a different nonce. Each TCP channel has a 20-second receive timeout during work and a six-second timeout when idle. Idle workers exchange messages about every 550 ms. This design favors short CPU tasks.

```mermaid
sequenceDiagram
    participant A as Worker A
    participant C as Coordinator
    participant B as Worker B
    participant D as SQLite
    C->>A: Assign part 103, lease A
    A--xC: Connection drops
    C->>C: Return part 103 to front of queue
    C->>B: Assign part 103, lease B
    B->>C: Reply with lease B and result
    C->>D: Insert unique job and part
    D-->>C: Commit
    C->>B: Offer next task
```

SQLite stores committed parts with a composite primary key of job and index. The last insertion and final summary are in the same transaction. The database uses write-ahead logging. Live leases are in RAM. On startup, Orbit subtracts committed indices from the original job range and reconstructs outstanding work. The activity feed keeps the latest 300 events of the current session.

The coordinator commits every accepted result once. Computation can repeat after a failure. The design assumes deterministic tasks with no external side effects. An invalid reply disconnects that worker and sends the task back to the scheduler. There is no automatic quarantine for repeated bad replies.

## Wire and console interfaces

Workers send newline-delimited JSON over a persistent stream. Packets are capped at 96,000 bytes. In LAN mode the handshake uses TLS and an invitation provided by the operator. The local demo uses an authenticated loopback channel. The worker does not accept incoming commands from other workers.

The console fetches snapshots every second by default. Its settings allow 0.5, 1, 2 or 5 second intervals. The history sampler runs independently. CPU and RAM are arithmetic means of reporting worker percentages, with equal weight for each worker. Throughput counts committed tasks in a five-second window, divided by five. Per-worker average task times include transfer and any demo delay.

| Endpoint | Behavior |
| --- | --- |
| `GET /api/state` | Jobs, nodes, activity, recent readings and mode |
| `POST /api/jobs` | Accepts kind, total and optional name |
| `POST /api/control` | Accepts job id and pause, resume or cancel |
| `POST /api/local` | Demo-only add, stop or start |
| `GET /api/jobs/3/report.json` | Completed job, per-worker totals and reduced output |
| `GET /api/jobs/3/output.gif` | Completed animation in task order |
| `GET /api/jobs/3/output.mp4` | H.264 export with FFmpeg |

POST requests require JSON and the `X-Orbit: console` header. The browser UI sets both. The HTTP API listens on the coordinator's loopback interface only.

## Workloads and data

- **Julia set.** The frame index controls a complex parameter along a closed path. Each pixel is an escape-time palette index. Workers return 57,600 indexed bytes per frame using Base64. The host orders frames by index and encodes the animation. The in-browser preview samples up to 24 frames. Download the GIF or MP4 for the full sequence.
- **Neural inference.** Training starts with ten original 5 × 7 bitmap templates. Each pixel flips independently with a 9% probability. A 32-unit ReLU layer feeds ten output logits. Each worker loads the included JSON weights, classifies a separate 128-image batch, and returns a confusion matrix. The host sums the matrices. The row is the true digit and the column is the prediction. The 98.65% training-script test score used 2,000 held-out synthetic examples. The recorded cluster run used a different 40,960-image set and reached 98.23%. Neither measurement represents handwritten digits.
- **Monte Carlo.** Each part uses its own deterministic pseudo-random seed. The reducer sums the counts inside the circle and multiplies the combined fraction by four. Repeating the same size uses the same samples for reproducible comparisons.

### Rebuild the model

Only training needs NumPy. The original run used NumPy 2.3.5. The script trains on 12,000 synthetic glyphs, prints test accuracy and overwrites `orbit/weights.json`. Keep all workers on the same version of the weights.

```bash
python -m pip install numpy
python tools/train.py
```

### Build the optional native renderer

On Linux with g++, run the following commands from the repository root. Load only a trusted library built from this source.

```bash
g++ -O3 -ffp-contract=off -shared -fPIC native/julia.cpp -o julia.so
ORBIT_NATIVE=./julia.so python3 run.py demo
```

For the LAN worker set the same environment variable before `python3 run.py join`. The default implementation is pure Python. Both versions use the same double-precision recurrence. Twelve sampled frames matched byte for byte on the Linux test machine.

### Add a workload

Register a new bounded input type in `TYPES`. Implement its deterministic map operation, validation and reduction in `orbit/workloads.py`. Add front-end metadata and result presentation in `orbit/web/app.js`. Write tests for retry, invalid data and ordered reduction. Distribute the updated source to every participant before running it. The coordinator sends only task identifiers and sizes.
