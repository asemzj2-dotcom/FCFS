from collections import deque
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ==========================================
# 1. منطق الخوارزميات وحساب المقاييس
# ==========================================


def calculate_metrics(processes):
    """حساب متوسط وقت الانتظار ومتوسط وقت الاكتمال"""
    n = len(processes)
    if n == 0:
        return 0, 0
    avg_wt = sum(p["waiting_time"] for p in processes) / n
    avg_tat = sum(p["turnaround_time"] for p in processes) / n
    return round(avg_wt, 2), round(avg_tat, 2)


def fcfs(processes_input):
    """خوارزمية من يأتي أولاً يُخدم أولاً (First Come First Serve)"""
    processes = [p.copy() for p in processes_input]
    processes.sort(key=lambda x: (x["arrival"], x["pid"]))

    current_time = 0
    gantt = []

    for p in processes:
        if current_time < p["arrival"]:
            gantt.append({
                "Task": "Idle",
                "Start": current_time,
                "Finish": p["arrival"],
            })
            current_time = p["arrival"]

        start_time = current_time
        finish_time = start_time + p["burst"]
        gantt.append({"Task": p["pid"], "Start": start_time, "Finish": finish_time})

        p["completion"] = finish_time
        p["turnaround_time"] = p["completion"] - p["arrival"]
        p["waiting_time"] = p["turnaround_time"] - p["burst"]
        current_time = finish_time

    avg_wt, avg_tat = calculate_metrics(processes)
    return processes, gantt, avg_wt, avg_tat


def sjn(processes_input):
    """خوارزمية المهمة الأقصر تالياً (Shortest Job Next - Non-Preemptive)"""
    processes = [p.copy() for p in processes_input]
    n = len(processes)
    completed = 0
    current_time = 0
    is_completed = [False] * n
    gantt = []

    while completed < n:
        available = [
            i
            for i in range(n)
            if processes[i]["arrival"] <= current_time and not is_completed[i]
        ]

        if not available:
            next_arrival = min(
                processes[i]["arrival"] for i in range(n) if not is_completed[i]
            )
            gantt.append({
                "Task": "Idle",
                "Start": current_time,
                "Finish": next_arrival,
            })
            current_time = next_arrival
            continue

        idx = min(
            available, key=lambda i: (processes[i]["burst"], processes[i]["arrival"])
        )
        p = processes[idx]

        start_time = current_time
        finish_time = start_time + p["burst"]
        gantt.append({"Task": p["pid"], "Start": start_time, "Finish": finish_time})

        p["completion"] = finish_time
        p["turnaround_time"] = p["completion"] - p["arrival"]
        p["waiting_time"] = p["turnaround_time"] - p["burst"]

        is_completed[idx] = True
        completed += 1
        current_time = finish_time

    avg_wt, avg_tat = calculate_metrics(processes)
    return processes, gantt, avg_wt, avg_tat


def round_robin(processes_input, quantum):
    """خوارزمية الجدولة الدائرية (Round Robin)"""
    processes = [p.copy() for p in processes_input]
    n = len(processes)
    for p in processes:
        p["remaining"] = p["burst"]

    processes.sort(key=lambda x: (x["arrival"], x["pid"]))

    current_time = 0
    completed = 0
    queue = deque()
    visited = [False] * n
    gantt = []

    for i in range(n):
        if processes[i]["arrival"] <= current_time:
            queue.append(i)
            visited[i] = True

    while completed < n:
        if not queue:
            next_arrival = min(
                processes[i]["arrival"] for i in range(n) if not visited[i]
            )
            gantt.append({
                "Task": "Idle",
                "Start": current_time,
                "Finish": next_arrival,
            })
            current_time = next_arrival
            for i in range(n):
                if processes[i]["arrival"] <= current_time and not visited[i]:
                    queue.append(i)
                    visited[i] = True

        idx = queue.popleft()
        p = processes[idx]

        exec_time = min(quantum, p["remaining"])
        start_time = current_time
        finish_time = start_time + exec_time

        if (
            gantt
            and gantt[-1]["Task"] == p["pid"]
            and gantt[-1]["Finish"] == start_time
        ):
            gantt[-1]["Finish"] = finish_time
        else:
            gantt.append({"Task": p["pid"], "Start": start_time, "Finish": finish_time})

        p["remaining"] -= exec_time
        current_time = finish_time

        for i in range(n):
            if processes[i]["arrival"] <= current_time and not visited[i]:
                queue.append(i)
                visited[i] = True

        if p["remaining"] > 0:
            queue.append(idx)
        else:
            p["completion"] = current_time
            p["turnaround_time"] = p["completion"] - p["arrival"]
            p["waiting_time"] = p["turnaround_time"] - p["burst"]
            completed += 1

    avg_wt, avg_tat = calculate_metrics(processes)
    return processes, gantt, avg_wt, avg_tat


# ==========================================
# 2. واجهة المستخدم والرسوم البيانية (Streamlit)
# ==========================================

st.set_page_config(
    page_title="CPU Scheduling Simulator", page_icon="⚙️", layout="wide"
)

st.markdown(
    """
    <style>
    .main-header {font-size: 2.3rem; font-weight: 700; color: #1E88E5; margin-bottom: 0;}
    .sub-header {font-size: 1.1rem; color: #666; margin-bottom: 1.5rem;}
    </style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    '<p class="main-header">⚙️ CPU Process Scheduling Simulator</p>',
    unsafe_allow_html=True,
)
st.markdown(
    '<p class="sub-header">Interactive Dashboard to Simulate & Compare FCFS, SJN, and Round Robin Algorithms</p>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("🛠️ Simulation Settings")
    quantum = st.number_input(
        "Round Robin Time Quantum (ms)", min_value=1, max_value=50, value=3, step=1
    )

    st.divider()
    st.subheader("📋 Process Input Table")
    st.caption("عدّل القيم أو أضف/احذف عمليات مباشرة:")

    default_data = pd.DataFrame([
        {"pid": "P1", "arrival": 0, "burst": 8},
        {"pid": "P2", "arrival": 1, "burst": 4},
        {"pid": "P3", "arrival": 2, "burst": 9},
        {"pid": "P4", "arrival": 3, "burst": 5},
    ])

    edited_df = st.data_editor(
        default_data,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "pid": st.column_config.TextColumn("Process ID", required=True),
            "arrival": st.column_config.NumberColumn(
                "Arrival Time", min_value=0, step=1, required=True
            ),
            "burst": st.column_config.NumberColumn(
                "Burst Time", min_value=1, step=1, required=True
            ),
        },
    )

if edited_df.empty or edited_df.isnull().values.any():
    st.warning(
        "⚠️ Please ensure all process rows have valid Process ID, Arrival Time, and Burst Time."
    )
    st.stop()

processes_list = edited_df.to_dict("records")

fcfs_res, fcfs_gantt, fcfs_wt, fcfs_tat = fcfs(processes_list)
sjn_res, sjn_gantt, sjn_wt, sjn_tat = sjn(processes_list)
rr_res, rr_gantt, rr_wt, rr_tat = round_robin(processes_list, quantum)


def plot_gantt(gantt_data, title):
    df_gantt = pd.DataFrame(gantt_data)
    df_gantt["Duration"] = df_gantt["Finish"] - df_gantt["Start"]

    fig = go.Figure()
    colors = px.colors.qualitative.Set2
    unique_tasks = [t for t in df_gantt["Task"].unique() if t != "Idle"]
    color_map = {task: colors[i % len(colors)] for i, task in enumerate(unique_tasks)}
    color_map["Idle"] = "#E0E0E0"

    for _, row in df_gantt.iterrows():
        fig.add_trace(
            go.Bar(
                x=[row["Duration"]],
                y=[title],
                base=[row["Start"]],
                orientation="h",
                name=row["Task"],
                marker=dict(
                    color=color_map[row["Task"]],
                    line=dict(color="white", width=1.5),
                ),
                text=f"{row['Task']}<br>({row['Start']}-{row['Finish']})",
                textposition="inside",
                insidetextanchor="middle",
                hovertemplate=f"<b>Process:</b> {row['Task']}<br><b>Start:</b> {row['Start']}<br><b>Finish:</b> {row['Finish']}<br><b>Duration:</b> {row['Duration']}<extra></extra>",
                showlegend=False,
            )
        )

    fig.update_layout(
        barmode="stack",
        height=140,
        margin=dict(l=10, r=10, t=30, b=20),
        title=dict(text=title, font=dict(size=15)),
        xaxis=dict(title="Time (ms)", showgrid=True, zeroline=True),
        yaxis=dict(showticklabels=False),
    )
    return fig


st.subheader("📊 Performance Overview")
col1, col2, col3 = st.columns(3)

best_wt = min(fcfs_wt, sjn_wt, rr_wt)
best_tat = min(fcfs_tat, sjn_tat, rr_tat)

with col1:
    st.info("**FCFS (First Come First Serve)**")
    st.metric(
        "Avg Waiting Time",
        f"{fcfs_wt} ms",
        delta="Best" if fcfs_wt == best_wt else None,
    )
    st.metric(
        "Avg Turnaround Time",
        f"{fcfs_tat} ms",
        delta="Best" if fcfs_tat == best_tat else None,
    )

with col2:
    st.success("**SJN (Shortest Job Next)**")
    st.metric(
        "Avg Waiting Time",
        f"{sjn_wt} ms",
        delta="Best" if sjn_wt == best_wt else None,
    )
    st.metric(
        "Avg Turnaround Time",
        f"{sjn_tat} ms",
        delta="Best" if sjn_tat == best_tat else None,
    )

with col3:
    st.warning(f"**Round Robin (Quantum = {quantum})**")
    st.metric(
        "Avg Waiting Time",
        f"{rr_wt} ms",
        delta="Best" if rr_wt == best_wt else None,
    )
    st.metric(
        "Avg Turnaround Time",
        f"{rr_tat} ms",
        delta="Best" if rr_tat == best_tat else None,
    )

st.divider()

st.subheader("⏱️ Execution Timeline (Gantt Charts)")
st.plotly_chart(
    plot_gantt(fcfs_gantt, "FCFS Execution Timeline"), use_container_width=True
)
st.plotly_chart(
    plot_gantt(sjn_gantt, "SJN Execution Timeline"), use_container_width=True
)
st.plotly_chart(
    plot_gantt(rr_gantt, f"Round Robin (Q={quantum}) Execution Timeline"),
    use_container_width=True,
)

st.divider()

st.subheader("📈 Visual Performance Comparison")

comp_df = pd.DataFrame({
    "Algorithm": ["FCFS", "SJN", f"Round Robin (Q={quantum})"],
    "Average Waiting Time": [fcfs_wt, sjn_wt, rr_wt],
    "Average Turnaround Time": [fcfs_tat, sjn_tat, rr_tat],
})

chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    fig_bar = px.bar(
        comp_df.melt(
            id_vars="Algorithm", var_name="Metric", value_name="Time (ms)"
        ),
        x="Algorithm",
        y="Time (ms)",
        color="Metric",
        barmode="group",
        text_auto=True,
        title="Average Waiting vs Turnaround Time",
        color_discrete_sequence=["#EF553B", "#636EFA"],
    )
    st.plotly_chart(fig_bar, use_container_width=True)

with chart_col2:
    all_details = []
    for algo_name, res in [
        ("FCFS", fcfs_res),
        ("SJN", sjn_res),
        ("Round Robin", rr_res),
    ]:
        for p in res:
            all_details.append({
                "Algorithm": algo_name,
                "Process": p["pid"],
                "Waiting Time": p["waiting_time"],
                "Turnaround Time": p["turnaround_time"],
            })
    details_df = pd.DataFrame(all_details)

    fig_proc = px.bar(
        details_df,
        x="Process",
        y="Waiting Time",
        color="Algorithm",
        barmode="group",
        text_auto=True,
        title="Waiting Time per Process Across Algorithms",
        color_discrete_sequence=px.colors.qualitative.Pastel,
    )
    st.plotly_chart(fig_proc, use_container_width=True)

st.subheader("📑 Detailed Process Metrics")
tab1, tab2, tab3 = st.tabs(["FCFS Details", "SJN Details", "Round Robin Details"])


def format_result_df(res):
    df = pd.DataFrame(res)[[
        "pid",
        "arrival",
        "burst",
        "completion",
        "turnaround_time",
        "waiting_time",
    ]]
    df.columns = [
        "Process ID",
        "Arrival Time",
        "Burst Time",
        "Completion Time",
        "Turnaround Time",
        "Waiting Time",
    ]
    return df.sort_values(by="Process ID")


with tab1:
    st.dataframe(format_result_df(fcfs_res), use_container_width=True, hide_index=True)
with tab2:
    st.dataframe(format_result_df(sjn_res), use_container_width=True, hide_index=True)
with tab3:
    st.dataframe(format_result_df(rr_res), use_container_width=True, hide_index=True)