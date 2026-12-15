# Project overview

## What we are building

The backend and agent layer of a personal assistant that runs entirely on the user's own Windows machine. There is no user interface. It manages calendar, tasks, notes and files, holds conversations, answers from local documents, and runs multi-step assistants and workflows that the user defines.

It is a ten-milestone assignment. The original brief is in `complete-project-details/`, which is not in Git.

## Rules that always apply

1. All data, state and processing stay on the user's machine.
2. Only calls to the configured LLM providers leave the machine, and others must be able to check this.
3. SQLite is the only database. No Redis, Celery, Kubernetes or user roles.
4. Access uses one local API token.
5. Users bring their own LLM key. A missing key gives a clear error.
6. No secrets or personal data in Git or its history.
7. Earlier milestones must keep working.
8. Every deliverable has tests that need no live LLM and no network.

## How it fits together

```text
Other programs ──> Local API (M3) ──> Assistants (M5, M7, M9) ──> LLM gateway (M5) ──> Providers
                        │                    │
                        │                    ├──> Knowledge base (M6)
                        ▼                    ▼
                     Services: calendar, tasks, notes, files (M3)
                                     │
                                     ▼
                             Data layer, SQLite (M2)

Background jobs (M4) run scheduled and slow work.
Safety rules (M8) check every action.
Settings, logging and observability (M1) are used by everything.
```

The key idea: **the LLM never changes anything itself.** It asks for a tool, the safety rules decide, and a service makes the change. The API and the assistants use the same services, so each rule is written once.

## Milestones

| | Name | Result |
|---|---|---|
| M1 | Foundation | Settings, logging, observability, shared records, tests |
| M2 | Data layer | SQLite storage, upgrades, search, history, retention |
| M3 | Services and API | Business rules, local API, folder boundary, repeating events |
| M4 | Jobs and streaming | Queue that survives restarts, schedules, uploads, progress feed |
| M5 | LLM gateway | Models, fallback, cost; chat, personalised, calendar and task assistants |
| M6 | Knowledge | Document indexing, combined search, sources, contradictions |
| M7 | Multi-step assistants | Meeting, presentation and email assistants; long-term memory |
| M8 | Safety | Rule engine, approvals, dry run, audit, hiding personal data, erasure |
| M9 | Workflows | Router, user-defined assistants, MCP tools, triggers |
| M10 | Shipping | Evaluation, cost forecasts, failure tests, packaging |

## Technology

| Area | Choice |
|---|---|
| Language and system | Python 3.12.10 on Windows 11 |
| Setup | `uv` with a lock file |
| Validation | pydantic |
| Database (M2) | SQLite, SQLAlchemy, Alembic |
| API (M3) | FastAPI |
| Agents (M5 onwards) | LangChain for models and tools; LangGraph for multi-step runs |
| Document search (M6) | SQLite full-text search and `sqlite-vec` |

LangChain and LangGraph are not used before M5, and services never import them.

## Seed data

A fictional person's calendar, tasks, notes, mail, documents and chats, with deliberate problems such as duplicates, contradictions and broken files. It is for tests and demos, not part of the product. We have photos of its guide and of the three M1 files, which are typed into `tests/seed_m1.py`. **The real files are needed for M2.**
