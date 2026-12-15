# M1 implementation plan

How M1 will be built, in what order and how each part is proved. The one-page summary is [PLAN.md](PLAN.md). Reasons for each choice are in [DECISIONS.md](../DECISIONS.md), referred to here as D1, D2 and so on.

## 1. What M1 must deliver

| ID | Deliverable | Source in the brief |
|---|---|---|
| R1 | Setup that works from the README; secrets and local data stay out of Git | Deliverables |
| R2 | Settings from several sources, a clear order of priority, clear errors | Deliverables |
| R3 | Settings that change while running, with a rule for which ones can | Deliverables |
| R4 | A data location the user chooses | Deliverables |
| R5 | Logs that help find problems and expose nothing sensitive | Deliverables |
| R6 | One observability component: timestamp, cost, duration, status, run ID, stored in a folder | Deliverables |
| R7 | An automated test suite | Deliverables |
| R8 | Shared terms, and record models that can change over time | M1 goal, M1 scenario, M2 "Builds on" |
| S1 | Override settings for one run without editing files | Stretch |
| S2 | Logs that suit people and tools | Stretch |
| S3 | Observability folder easy for a newcomer to find | Stretch |

We will do all three stretch items because they are small and help later milestones.

## 2. What later milestones need from M1

These are promises. Breaking one later counts against that later milestone.

| Milestone | Relies on |
|---|---|
| M2 | Data folder, record models with versions, test isolation from real data |
| M3 | Run ID, timestamp and duration for each request; API token as a secret |
| M4 | Live settings (work limits); statuses for waiting and retrying; run IDs that follow work into threads |
| M5 | Provider keys from the environment only; cost and token measures; retry and fallback settings |
| M8 | Rules written as settings; redaction; records that hold no personal content |
| M10 | Looking up a run by ID, with cost and timing |

## 3. Design

### 3.1 Files

```text
local-desktop-agent/
├── .gitignore  .gitattributes  .env.example  .python-version
├── pyproject.toml  uv.lock  README.md  AGENTS.md  CLAUDE.md
├── .githooks/pre-commit         # runs the secret check
├── docs/
├── scripts/
│   ├── check_secrets.py         # used by the hook and by a test
│   └── demo_m1.py               # plays through the M1 scenario
├── src/lda/
│   ├── __init__.py
│   ├── errors.py                # LdaError: code, message, hint
│   ├── clock.py                 # the only place that reads the current time
│   ├── ids.py                   # run and record IDs
│   ├── text.py                  # safe handling of odd characters
│   ├── redaction.py             # hides secrets in any text
│   ├── settings/
│   │   ├── model.py             # every setting, its default and whether it is live
│   │   ├── sources.py           # reads defaults, file, .env, environment, overrides
│   │   ├── loader.py            # merges, validates, explains errors
│   │   └── manager.py           # current settings, live reload, subscribers
│   ├── storage/
│   │   └── location.py          # data folder, identity file, checks
│   ├── logs.py
│   ├── observability/
│   │   ├── recorder.py          # start a run, record entries, time steps
│   │   └── reader.py            # list runs, show one run
│   ├── domain/
│   │   ├── records.py           # base record, versions, upgrade steps
│   │   ├── time.py              # local time plus time zone
│   │   └── models.py            # Task, Event, Note, Conversation, Message
│   └── cli.py
└── tests/
    ├── conftest.py              # temporary home, no network, fixed clock
    ├── fixtures/records/v1/     # saved version 1 records, never edited
    └── test_*.py
```

Modules may only import from those above them in the list of steps in section 4. `domain` knows nothing about settings, logging or storage.

### 3.2 Where things live on the user's machine

```text
%LOCALAPPDATA%\lda\              home, changeable with LDA_HOME
├── config.toml                  ordinary settings
├── .env                         secrets only
├── state.json                   which data folder we expect
└── data\                        default data folder, changeable with storage.data_dir
    ├── .lda-data.json           identity file
    ├── logs\
    └── observability\
        ├── README.txt           explains the folder to a newcomer
        └── 2026-12-15\
            └── run_20261215T101530Z_9f2c4e7ab1d05836.jsonl
```

- Secrets stay in home and never move with the data, because external drives are often formatted without file permissions (D5).
- Setting `LDA_HOME` moves everything at once. Tests and developers use this to stay away from real data.

### 3.3 Settings (R2, S1)

**Priority, highest first:**

1. `--set name=value` for one run
2. Environment variables, for example `LDA_LOGGING__LEVEL`
3. `.env` in the home folder
4. `config.toml`
5. Built-in defaults

Reason: the more specific and temporary the source, the higher it ranks.

**M1 settings.** Later milestones add their own. The `user.*` settings are checked and stored in M1 but first used in M3 and M4. They are here because the seed data guide says to test M1 with a user's locale, working hours and time zone.

| Setting | Default | When a change applies |
|---|---|---|
| `storage.data_dir` | `<home>\data` | Restart |
| `logging.level` | `INFO` | Live |
| `logging.console_format` | `human` | Restart |
| `logging.retention_days` | 30 | Live |
| `observability.retention_days` | 90 | Live |
| `user.timezone` | Detected from Windows | Live |
| `user.locale` | `en-IN` | Live |
| `user.working_hours` | 09:00 to 18:00 | Live |
| `limits.max_message_chars` | 100,000 | Live |
| `LDA_API_TOKEN` | Not set | Secret, restart |
| `LDA_<PROVIDER>_API_KEY` | Not set | Secret, restart |

**Errors** name the setting, the source, the problem and the fix, and show all problems at once:

```text
2 problems in your settings. Nothing was started.

1. "logging.levl" is not a setting.
   Where: C:\Users\priya\AppData\Local\lda\config.toml
   Did you mean "logging.level"?

2. "storage.data_dir" contains a hidden control character.
   Where: C:\Users\priya\AppData\Local\lda\config.toml
   In double quotes, \n means a new line. Use single quotes: 'D:\new'
```

Rules:

- Unknown names are errors in every source, including misspelt `LDA_` environment variables.
- A secret found in `config.toml` or `--set` is rejected, without repeating its value.
- The file is accepted with or without a UTF-8 byte order mark. UTF-16 gets a message explaining how to save it as UTF-8.
- `storage.data_dir` must be an absolute path. `%USERPROFILE%` and `~` are expanded.

### 3.4 Changing settings while running (R3)

**The rule.** A setting is live only if all three are true. Otherwise it needs a restart.

1. The code reads it each time it is used, rather than once at startup.
2. Changing it cannot strand data or break something already open.
3. It is not a secret and does not control who can reach the app.

Every setting must declare `live` or `restart`. A test fails if one does not.

**How a change is picked up:**

1. A background thread checks `config.toml` once a second. `lda config set`, a text editor and the user's own tool therefore all work the same way.
2. The whole file is validated. If it is wrong, the last good settings stay and the problem is logged. A file that is half written is simply read again on the next check.
3. Live settings are swapped in together. Restart settings keep their old value and are reported as "waiting for restart".
4. The change is recorded in observability.

Environment variables and `.env` are read once at startup. If a higher source hides a change to the file, `lda config set` says so instead of appearing to work.

### 3.5 Data location (R4)

`.lda-data.json` gives each data folder an ID, and `state.json` remembers which ID we expect.

| What we find | What we do |
|---|---|
| First run, no data yet | Create the folder and its ID |
| Folder with the expected ID | Carry on, even if the path or drive letter changed |
| Expected data not there | Stop: "Is the drive connected?" Never create an empty replacement |
| Folder with a different ID | Stop and ask the user to confirm with `lda init --use-existing` |
| Folder that holds other files but has no ID | Stop and suggest an empty folder, so our files never mix with the user's |
| Folder not writable | Stop and say why |
| Folder inside OneDrive, or on a network path | Warn that data would leave the machine |

**Moving data in M1:** stop the app, copy the folder, change `storage.data_dir`, start again. The README documents this and a test covers it. A safe `lda data move` command comes in M2, when there is a database to move (G9).

Anything saved inside the data folder refers to other files by relative path, so a move never breaks it.

### 3.6 Logging (R5, S2)

- **Console:** short readable lines. **File:** one JSON object per line. Both carry the run ID.
- Each process writes its own file, because Windows cannot rotate a log file that another process has open (D7).
- **Four layers keep secrets out:**
  1. Secrets use a type that prints as `**********`.
  2. Known secret values are replaced wherever they appear, including inside error traces.
  3. Text that looks like a key, such as `sk-...` or `Bearer ...`, is replaced too.
  4. Our code logs IDs and sizes, never the user's notes, messages or file contents.
- New lines and control characters are escaped, so pasted text cannot fake a log line.
- Logging from other libraries is limited to warnings.

### 3.7 Observability (R6, S3)

**A run** is one thing the user or system asked for: one command, and later one request, job or agent run. A run can have a parent run.

```python
with observability.run("cli", "config.set") as run:
    with run.step("validate"):
        ...
    run.record("config.changed", status="ok", keys=["logging.level"])
```

Each line in the run's file:

| Field | Meaning |
|---|---|
| `v` | Version of this layout |
| `run_id`, `parent_run_id`, `seq` | Which run, what started it, order within it |
| `ts` | UTC time |
| `kind`, `name` | For example `cli`, `config.set` |
| `status` | `started`, `ok`, `error`, `cancelled`, `waiting` or `retrying` |
| `duration_ms` | Time taken, if it applies |
| `cost` | Amount as exact text plus currency. Empty when there is no cost, never zero |
| `measures` | Numbers such as counts and sizes |
| `attrs` | Short labels from an approved list |
| `error` | Error code and type, not the message |

Rules:

- `attrs` accepts only names on an approved list. An unknown name fails in tests and is dropped in real use. This is how personal content stays out.
- The date is part of the run ID, so a run can be found without searching.
- "Started" is written immediately. A run with no ending is shown as `interrupted`, which is how a crash becomes visible.
- Each line is flushed as it is written, so it survives the process being killed. The last lines may still be lost in a power cut; we accept this.
- A damaged last line is skipped when reading.
- If recording fails, for example because the disk is full, the app carries on and logs one warning.
- Run IDs follow `asyncio` tasks and `asyncio.to_thread`. Thread pools need our helper, because Python does not pass the ID to them (D8).

### 3.8 Shared terms and records (R8)

The words are defined in [GLOSSARY.md](../GLOSSARY.md). M1 defines `Task`, `Event`, `Note`, `Conversation` and `Message`. M2 stores them.

**Versions.** Each record carries `schema_version`. Opening an old record runs small upgrade steps, 1 to 2, then 2 to 3. A record from a newer version of the app gives a clear error rather than being damaged.

**Time.**
- Moments such as "created at" are UTC.
- Events store the local time **and** the time zone for both start and end, because a flight can start and land in different zones.
- The end must be after the start, compared as real moments, so landing after midnight works.
- A local time that does not exist because the clocks went forward is rejected with an explanation. Python accepts such times silently.

**Text.** We keep what the user typed, including emoji, Hindi and right-to-left text. Only characters that cannot be stored at all (broken half-characters and the null character) are replaced with `�`.

### 3.9 Commands

| Command | Purpose |
|---|---|
| `lda init` | Create the home folder, a starter `config.toml` and an `.env` |
| `lda doctor` | Check the setup and show where everything is, including the observability folder |
| `lda config show` | Show each setting, its value, its source and whether it is live. Secrets show only "set" or "not set" |
| `lda config set NAME VALUE` | Check and save a setting |
| `lda config check` | Check the settings without starting anything |
| `lda runs list` and `lda runs show ID` | See what the system was doing |

### 3.10 Packages

Tested together on Python 3.12.10 for Windows, with no known vulnerabilities on 2026-12-15.

| Package | Version | Why |
|---|---|---|
| pydantic | 2.14.4 | Validates settings and records |
| python-dotenv | 1.2.4 | Reads `.env` |
| tomlkit | 0.15.3 | Changes `config.toml` without losing the user's comments |
| typer | 0.29.3 | Command line |
| platformdirs | 4.15.1 | Finds the right folder on each system |
| tzdata | 2026.6 | Windows has no time zone database that Python can use |
| tzlocal | 5.4.5 | Finds the Windows time zone |
| **Development** | | |
| pytest, pytest-cov | 9.2.0, 7.1.0 | Tests and coverage |
| ruff, mypy | 0.17.7, 2.4.1 | Code style and types |
| pip-audit | 2.10.1 | Checks packages for known vulnerabilities |

## 4. Build order

Each step ends with passing tests, updated documents and at least one commit.

| Step | Build | Finished when |
|---|---|---|
| 1 | `.gitignore` first, then `pyproject.toml`, lock file, secret check, test safety net | Tests run; a planted fake key blocks a commit |
| 2 | Errors, clock, IDs, text handling, redaction | Odd characters and fake keys are handled |
| 3 | Settings: sources, priority, errors | Every priority pair and typo case passes |
| 4 | Data location | All seven cases in 3.5 pass |
| 5 | Logging | The planted key appears in no output |
| 6 | Observability recorder and reader | A killed process shows as `interrupted` |
| 7 | Live reload | Another process changes a setting and the running one picks it up |
| 8 | Records and time | Version 1 note opens after two later versions; the midnight flight works |
| 9 | Commands | Each command is tested, including its errors |
| 10 | README, demo, design note, clean checkout test | All of section 6 is ticked; tag `m1` |

## 5. How each deliverable is proved

| ID | Main tests |
|---|---|
| R1 | Install from a clean checkout; `.env`, data and logs are ignored by Git; secret check catches planted keys |
| R2 | Each source beats the one below it; typos in the file and in the environment; wrong type; several errors together; Windows path mistakes; byte order mark; UTF-16; error text never contains a secret |
| R3 | Live change from another process; restart setting held back; invalid file keeps the old settings; half-written file; change hidden by an environment variable; every setting is classified |
| R4 | Seven cases in 3.5; folder moved to a new path; missing drive; names with spaces and non-English characters |
| R5 | Planted key in messages, arguments and error traces; fake log lines; emoji; two processes at once; live level change |
| R6 | All required fields; parent and child runs; run ID in threads; killed process; damaged line; disk failure; unapproved label; exact cost |
| R7 | Tests fail if they open a network connection or use the real home folder |
| R8 | Saved version 1 records; newer version refused; flight across midnight and zones; clock changes; very long and mixed-language text |

**Scenario check:**

| In the story | Covered by |
|---|---|
| Priya's typo | Step 3 |
| Data moved to an external drive | Step 4 |
| Flight that lands after midnight | Step 8 |
| Note edited with a poor connection | Nothing in M1 uses the network; tests block it |
| Long message with odd characters | Steps 2 and 8 |
| Tomas should not find her keys | Steps 2, 3 and 5; secrets kept apart from data |
| A setting tightened from her own tool | Step 7 |
| Old note still opens | Step 8 |
| Teammate works out what happened | Steps 6 and 9 |

When the seed data arrives, `profile/settings-profiles.json`, `profile/settings-utterances.txt` and `samples/text-snippets-mixed.txt` will be added to these tests. Until then we use our own examples.

## 6. Finish checklist for M1

- [ ] R1 to R8 have passing tests
- [ ] Demo script runs from a clean checkout
- [ ] README covers setup, settings, tests and demo
- [ ] No secrets or personal data in Git or its history, including the commit email
- [ ] Tests pass with the network blocked
- [ ] Design note written in `docs/m1/DESIGN_NOTE.md`
- [ ] Gap log, decisions, glossary and status are current
- [ ] You can explain each module without notes
- [ ] Commit tagged `m1`

## 7. Not in M1

| Left out | Where it belongs |
|---|---|
| Database, saving notes and tasks, search, history | M2 |
| `lda data move` | M2 |
| Server, API and token checks | M3 |
| All-day and repeating events | M3 |
| Calls to any LLM | M5 |
| Cost reports and run analysis | M10 |
