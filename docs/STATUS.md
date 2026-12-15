# Status

**Start here.** This page says where the project is and what to do next. Update it at the end of every working session.

**Last updated:** 2026-12-15

## Now

- **Milestone:** M1, Foundation. Plan approved
- **Finished:** Steps 1 and 2 (138 tests pass)
- **Next action:** Step 3 in [m1/IMPLEMENTATION.md](m1/IMPLEMENTATION.md#4-build-order): settings, their priority and clear errors
- **Git:** Branch `main`, connected to a GitHub repository named `tech-learning-docs`

## Waiting for the project owner

| Question | Needed by |
|---|---|
| Use a private "noreply" email for commits? (G16) | As soon as possible: the first commit is already pushed with a personal address |
| Real seed data files (G15) | M2 |
| Which LLM provider is available? | M5 |

## Progress

| Milestone | Started | Deliverables done | Plan and gap log | Self-verified | Submitted |
|---|---|---|---|---|---|
| M1 Foundation | Yes | | Approved | | |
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
- [ ] 3. Settings
- [ ] 4. Data location
- [ ] 5. Logging
- [ ] 6. Observability
- [ ] 7. Live reload
- [ ] 8. Records and time
- [ ] 9. Commands
- [ ] 10. README, demo, design note, tag

## Documents

| Document | Read it for |
|---|---|
| [PROJECT.md](PROJECT.md) | What we are building and the rules that always apply |
| [GLOSSARY.md](GLOSSARY.md) | What our words mean |
| [DECISIONS.md](DECISIONS.md) | What we chose and why |
| [GAP_LOG.md](GAP_LOG.md) | What the brief leaves out and how we fill it |
| [m1/PLAN.md](m1/PLAN.md) | One-page M1 plan |
| [m1/IMPLEMENTATION.md](m1/IMPLEMENTATION.md) | Detailed M1 design, build order and tests |
| [m1/WALKTHROUGH.md](m1/WALKTHROUGH.md) | How the M1 code works, step by step, with questions to test yourself |

## Session log

Newest first. Two or three lines each.

**2026-12-15.** Built step 2: errors, clock, IDs, text handling and redaction, using only the standard library. Time zone data will be added in step 3.

**2026-12-15.** M1 plan approved. Built step 1: environment, secret check with Git hook, test safety net. Found that Windows `asyncio` avoids Python's audit hooks and covered it.

**2026-12-15.** Read the brief, diagram and seed-data photos. Fixed the Python version at 3.12.10. Tested the risky M1 design choices on Windows. Wrote the M1 plan and these documents.
