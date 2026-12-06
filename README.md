# 🛡️ Project Sentinel

### AI-Powered Application Monitoring, Incident Investigation & Human-Approved Recovery

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit)](https://streamlit.io/)
[![Docker](https://img.shields.io/badge/Containerized-Docker-2496ED?logo=docker)](https://www.docker.com/)
[![License](https://img.shields.io/badge/License-MIT-lightgrey.svg)](LICENSE)

**Project Sentinel** is an AI-powered application monitoring and incident management platform designed to detect application issues, investigate incidents using collected evidence, and support controlled recovery through human approval.

Instead of simply reporting that an application is unhealthy, Sentinel aims to understand what happened, collect supporting evidence, generate an investigation, and provide an operator with recovery options.

---

## 🚀 Overview

Modern applications can experience failures caused by resource exhaustion, unhealthy services, unexpected process behavior, and other runtime problems.

Traditional monitoring systems primarily focus on metrics and alerts. Investigating the actual cause of an incident often requires developers or operators to manually inspect logs, metrics, and application behavior.

**Sentinel brings these activities into one workflow.**

The platform combines:

1. Application and system monitoring.
2. Incident detection and lifecycle management.
3. Evidence collection and storage.
4. AI-assisted incident investigation.
5. Recovery recommendations and approval workflows.
6. A centralized operational dashboard.

### Core Principle

**AI-assisted decisions with human-controlled recovery.**

Sentinel is designed to use AI to assist with investigation while keeping recovery actions subject to an explicit approval workflow.

---

## ✨ Key Features

### 1. Application Monitoring

- Monitors the health of a deployed application.
- Collects system and process-level resource metrics.
- Tracks application health and runtime behavior.
- Identifies abnormal conditions using configurable thresholds.
- Maintains monitoring snapshots associated with incidents.

### 2. Incident Management

- Creates incidents when monitored conditions indicate a problem.
- Tracks incident status and lifecycle.
- Maintains incident-related events.
- Associates monitoring evidence with relevant incidents.
- Supports incident resolution tracking.

### 3. AI-Powered Investigation

Sentinel uses an AI integration to assist with incident analysis.

The investigation workflow can:

- Retrieve evidence associated with an incident.
- Analyze collected monitoring information.
- Generate investigation findings.
- Maintain investigation stages and results.
- Store investigation reports for later review.

The goal is to make investigations evidence-oriented rather than relying only on unsupported AI-generated assumptions.

### 4. Evidence Collection

Evidence is an important part of the investigation process.

Sentinel maintains monitoring snapshots and incident-related information so that investigation results can be connected to recorded application behavior.

### 5. Human-Approved Recovery

Sentinel includes a recovery approval workflow designed to prevent recovery actions from being executed without authorization.

The workflow includes:

- Recovery approval requests.
- Approval and rejection decisions.
- Operator identification.
- Decision reasons.
- Recovery execution integration.
- Recovery status tracking.

**AI-assisted investigation does not mean unrestricted autonomous execution.** Recovery is controlled through an explicit approval process.

### 6. Operational Dashboard

The Streamlit dashboard provides a centralized interface for monitoring and managing the platform.

Dashboard sections include:

- **Overview** — operational status and system metrics.
- **Incidents** — incident information and lifecycle.
- **AI Investigations** — investigation activity and results.
- **Recovery Center** — recovery requests and approval management.

---

## ⚙️ Getting Started

### Prerequisites

Make sure the following tools are installed:

- Python 3.11 or later
- Git
- Docker Desktop
- A code editor such as Visual Studio Code
- An Adaption API key for AI investigation functionality

### 1. Clone the Repository

```bash
git clone https://github.com/Allen-Jusvin/Project-Sentinal.git
```

Navigate into the project directory:

```bash
cd Project-Sentinal
```

### 2. Create a Virtual Environment

**Windows PowerShell:**

```powershell
python -m venv venv
```

Activate it:

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, you can use the environment's Python executable directly:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Install Dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create your local `.env` file from the example:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure the required values.

```env
ADAPTION_API_KEY=your_api_key_here
ADAPTION_MODEL=deepseek-v4-flash

APP_ENV=development
DATABASE_URL=sqlite:///./sentinel.db

ANOMALY_THRESHOLD=3.0
MONITOR_INTERVAL=5
```

**Important:** Never commit your actual `.env` file or API keys to GitHub.

---

## ▶️ Running the Platform

Sentinel includes a backend API, a monitored application, and a Streamlit dashboard.

The configured development ports are:

| Service | Port | Local URL |
|---|---:|---|
| Sentinel API | 8000 | http://127.0.0.1:8000 |
| Monitored Application | 8001 | http://127.0.0.1:8001 |
| Streamlit Dashboard | 8501 | http://127.0.0.1:8501 |

### Dashboard

From the project root, run:

```powershell
python -m streamlit run dashboard/app.py
```

Open:

http://127.0.0.1:8501

### Backend and Monitored Application

The backend and monitored application are designed to run as separate services. The deployment configuration is maintained in the `deployment/` directory.

Use the Docker configuration provided there to start the services.

Verify the monitored application health endpoint:

```powershell
Invoke-RestMethod http://127.0.0.1:8001/health
```

Expected response:

```text
status
------
healthy
```

The Sentinel API's interactive documentation, when the API is running, is available at:

http://127.0.0.1:8000/docs

---

## 🧪 Testing

Sentinel includes tests for validating important application workflows.

Run the test suite from the project root:

```powershell
python -m pytest
```

To run the evidence-based investigation test:

```powershell
python -m tests.test_evidence_investigator
```

For Python syntax validation, use:

```powershell
python -m compileall sentinel
```

---

## 🔐 Security Considerations

Security and controlled execution are important design considerations.

- API keys and sensitive configuration are stored in environment variables.
- `.env` is excluded from version control.
- The local SQLite database is excluded from version control.
- Recovery operations use an explicit approval workflow.
- Recovery decisions maintain operator and decision information.
- Investigation findings should be interpreted in the context of collected evidence.

**Note:** This project is under active development. It should be evaluated and hardened before being used in production environments.

---

## 🛣️ Future Improvements

Potential areas for further development include:

- More advanced anomaly detection.
- Expanded monitoring integrations.
- Richer investigation evidence and correlation.
- Additional recovery actions and safeguards.
- Improved incident analytics.
- Authentication and role-based access control.
- Audit logging and operational observability.
- Production deployment and scalability improvements.

---

## 🤝 Contributing

Contributions, suggestions, and feedback are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Run the relevant tests.
5. Submit a pull request.

---

## 📄 License

No license has been specified yet. Licensing terms will be added when the project license is selected.

---

## 👨‍💻 Author

**Allen Jusvin**

GitHub: [@Allen-Jusvin](https://github.com/Allen-Jusvin)

Project Repository: [Project-Sentinal](https://github.com/Allen-Jusvin/Project-Sentinal)

---

<p align="center">
  <b>Project Sentinel</b><br>
  Monitor. Investigate. Recover. — With Human Control.
</p>
