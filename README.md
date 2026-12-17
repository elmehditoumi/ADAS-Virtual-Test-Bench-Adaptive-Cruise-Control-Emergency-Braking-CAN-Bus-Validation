# Adaptive Cruise Control · Virtual CAN test bench

**Elmehdi Toumi · M2 Mechatronics · Université Ibn Tofail, Kénitra**

A local driving simulator for adaptive cruise control (ACC), forward collision warning (FCW) and automatic emergency braking (AEB). Compare two vehicle speeds, watch the raw CAN payloads and interrupt the radar to see how the brake controller handles stale data.

![Interactive ACC dashboard with two vehicles and CAN payloads](docs/preview.png)

## Run the simulator

On Windows with Python installed, extract the project and run **simulator/Lancer.bat**. The first launch installs dependencies. For a manual setup, use Python 3.11 or 3.12 in a virtual environment and run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python simulator/acc6.py --test
python simulator/acc6.py
```

Open [the local dashboard](http://127.0.0.1:8766). The interface is in French. Docker is optional. Stop with Ctrl+C. Raw CAN logs are saved in the working directory.

## Try two experiments

| Control | What to observe |
| --- | --- |
| Suivi auto | The lead vehicle slows from 90 to 54 km/h and returns to 90. Target gap is 5 m plus two seconds of travel. |
| Démo 50 s | At a fixed 1 m/s, imposed gaps of 3, 2 and 1 m trigger normal, FCW and AEB. The radar stops for ten seconds, then resumes. |

The automatic cycle yields a minimum gap of 35.14 m. In the fixed scenario, the last radar frame arrives at 29.950 s and the brake ECU detects a timeout at 30.100 s. The fixed scenario tests decisions with imposed inputs. Brake commands do not change vehicle speed in this mode.

## Architecture

```mermaid
flowchart TD
    R[Radar ECU] -->|0x120 every 50 ms| B[Virtual CAN]
    B --> F[Brake ECU]
    F -->|0x250 every 20 ms| B
    B --> G[Gateway]
    G --> H[Local web dashboard]
    G --> M[Mosquitto]
    M --> N[Node-RED]
    N --> I[InfluxDB]
    I --> V[Grafana]
```

The simulator uses three python-can interfaces in one process. The lead speed comes from the vehicle model. MQTT publishes decoded snapshots at 5 Hz and on state changes. Use raw CSV logs for timing analysis.

## CAN validation

The [DBC](dbc/ACC_V6.dbc) describes two standard identifiers with big-endian signals and rolling four-bit counters. Decode the supplied synthetic recording with:

```sh
python dbc/verifier.py dbc/exemple.csv
```

Expect 800 radar frames, 2,500 brake frames, zero counter skips and one long radar interval caused by the injected outage. Replace the sample path with a session CSV to inspect your own run. The [MATLAB reference](matlab/Demo_ACC.m) reproduces the longitudinal scenario independently.

## Optional local telemetry

If the existing acc-uit stack with the CAN V3 flow is already running, use it directly. Otherwise, with the four ports free, run:

```sh
cd supervision
python init.py
docker compose up -d
```

Open [Grafana](http://127.0.0.1:3000/d/acc-can3/acc?from=now-5m&to=now&refresh=5s) or [Node-RED](http://127.0.0.1:1880). The local broker accepts anonymous messages on port 1883, topic `wokwi/acc/can3`. InfluxDB uses port 8086. Keep the generated .env private and retain it for existing volumes. Stop with `docker compose down`. Use only on a trusted local machine.

## Scope

Educational simulation with logical timing. Physical CAN arbitration, electrical termination, real-time deadlines and hardware braking have not been validated. The simulated timeout releases the brake as a classroom exercise. This software must not control a vehicle.
