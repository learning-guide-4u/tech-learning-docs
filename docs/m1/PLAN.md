# M1 plan: Foundation and Python core

Written before any code, as the brief requires. The detailed build plan is in [IMPLEMENTATION.md](IMPLEMENTATION.md).

## Goal

Give every later milestone a base it can rely on: a project anyone can set up, validated settings, safe logs, a record of every run, shared terms and tests.

## Risks

| Risk | What we do about it |
|---|---|
| A secret reaches a log, an error message, the terminal or Git | Secrets come only from the environment or `.env`. One redaction step covers every output. A test plants a fake key and searches everything we write. |
| A typo in a setting is ignored | Unknown names are errors, including environment variables, with a "did you mean" hint. |
| The data drive is unplugged and we silently start with empty data | The data folder has an identity file. If the expected data is not there, we stop and say so. |
| A live change leaves settings half applied | The whole file is checked first, then swapped in one step. If it is invalid, the last good settings stay. |
| Old records stop opening after an upgrade | Every record has a version number and an upgrade path. A saved version 1 note is tested forever. |
| Recording what happened slows down or breaks the app | Recording failures never stop the work being recorded. |
| Windows surprises: backslashes in paths, locked files, OneDrive folders | Each was tested first. See [DECISIONS.md](../DECISIONS.md). |

## Assumptions

- One person uses one Windows account, on Python 3.12.10.
- The app must start without an LLM key. Only actions that need a model fail, with a clear message.
- M1 has no server or database. M2 stores records and M3 adds the API.
- Someone with full access to the user's own Windows login can read their files. M1 prevents stumbling on keys, not a determined attacker.

## What the brief does not tell us

The full list is in [GAP_LOG.md](../GAP_LOG.md). The main ones are:

- M2 expects "models that change over time" from M1, but M1 does not list them as a deliverable.
- The brief does not say what counts as a "run".
- It does not say which settings must be changeable while running.
- It does not say whether a missing LLM key should stop the app from starting.
- The seed data came as photos, and one of them is cut off.

## How we will know we are done

1. A new person can go from a clean checkout to passing tests using only the README.
2. Every deliverable has passing tests, listed in [IMPLEMENTATION.md](IMPLEMENTATION.md#5-how-each-deliverable-is-proved).
3. The demo script plays through the scenario: typo, moved data, live change, old note, run lookup.
4. The planted fake key appears in no log, run record, error or command output.
5. Tests pass with network access blocked and never touch real user data.
6. The design note is written, the documents are current and the commit is tagged `m1`.
