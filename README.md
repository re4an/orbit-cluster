# Orbit

**A small distributed compute cluster for a room full of laptops.** Start a coordinator, invite classmates, and split a render, neural network inference run, or Monte Carlo calculation into independent tasks. If someone closes their laptop, another worker can finish the interrupted task.

Orbit includes a Python scheduler, a SQLite result store, an optional C++ renderer, and a browser console with a rotatable 3D map. The console runs locally and the project bundles its fonts and model weights.

## Try it on one computer

Use Python 3.10 or newer and a modern browser. Extract the entire folder first. Open a terminal in the folder containing `run.py`.

```bash
python run.py demo
```

Windows users can also double-click **Start-Orbit.bat**. On macOS or Linux use `python3 run.py demo` or `sh start.sh`. The demo uses only the Python standard library. It opens [the dashboard](http://127.0.0.1:9416) and starts 20 worker processes on the same computer.

1. **Watch the map.** Violet laptops are computing. Green laptops are idle. Drag to orbit, or click a laptop to see what it is doing.
2. **Test recovery.** Select a busy laptop and click **Disconnect worker**. Open **Activity** and select the **Retry** filter. Find the offline worker under **Nodes** and restart it.
3. **Inspect the output.** Choose **Jobs**, then a completed job. Download its JSON report or the rendered animation. Use **New job** to choose a workload and size.
4. **Stop the demo** with Ctrl+C in the terminal. Export anything you want to keep first. Use `python run.py demo --data .orbit/demo` to retain jobs across restarts.

The demo adds 1.1–2.2 seconds after each computation so you can watch tasks move. Local processes share one machine's RAM and CPU. If resources are limited, try `python run.py demo --workers 4 --empty`.

## Connect 20 real laptops

Use a private network where participants have permission to communicate directly. Give everyone the same version of this project. Install Python on each machine.

**On the first laptop**, start the coordinator. The host uses the OpenSSL command or the optional Python package `cryptography` to generate an ephemeral TLS certificate. If OpenSSL is missing, install the package with `python -m pip install cryptography`.

```bash
python run.py host
```

The terminal prints a private join code. Share it only with participants you trust. Keep the host running and awake. Only the host can open the dashboard at [127.0.0.1:9416](http://127.0.0.1:9416).

**On the other 19 laptops**, run the command below. Give each worker a unique name from `node-02` to `node-20`. Paste the code at the hidden prompt, then press Enter.

```bash
python run.py join --name node-02
```

**On the first laptop**, open a second terminal in the same folder to contribute the twentieth worker.

```bash
python run.py join --name node-01 --host 127.0.0.1
```

Check that **Online nodes** reads **20 / 20** before submitting work. The host starts with an empty queue on its first run. One worker handles one task at a time. LAN workers have no demo delay.

If automatic discovery fails, enter the host's private IPv4 address explicitly. Replace the example address below with the actual address from the host's network settings.

```bash
python run.py join --host 192.168.1.50 --name node-02
```

Workers connect to TCP 9417. Discovery uses UDP 41917. Client isolation on campus or guest Wi-Fi may prevent direct connections. Use a permitted private network. Keep the service off the public internet. See the [operations guide](docs/operations.md) for ports, restarts and trust assumptions.

## What gets computed

| Workload | One task | Output |
| --- | --- | --- |
| Fractal animation | Render one 320 × 180 Julia set frame | Ordered 10 fps GIF. MP4 is available with FFmpeg and libx264 on the host |
| Digit recognition | Run a 35 → 32 → 10 neural network on 128 noisy synthetic 5 × 7 glyphs | Accuracy and a 10 × 10 confusion matrix |
| Monte Carlo π | Draw 150,000 seeded points in a unit square and count points inside a quarter circle | Estimate, sample count and absolute error |

Inputs are deterministic for a given job type and size. The neural network runs independently on each worker, so Orbit distributes batches of images. The system accepts the three bundled operations. It does not run arbitrary uploaded programs, pool physical memory or split one large model across GPUs.

## How the work moves

```mermaid
flowchart TD
  UI["Local browser"] -->|Submit or pause| C["Coordinator"]
  C --> Q["Round-robin scheduler"]
  Q -->|Lease one task| W["Available worker"]
  W -->|Validated result| DB[("SQLite")]
  W -->|Disconnect or timeout| Q
  DB -->|Missing tasks on restart| Q
  DB --> R["Ordered reduction"]
  R -->|Report or animation| UI
```

The coordinator rotates among active jobs. Each free worker requests another task, so faster machines naturally receive more work. A random lease ID and a unique database key prevent double counting. Execution can repeat after a disconnect. Each task can contribute only one committed result. See [architecture](docs/architecture.md) for recovery, protocol and implementation details.

## Measurements

In a recorded local run, all 20 workers contributed to all three jobs. Worker 07 disconnected during task 103 of digit recognition. The scheduler requeued the task once. All **980 tasks** completed, including 240 animation frames, 40,960 synthetic classifications and 63 million Monte Carlo points. [Per-job reports](docs/demo-results.json) include each worker's contribution.

The separate benchmark runs the regular TLS worker protocol over loopback, without demo pacing. Each run estimates π from 27 million points. The coordinator measures from job submission through the last task, after the workers connect.

| Local processes | Median of 3 runs | Speedup vs. 1 |
| ---: | ---: | ---: |
| 1 | 6.334 s | 1.00× |
| 4 | 2.430 s | 2.61× |
| 20 | 1.504 s | 4.21× |

All nine runs returned 21,205,348 points inside the quarter circle. This was a single Linux environment reporting nine logical CPUs and Python 3.12.16. The results include scheduling, idle polling, communication and persistence overhead. Physical laptops, Wi-Fi conditions and other workloads will give different timings. [Raw benchmark results](docs/benchmark.json)

## Reproduce the checks

Run from the project root. The benchmark uses the LAN certificate dependency described above. Close the local demo before capturing a fresh replay.

```bash
python -m unittest discover -v
python tools/benchmark.py --workers 1 4 20 --tasks 180 --repeats 3
python tools/replay.py --output Orbit-Replay.html
```

The replay is a self-contained browser file. It captures a real local demo, including a deliberate worker interruption. Playback starts about 19 seconds into the run. The replay is read-only and works offline.

- [Operations and troubleshooting](docs/operations.md)
- [Scheduler, transport, model training and C++ acceleration](docs/architecture.md)
- [Inter font and its SIL Open Font License](orbit/web/fonts/OFL.txt)
