# Operations guide

[Back to Orbit](../README.md)

## Before a group session

- Keep the dashboard on the coordinator. All control requests are local. The host browser can submit work and inspect results. The other laptops join as workers through their terminals.
- Use a private, trusted network. If you want to listen on one interface, run `python run.py host --bind 192.168.1.50` with the actual LAN address. The default host listener uses all IPv4 interfaces. Use `--no-discovery` to suppress broadcasts.
- If you have no OpenSSL executable, run `python -m pip install cryptography` on the coordinator. No certificate package is required for the local demo or standalone worker.
- Use `python -m pip install psutil` on workers to enable cross-platform CPU and RAM readings. Linux and Windows also have built-in fallback collectors. For the local demo, install it on the coordinator. A dash indicates an unavailable sensor.
- Start with one short job to verify connectivity. A render of 60 frames makes a six-second animation. The console supports 1–900 tasks per job, up to 24 unfinished jobs and up to 32 local demo processes.

## Ports and connections

| Port | Where it listens | Purpose |
| --- | --- | --- |
| TCP 9416 | Coordinator loopback | Browser UI and local HTTP API |
| TCP 9417 | Coordinator LAN interface in host mode, loopback in demo mode | Persistent worker connections |
| UDP 41917 | Worker during discovery | Receive a matching broadcast from the host |

If a port is busy, try `python run.py host --port 9517 --ui 9516` and use the printed console URL. Automatic discovery includes the custom worker port. For a manual connection specify both `--host` and `--port 9517`.

A network administrator may need to permit communication between participating devices. Client isolation blocks connections even when laptops have the same Wi-Fi name. Direct addressing helps when broadcasts alone are blocked. Avoid public port forwarding.

## Recovering from problems

| Observation | Action |
| --- | --- |
| Browser stays closed | Open the URL printed by the coordinator on the same machine. Keep the terminal open. |
| Windows cannot find Python | Install Python 3.10+ with the Python launcher. Try `py -3 run.py demo`. |
| Worker cannot find coordinator | Use `--host` with the LAN IPv4 address, check the port, and verify that the network permits peer connections. |
| Code rejected or certificate mismatch | Obtain the current invitation privately from the host. Restarting the host rotates both credentials. |
| Worker name already in use | Pick a unique name or wait until the previous connection times out. |
| All tasks queued | Attach a worker. The coordinator schedules work and a separate worker performs it. |
| Unexpected CPU or RAM values | Readings are for each worker's system. In demo mode all processes share the same host. Initial readings can take several seconds. |
| No GPU value | GPU utilization is sampled only if NVIDIA's `nvidia-smi` reports it. The bundled workloads use the CPU. |
| MP4 option missing | Install FFmpeg with libx264 on the host and restart Orbit, or use the built-in GIF download. |
| Results disappeared after closing | The default demo is temporary. Use `--data .orbit/demo` before starting a session to keep results. |

## Pause, cancel and restart

Pause stops new task assignments. Tasks in flight can finish. If the final tasks finish while paused, the job completes. Resume releases any remaining tasks. Cancelling deletes partial results for that job and discards late replies. A completed job's **Run again** action submits a separate copy.

Stop workers and the coordinator with Ctrl+C. Host mode stores its database under `.orbit/` in the current working directory by default. Reopen the same directory to recover completed parts and queue missing work. Rejoin the workers with the new code. Only run one coordinator per data directory. Back up the directory while stopped if you need to retain results. A 900-frame render uses about 52 MB of raw frame data plus database overhead. History persists until the database is archived or removed.

## Trust boundaries

The private invitation combines a public certificate fingerprint and a random session token. Workers pin the certificate before sending the token. Discovery sends the public fingerprint and worker port. The token stays out of the broadcast, dashboard, database and reports.

Invite only trusted contributors. Anyone holding the code can submit results for their assigned work and choose a worker name. Orbit checks sizes, ranges and lease IDs. It cannot establish whether an authorized worker computed a numerically correct answer. Do not expose it as a public multi-tenant service. Anyone with local access to the coordinator can operate the dashboard. The host is a single point of availability.

## Optional container worker

The Dockerfile packages the worker. Build it from the project root. Give it a direct coordinator address and enter the code when prompted.

```bash
docker build -t orbit-worker .
docker run --rm -it orbit-worker --host 192.168.1.50 --name node-08
```

Replace the example address before running. Docker is optional. The ordinary Python worker supports the same tasks.
