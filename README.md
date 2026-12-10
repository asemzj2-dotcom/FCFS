# ⚙️ CPU Process Scheduling Simulator

An interactive **Streamlit** dashboard that simulates and compares three classic CPU scheduling algorithms:

| Algorithm | Type | Idea |
|-----------|------|------|
| **FCFS** – First Come First Serve | Non-preemptive | Run in order of arrival |
| **SJN** – Shortest Job Next | Non-preemptive | Run the shortest ready job first |
| **Round Robin** | Preemptive | Each process gets a fixed time quantum, then goes to the back of the queue |

## Features

- 📊 **Dashboard** – Gantt charts, average waiting / turnaround bar charts, per-process comparison, full metrics table (CSV export)
- 🧮 **Algorithm details** – per-algorithm Gantt chart, per-process table, explanation and formulas
- 🎞️ **Replay** – drag a time slider and watch all three schedules unfold side by side
- 📈 **Quantum analysis** – see how Round Robin's performance changes with the time quantum
- 🧪 Input via **ready-made examples**, an **editable table**, or a **random generator**
- Handles CPU idle gaps (processes that arrive late)

Metrics: waiting time, turnaround time, response time, CPU utilization, throughput, context switches.

## Run locally

```bash
git clone <your-repo-url>
cd process-scheduling-simulator
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Tests

```bash
pip install pytest
python -m pytest
```

## Project structure

```
├── app.py               # Streamlit dashboard (UI)
├── scheduler.py         # Scheduling algorithms + metrics (pure Python)
├── tests/               # Unit tests + UI smoke test
├── requirements.txt
└── README.md
```

## Formulas

- Turnaround = Completion − Arrival
- Waiting = Turnaround − Burst
- Response = First CPU start − Arrival

## Deploy for free

Push to GitHub, then create an app on [Streamlit Community Cloud](https://streamlit.io/cloud) pointing at `app.py`.
