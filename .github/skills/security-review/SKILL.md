---
name: security-review
description: Security by Design and Security by Default checklist for the pirate joke hosted agent, its deployment scripts and GitHub workflows. Use when reviewing changes that touch data handling, identity, dependencies, workflows or publishing.
metadata:
  owner: reviewer
---

# Security review

Report only concrete, exploitable or policy-violating issues, with file, line and evidence.

## Secrets and identifiers

- No keys, tokens, connection strings, IP addresses, tenant or subscription IDs, or real resource
  names in code, docs, examples, tests or diagrams. Placeholders only.
- `.env` stays ignored; `.env.example` holds placeholders.

## Identity and access

- Authentication uses `DefaultAzureCredential` or the hosted managed identity; no API keys.
- Role assignments stay least-privilege (for example **Monitoring Metrics Publisher** for telemetry,
  **Foundry Agent Consumer** at agent scope for pilot users).
- No Azure Bot Service resource and no public ingress beyond the scoped Microsoft 365 Activity route.

## Untrusted input

- Model output is validated (`models.parse_joke`) and never used as card JSON or executed.
- `activity.value` from card clicks is type-checked; unknown actions are ignored; ratings are range-checked.
- History, rating IDs and comments are bounded in count and size.

## Data handling and telemetry

- User text, model replies and rating comments are not logged or traced unless `LOG_PAYLOAD=true`.
- `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT` follows `LOG_PAYLOAD`.

## Supply chain and CI

- Direct dependencies are pinned in `src/requirements.txt` (runtime), `requirements-dev.txt`
  (development), and `scripts/requirements.txt` (deployment).
- Workflows use least-privilege `permissions`, actions pinned to full commit SHAs, and
  `persist-credentials: false`; no `pull_request_target` with an untrusted checkout.
- CodeQL and Dependabot stay enabled.

Report vulnerabilities through the process in [SECURITY.md](../../../SECURITY.md), never in a public issue.
