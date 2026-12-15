# Gap and assumption log

The brief is incomplete on purpose and asks us to record each gap, how we resolved it and why. Add new entries at the end and never reuse a number.

**Status:** *Proposed* means waiting for the project owner to agree. *Agreed* means settled. *Open* means not answered yet.

## M1

| ID | Gap | How we resolve it | Why | Status |
|---|---|---|---|---|
| G1 | M2 builds on M1's "models that change over time", but M1 does not list them | M1 defines versioned record models and their upgrade steps; M2 stores them | The M1 goal, the M1 scenario and M2 all depend on them | Proposed |
| G2 | What is a "run"? | One thing the user or system asked for: a command, request, job or agent run. Runs can have a parent | Matches "everything done in one run can be found together" and the per-run storage in the checklist | Proposed |
| G3 | Which settings must change while running? | A three-part rule, and every setting declares `live` or `restart` | The brief asks for a clear rule, and a test can enforce this one | Proposed |
| G4 | The app must "run with the key given when it starts" and show a clear error if the key is missing. Does a missing key stop the app? | No. `lda doctor` reports it, and only actions that need a model fail | In M5, Diego wants to read past work with no signal, and M1 to M4 need no model | Proposed |
| G5 | Can an LLM key change without a restart? | No | "The key given when it starts" | Proposed |
| G6 | Who is Tomas, technically? He borrows the machine, perhaps using Priya's own login | Prevent stumbling: keys are never shown, logged or stored with the data. We do not claim to stop someone using her login on purpose | Windows gives any program under the same login access to the same files | Proposed |
| G7 | Where may keys be stored? | Environment variables or `.env` only, so not Windows Credential Manager | M5 says so directly | Agreed (brief) |
| G8 | What happens if the chosen data drive is missing? | Stop with a clear message and never create an empty folder in its place | Silently starting empty would look like data loss | Proposed |
| G9 | Must M1 move the data for the user? | M1 documents and tests a manual move. `lda data move` comes in M2 | A safe move depends mostly on the database, which does not exist yet | Proposed |
| G10 | The brief wants both useful records and no sensitive data in them | Records hold IDs, sizes, times, costs and approved labels, never content | M5 needs full inputs and outputs; those will go in SQLite, not in observability | Proposed |
| G11 | How long are logs and run records kept? | 30 and 90 days, both changeable | Enough to investigate a recent problem. M10 compares months, so run records last longer | Proposed |
| G12 | "Characters that are odd": keep, clean or reject? | Keep everything except characters that cannot be stored | Changing what a user wrote is worse than storing something strange | Proposed |
| G13 | Which time zone does an event belong to? | Start and end each store their own zone | The flight in the scenario may land in a different zone | Proposed |
| G14 | Does cloud sync break "data stays on the machine"? | Warn if the data folder is inside OneDrive or on a network path, but allow it | The user may choose it, but should know. On many Windows machines Desktop and Documents are already in OneDrive | Proposed |
| G15 | The real seed data was not supplied, only photos of its guide | Build M1 with our own examples and add the seed files when they arrive | Little in M1 depends on them | Open |
| G16 | Do commit names and emails count as personal data in the history? | Treat the email as personal and use a private "noreply" address for this repository | "Personal data must not appear in the repository or its history" | Open |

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
