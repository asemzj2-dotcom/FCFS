"""
⚙️ CPU Process Scheduling Simulator  -  Streamlit dashboard
Run with:   streamlit run app.py
"""
from __future__ import annotations

import random

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from scheduler import Process, ScheduleResult, round_robin, run_all

st.set_page_config(page_title="CPU Scheduling Simulator", page_icon="⚙️", layout="wide")

ALGO_COLORS = {"FCFS": "#636EFA", "SJN": "#00CC96", "Round Robin": "#EF553B"}
PALETTE = px.colors.qualitative.Plotly + px.colors.qualitative.D3

PRESETS: dict[str, list[tuple[str, int, int]]] = {
    "Classic example (4 processes)": [("P1", 0, 8), ("P2", 1, 4), ("P3", 2, 9), ("P4", 3, 5)],
    "Convoy effect (long job first)": [("P1", 0, 24), ("P2", 1, 3), ("P3", 2, 3)],
    "Idle CPU gaps": [("P1", 0, 3), ("P2", 10, 2), ("P3", 11, 6), ("P4", 25, 4)],
    "Mixed workload (6 processes)": [
        ("P1", 0, 7), ("P2", 2, 4), ("P3", 4, 1), ("P4", 5, 4), ("P5", 6, 2), ("P6", 8, 6),
    ],
}


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def to_df(rows: list[tuple[str, int, int]]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["Process", "Arrival", "Burst"])


def df_to_processes(df: pd.DataFrame) -> list[Process]:
    df = df.dropna(how="all")
    procs = []
    for i, row in df.iterrows():
        if pd.isna(row["Process"]) or pd.isna(row["Arrival"]) or pd.isna(row["Burst"]):
            raise ValueError(f"Row {i + 1} is incomplete - fill in all three columns.")
        procs.append(Process(str(row["Process"]).strip(), int(row["Arrival"]), int(row["Burst"])))
    return procs


def stats_df(res: ScheduleResult) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Process": s.pid, "Arrival": s.arrival, "Burst": s.burst,
                "Start": s.first_start, "Completion": s.completion,
                "Turnaround": s.turnaround, "Waiting": s.waiting, "Response": s.response,
            }
            for s in res.stats
        ]
    )


def gantt(res: ScheduleResult, colors: dict[str, str], until: int | None = None, title: str = "") -> go.Figure:
    fig = go.Figure()
    shown: set[str] = set()
    for seg in res.segments:
        end = seg.end if until is None else min(seg.end, until)
        if end <= seg.start:
            continue
        fig.add_trace(
            go.Bar(
                x=[end - seg.start], y=[""], base=[seg.start], orientation="h",
                marker=dict(color=colors[seg.pid], line=dict(color="white", width=1.5)),
                text=seg.pid, textposition="inside", insidetextanchor="middle",
                textfont=dict(color="white", size=14),
                name=seg.pid, legendgroup=seg.pid, showlegend=seg.pid not in shown,
                hovertemplate=f"<b>{seg.pid}</b><br>{seg.start} → {seg.end}<extra></extra>",
            )
        )
        shown.add(seg.pid)
    ticks = sorted({0, *(s.start for s in res.segments), *(s.end for s in res.segments)})
    if len(ticks) > 30:
        ticks = None
    fig.update_layout(
        barmode="overlay", title=title, height=190, margin=dict(l=10, r=10, t=45, b=10),
        xaxis=dict(title="Time", range=[0, res.makespan], tickmode="array" if ticks else "auto", tickvals=ticks),
        yaxis=dict(visible=False),
        legend=dict(orientation="h", y=-0.45),
    )
    return fig


# --------------------------------------------------------------------------- #
# Sidebar - input
# --------------------------------------------------------------------------- #
st.sidebar.title("⚙️ Configuration")
mode = st.sidebar.radio("Workload source", ["Example", "Manual", "Random"])

if mode == "Example":
    preset = st.sidebar.selectbox("Choose an example", list(PRESETS))
    base_df = to_df(PRESETS[preset])
    st.sidebar.dataframe(base_df, hide_index=True, width="stretch")
elif mode == "Manual":
    st.sidebar.caption("Edit the table, or add rows with the ➕ at the bottom.")
    base_df = st.sidebar.data_editor(
        st.session_state.get("manual_df", to_df(PRESETS["Classic example (4 processes)"])),
        num_rows="dynamic", hide_index=True, width="stretch", key="manual_editor",
        column_config={
            "Process": st.column_config.TextColumn(required=True),
            "Arrival": st.column_config.NumberColumn(min_value=0, step=1, required=True, default=0),
            "Burst": st.column_config.NumberColumn(min_value=1, step=1, required=True, default=1),
        },
    )
else:
    n = st.sidebar.slider("Number of processes", 2, 15, 6)
    max_arr = st.sidebar.slider("Max arrival time", 0, 30, 10)
    max_burst = st.sidebar.slider("Max burst time", 1, 30, 10)
    seed = st.sidebar.number_input("Seed", value=42, step=1)
    if st.sidebar.button("🎲 Generate", width="stretch") or "random_df" not in st.session_state:
        rng = random.Random(int(seed))
        st.session_state["random_df"] = to_df(
            [(f"P{i + 1}", rng.randint(0, max_arr), rng.randint(1, max_burst)) for i in range(n)]
        )
    base_df = st.session_state["random_df"]
    st.sidebar.dataframe(base_df, hide_index=True, width="stretch")

quantum = st.sidebar.slider("Round Robin time quantum", 1, 10, 3)

# --------------------------------------------------------------------------- #
# Run simulation
# --------------------------------------------------------------------------- #
st.title("⚙️ CPU Process Scheduling Simulator")
st.caption("Compare **FCFS**, **SJN** and **Round Robin** by waiting time, turnaround time and more.")

try:
    processes = df_to_processes(base_df)
    results = run_all(processes, quantum)
except ValueError as err:
    st.error(str(err))
    st.stop()

pids = [p.pid for p in processes]
pid_colors = {pid: PALETTE[i % len(PALETTE)] for i, pid in enumerate(pids)}

summary = pd.DataFrame(
    [
        {
            "Algorithm": name,
            "Avg Waiting": r.avg_waiting,
            "Avg Turnaround": r.avg_turnaround,
            "Avg Response": r.avg_response,
            "CPU Utilization %": r.cpu_utilization,
            "Throughput": r.throughput,
            "Context Switches": r.context_switches,
        }
        for name, r in results.items()
    ]
)

tab_dash, tab_detail, tab_replay = st.tabs(["📊 Dashboard", "🧮 Algorithm details", "🎞️ Replay"])

# --------------------------------------------------------------------------- #
# Dashboard
# --------------------------------------------------------------------------- #
with tab_dash:
    best_w = summary.loc[summary["Avg Waiting"].idxmin(), "Algorithm"]
    best_t = summary.loc[summary["Avg Turnaround"].idxmin(), "Algorithm"]
    cols = st.columns(3)
    for col, (_, row) in zip(cols, summary.iterrows()):
        with col:
            st.markdown(f"#### {row['Algorithm']}")
            c1, c2 = st.columns(2)
            c1.metric("Avg waiting", f"{row['Avg Waiting']:.2f}")
            c2.metric("Avg turnaround", f"{row['Avg Turnaround']:.2f}")
    st.success(f"🏆 Lowest average waiting time: **{best_w}**   |   Lowest average turnaround time: **{best_t}**")

    st.subheader("Gantt charts")
    st.caption("Empty gaps mean the CPU was idle. Colors identify processes.")
    for name, res in results.items():
        st.plotly_chart(gantt(res, pid_colors, title=res.algorithm), width="stretch")

    st.subheader("Average waiting & turnaround time")
    long = summary.melt(id_vars="Algorithm", value_vars=["Avg Waiting", "Avg Turnaround"],
                        var_name="Metric", value_name="Time")
    fig = px.bar(long, x="Algorithm", y="Time", color="Metric", barmode="group", text_auto=".2f",
                 color_discrete_sequence=["#636EFA", "#FFA15A"])
    fig.update_layout(height=400, margin=dict(t=20))
    st.plotly_chart(fig, width="stretch")

    st.subheader("Per-process comparison")
    per = pd.concat([stats_df(r).assign(Algorithm=n) for n, r in results.items()])
    left, right = st.columns(2)
    for col, metric in zip((left, right), ("Waiting", "Turnaround")):
        fig = px.bar(per, x="Process", y=metric, color="Algorithm", barmode="group",
                     color_discrete_map=ALGO_COLORS, title=f"{metric} time per process",
                     category_orders={"Process": pids})
        fig.update_layout(height=380, legend=dict(orientation="h", y=-0.25))
        col.plotly_chart(fig, width="stretch")

    st.subheader("Full comparison table")
    st.dataframe(
        summary.style.format(
            {"Avg Waiting": "{:.2f}", "Avg Turnaround": "{:.2f}", "Avg Response": "{:.2f}",
             "CPU Utilization %": "{:.1f}", "Throughput": "{:.3f}"}
        ).highlight_min(subset=["Avg Waiting", "Avg Turnaround", "Avg Response", "Context Switches"], color="#1b5e20")
         .highlight_max(subset=["CPU Utilization %", "Throughput"], color="#1b5e20"),
        hide_index=True, width="stretch",
    )
    st.download_button("⬇️ Download comparison (CSV)", summary.to_csv(index=False), "comparison.csv", "text/csv")

    st.subheader("Effect of the time quantum on Round Robin")
    max_q = max(p.burst for p in processes)
    sweep = pd.DataFrame(
        [
            {"Quantum": q, "Avg Waiting": (r := round_robin(processes, q)).avg_waiting,
             "Avg Turnaround": r.avg_turnaround, "Context Switches": r.context_switches}
            for q in range(1, max_q + 1)
        ]
    )
    fig = px.line(sweep, x="Quantum", y=["Avg Waiting", "Avg Turnaround"], markers=True)
    fig.add_vline(x=quantum, line_dash="dash", annotation_text=f"selected q={quantum}")
    fig.update_layout(height=360, yaxis_title="Time", legend_title="")
    st.plotly_chart(fig, width="stretch")
    st.caption("A tiny quantum means many context switches; a huge quantum makes Round Robin behave like FCFS.")

# --------------------------------------------------------------------------- #
# Details
# --------------------------------------------------------------------------- #
with tab_detail:
    explanations = {
        "FCFS": "Processes run in the order they arrive. Simple and fair in order, but a long job at the front "
                "makes everyone behind it wait (the **convoy effect**).",
        "SJN": "Among the processes that have already arrived, the one with the **shortest burst** runs next "
               "(non-preemptive). Gives the lowest average waiting time, but long jobs can starve.",
        "Round Robin": f"Each process gets at most **{quantum}** time units, then goes to the back of the queue. "
                       "Great responsiveness and fairness, at the cost of more context switches.",
    }
    for sub, (name, res) in zip(st.tabs(list(results)), results.items()):
        with sub:
            st.info(explanations[name])
            st.plotly_chart(gantt(res, pid_colors, title=res.algorithm), width="stretch", key=f"d_{name}")
            st.dataframe(stats_df(res), hide_index=True, width="stretch")
            m = st.columns(5)
            m[0].metric("Avg waiting", f"{res.avg_waiting:.2f}")
            m[1].metric("Avg turnaround", f"{res.avg_turnaround:.2f}")
            m[2].metric("Avg response", f"{res.avg_response:.2f}")
            m[3].metric("CPU utilization", f"{res.cpu_utilization:.1f}%")
            m[4].metric("Context switches", res.context_switches)
    with st.expander("📐 Formulas"):
        st.markdown(
            "- **Turnaround time** = Completion time − Arrival time\n"
            "- **Waiting time** = Turnaround time − Burst time\n"
            "- **Response time** = First CPU start − Arrival time\n"
            "- **CPU utilization** = Busy time ÷ Elapsed time"
        )

# --------------------------------------------------------------------------- #
# Replay
# --------------------------------------------------------------------------- #
with tab_replay:
    horizon = max(r.makespan for r in results.values())
    t = st.slider("Current time", 0, horizon, 0, help="Drag to watch the schedules unfold.")
    for name, res in results.items():
        st.plotly_chart(
            gantt(res, pid_colors, until=t, title=f"{res.algorithm}  -  t = {t}"),
            width="stretch", key=f"r_{name}",
        )
        done = [s.pid for s in res.stats if s.completion <= t]
        st.caption(f"Finished by t={t}: {', '.join(done) if done else '—'}")
