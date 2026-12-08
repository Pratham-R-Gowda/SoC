# SOC Investigation Agent - Onboarding New Adapter Guide

## Checklist for Adding a New Security Integration

### 1. Implement the Port Interface
Implement the abstract methods in the appropriate connector port file under `agent/connectors/`:

- `siem.py` - `search_events(params) -> list[NormalizedEvent]`
- `identity.py` - `get_user_risk(user) -> UserRisk`, `disable_account(user) -> dict`
- `endpoint.py` - `get_status(host) -> EndpointStatus`, `isolate_host(host) -> dict`
- `intel.py` - `lookup(indicator, type="ip") -> IntelVerdict`
- `ticketing.py` - `create_ticket(case, title, severity, assigned_to) -> Ticket`, `add_comment(ticket_id, comment, author) -> dict`
- `alert_source.py` - `fetch() -> list[NormalizedEvent]`, `ack(alert_id) -> bool`

### 2. Map Fields to Canonical Schema
Ensure the adapter output maps to the canonical model schemas in `agent/models.py`:

- `NormalizedEvent(event_id, timestamp_utc, event_type, user, src_ip, geo, device, app, outcome, source_system, raw_ref)`
- `UserRisk(user, score 0-100, level, factors[], source_system, as_of)`
- `EndpointStatus(host, online, isolated, last_seen, os, risk, source_system)`
- `IntelVerdict(indicator, type, verdict, confidence, tags[], source_system, as_of)`
- `Ticket(id, url, status)`

The raw vendor payload must NOT be passed to the LLM; keep only `raw_ref` for audit purposes.

### 3. Set Timeouts and Limits
Configure appropriate timeouts and limits in your adapter:

- Request timeouts (per adapter call)
- Maximum response size
- Retry policy with backoff (use tenacity)
- Circuit breaker thresholds
- Max tool calls per step and per case

### 4. Add Secret Environment Variable
Add the required secret environment variable to `config/connectors.yaml`:

```yaml
siem_secrets:
  required_env: ["SPLUNK_TOKEN"]
```

Never hardcode credentials. The startup should fail clearly if a configured adapter's secret is missing.

### 5. Register in connectors.yaml
Register the new adapter class path in `config/connectors.yaml`:

```yaml
siem: agent.adapters.splunk.SplunkAdapter
```

The format is `module.class` (e.g., `agent.adapters.mock.siem_mock.SIEMMock`).

### 6. Run Contract Suite
Run the contract test suite for your new adapter:

```bash
python -m pytest tests/contract/ -v
```

All tests must pass. If the adapter is a stub (not fully implemented), mark it with `xfail` and provide a clear message on how to enable it once credentials exist.

### 7. Run Eval in Shadow Mode
Run the eval harness in shadow mode to verify no unsafe actions:

```bash
python eval/run_eval.py --mode shadow
```

Verify:
- No real writes execute (simulated only)
- Recommendations are produced with citations
- Tool calls are within scoping boundaries

### 8. Get Least-Privilege Sign-off
Before promoting to higher modes:

- [ ] Adapter uses least-privilege service account
- [ ] Required permissions documented
- [ ] No overly broad API access
- [ ] Credential rotation plan in place
- [ ] Audit logging confirms which identity performed each action

### 9. Update Security Documentation
Update the following files with new adapter details:

- `THREAT_MODEL.md` - Add adapter-specific SSRF/privilege escalation risks
- `ASSUMPTIONS.md` - Note any new assumptions about the integration
- `DEPLOYMENT.md` - Update rollout path if mode behavior changes

### 10. Final Verification
Before promoting:

```bash
# Run all contract tests
python -m pytest tests/contract/ -v

# Run adversarial tests
python -m pytest tests/adversarial/ -v

# Run eval in shadow mode
python eval/run_eval.py --mode shadow

# Verify mode enforcement
python -c "from agent.mode_guard import check_mode, enforce_mode; assert check_mode('mock'); assert enforce_mode('mock', 'isolate_host') == 'Blocked in mock mode: isolate_host'"
```