# Local Desktop Agent

The backend and agent layer of a personal assistant that runs entirely on your own computer. It is being built in ten milestones, and the first one, the foundation, is ready: settings, data folder, logs, run records and the commands to use them. See [docs/STATUS.md](docs/STATUS.md) for progress.

## Set up

You need Windows 10 or 11, [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/). `uv` installs the right Python version for you.

In PowerShell, from the project folder:

```powershell
uv sync
uv run lda init
uv run lda doctor
```

| Command | What it does |
|---|---|
| `uv sync` | Installs Python 3.12.10 and the exact package versions from `uv.lock` |
| `uv run lda init` | Creates your settings files and data folder. Never replaces a file that exists |
| `uv run lda doctor` | Checks everything, and shows where your settings, data, logs and run records are |

You do not need an LLM key yet. When you do, put it in the `.env` file that `lda init` made.

## Commands

Put `uv run` in front of each one.

| Command | Use it to |
|---|---|
| `lda doctor` | Check the set-up and see where everything is |
| `lda config show` | See each setting, its value and where it came from. Keys show only "set" or "not set" |
| `lda config set NAME VALUE` | Change a setting. It is checked first |
| `lda config check` | Check your settings without starting anything |
| `lda run` | Keep the app running. For now it only watches your settings; the local API comes in milestone 3 |
| `lda runs list` | See what the assistant did, newest first. `--failed` leaves out what worked |
| `lda runs show RUN_ID` | See everything that happened in one run |

See the whole first milestone at work, in a temporary folder:

```powershell
uv run python scripts/demo_m1.py
```

## Settings

Your settings live in the **home folder**, `%LOCALAPPDATA%\lda`. Set the environment variable `LDA_HOME` to use another folder.

| File | Holds |
|---|---|
| `config.toml` | Ordinary settings. `lda init` lists them all in it, with explanations |
| `.env` | Secrets only |

If the same setting is in several places, the highest in this list wins:

1. `--set`, for one run: `lda --set logging.level=DEBUG doctor`
2. An environment variable: `LDA_LOGGING__LEVEL`, with two underscores between group and name
3. `.env`
4. `config.toml`
5. The built-in default

The more temporary the place, the higher it ranks. A wrong setting stops the app and shows every mistake, where it is and how to fix it.

| Setting | Default | Change applies |
|---|---|---|
| `storage.data_dir` | `data` in the home folder | After a restart |
| `logging.level` | `INFO` | At once |
| `logging.console_format` | `human` (or `json`) | After a restart |
| `logging.retention_days` | 30 | At once |
| `observability.retention_days` | 90 | At once |
| `user.timezone` | Detected from Windows | At once |
| `user.locale` | `en-IN` | At once |
| `user.work_start`, `user.work_end` | `"09:00"`, `"18:00"` | At once |
| `assistant.tone` | `neutral` | At once |
| `assistant.verbosity` | `normal` | At once |
| `assistant.formality` | `medium` | At once |
| `assistant.persona` | `executive-assistant` | At once |
| `assistant.model_preference` | `balanced` | At once |
| `notifications.reminders` | `all` | At once |
| `notifications.digest` | `daily` | At once |
| `quiet_hours.enabled` | `false` | At once |
| `quiet_hours.start`, `quiet_hours.end` | `"22:00"`, `"08:00"` | At once |
| `limits.max_message_chars` | 100000 | At once |
| Keys and tokens in `.env` | | After a restart |

The `user`, `assistant`, `notifications`, `quiet_hours` and `limits` settings are checked and saved now. The milestones that act on them come later.

### Changing settings while the app is running

Use `lda config set`, a text editor or a tool of your own. The app looks at `config.toml` every second and applies a change within about two seconds. If the new file has a mistake, nothing changes and the log says what is wrong.

A setting can change while running only if all three are true. The others wait for a restart.

1. The app reads it each time it needs it.
2. Changing it cannot strand data or break something already open.
3. It is not a secret and does not decide who can reach the app.

## Moving your data

For example to an external drive:

1. Stop the app.
2. Copy the data folder to its new place. `lda doctor` shows where it is now.
3. `lda config set storage.data_dir "E:\lda-data"`
4. `lda doctor`. When everything is fine, you can delete the old copy.

If the drive is not connected, the app stops and says so. It never starts with an empty folder in place of your data.

## When something goes wrong

1. `lda runs list` shows what happened and when. `unfinished` means that the run is still going, or that the app was stopped in the middle.
2. `lda runs show RUN_ID` shows the steps, times, costs and the type of error.
3. Search for the same run ID in the `logs` folder for the messages and the place in the code.

Run records are plain files, one for each run: `<data folder>\observability\<day>\<run ID>.jsonl`. A `README.txt` in that folder explains them.

Logs and run records never hold your notes, messages or keys on purpose. Logs also hide text that looks like a key, an email address, or a card, phone or ID number. **Before you share a log, still read it:** a name or a password in an ordinary sentence cannot be recognised.

## For developers

```powershell
git config core.hooksPath .githooks    # once per clone: checks for secrets before each commit
uv run pytest                          # never uses the network or your real data
uv run ruff check .
uv run ruff format .
uv run mypy
```

| Folder | Contents |
|---|---|
| `src/lda/` | The application |
| `tests/` | Automated tests |
| `scripts/` | The demo and the secret check |
| `docs/` | Plans, decisions and status. Start with [docs/STATUS.md](docs/STATUS.md) |

### Keeping secrets out of Git

- Real keys go in a file named `.env`, which Git ignores. `.env.example` is an empty template.
- `.gitignore` also keeps out local data, logs, databases and the assignment files.
- Before each commit, `scripts/check_secrets.py` looks for keys, your email address and your Windows user folder. If it finds one, the commit stops. The tests run the same check on every project file, including new ones.
- If a real key was ever committed, replace it with a new one. Deleting it later does not remove it from the history.
