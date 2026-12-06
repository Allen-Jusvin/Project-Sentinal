
import time
import threading

import psutil

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST
)
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


app = FastAPI(
    title="Sentinel Monitored Application",
    version="1.0.0"
)


# -------------------------------
# Application State
# -------------------------------

failure_active = threading.Event()
failure_lock = threading.Lock()


# -------------------------------
# Prometheus Metrics
# -------------------------------

REQUEST_COUNT = Counter(
    "sentinel_requests_total",
    "Total application requests",
    ["method", "endpoint", "status"]
)

REQUEST_LATENCY = Histogram(
    "sentinel_request_latency_seconds",
    "Application request latency",
    ["endpoint"]
)

CPU_USAGE = Gauge(
    "sentinel_cpu_usage_percent",
    "System CPU utilization percentage"
)

MEMORY_USAGE = Gauge(
    "sentinel_memory_usage_percent",
    "System memory utilization percentage"
)

PROCESS_CPU = Gauge(
    "sentinel_process_cpu_percent",
    "Application process CPU utilization"
)

FAILURE_STATUS = Gauge(
    "sentinel_failure_active",
    "Whether the simulated failure is active"
)


# -------------------------------
# Request Monitoring Middleware
# -------------------------------

class MonitoringMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request, call_next):

        start = time.perf_counter()

        try:
            response = await call_next(request)

        except Exception:
            raise

        finally:
            elapsed = time.perf_counter() - start

            endpoint = request.url.path

            REQUEST_LATENCY.labels(
                endpoint=endpoint
            ).observe(elapsed)

        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=request.url.path,
            status=response.status_code
        ).inc()

        return response


app.add_middleware(MonitoringMiddleware)


# -------------------------------
# Root Endpoint
# -------------------------------

@app.get("/")
def home():

    return {
        "application": "Sentinel Target Application",
        "message": "Application is running"
    }


# -------------------------------
# Health Endpoint
# -------------------------------

@app.get("/health")
def health():

    if failure_active.is_set():

        return JSONResponse(
            status_code=503,
            content={
                "status": "degraded",
                "reason": "Simulated CPU overload"
            }
        )

    return {
        "status": "healthy"
    }


# -------------------------------
# Metrics Endpoint
# -------------------------------

@app.get("/metrics")
def metrics():

    CPU_USAGE.set(psutil.cpu_percent(interval=None))

    MEMORY_USAGE.set(
        psutil.virtual_memory().percent
    )

    PROCESS_CPU.set(
        psutil.Process().cpu_percent(interval=None)
    )

    FAILURE_STATUS.set(
        1 if failure_active.is_set() else 0
    )

    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )


# -------------------------------
# Failure Simulation
# -------------------------------

class FailureRequest(BaseModel):

    duration: int = Field(
        default=10,
        ge=1,
        le=45
    )


def consume_cpu(duration):

    end_time = time.monotonic() + duration

    while time.monotonic() < end_time:

        # Controlled CPU-intensive operation
        _ = sum(i * i for i in range(1000))

    failure_active.clear()


@app.post("/simulate-failure")
def simulate_failure(request: FailureRequest):

    with failure_lock:

        if failure_active.is_set():

            raise HTTPException(
                status_code=409,
                detail="A failure simulation is already running"
            )

        failure_active.set()

    worker = threading.Thread(
        target=consume_cpu,
        args=(request.duration,),
        daemon=True
    )

    worker.start()

    return {
        "message": "CPU overload simulation started",
        "duration_seconds": request.duration
    }


# -------------------------------
# Application Startup
# -------------------------------

@app.on_event("startup")
def startup():

    psutil.cpu_percent(interval=None)
    psutil.Process().cpu_percent(interval=None)

    print("Sentinel target application started")
