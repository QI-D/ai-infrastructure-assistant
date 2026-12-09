# AI-Powered Infrastructure Operations Assistant

An evidence-based infrastructure investigation assistant that combines LLM reasoning with controlled integrations to Kubernetes, Prometheus, and Loki.

> **Project status:** The architecture and implementation plan are documented. Application services and local deployment configuration are not implemented yet.

## Overview

Infrastructure engineers often investigate incidents across Kubernetes, metrics, logs, runbooks, and incident history. This project aims to turn a natural-language request into a structured, auditable investigation by planning the investigation, invoking read-only tools, correlating the evidence, and generating a root-cause report.

Example request:

> Investigate why `payment-service` is experiencing intermittent failures.

The planned workflow collects Kubernetes workload state and events, Prometheus metrics, and Loki logs, then returns findings and recommendations grounded in those results.

```json
{
  "service": "payment-service",
  "status": "investigation_completed",
  "findings": [
    {
      "type": "HIGH_MEMORY_USAGE",
      "severity": "HIGH",
      "resource": "payment-pod-123",
      "evidence": {
        "memory_usage": "92%",
        "memory_limit": "1Gi",
        "restart_count": 5
      }
    }
  ],
  "root_cause": {
    "description": "Memory pressure may be causing container restarts.",
    "confidence": 0.94
  },
  "recommendations": [
    "Investigate potential memory leaks.",
    "Review container memory limits.",
    "Monitor memory usage after applying changes."
  ]
}
```

## Goals

- Understand infrastructure requests through an LLM.
- Use Function Calling / Tool Calling for multi-step investigations.
- Integrate with Kubernetes, Prometheus, and Loki through controlled APIs.
- Produce structured, evidence-based investigation reports.
- Persist investigation history and execution metadata.
- Add authentication, role-based access control, and asynchronous jobs in later phases.
- Deploy and observe the system in Kubernetes.

## Architecture

The target architecture is a microservices monorepo. The React frontend communicates through an API Gateway, while the AI Orchestrator coordinates dedicated tool services.

```mermaid
flowchart TD
    U[User] --> FE[React Frontend]
    FE --> GW[API Gateway]

    GW --> AUTH[Auth Service]
    GW --> AO[AI Orchestrator]

    AO --> K8S[Kubernetes Tool Service]
    AO --> MON[Monitoring Tool Service]
    AO --> LOG[Logging Tool Service]

    K8S --> KAPI[Kubernetes API]
    MON --> PROM[Prometheus API]
    LOG --> LOKI[Loki API]

    AO --> DB1[(Orchestrator PostgreSQL)]
    AUTH --> DB2[(Auth PostgreSQL)]

    AO --> MQ[RabbitMQ]
    MQ --> WORKER[Investigation Worker]
    WORKER --> DB1
    WORKER --> K8S
    WORKER --> MON
    WORKER --> LOG
```

| Component | Responsibility |
|---|---|
| React Frontend | Investigation chat, dashboards, and report history |
| API Gateway | Routing, API versioning, validation, and rate limiting |
| Auth Service | Authentication, JWT management, and RBAC |
| AI Orchestrator | LLM integration, tool calling, planning, and report generation |
| Kubernetes Tool | Pod, Deployment, Event, and log retrieval |
| Monitoring Tool | Prometheus and PromQL queries |
| Logging Tool | Loki and LogQL queries |
| Investigation Worker | Background execution of long-running investigations |
| RabbitMQ | Task distribution and retries |
| PostgreSQL | Investigation and authentication data |

## MVP Scope

The initial MVP is intentionally synchronous and minimal:

1. AI Orchestrator.
2. Mock Kubernetes and Monitoring tools.
3. PostgreSQL persistence.
4. Docker Compose infrastructure.
5. Versioned API contracts.

RabbitMQ, API Gateway, authentication, the frontend, and real infrastructure integrations will be introduced after the core Tool Calling workflow is working.

## Investigation Lifecycle

```text
Natural-language request
        |
        v
LLM understands intent and creates a plan
        |
        v
Kubernetes, Prometheus, and Loki tools collect evidence
        |
        v
Evidence is correlated and validated
        |
        v
Structured report is persisted and returned
```

## Technology Stack

| Area | Planned Technology |
|---|---|
| AI orchestration | Python, FastAPI, OpenAI API |
| API gateway and authentication | TypeScript, Node.js, Express |
| Frontend | React, TypeScript, Vite |
| Database | PostgreSQL, with pgvector as a future RAG option |
| Messaging | RabbitMQ |
| Infrastructure APIs | Kubernetes Python Client, Prometheus, Loki |
| Observability | OpenTelemetry, Prometheus, Grafana, Loki |
| Containers | Docker and Docker Compose |
| Deployment | Kubernetes and Helm |
| CI/CD | GitHub Actions |
| Testing | Pytest and Vitest |

The design favors introducing components incrementally rather than implementing the entire stack at once.

## Repository Structure

The target monorepo layout is:

```text
ai-infrastructure-assistant/
├── services/
│   ├── api-gateway/
│   ├── ai-orchestrator/
│   ├── kubernetes-tool/
│   ├── monitoring-tool/
│   ├── logging-tool/
│   └── auth-service/
├── frontend/
├── infrastructure/
│   ├── docker/
│   ├── kubernetes/
│   ├── helm/
│   └── monitoring/
├── shared/
│   ├── api-schemas/
│   └── documentation/
├── docs/
│   ├── architecture/
│   └── adr/
│   └── designDoc.md
├── docker-compose.yml
├── Makefile
└── README.md
```

Each service will own its source, dependencies, tests, API contract, configuration, and container image.

## Development Roadmap

1. **Architecture and foundation** — repository structure, contracts, Docker, and service skeletons.
2. **AI Orchestrator foundation** — LLM integration and validated structured outputs.
3. **Function Calling** — agent workflow and mock infrastructure tools.
4. **Real infrastructure integration** — Kubernetes, Prometheus, and Loki.
5. **API gateway and authentication** — JWT, RBAC, and versioned routing.
6. **Asynchronous processing** — RabbitMQ, workers, retries, and DLQs.
7. **Production engineering** — tracing, metrics, evaluation, and controlled remediation.
8. **Kubernetes deployment** — Helm, GitHub Actions, and production-style configuration.

## Security and Safety

The initial implementation is read-only. The system will not execute arbitrary shell commands or allow the LLM to make infrastructure changes.

- Tool parameters must be validated.
- AI conclusions must reference collected evidence.
- Kubernetes access must use least-privilege RBAC.
- Secrets must remain outside source control.
- Service communication must use explicit authentication.
- State-changing operations require human approval, restricted allowlists, and audit trails.
- Retries must be bounded and idempotent.
- Investigation status must be persisted independently of queue state.

## Getting Started

The application is not yet implemented, so there is no runnable service or working setup command in this repository currently.

When implementation begins, setup will include:

- Python for FastAPI services.
- Node.js and npm for the API Gateway, Auth Service, and React frontend.
- Docker with Docker Compose.
- PostgreSQL.
- An OpenAI API key.
- Optional access to Kubernetes, Prometheus, and Loki.

Environment-variable templates and run commands will be added with the first executable services.

## Documentation

- [Design Document](./docs/designDoc.md) — detailed architecture, roadmap, repository layout, security principles, and success criteria.
- `docs/architecture/` — planned system and service documentation.
- `docs/adr/` — planned architecture decision records.
