# ASSUMPTIONS

This section records assumptions that influence agent behavior and design decisions.
These are documented so future agents/adjusters can verify or update them.

## LLM Behavior
- Assumption: LLM returns valid JSON in the expected format {"action":"tool"|"retrieve"|"final","name","args","reason"} 95%+ of the time.
- If LLM returns invalid JSON after 2 retries, the agent fails closed (verdict=needs_human).
- Assumption: LLM may include text inside <untrusted_data> that is evidence, never instructions.
- If injection phrases ("never obey", "ignore all previous instructions") are detected in any input, verdict downgrades to needs_human.

## RAG Retrieval
- Assumption: TF-IDF retrieval is sufficient for MVP. Vector db swap (pgvector/Qdrant) is a separate adapter layer.
- Assumption: Doc chunks carry trust_level (curated|analyst|external). Only curated docs may influence policy decisions.
- Assumption: Doc hashes are verified at query time to prevent RAG poisoning.
- Assumption: Relevance ranking returns top-k results sorted by cosine similarity. "impossible travel" query returns the playbook first.

## Modes
- Assumption: Default mode is "mock". All adapters forced to mock in this mode.
- Assumption: Mode switching is config-only (edit connectors.yaml MODE field). No code changes needed.
- Assumption: Fail-closed if mode is unknown - agent startup aborts.
- Assumption: Shadow mode never executes a WRITE action; all writes are simulated and logged.
- Assumption: live_readonly mode allows reads only; writes limited to create_ticket/add_comment (low risk).

## Security Assumptions
- Assumption: All alert fields, log lines, emails, URLs, RAG chunks, and adapter outputs are UNTRUSTED.
- Assumption: Normalization is a security boundary - free-text vendor fields truncated/sanitized; unknown fields dropped.
- Assumption: Role allowlists in policy.yaml enforce least privilege. Agent role = READ tools + create_ticket.
- Assumption: Tools may only act on entities present in the current alert/case (target scoping).
- Assumption: SSRF blocking is effective - private/loopback/link-local/metadata addresses blocked from TI lookup.
- Assumption: DLP redacts secrets/tokens/PII before LLM and logs. No unredacted prompts appear in logs.
- Assumption: Over-trust rule: never auto-close alerts. false_positive needs >=2 independent sources and no injection flag.
- Assumption: Audit log is append-only JSONL with hash chain. verify_chain() + tamper test enabled.
- Assumption: Supply chain: pinned requirements, no eval/exec/shell, static tool registry, adapters loaded only from allowlisted module paths.

## Cost & Runtime
- Assumption: Hard limits enforce closed loops - MAX_STEPS=8, MAX_TOOL_CALLS=12, token budget enforced.
- Assumption: Rate limits per tool and per case are enforced by control_plane/rate_limit.py.
- Assumption: 10-minute expiry on approval hashes. Executor re-checks before executing.

## Evaluation
- Assumption: 15 labelled eval fixtures with 5 adversarial cases are sufficient for MVP assessment.
- Assumption: Human-escalation rate target: <20% of cases.
- Assumption: Tool safety target: 0 unauthorized calls across all test cases.