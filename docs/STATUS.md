# Status

**Start here.** This page says where the project is and what to do next. Update it at the end of every working session.

**Last updated:** 2026-12-16

## Now

- **Milestone:** M1, Foundation. All ten steps are built and 416 tests pass, also in a fresh clone
- **Next action:** The project owner reads [m1/WALKTHROUGH.md](m1/WALKTHROUGH.md), commits, pushes and tags `m1`. Then write `m2/PLAN.md` and get it approved
- **See it work:** `uv run python scripts/demo_m1.py`
- **Git:** Branch `main`, connected to a GitHub repository named `tech-learning-docs`

## Waiting for the project owner

| Question | Needed by |
|---|---|
| Use a private "noreply" email for commits? (G16) | Before submission: the two commits so far show personal addresses and names, from two accounts. Changing them means rewriting the history |
| Real seed data files instead of photos, and the rest of `settings-profiles.json` (G15) | M2 |
| Agree with decisions D21 to D29 and gaps G28 to G31, made while building steps 4 to 10 | M2 |
| Which LLM provider is available? | M5 |

## Progress

| Milestone | Started | Deliverables done | Plan and gap log | Self-verified | Submitted |
|---|---|---|---|---|---|
| M1 Foundation | Yes | Yes, with all three stretch items | Yes | Yes: tests, demo, fresh clone | |
| M2 Data layer | | | | | |
| M3 Services and API | | | | | |
| M4 Jobs and streaming | | | | | |
| M5 LLM gateway | | | | | |
| M6 Knowledge | | | | | |
| M7 Multi-step assistants | | | | | |
| M8 Safety | | | | | |
| M9 Workflows | | | | | |
| M10 Shipping | | | | | |

### M1 steps

- [x] 1. Project skeleton and secret check
- [x] 2. Errors, clock, IDs, text, redaction
- [x] 3. Settings
- [x] 4. Data location
- [x] 5. Logging
- [x] 6. Observability
- [x] 7. Live reload
- [x] 8. Records and time
- [x] 9. Commands
- [x] 10. README, demo, design note (the tag comes with the commit)

## Documents

| Document | Read it for |
|---|---|
| [PROJECT.md](PROJECT.md) | What we are building and the rules that always apply |
| [GLOSSARY.md](GLOSSARY.md) | What our words mean |
| [DECISIONS.md](DECISIONS.md) | What we chose and why |
| [GAP_LOG.md](GAP_LOG.md) | What the brief leaves out and how we fill it |
| [m1/PLAN.md](m1/PLAN.md) | One-page M1 plan |
| [m1/IMPLEMENTATION.md](m1/IMPLEMENTATION.md) | Detailed M1 design, build order and tests |
| [m1/DESIGN_NOTE.md](m1/DESIGN_NOTE.md) | One page: what M1 does, its main choices and limits |
| [m1/WALKTHROUGH.md](m1/WALKTHROUGH.md) | How the M1 code works, step by step, with questions to test yourself |

## Session log

Newest first. Two or three lines each.

**2026-12-16.** Final check of M1 with the real commands in awkward situations. Found and fixed three problems that the tests had missed: settings lost when several programs save together (D28), a raw Python error when home cannot be created, and a data folder that could hold the keys (D29).

**2026-12-16.** Built steps 4 to 10: data folder, logs, observability, live settings, records, commands and demo. Added the M1 seed data from photos, which brought new settings and hiding of personal details in logs (D21, D25). Broke the code on purpose in 26 places; added tests for the four that were missed.

**2026-12-15.** Built step 3: settings from five sources, checks, clear errors and secrets. Found and covered several silent mistakes in the libraries (D20).

**2026-12-15.** Built step 2: errors, clock, IDs, text handling and redaction, using only the standard library. Time zone data will be added in step 3.

**2026-12-15.** M1 plan approved. Built step 1: environment, secret check with Git hook, test safety net. Found that Windows `asyncio` avoids Python's audit hooks and covered it.

**2026-12-15.** Read the brief, diagram and seed-data photos. Fixed the Python version at 3.12.10. Tested the risky M1 design choices on Windows. Wrote the M1 plan and these documents.
