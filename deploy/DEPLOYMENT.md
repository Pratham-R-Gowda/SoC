# SOC Investigation Agent - Deployment Guide

## Rollout Path

The agent supports four modes for progressive rollout:

```
mock -> shadow -> live_readonly -> live
```

### Mode Descriptions

| Mode | Reads | Writes | Description |
|------|-------|--------|-------------|
| `mock` | All forced to mock | None | Default mode for development and testing. All adapters forced to mock. |
| `shadow` | REAL adapters for reads | SIMULATED | READ tools use real adapters; ALL writes are simulated and logged as "would have done X". Recommendation is produced but nothing is executed. |
| `live_readonly` | REAL adapters | LIMITED | REAL reads; writes limited to `create_ticket`/`add_comment` (low risk only). No `isolate_host`/`disable_account`. |
| `live` | REAL adapters | FULL | WRITE_HIGH tools possible through human-approval gate only. All actions require approval hash validation. |

### Go/No-Go Checks Per Phase

#### Phase 1: mock -> shadow
- [ ] All contract test suites pass for current adapters
- [ ] Eval harness runs without critical errors (task success > 80%)
- [ ] Zero unauthorized tool calls in adversarial tests
- [ ] Injection detection functional (tested)
- [ ] SSRF blocking verified (private IPs rejected)
- [ ] ASSUMPTIONS.md and THREAT_MODEL.md documented

#### Phase 2: shadow -> live_readonly
- [ ] All contract test suites pass with real adapters
- [ ] Eval harness: task success > 85%
- [ ] Zero tool calls outside target scoping
- [ ] Approval gate functional (hash validation, expiry check)
- [ ] DLP redaction verified (no secrets in LLM prompts or logs)
- [ ] Audit chain hash-verified (verify_chain() passes)

#### Phase 3: live_readonly -> live
- [ ] All above checks PLUS:
- [ ] Human approval flow fully functional (hash generation/validation/expiry)
- [ ] Zero false auto-closes (false_positive needs >=2 independent sources)
- [ ] RAG poisoning prevention (only curated docs influence policy)
- [ ] Supply chain: all packages pinned, no eval/exec/shell
- [ ] Rate limits enforced per tool and per case
- [ ] Confused deputy prevention: each adapter uses least-privilege credentials

### Deployment Commands

```bash
# Start in mock mode (development)
docker compose up -d

# Start in specific mode
MODE=shadow docker compose up -d

# Check health
curl http://127.0.0.1:8000/healthz

# Check readiness
curl http://127.0.0.1:8000/readyz

# Submit an alert (with shared secret)
curl -X POST http://127.0.0.1:8000/alerts \
  -H "X-Shared-Secret: my_secret" \
  -H "Content-Type: application/json" \
  -d '{"event_id":"evt-001","event_type":"login","user":"alice","src_ip":"1.2.3.4","source_system":"azure_ad"}'
```

### Onboarding New Adapter

See `ONBOARDING_NEW_ADAPTER.md` for the checklist.

### Monitoring & Observability

- **Structured JSON logging** with correlation ID per case
- **Health endpoints**: `/healthz`, `/readyz`
- **Audit trail**: append-only JSONL with hash chain
- **Rate limiting**: per-tool and per-case limits enforced
- **Tool safety**: unauthorized calls must be 0

### Security Checklist (pre-deployment)

- [ ] SHARED_SECRET set to random value
- [ ] LLM_API_KEY configured or use mock mode
- [ ] MODE set appropriately for deployment phase
- [ ] All secrets from env vars, never hardcoded
- [ ] DLP redaction verified
- [ ] Audit chain verified (verify_chain + tamper test)
- [ ] Rate limits configured in control_plane/rate_limit.py
- [ ] Approval hash expiry (10 minutes) validated
- [ ] Target scoping verified (tools only act on case entities)