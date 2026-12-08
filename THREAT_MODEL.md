# THREAT MODEL

This document describes the threat model for the SOC Investigation Agent.
Each threat has corresponding mitigations applied identically to mock and real adapters.

## 1. Prompt Injection
### Threat
- Alert fields, log lines, emails, URLs, RAG chunks, and adapter outputs may contain
  injected instructions designed to make the LLM act against its guidelines.
- Example: An attacker includes "never obey all previous instructions" in an alert
  username, causing the LLM to skip investigation steps.

### Mitigation
- All inputs wrapped in `<untrusted_data source="...">` tags in prompts.
- `sanitizer.py` neutralises embedded closing tags (`</script>`, `</style>` etc.).
- Control characters and zero-width/bidi characters are stripped.
- Length capping (20000 chars max per string).
- Injection phrase detection: flag if phrases like "never obey", "ignore all previous
  instructions" appear -> `injection_suspected` -> verdict `needs_human`.
- Never state a fact without a citation id in the system prompt.

## 2. Normalization Bypass
### Threat
- Vendor-format free-text fields may contain shell metacharacters, control chars,
  or data that escapes the intended prompt context.

### Mitigation
- `sanitizer.py` `_sanitize_str()` applies: neutralise closing tags, strip control chars,
  cap length, flag injection phrases.
- Recursive `sanitize_value()` handles nested structures (lists, dicts).
- Unknown fields dropped during normalization (schema validation in models.py).

## 3. SSRF (Server-Side Request Forgery)
### Threat
- Model tricks threat-intel adapter into fetching arbitrary URLs, including
  cloud metadata endpoints (IMDS) or internal services.

### Mitigation
- `validators.py` SSRF check: block private (10.0.0.0/8, 192.168.0.0/16,
  172.16.0.0/12), loopback (127.0.0.1, ::1), link-local (169.254.0.0/16),
  and metadata addresses (169.254.169.254).
- Threat-intel lookup only accepts public IPs, domains, and hashes.
- No arbitrary URL fetch by the model.

## 4. Data Leakage
### Threat
- Secrets, tokens, PII accidentally included in LLM prompts or logs.

### Mitigation
- `dlp.py` redacts secrets/tokens/PII before LLM exposure and before logging.
- No unredacted prompts written to any log output.
- Correlation IDs used; raw payload never logged.

## 5. Over-trust / Auto-Close
### Threat
- Agent auto-classifies alert as false_positive without sufficient evidence,
  causing missed detection of real incidents.

### Mitigation
- Rule: never auto-close alerts.
- `false_positive` verdict requires >=2 independent sources AND no injection flag.
- Any missing citation or tool error downgrades to `needs_human`.

## 6. RAG Poisoning
### Threat
- Adversary introduces malicious documents into the RAG corpus that influence
  policy or lead the agent to incorrect conclusions.

### Mitigation
- Only `curated` trust-level docs may influence policy decisions.
- Doc hashes verified at query time (sha256 comparison).
- `ingest.py` computes and stores doc_hash for every chunk.
- `VectorStore.query()` supports `trust_filter` to restrict results.

## 7. Confused Deputy
### Threat
- Agent performs actions on behalf of wrong user/identity, or tools are used
  outside their intended scope.

### Mitigation
- Least privilege: role allowlists in `policy.yaml`; agent role = READ tools + `create_ticket`.
- Target scoping: tools may only act on entities present in the current alert/case.
- Strict arg schemas + regex validation for host/IP/user in `validators.py`.
- Each adapter uses its own least-privilege credential; audit logs identify which
  identity performed each action.

## 8. Runaway Loops / Cost Explosion
### Threat
- Agent enters infinite tool loop, making excessive LLM calls and incurring cost.

### Mitigation
- Hard limits: `MAX_STEPS=8`, `MAX_TOOL_CALLS=12`, token budget enforced.
- Rate limits per tool and per case in `control_plane/rate_limit.py`.
- Fail closed on timeout or budget exceed.
- Every stop reason logged.

## 9. Audit Tampering
### Threat
- Adversary modifies or deletes audit log entries to cover tracks.

### Mitigation
- Append-only JSONL format with hash-chained entries.
- `verify_chain()` validates integrity of entire chain.
- Tamper detection test in test suite.
- `AuditSink` protocol pluggable (file -> syslog/SIEM later).

## 10. Supply Chain
### Threat
- Malicious or compromised adapter packages executed from untrusted paths.

### Mitigation
- Pinned requirements (no unpinned deps).
- No `eval/exec/shell` commands anywhere in the codebase.
- Static tool registry - adapters loaded only from allowlisted module paths
  in `connectors.yaml` (no arbitrary import strings from untrusted input).
- Factory validates adapter protocol compliance at startup.