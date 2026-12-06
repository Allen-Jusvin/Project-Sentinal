
import time
import requests
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px

from datetime import datetime
from prometheus_client.parser import text_string_to_metric_families


# ============================================================
# CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Project Sentinel",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_URL = "http://127.0.0.1:8000"
APP_URL = "http://127.0.0.1:8001"

REQUEST_TIMEOUT = 5


# ============================================================
# CUSTOM STYLING
# ============================================================


st.markdown("""
<style>

/* Main application */
.stApp {
    background: #F7F8FC;
    color: #20243A;
}

/* Main content spacing */
.block-container {
    max-width: 1500px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #EAECF2;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #62677A;
}

/* Headings */
h1 {
    color: #20243A !important;
    font-weight: 750 !important;
    letter-spacing: -1.2px;
}

h2, h3 {
    color: #292D43 !important;
    font-weight: 650 !important;
    letter-spacing: -0.4px;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #EAECF2;
    border-radius: 14px;
    padding: 20px 22px;
    box-shadow: 0 2px 8px rgba(25, 30, 60, 0.025);
}

[data-testid="stMetricLabel"] {
    color: #777D91 !important;
    font-size: 13px !important;
    font-weight: 550 !important;
}

[data-testid="stMetricValue"] {
    color: #252943 !important;
    font-size: 27px !important;
    font-weight: 700 !important;
}

/* Buttons */
.stButton > button {
    border-radius: 9px;
    border: 1px solid #E4E5F0;
    background: #FFFFFF;
    color: #4842C8;
    font-weight: 600;
    transition: all 0.2s ease;
}

.stButton > button:hover {
    border-color: #6C63FF;
    background: #F3F2FF;
    color: #554BE0;
}

/* Primary buttons */
.stButton > button[kind="primary"] {
    background: #6C63FF;
    color: #FFFFFF;
    border: none;
}

.stButton > button[kind="primary"]:hover {
    background: #554BE0;
    color: #FFFFFF;
}

/* Inputs */
.stTextInput input,
.stSelectbox div[data-baseweb="select"] > div {
    border-radius: 9px;
    border-color: #E4E6EF;
    background: #FFFFFF;
}

/* Expanders */
[data-testid="stExpander"] {
    background: #FFFFFF;
    border: 1px solid #EAECF2;
    border-radius: 12px;
    margin-bottom: 9px;
}

/* Dataframes */
[data-testid="stDataFrame"] {
    border: 1px solid #EAECF2;
    border-radius: 12px;
    overflow: hidden;
}

/* Dividers */
hr {
    border-color: #EAECF2 !important;
}

/* Captions */
.stCaption {
    color: #9297A8 !important;
}

/* Alerts */
[data-testid="stAlert"] {
    border-radius: 11px;
}

/* Radio navigation */
[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 8px;
}

/* Hide Streamlit branding */
#MainMenu {
    visibility: hidden;
}

footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)



# ============================================================
# API FUNCTIONS
# ============================================================

def api_get(path, params=None):
    response = requests.get(
        f"{API_URL}{path}",
        params=params,
        timeout=REQUEST_TIMEOUT
    )
    response.raise_for_status()
    return response.json()


def api_post(path, payload):
    response = requests.post(
        f"{API_URL}{path}",
        json=payload,
        timeout=REQUEST_TIMEOUT
    )
    response.raise_for_status()
    return response.json()


def get_incidents(status=None, severity=None):
    params = {
        "limit": 100,
        "offset": 0
    }

    if status and status != "ALL":
        params["status"] = status

    if severity and severity != "ALL":
        params["severity"] = severity

    return api_get("/api/incidents", params)


def get_incident_details(incident_id):
    return api_get(f"/api/incidents/{incident_id}")

def get_incident_investigations(incident_id):
    response = api_get(
        f"/api/incidents/{incident_id}/investigations"
    )

    return response.get("investigations", [])


def get_application_health():
    try:
        response = requests.get(
            f"{APP_URL}/health",
            timeout=REQUEST_TIMEOUT
        )

        try:
            body = response.json()
        except ValueError:
            body = {"message": response.text[:300]}

        return {
            "reachable": True,
            "healthy": response.status_code == 200,
            "status_code": response.status_code,
            "details": body
        }

    except requests.RequestException as error:
        return {
            "reachable": False,
            "healthy": False,
            "status_code": None,
            "details": {"error": str(error)}
        }


def get_application_metrics():
    try:
        response = requests.get(
            f"{APP_URL}/metrics",
            timeout=REQUEST_TIMEOUT
        )
        response.raise_for_status()

        values = {}

        for family in text_string_to_metric_families(
            response.text
        ):
            for sample in family.samples:
                values[sample.name] = sample.value

        latency_sum = values.get(
            "sentinel_request_latency_seconds_sum", 0
        )

        latency_count = values.get(
            "sentinel_request_latency_seconds_count", 0
        )

        average_latency = (
            latency_sum / latency_count
            if latency_count > 0
            else 0
        )

        return {
            "available": True,
            "cpu": values.get(
                "sentinel_cpu_usage_percent"
            ),
            "memory": values.get(
                "sentinel_memory_usage_percent"
            ),
            "process_cpu": values.get(
                "sentinel_process_cpu_percent"
            ),
            "failure_active": values.get(
                "sentinel_failure_active"
            ),
            "average_latency": average_latency,
            "requests": values.get(
                "sentinel_requests_total"
            )
        }

    except Exception as error:
        return {
            "available": False,
            "error": str(error)
        }


# ============================================================
# HELPERS
# ============================================================

def format_datetime(value):
    if not value:
        return "N/A"

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
        return parsed.astimezone().strftime(
            "%d %b %Y, %I:%M:%S %p"
        )
    except (ValueError, TypeError):
        return str(value)


def display_status(status):
    colors = {
        "OPEN": "🔴",
        "RESOLVED": "🟢",
        "PENDING": "🟡",
        "APPROVED": "🟢",
        "REJECTED": "🔴",
        "INVALIDATED": "⚪",
        "EXPIRED": "⚪",
        "EXECUTED": "🟢",
        "FAILED": "🔴",
        "EXECUTING": "🟡"
    }

    return f"{colors.get(status, '⚪')} {status}"


def show_json_section(title, data):
    with st.expander(title):
        st.json(data if data is not None else {})


def get_all_approvals(incidents):
    approvals = []

    for incident in incidents:
        try:
            details = get_incident_details(
                incident["id"]
            )

            for approval in details.get("approvals", []):
                approvals.append(approval)

        except Exception:
            continue

    return approvals


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown("# 🛡️ SENTINEL")

    st.caption("AI-POWERED CLOUD OPERATIONS")

    st.divider()

    st.markdown("### Navigation")

    page = st.radio(
        "Select dashboard section",
        [
            "Overview",
            "Incidents",
            "AI Investigations",
            "Recovery Center"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown("### Connection")

    st.code(f"API: {API_URL}")
    st.code(f"APP: {APP_URL}")

    if st.button(
        "🔄 Refresh Dashboard",
        use_container_width=True
    ):
        st.rerun()

    st.caption(
        "Project Sentinel | TRIVORA 2026"
    )


# ============================================================
# HEADER
# ============================================================

st.markdown(
    '<p class="section-label">INTELLIGENT CLOUD OPERATIONS PLATFORM</p>',
    unsafe_allow_html=True
)

st.title("🛡️ Project Sentinel")

st.markdown(
    "AI-powered failure detection, evidence-based investigation "
    "and controlled infrastructure recovery."
)

st.divider()


# ============================================================
# LOAD GLOBAL DATA
# ============================================================

api_connected = False
api_status = "Disconnected"

try:
    api_info = api_get("/")
    api_connected = True
    api_status = api_info.get("status", "Connected")
except Exception as error:
    api_error = str(error)

health = get_application_health()
metrics = get_application_metrics()

try:
    incident_response = get_incidents()
    all_incidents = incident_response.get(
        "incidents", []
    )
    total_incidents = incident_response.get(
        "total", len(all_incidents)
    )
except Exception as error:
    all_incidents = []
    total_incidents = 0
    incidents_error = str(error)


open_incidents = [
    incident for incident in all_incidents
    if incident.get("status") == "OPEN"
]

resolved_incidents = [
    incident for incident in all_incidents
    if incident.get("status") == "RESOLVED"
]


# ============================================================
# LOAD ALL AI INVESTIGATIONS
# ============================================================

all_investigations = []
investigation_errors = []

for incident in all_incidents:
    incident_id = incident.get("id")

    if not incident_id:
        continue

    try:
        investigations = get_incident_investigations(
            incident_id
        )

        for investigation in investigations:
            investigation["incident_type"] = incident.get(
                "type", "UNKNOWN"
            )
            investigation["incident_status"] = incident.get(
                "status", "UNKNOWN"
            )

        all_investigations.extend(investigations)

    except Exception as error:
        investigation_errors.append(
            f"{incident_id}: {error}"
        )

total_investigations = len(all_investigations)




# ============================================================
# OVERVIEW PAGE
# ============================================================

if page == "Overview":

    st.markdown("""
        <div style="margin-bottom: 24px;">
            <h2 style="margin-bottom: 4px; font-weight: 700;">
                System Overview
            </h2>
            <p style="color: #8B8B9A; margin-top: 0;">
                Monitor your infrastructure and AI-driven investigations.
            </p>
        </div>
    """, unsafe_allow_html=True)

    # --------------------------------------------------------
    # SUMMARY METRIC CARDS
    # --------------------------------------------------------

    def overview_card(label, value, description, accent):
        st.markdown(f"""
            <div style="
                background: #FFFFFF;
                border: 1px solid #EAECF2;
                border-radius: 14px;
                padding: 20px;
                min-height: 125px;
            ">
                <div style="color: #9292A3; font-size: 13px;
                            font-weight: 600; margin-bottom: 12px;">
                    {label}
                </div>
                <div style="color: {accent}; font-size: 27px;
                            font-weight: 750; margin-bottom: 6px;">
                    {value}
                </div>
                <div style="color: #9292A3; font-size: 12px;">
                    {description}
                </div>
            </div>
        """, unsafe_allow_html=True)

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        overview_card(
            "SENTINEL API",
            "ONLINE" if api_connected else "OFFLINE",
            "Backend connectivity",
            "#16A36A" if api_connected else "#DC5353"
        )

    with col2:
        overview_card(
            "APPLICATION",
            "HEALTHY" if health["healthy"] else "UNHEALTHY",
            "Monitored application status",
            "#16A36A" if health["healthy"] else "#DC5353"
        )

    with col3:
        overview_card(
            "OPEN INCIDENTS",
            len(open_incidents),
            "Incidents requiring attention",
            "#DC8B35" if open_incidents else "#16A36A"
        )

    with col4:
        overview_card(
            "AI INVESTIGATIONS",
            total_investigations,
            "Recorded AI investigation reports",
            "#8B6CF6"
        )

    st.markdown("<div style='height: 24px;'></div>",
                unsafe_allow_html=True)

    # --------------------------------------------------------
    # LIVE APPLICATION METRICS
    # --------------------------------------------------------

    st.markdown("### Live Application Metrics")
    st.caption("Real-time resource utilization from the monitored application.")

    if metrics["available"]:

        cpu = metrics.get("cpu")
        memory = metrics.get("memory")
        process_cpu = metrics.get("process_cpu")
        latency = metrics.get("average_latency")

        a, b, c, d = st.columns(4)

        a.metric("CPU Usage",
                 f"{cpu:.2f}%" if cpu is not None else "N/A")

        b.metric("Memory Usage",
                 f"{memory:.2f}%" if memory is not None else "N/A")

        c.metric("Process CPU",
                 f"{process_cpu:.2f}%" if process_cpu is not None else "N/A")

        d.metric("Avg Request Latency",
                 f"{latency * 1000:.2f} ms" if latency is not None else "N/A")

        metric_names = ["CPU Usage", "Memory Usage", "Process CPU"]
        metric_values = [cpu, memory, process_cpu]

        chart_data = [
            {"Metric": name, "Usage (%)": value}
            for name, value in zip(metric_names, metric_values)
            if value is not None
        ]

        if chart_data:

            fig = px.bar(
                chart_data,
                x="Metric",
                y="Usage (%)",
                color="Metric",
                text_auto=".1f",
                color_discrete_sequence=[
                    "#8B6CF6", "#A78BFA", "#C4B5FD"
                ]
            )

            fig.update_layout(
                template="plotly_white",
                title="Resource Utilization",
                showlegend=False,
                yaxis_title="Usage (%)",
                xaxis_title="",
                height=320,
                margin=dict(l=10, r=10, t=55, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )

            fig.update_traces(
                marker_line_width=0,
                textposition="outside"
            )

            st.plotly_chart(fig, use_container_width=True)

        failure_active = metrics.get("failure_active")

        st.markdown("#### Failure Injection Status")

        if failure_active is None:
            st.info("Failure injection metric unavailable.")
        elif failure_active >= 1:
            st.error("Simulated failure is currently active.")
        else:
            st.success("No simulated failure detected.")

    else:
        st.warning(
            "Application metrics unavailable: "
            + metrics.get("error", "Unknown error")
        )

    st.markdown("<div style='height: 20px;'></div>",
                unsafe_allow_html=True)

    # --------------------------------------------------------
    # INCIDENT ANALYTICS
    # --------------------------------------------------------

    st.markdown("### Incident Analytics")
    st.caption("Understand incident distribution and system reliability.")

    a, b, c = st.columns(3)

    a.metric("Total Incidents", total_incidents)
    b.metric("Open Incidents", len(open_incidents))
    c.metric("Resolved Incidents", len(resolved_incidents))

    if all_incidents:

        severity_counts = {}

        for incident in all_incidents:
            severity = incident.get("severity", "UNKNOWN")
            severity_counts[severity] = (
                severity_counts.get(severity, 0) + 1
            )

        left, right = st.columns([1, 1.5])

        with left:

            fig = px.pie(
                names=list(severity_counts.keys()),
                values=list(severity_counts.values()),
                hole=0.62,
                color_discrete_sequence=[
                    "#8B6CF6", "#A78BFA",
                    "#C4B5FD", "#DDD6FE"
                ]
            )

            fig.update_layout(
                template="plotly_white",
                title="Incidents by Severity",
                height=340,
                margin=dict(l=10, r=10, t=55, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=-0.15
                )
            )

            st.plotly_chart(fig, use_container_width=True)

        with right:

            st.markdown("#### Recent Incidents")

            for incident in all_incidents[:5]:

                with st.container(border=True):

                    left, right = st.columns([4, 1])

                    left.markdown(
                        f"**{incident.get('type', 'Unknown')}**"
                    )

                    left.caption(
                        f"ID: {incident.get('id')}"
                    )

                    right.write(
                        display_status(
                            incident.get("status", "UNKNOWN")
                        )
                    )

                    st.caption(
                        f"Severity: {incident.get('severity', 'UNKNOWN')} "
                        f"| Occurrences: {incident.get('occurrences', 0)}"
                    )

    else:
        st.success(
            "No incidents found in the current API response."
        )


# ============================================================
# INCIDENTS PAGE
# ============================================================


elif page == "Incidents":

    st.subheader("Incident Management")

    f1, f2 = st.columns(2)

    with f1:
        status_filter = st.selectbox(
            "Incident Status",
            ["ALL", "OPEN", "RESOLVED"]
        )

    with f2:
        severity_filter = st.selectbox(
            "Severity",
            ["ALL", "CRITICAL", "HIGH", "MEDIUM", "LOW"]
        )

    try:
        response = get_incidents(
            status_filter,
            severity_filter
        )

        incidents = response.get("incidents", [])

        st.caption(
            f"Showing {response.get('returned', len(incidents))} "
            f"of {response.get('total', len(incidents))} incidents"
        )

        if not incidents:
            st.info("No incidents match these filters.")

        for incident in incidents:

            with st.expander(
                f"{incident.get('type')} | "
                f"{incident.get('severity')} | "
                f"{incident.get('status')}"
            ):

                st.write("**Incident ID**")
                st.code(incident.get("id", ""))

                a, b, c = st.columns(3)

                a.metric(
                    "Severity",
                    incident.get("severity", "N/A")
                )

                b.metric(
                    "Status",
                    incident.get("status", "N/A")
                )

                c.metric(
                    "Occurrences",
                    incident.get("occurrences", 0)
                )

                st.write(
                    "**Started:**",
                    format_datetime(
                        incident.get("started_at")
                    )
                )

                st.write(
                    "**Last Seen:**",
                    format_datetime(
                        incident.get("last_seen_at")
                    )
                )

                st.write(
                    "**Resolved:**",
                    format_datetime(
                        incident.get("resolved_at")
                    )
                )

                if st.button(
                    "View Full Incident Details",
                    key=f"incident_{incident['id']}"
                ):
                    st.session_state[
                        "selected_incident"
                    ] = incident["id"]

                selected = st.session_state.get(
                    "selected_incident"
                )

                if selected == incident["id"]:

                    try:
                        details = get_incident_details(
                            incident["id"]
                        )

                        show_json_section(
                            "Complete Incident Record",
                            details.get("incident")
                        )

                        show_json_section(
                            "Incident Events",
                            details.get("events", [])
                        )

                        show_json_section(
                            "Recovery Approvals",
                            details.get("approvals", [])
                        )

                    except Exception as error:
                        st.error(str(error))

    except Exception as error:
        st.error(f"Unable to load incidents: {error}")


# ============================================================
# AI INVESTIGATIONS PAGE
# ============================================================

elif page == "AI Investigations":

    st.subheader("AI Investigation Center")

    try:
        response = get_incidents()
        incidents = response.get("incidents", [])

        if not incidents:
            st.info("No incident records available.")
        else:

            incident_options = {
                (
                    f"{item.get('type')} | "
                    f"{item.get('id')}"
                ): item["id"]
                for item in incidents
            }

            selected_label = st.selectbox(
                "Select an incident",
                list(incident_options.keys())
            )

            incident_id = incident_options[
                selected_label
            ]

            investigations = get_incident_investigations(
                incident_id
            )

            st.markdown("### Investigation History")

            st.metric(
                "Total Investigations",
                len(investigations)
            )

            if not investigations:
                st.info(
                    "No AI investigations are recorded "
                    "for this incident."
                )

            for investigation in reversed(
                investigations
            ):

                stage = investigation.get(
                    "stage", "unknown"
                )

                with st.expander(
                    f"{stage.upper()} INVESTIGATION | "
                    f"{format_datetime(investigation.get('investigated_at'))}"
                ):

                    st.write(
                        "**Investigation ID:**",
                        investigation.get("investigation_id")
                    )

                    st.write(
                        "**Model:**",
                        investigation.get("model", "N/A")
                    )

                    report = investigation.get(
                        "report", {}
                    )

                    st.markdown("#### AI Investigation Report")
                    st.json(report)

                    usage = investigation.get(
                        "usage"
                    )

                    if usage:
                        st.markdown("#### Token Usage")
                        st.json(usage)

    except Exception as error:
        st.error(
            f"Unable to load AI investigation history: {error}"
        )


# ============================================================
# RECOVERY CENTER
# ============================================================

elif page == "Recovery Center":

    st.subheader("Human-Controlled Recovery Center")

    st.warning(
        "Recovery operations can affect the running Docker "
        "container. Review the incident and approval before "
        "executing any recovery."
    )

    try:
        response = get_incidents()
        incidents = response.get("incidents", [])

        approvals = get_all_approvals(incidents)

        if approvals:

            st.markdown("### Recovery Approval History")

            for approval in reversed(approvals):

                approval_id = approval.get(
                    "approval_id"
                )

                status = approval.get(
                    "status", "UNKNOWN"
                )

                with st.expander(
                    f"{approval.get('action')} | "
                    f"{display_status(status)}"
                ):

                    st.write(
                        "**Approval ID:**",
                        approval_id
                    )

                    st.write(
                        "**Incident ID:**",
                        approval.get("incident_id")
                    )

                    st.write(
                        "**Target:**",
                        approval.get("target")
                    )

                    st.write(
                        "**Requested:**",
                        format_datetime(
                            approval.get("requested_at")
                        )
                    )

                    st.write(
                        "**Expires:**",
                        format_datetime(
                            approval.get("expires_at")
                        )
                    )

                    if status == "PENDING":

                        st.markdown(
                            "#### Human Decision"
                        )

                        reason = st.text_input(
                            "Decision reason",
                            key=f"reason_{approval_id}"
                        )

                        a, b = st.columns(2)

                        if a.button(
                            "Approve",
                            key=f"approve_{approval_id}"
                        ):
                            try:
                                result = api_post(
                                    f"/api/recovery-approvals/{approval_id}/decision",
                                    {
                                        "approved": True,
                                        "decided_by": "sentinel-dashboard-operator",
                                        "reason": reason
                                    }
                                )

                                st.success(
                                    f"Approval updated: {result}"
                                )
                                st.rerun()

                            except Exception as error:
                                st.error(str(error))

                        if b.button(
                            "Reject",
                            key=f"reject_{approval_id}"
                        ):
                            try:
                                result = api_post(
                                    f"/api/recovery-approvals/{approval_id}/decision",
                                    {
                                        "approved": False,
                                        "decided_by": "sentinel-dashboard-operator",
                                        "reason": reason
                                    }
                                )

                                st.success(
                                    f"Approval updated: {result}"
                                )
                                st.rerun()

                            except Exception as error:
                                st.error(str(error))

                    elif status == "APPROVED":

                        st.markdown(
                            "#### Execute Approved Recovery"
                        )

                        st.write(
                            "This operation will actually restart "
                            "the authorized monitored Docker container."
                        )

                        confirmed = st.checkbox(
                            "I understand that this will restart "
                            "sentinel-monitored-app.",
                            key=f"confirm_{approval_id}"
                        )

                        if st.button(
                            "Execute Recovery",
                            key=f"execute_{approval_id}",
                            disabled=not confirmed,
                            type="primary"
                        ):

                            try:
                                result = api_post(
                                    f"/api/recovery-approvals/{approval_id}/execute",
                                    {}
                                )

                                if result.get("success"):
                                    st.success(
                                        "Recovery executed successfully."
                                    )
                                    st.json(result)
                                else:
                                    st.error(
                                        "Recovery failed or was rejected."
                                    )
                                    st.json(result)

                                st.rerun()

                            except Exception as error:
                                st.error(
                                    f"Recovery execution failed: {error}"
                                )

        else:
            st.info(
                "No recovery approvals are available."
            )

        st.divider()

        st.markdown("### Request New Recovery Approval")

        open_incidents = [
            incident for incident in incidents
            if incident.get("status") == "OPEN"
        ]

        if not open_incidents:

            st.info(
                "No OPEN incidents are available for recovery approval."
            )

        else:

            incident_options = {
                f"{item.get('type')} | {item.get('id')}":
                item["id"]
                for item in open_incidents
            }

            selected = st.selectbox(
                "Select an open incident",
                list(incident_options.keys())
            )

            if st.button(
                "Request Container Restart Approval",
                type="primary"
            ):

                try:
                    incident_id = incident_options[
                        selected
                    ]

                    result = api_post(
                        f"/api/incidents/{incident_id}/recovery-approvals",
                        {
                            "action": "restart_container"
                        }
                    )

                    st.success(
                        "Recovery approval request created."
                    )
                    st.json(result)

                    st.rerun()

                except Exception as error:
                    st.error(
                        f"Unable to create approval: {error}"
                    )

    except Exception as error:
        st.error(
            f"Unable to load recovery information: {error}"
        )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "PROJECT SENTINEL | AI-POWERED CLOUD FAILURE DETECTION "
    "AND CONTROLLED RECOVERY"
)

st.caption(
    f"Last dashboard refresh: "
    f"{datetime.now().astimezone().strftime('%d %b %Y %I:%M:%S %p')}"
)
