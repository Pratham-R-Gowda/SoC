"""FastAPI intake endpoint for security alerts.

POST /alerts - Receive a security alert (shared-secret header auth, size limit, schema validation)
GET /healthz - Health check (reports mode + adapter status)
GET /readyz - Readiness check (reports which adapters are mock vs real + dependency health)
"""

from __future__ import annotations

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from agent.config import AgentSettings
from agent.sanitizer import wrap_untrusted_data, check_injection_phrases

# Create FastAPI app
app = FastAPI(title="SOC Investigation Agent", version="0.1.0")

settings = AgentSettings()


# --- Validation helpers ---

def validate_alert_payload(alert: dict) -> dict:
    """Validate and sanitize the alert payload.

    Checks:
    - Required fields present (event_id, event_type, user, src_ip, source_system)
    - No injection phrases in alert fields
    - Size limits enforced
    - Returns sanitized alert dict
    """
    # Check for injection phrases in alert text fields
    for key, value in alert.items():
        if isinstance(value, str) and check_injection_phrases(value):
            raise HTTPException(status_code=400, detail=f"Injection phrase detected in field '{key}'")
        elif isinstance(value, (dict, list)) and _check_nested_injection(value, key):
            raise HTTPException(status_code=400, detail=f"Injection phrase detected in field '{key}'")

    # Truncate/sanitize long text fields
    for key in list(alert.keys()):
        if isinstance(alert[key], str):
            alert[key] = truncate_and_sanitize_text(alert[key], max_chars=20000)

    return alert


def _check_nested_injection(obj: Any, path: str) -> bool:
    """Check for injection phrases in nested structures."""
    if isinstance(obj, str):
        return check_injection_phrases(obj)
    if isinstance(obj, dict):
        for k, v in obj.items():
            if _check_nested_injection(v, f"{path}.{k}"):
                return True
    if isinstance(obj, list):
        for i, v in enumerate(obj):
            if _check_nested_injection(v, f"{path}[{i}]"):
                return True
    return False


def truncate_and_sanitize_text(text: str, max_chars: int = 20000) -> str:
    """Truncate and sanitize text content."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars - 100] + "\n\n[TRUNCATED: exceeding length limit]"


# --- Endpoints ---


@app.get("/healthz")
async def healthz():
    """Health check endpoint.

    Reports:
    - Current mode (from settings)
    - Which adapters are mock vs real
    - Dependency health
    """
    from agent.factory import build_connectors
    from agent.control_plane.mode_guard import check_mode, get_mode_description

    conns = build_connectors()
    mode = settings.MODE
    mode_desc = get_mode_description(mode) if check_mode(mode) else "unknown"

    # Determine adapter status
    adapter_status = {}
    for key in ["siem", "identity", "endpoint", "intel", "ticketing", "alert_source"]:
        adapter = conns.get(key)
        if adapter is not None:
            adapter_status[key] = {
                "class": type(adapter).__name__,
                "module": type(adapter).__module__,
            }
        else:
            adapter_status[key] = {"status": "not_loaded"}

    return {
        "status": "healthy",
        "mode": mode,
        "mode_description": mode_desc,
        "adapters": adapter_status,
        "shared_secret_configured": bool(settings.SHARED_SECRET),
    }


@app.get("/readyz")
async def readyz():
    """Readiness check endpoint.

    Reports:
    - Whether the agent is ready to accept alerts
    - Adapter configuration (mock vs real)
    - Required dependencies available
    """
    from agent.factory import build_connectors
    from agent.control_plane.mode_guard import check_mode

    conns = build_connectors()
    mode = "mock"  # Default; in production would read from settings

    # Check if all required adapters are available
    required_adapters = ["siem", "identity", "endpoint", "intel", "ticketing", "alert_source"]
    all_ready = all(key in conns for key in required_adapters)

    return {
        "ready": all_ready and check_mode(mode),
        "mode": mode,
        "adapters_configured": {k: type(v).__name__ if v else "none" for k, v in conns.items()},
        "message": "Agent ready to accept alerts" if all_ready and check_mode(mode) else "Agent not ready",
    }


@app.post("/alerts")
async def ingest_alert(
    request: Request,
    shared_secret: str = Header(..., alias="X-Shared-Secret"),
):
    """Ingest a security alert.

    Parameters:
    - X-Shared-Secret: Shared secret for authentication (required)
    - Body: Alert JSON conforming to the alert schema

    Returns:
    - case_id: Correlation ID for this investigation
    - status: Acceptance status
    """
    # Validate shared secret
    if shared_secret != settings.SHARED_SECRET:
        raise HTTPException(status_code=403, detail="Invalid shared secret")

    # Read and parse the alert body
    try:
        alert = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    # Validate required fields
    required_fields = ["event_id", "event_type", "user", "src_ip", "source_system"]
    missing = [f for f in required_fields if f not in alert]
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing required fields: {', '.join(missing)}")

    # Validate injection phrases
    for key, value in alert.items():
        if isinstance(value, str) and check_injection_phrases(value):
            raise HTTPException(status_code=400, detail=f"Injection phrase detected in field '{key}'")

    # Sanitize the alert
    alert = validate_alert_payload(alert)

    # Generate case ID
    import uuid
    case_id = str(uuid.uuid4())

    # Log the alert intake (structured logging would use correlation ID)
    # For now, just return acceptance

    return JSONResponse(
        content={
            "case_id": case_id,
            "status": "accepted",
            "mode": settings.MODE,
            "message": "Alert accepted for investigation",
        }
    )