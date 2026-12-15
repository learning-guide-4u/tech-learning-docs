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

**Its limits:** it knows common key formats, not every possible secret. Someone can skip it with `git commit --no-verify`, and each clone must turn the hook on once. The tests run the same check on all tracked files as a second line of defence.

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
