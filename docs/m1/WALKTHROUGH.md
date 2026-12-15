# M1 walkthrough

Explains the code in the order it was built, for learning and for answering "how does this work?". Each step ends with questions you should be able to answer without notes.

## Step 1. Project skeleton and secret check

**What:** the project's setup files, a guard that checks for secrets, and a safety net for tests.

**Why:** a project is shared. Others must be able to install it, and one careless commit can publish a key for ever.

**Story:** Priya pastes her real key into a notes file while testing and forgets about it. She runs `git commit`. The commit stops and says `notes.txt:2  OpenAI or Anthropic key`. She removes it, and nothing was ever published.

### How setup works

| File | Job |
|---|---|
| `.python-version` | Tells `uv` which Python to install: 3.12.10 |
| `pyproject.toml` | Describes the project: name, packages, and settings for the tools |
| `uv.lock` | Records the exact version of every package, including packages that our packages need |
| `.gitignore` | Files Git must not see |
| `.gitattributes` | Stores text with the same line endings on every computer |
| `.env.example` | Names of the secrets, with no values |

`uv sync` reads the first three files and builds `.venv`, a private Python environment for this project only.

**Why `src/lda/` and not just `lda/`?** With the code inside `src`, tests can only import the *installed* package. If packaging is broken, the tests fail here rather than on someone else's computer.

### How the secret check works

```text
git commit → .githooks/pre-commit → scripts/check_secrets.py → found something? → commit stops
```

`check_secrets.py` does three things for each file about to be committed:

1. **Checks the name.** `.env`, databases, key files and the assignment folder are never allowed.
2. **Checks each line** against patterns for common keys, our own `LDA_` secrets and hard-coded passwords.
3. **Looks for your details:** your Git email and your Windows user folder. It asks the computer for these each time, so they are never written in the code.

Details worth knowing:

- It reads the **staged** version with `git show :file`. The file on disk may already be different.
- It prints the file, line and type of problem, but never the secret. Otherwise the check itself would leak it into a terminal or log.
- Windows can save text as UTF-16, which puts a zero byte next to each letter and hides a key from the patterns. We remove those bytes first.
- If the project environment is missing, the hook **stops** the commit. A check that passes when it cannot run gives false confidence.

**Its limits:** it knows common key formats, not every possible secret. Someone can skip it with `git commit --no-verify`, and each clone must turn the hook on once. The tests run the same check on every project file, including new ones, as a second line of defence.

### How the test safety net works

pytest loads `tests/conftest.py` by itself. Its *fixtures* are set-up code, and `autouse=True` applies them to every test:

- `isolated_home` gives each test a new, empty home folder and removes any `LDA_` settings on this computer.
- `nothing_blocked` fails a test that tried something forbidden.

`tests/safety_net.py` does the blocking with an **audit hook**. Python announces sensitive actions such as "about to connect" or "about to open a file". Our function hears this first and can stop the action by raising an error.

Two details matter:

- **A gap we found by testing:** on Windows, `asyncio` does not announce connections to a plain IP address. We wrap that one function ourselves.
- **Hidden errors:** application code might catch our error and carry on. Blocked actions are therefore also written to a list, and the test fails at the end if the list is not empty.

**Its limit:** it sees only the test process, not other programs a test starts.

### Check yourself

1. What is the difference between `pyproject.toml` and `uv.lock`?
2. You stage a file with a key, then delete the key from the file but do not stage it again. What does the check say, and why?
3. Why does the hook fail when it cannot find Python?
4. Why is raising an error not enough to prove that a test made no network calls?
5. A real key was committed yesterday and deleted today. Is it safe now?

## Step 2. Small helpers

**What:** five small files in `src/lda/` that every later part uses.

**Why:** if each part of the project handled errors, time and secrets in its own way, they would disagree and some would get it wrong. We solve each problem once.

| File | Answers the question |
|---|---|
| `errors.py` | How do we tell the user something went wrong? |
| `clock.py` | What time is it? |
| `ids.py` | How do we name each run and record? |
| `text.py` | What do we do with strange characters? |
| `redaction.py` | How do we keep secrets out of logs? |

They use only Python itself, so step 2 adds no packages.

### errors.py: clear errors

**Story:** Priya's data drive is unplugged. She should see "The data folder is missing. Is the drive connected?", not twenty lines of Python.

**How:** `LdaError` carries three things: a **message** (what happened), a **hint** (what to do) and a **code** (a short name that programs can check). Each part of the project makes its own kind, for example `InvalidIdError`. Catching `LdaError` catches all planned errors; anything else is a bug.

### clock.py: one clock

**Story:** we must test a flight that lands after midnight. We cannot wait until midnight to run the test.

**How:** all code asks `clock.now()`. A test replaces it with a pretend clock and moves it to any moment. A lint rule rejects code that reads the time another way.

There are two functions because there are two questions:

| Function | Like | Use it for |
|---|---|---|
| `now()` | A wall clock | When did this happen? |
| `monotonic()` | A stopwatch | How long did this take? |

Windows sometimes corrects the wall clock. Measuring with it could say that a job took minus three seconds.

### ids.py: unique names

**Story:** a teammate asks "what happened in this run?" and gives you an ID.

**How:** a run ID such as `run_20261215T101530Z_9f2c4e7ab1d05836` holds the start time and a random part. The date says which folder to look in, and the random part keeps two runs in the same second apart.

**Security:** a user can type an ID, and it becomes part of a file path. Someone could type `../../secrets`. `run_date()` accepts only our exact format, so that never reaches the disk.

### text.py: strange characters

**Story:** Priya pastes a long message with emoji, Hindi and a broken character. Nothing should crash, and her words should not change.

**How:** there are two functions with different jobs:

- `make_storable()` is for **saving**. It changes only what cannot be saved: null characters and broken halves of characters. Two matching halves are joined back into the right emoji.
- `to_one_line()` is for **logs**. It shows a new line as `\n`. Otherwise someone could paste text containing a new line and a fake log entry, and it would look real.

### redaction.py: hiding secrets

**Story:** a provider replies "key sk-abc... was refused" and we log the reply. Tomas, who borrows the laptop, opens the log. He sees `key **** was refused`.

**How:** two methods, because each misses something the other catches:

1. **Exact.** At startup we register Priya's real keys. They are hidden wherever they appear, even inside a web address or JSON.
2. **By shape.** Text that looks like a key is hidden even if we have never seen it.

Secrets shorter than 8 characters are refused, because replacing a tiny value such as `abc` would damage ordinary text.

**Its limit:** "my password is hunter2" looks like an ordinary sentence. So the real rule is that our code never logs what the user wrote. Redaction is the second lock on the door, not the first.

### Check yourself

1. Why are there two clock functions?
2. Why does `run_date()` refuse `../../secrets`?
3. Why not use `to_one_line()` on a note before saving it?
4. Why do we need both ways of hiding secrets?
5. Why is the longest registered secret replaced first?

## Step 3. Settings

**What:** the app reads its options from several places, decides which one wins, and explains mistakes.

**Why:** settings are the first thing a new user touches. If a mistake is ignored, the user believes a setting is on when it is not.

**Story:** on Sunday evening Priya writes `levl = "DEBUG"` in her settings file. The app answers:

```text
1. "logging.levl" is not a setting.
   Where: C:\Users\priya\AppData\Local\lda\config.toml
   Fix: Did you mean "logging.level"?
```

She fixes it in ten seconds.

### The four files

Follow a setting through them in this order:

| File | Job |
|---|---|
| `settings/sources.py` | **Collect.** Read each place and give every value a standard name such as `logging.level` |
| `settings/model.py` | **Rules.** The list of all settings, their defaults and what is allowed |
| `settings/loader.py` | **Decide.** Check everything, then let the highest source win |
| `settings/secrets.py` | **Protect.** API keys, kept apart from ordinary settings |

### Which source wins

```text
--set  >  environment variable  >  .env  >  config.toml  >  built-in default
```

**Story:** Priya's file says `INFO`. Today she is chasing a problem and starts the app with `--set logging.level=DEBUG`. That run uses `DEBUG`, and tomorrow everything is back to normal without editing a file. The more temporary the source, the higher it ranks.

In the code, the sources are a list from lowest to highest. Each one is laid on top of the one before, so later values replace earlier ones.

### How one line defines a setting

```python
retention_days: WholeNumber = setting(
    30,
    about="How many days to keep logs",
    must_be="a whole number from 1 to 3650",
    applies="live",
    ge=1,
    le=3650,
)
```

The name, default, limits and error message all come from here. `applies` says whether it can change while running; step 7 uses it. A test fails if a setting has no description.

### How mistakes are found

1. Each source is checked **separately** on top of the defaults. Any error must then belong to that source, so we can say exactly where it is.
2. Problems are collected, not raised one by one. Priya sees all of them at once.
3. "Did you mean" compares the wrong name with all real names and picks the most similar.

### How secrets stay secret

- They are allowed only in `.env` or environment variables. A key in `config.toml` is refused.
- They are registered with redaction **before** any check can fail.
- They are held in a type that prints as `**********`. Code must ask for the real value on purpose.
- Error messages never repeat what was typed.

A missing key does not stop the app. `provider_key("openai")` raises a clear error only when something needs it.

### Check yourself

1. The file says `ERROR`, an environment variable says `DEBUG`. Which is used, and why?
2. Why is a misspelt environment variable an error rather than ignored?
3. Why do we check a value in the file even when an environment variable replaces it?
4. Why must secrets be registered before the checks run?
5. What happens with `retention_days = true`, and what would happen without our check?

## Step 4. The data folder

**What:** the app finds the folder with the user's data, and makes sure it is the right one.

**Why:** a missing drive must never look like lost data.

**Story:** Priya moves her data to an external drive. One evening the drive is not plugged in. A careless app would see no folder, make an empty one and show no notes. Priya would think that everything was gone. Ours says "Your data was not found. Is the drive connected?" and stops.

### How it works

Think of a coat check. The coat has a ticket, and you keep the other half:

| File | Is | Says |
|---|---|---|
| `<data folder>\.lda-data.json` | The ticket on the coat | "I am folder 7f3a..." |
| `<home>\state.json` | The half in your pocket | "I expect folder 7f3a..." |

`open_data_folder()` in `storage/location.py` compares the two:

| It finds | It does |
|---|---|
| Nothing, and no ticket in the pocket | First start: create the folder |
| Nothing, but there is a ticket in the pocket | Stop. The data is somewhere else |
| The right ID, perhaps in a new place | Carry on |
| Another ID | Stop, until the user runs `lda init --use-existing` |
| Other people's files and no ID | Stop, so that our files never mix with theirs |

**`files.py`** saves small files safely. It writes a temporary file first, then swaps it in one step. If the power fails, the file holds all of the old text or all of the new, never half.

### Check yourself

1. Why is the ID in two places?
2. The drive letter changes from `E:` to `F:`. What must Priya do, and why does the app then accept the folder?
3. Why do we warn about OneDrive instead of refusing it, but refuse the home folder as data folder?
4. Why write a temporary file first?

## Step 5. Logs

**What:** messages that help to find the cause of a problem, on screen and in a file.

**Why:** when something breaks, the log is often all we have. But logs get copied and shared, so nothing private may be in them.

**Story:** a provider answers "key sk-abc... was refused", and the app logs the error. Tomas borrows the laptop and opens the log. He reads "key **** was refused".

### How it works

| Where | Looks like | For |
|---|---|---|
| Screen | `09:00:00 INFO  Settings changed: logging.level  [run_2026...]` | People |
| File | `{"ts": "...", "level": "INFO", "run_id": "...", "message": "..."}` | Tools |

Every line goes through `safe_for_logs()`, in this order:

1. Hide our real keys, and anything that looks like a key (step 2).
2. Hide email addresses, long numbers and ID numbers. The seed file `text-snippets-mixed.txt` gave us the list.
3. Put everything on one line, so that pasted text cannot pretend to be another log line.

**Why hide an order number?** The seed file has `4111 1111 1111 1111` as a card and `4111111111111111` as an order number. No program can tell them apart by looking. Hiding both costs little.

**Why does each process have its own file?** Python normally renames a full log file. Windows refuses that while another program has the file open. We never rename: a full file is simply followed by a new one.

### Check yourself

1. Why must the text of an error also be protected, not only our own messages?
2. What would go wrong if two processes shared one file that gets renamed?
3. "My password is hunter2" is not hidden. What protects the user then?

## Step 6. Observability

**What:** a record of everything the assistant did: when, how long, how it ended and what it cost.

**Why:** logs are sentences for people. Records are facts that can be counted and compared. Later milestones use them for costs and for finding slow work.

**Story:** months later a teammate hears "it did something odd on Tuesday". They run `lda runs list`, see one run marked `unfinished`, and open it with `lda runs show`. It stopped right after reading a file. Now they know where to look.

### How it works

A **run** is one thing that was asked for. It works like a parcel with a tracking number: everything that happens to it is written under the same number.

```python
with observability.run("cli", "config.set") as run:  # writes "start"
    run.record("config.saved", ...)  # writes "event"
    # writes "end" by itself
```

- **Each run has one file**, `<day>/<run ID>.jsonl`, with one entry on each line.
- **The start is written at once.** If the app is killed there is no end, and the run shows as `unfinished`. That is how a crash becomes visible.
- **A run inside a run remembers its parent.** A `ContextVar` holds the current run. It is like a name badge that each thread or task wears, so two runs at the same time do not mix. Thread pools lose the badge, which is why `in_current_run()` exists.
- **Only approved labels are allowed.** Nobody can write a note's title by mistake: the tests stop them, and in real use the label is dropped.
- **Costs use `Decimal`.** With ordinary numbers, `0.1 + 0.2` is `0.30000000000000004`. Small errors add up over thousands of calls.
- **Recording never stops the work.** If the disk is full, the app warns once and carries on.

### Check yourself

1. What is the difference between a log line and a run record?
2. Why do we write the start at once, rather than everything at the end?
3. Why do we keep the type of an error but not its text?
4. A run has no "end" entry. Name two possible reasons.

## Step 7. Changing settings while running

**What:** the app notices a change in `config.toml` and uses it without a restart. `lda config set` saves a change safely.

**Why:** M1 asks for it, and stopping an assistant in the middle of its work to change one number is annoying.

**Story:** Priya's own tool lowers `limits.max_message_chars` in the file. Two seconds later the running app uses the new limit. She did not touch the app.

### How it works

`settings/manager.py` looks at the file once a second:

```text
changed? ─> the same on two looks? ─> all correct? ─> swap all live settings together ─> tell the others
                   │ no                     │ no
                   └─ wait                  └─ keep the old settings, log the mistake
```

- **Two equal looks.** Some editors empty a file before writing it. An empty file is valid and means "all defaults", so without this rule the app could jump to the defaults for a moment.
- **Live or restart.** Changing `storage.data_dir` while files are open would split the data over two folders. So it waits, and the log says "Restart to apply".
- **One swap.** The settings never change halfway through. Code asks for `manager.current` each time and gets either all old or all new values.

`settings/writer.py` saves. It checks the new value, changes only that line, keeps your comments, and checks the whole file again before saving. Only one program at a time may save: `one_at_a_time()` in `files.py` works like the lock on a fitting room. A text editor does not know our lock, so just before saving we also check that the file is still the one we read.

### Check yourself

1. Why look at the file rather than send the app a message?
2. Which three things must be true for a setting to be live?
3. What happens if the file has one correct change and one mistake?
4. `lda config set` says "no effect yet". Why can that happen?

## Step 8. Records and time

**What:** the shape of a task, event, note, conversation and message, and a way to open old ones.

**Why:** the app will change for years. The user's notes must survive every change.

**Story:** Priya saves a note on the first day. Two releases later, notes have tags and the field `body` is now called `text`. Her old note still opens.

### How old records open

Every saved record says which version it is. Each change of layout adds one small function:

```text
version 1 ──add empty tags──> version 2 ──rename body to text──> version 3
```

It works like the adapters between an old plug and a new socket. Each adapter knows only one step, so version 1 needs no special code when version 9 arrives. One test fails if someone changes a record and forgets to raise its version.

A record from a *newer* app is refused with "Update the app". Guessing could damage it.

### How time works

"9 o'clock in London" is not one fixed moment, because the clocks change twice a year. So `LocalTime` keeps what the wall clock shows **and** the place, and works out the exact moment when needed.

| Situation | What we do |
|---|---|
| A flight leaves Tokyo at 00:05 and lands in Honolulu at 12:00 the day before | Compare exact moments, not wall clocks. It is correct |
| 01:30 on the night when the clocks go forward | It does not exist. We say so; Python would silently accept it |
| 01:30 on the night when the clocks go back | It happens twice. `fold` says which one |

### Check yourself

1. Why one small step per version, rather than one function from every old version to the newest?
2. Why does each end of an event have its own time zone?
3. Why may an event at a time that does not exist still be *opened*, but not created?
4. Why is the length limit checked when a message is created, but not when it is opened?

## Step 9. Starting the app, and the commands

**What:** `app.py` starts the parts in the right order. `cli.py` holds the commands a person types.

**Story:** Priya's drive is missing, so most commands stop. But `lda config set` must still work, or she could never correct the path. So `app.py` has `need_data=False` for such commands.

### How it works

```text
start:  settings ─> data folder ─> run records ─> logs ─> react to changes
```

The order matters. Logs go in the data folder, and the settings say where that is.

`command()` in `cli.py` wraps each command, so that all of them treat errors the same way:

| What happened | What the user sees | Exit code |
|---|---|---|
| It worked | The answer | 0 |
| A problem we know (`LdaError`) | What is wrong and what to do | 1 |
| Typed wrongly | How to type it | 2 |
| A bug | A short apology and a run ID. The details go in the log | 3 |

Other programs read the exit code, which is why the numbers matter.

### Check yourself

1. Why must settings load before the logs start?
2. Why do we not show the details of a bug on screen?
3. Which commands work without the data folder, and why?

## Step 10. The proof

**What:** `scripts/demo_m1.py` plays Priya's whole story with real commands in real processes, and checks every result itself.

**Why:** tests check the parts. The demo shows that the parts work together, and it is something to show to other people.

Run `uv run python scripts/demo_m1.py` and read along with the story in the brief. A test runs it too, so it cannot stop working without us noticing.

### Check yourself

1. Why does the demo start real processes, when the tests can call the functions directly?
2. How does the demo prove that no key leaked?
