# Gap and assumption log

The brief is incomplete on purpose and asks us to record each gap, how we resolved it and why. Add new entries at the end and never reuse a number.

**Status:** *Proposed* means waiting for the project owner to agree. *Agreed* means settled. *Open* means not answered yet.

## M1

| ID | Gap | How we resolve it | Why | Status |
|---|---|---|---|---|
| G1 | M2 builds on M1's "models that change over time", but M1 does not list them | M1 defines versioned record models and their upgrade steps; M2 stores them | The M1 goal, the M1 scenario and M2 all depend on them | Agreed |
| G2 | What is a "run"? | One thing the user or system asked for: a command, request, job or agent run. Runs can have a parent | Matches "everything done in one run can be found together" and the per-run storage in the checklist | Agreed |
| G3 | Which settings must change while running? | A three-part rule, and every setting declares `live` or `restart` | The brief asks for a clear rule, and a test can enforce this one | Agreed |
| G4 | The app must "run with the key given when it starts" and show a clear error if the key is missing. Does a missing key stop the app? | No. `lda doctor` reports it, and only actions that need a model fail | In M5, Diego wants to read past work with no signal, and M1 to M4 need no model | Agreed |
| G5 | Can an LLM key change without a restart? | No | "The key given when it starts" | Agreed |
| G6 | Who is Tomas, technically? He borrows the machine, perhaps using Priya's own login | Prevent stumbling: keys are never shown, logged or stored with the data. We do not claim to stop someone using her login on purpose | Windows gives any program under the same login access to the same files | Agreed |
| G7 | Where may keys be stored? | Environment variables or `.env` only, so not Windows Credential Manager | M5 says so directly | Agreed (brief) |
| G8 | What happens if the chosen data drive is missing? | Stop with a clear message and never create an empty folder in its place | Silently starting empty would look like data loss | Agreed |
| G9 | Must M1 move the data for the user? | M1 documents and tests a manual move. `lda data move` comes in M2 | A safe move depends mostly on the database, which does not exist yet | Agreed |
| G10 | The brief wants both useful records and no sensitive data in them | Records hold IDs, sizes, times, costs and approved labels, never content | M5 needs full inputs and outputs; those will go in SQLite, not in observability | Agreed |
| G11 | How long are logs and run records kept? | 30 and 90 days, both changeable | Enough to investigate a recent problem. M10 compares months, so run records last longer | Agreed |
| G12 | "Characters that are odd": keep, clean or reject? | Keep everything except characters that cannot be stored | Changing what a user wrote is worse than storing something strange | Agreed |
| G13 | Which time zone does an event belong to? | Start and end each store their own zone | The flight in the scenario may land in a different zone | Agreed |
| G14 | Does cloud sync break "data stays on the machine"? | Warn if the data folder is inside OneDrive or on a network path, but allow it | The user may choose it, but should know. On many Windows machines Desktop and Documents are already in OneDrive | Agreed |
| G15 | The seed data came as photos, and `settings-profiles.json` is cut off after the start of the third profile | M1's three files are typed into `tests/seed_m1.py` as far as they are visible. Allowed values that we cannot see, such as `tutor` settings or `weekly`, are our guess | Enough to test M1 | Open: real files needed for M2 |
| G16 | Do commit names and emails count as personal data in the history? | Treat the email as personal and use a private "noreply" address for this repository | "Personal data must not appear in the repository or its history" | Open |
| G26 | What names do LLM keys have in `.env`? | Our own, such as `LDA_OPENAI_API_KEY`, not the usual `OPENAI_API_KEY` | A key set up for another program is never used, or charged, by accident. Using the usual name gives a hint | Agreed |
| G27 | Should a wrong setting stop the app, or be replaced by its default? | Stop, and show every mistake at once | A wrong value for a folder or a safety limit must not be guessed | Agreed |
| G28 | `settings-utterances.txt` asks for settings in words: "undo that", "for the next hour", "starting Thursday", "only on Fridays", "switch to Deep Work mode" | M1 provides the settings and can save a whole profile at once. Understanding the words is M5. Undo needs the history from M2. Temporary and planned changes need the jobs from M4 | M1 has no assistant, database or scheduler | Proposed |
| G29 | "Use the cheaper model" and "never use a cloud model for my work stuff" | `assistant.model_preference` covers the first. The second is a rule for M8, and needs a local model, which the brief does not mention | M1 makes no LLM calls | Proposed |
| G30 | "Change my time zone to Singapore, but keep reminders in IST" | One time zone in M1. Reminders get their own in M4 if needed | There are no reminders yet | Proposed |
| G31 | A long number can be a card, an order number or a phone number | In logs, hide them all (D21) | A log does not need them | Proposed |

## Seen early, to resolve in later milestones

| ID | Milestone | Gap |
|---|---|---|
| G17 | M3 | The diagram shows agents using the data layer directly, but the brief says changes go through the services. We plan to follow the brief |
| G18 | M3 | Is every small read request a run with its own file? A few thousand requests would make a few thousand files |
| G19 | M6, M7 | M7 relies on a knowledge graph from M6, but M6 does not list one |
| G20 | M5, M10 | M10 relies on prompt versions from M5, but M5 does not list them |
| G21 | M5, M6 | M6 relies on "shortened conversation context" from M5, but M5 does not list it |
| G22 | M6 | Local embedding models must be downloaded once, which is not LLM traffic |
| G23 | M8 | A tamper-evident audit and truly permanent deletion pull against each other |
| G24 | M9 | MCP tools may contact the internet, but only LLM calls may leave the machine |
| G25 | M10 | The diagram says the monitoring framework is "provided later"; the brief asks us to build it |
