"""Creates the Local Desktop Agent project (milestone 1) from this one file.

Every project file is below as plain text, with "#|" in front of each line.

    python make_lda.py

It creates the folder local-desktop-agent next to this file. It uses no network, and it
never replaces a folder that exists.
"""

import hashlib
import sys
from pathlib import Path

me = Path(__file__).resolve()
target = me.parent / "local-desktop-agent"
if target.exists():
    sys.exit(f"{target} already exists. Rename it first, then run this again.")

files = {}
checks = {}
for line in me.read_text(encoding="utf-8").splitlines():
    if line.startswith("#FILE "):
        _, check, name = line.split(" ", 2)
        files[name] = []
        checks[name] = check
    elif line.startswith("#|"):
        files[name].append(line[2:])

contents = {name: "".join(f"{line}\n" for line in lines) for name, lines in files.items()}
damaged = [n for n, c in contents.items() if hashlib.sha256(c.encode()).hexdigest()[:12] != checks[n]]
if len(files) != 34 or damaged:
    sys.exit(f"The copy is not complete: {len(files)} of 34 files, damaged: {damaged}")

for name, content in contents.items():
    path = target / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
print(f"Created {len(files)} files in {target}")

#FILE e976e7cbd775 .env.example
#|# Secrets for Local Desktop Agent. This file is only a template.
#|#
#|# Never put a real value in this file: it is stored in Git.
#|# Real values go in a file named ".env", which Git ignores.
#|
#|# Protects the local API (used from milestone 3).
#|LDA_API_TOKEN=
#|
#|# Keys for LLM providers (used from milestone 5). Fill in only the ones you use.
#|LDA_OPENAI_API_KEY=
#|LDA_ANTHROPIC_API_KEY=
#|LDA_GOOGLE_API_KEY=
#FILE 5b703ca38d3f .python-version
#|3.12.10
#FILE c3b5157700bd README.md
#|# Local Desktop Agent
#|
#|The backend and agent layer of a personal assistant that runs entirely on your own computer. It is being built in ten milestones, and the first one, the foundation, is ready: settings, data folder, logs, run records and the commands to use them. See [docs/STATUS.md](docs/STATUS.md) for progress.
#|
#|## Set up
#|
#|You need Windows 10 or 11, [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/). `uv` installs the right Python version for you.
#|
#|In PowerShell, from the project folder:
#|
#|```powershell
#|uv sync
#|uv run lda init
#|uv run lda doctor
#|```
#|
#|| Command | What it does |
#||---|---|
#|| `uv sync` | Installs Python 3.12.10 and the exact package versions from `uv.lock` |
#|| `uv run lda init` | Creates your settings files and data folder. Never replaces a file that exists |
#|| `uv run lda doctor` | Checks everything, and shows where your settings, data, logs and run records are |
#|
#|You do not need an LLM key yet. When you do, put it in the `.env` file that `lda init` made.
#|
#|## Commands
#|
#|Put `uv run` in front of each one.
#|
#|| Command | Use it to |
#||---|---|
#|| `lda doctor` | Check the set-up and see where everything is |
#|| `lda config show` | See each setting, its value and where it came from. Keys show only "set" or "not set" |
#|| `lda config set NAME VALUE` | Change a setting. It is checked first |
#|| `lda config check` | Check your settings without starting anything |
#|| `lda run` | Keep the app running. For now it only watches your settings; the local API comes in milestone 3 |
#|| `lda runs list` | See what the assistant did, newest first. `--failed` leaves out what worked |
#|| `lda runs show RUN_ID` | See everything that happened in one run |
#|
#|See the whole first milestone at work, in a temporary folder:
#|
#|```powershell
#|uv run python scripts/demo_m1.py
#|```
#|
#|## Settings
#|
#|Your settings live in the **home folder**, `%LOCALAPPDATA%\lda`. Set the environment variable `LDA_HOME` to use another folder.
#|
#|| File | Holds |
#||---|---|
#|| `config.toml` | Ordinary settings. `lda init` lists them all in it, with explanations |
#|| `.env` | Secrets only |
#|
#|If the same setting is in several places, the highest in this list wins:
#|
#|1. `--set`, for one run: `lda --set logging.level=DEBUG doctor`
#|2. An environment variable: `LDA_LOGGING__LEVEL`, with two underscores between group and name
#|3. `.env`
#|4. `config.toml`
#|5. The built-in default
#|
#|The more temporary the place, the higher it ranks. A wrong setting stops the app and shows every mistake, where it is and how to fix it.
#|
#|| Setting | Default | Change applies |
#||---|---|---|
#|| `storage.data_dir` | `data` in the home folder | After a restart |
#|| `logging.level` | `INFO` | At once |
#|| `logging.console_format` | `human` (or `json`) | After a restart |
#|| `logging.retention_days` | 30 | At once |
#|| `observability.retention_days` | 90 | At once |
#|| `user.timezone` | Detected from Windows | At once |
#|| `user.locale` | `en-IN` | At once |
#|| `user.work_start`, `user.work_end` | `"09:00"`, `"18:00"` | At once |
#|| `assistant.tone` | `neutral` | At once |
#|| `assistant.verbosity` | `normal` | At once |
#|| `assistant.formality` | `medium` | At once |
#|| `assistant.persona` | `executive-assistant` | At once |
#|| `assistant.model_preference` | `balanced` | At once |
#|| `notifications.reminders` | `all` | At once |
#|| `notifications.digest` | `daily` | At once |
#|| `quiet_hours.enabled` | `false` | At once |
#|| `quiet_hours.start`, `quiet_hours.end` | `"22:00"`, `"08:00"` | At once |
#|| `limits.max_message_chars` | 100000 | At once |
#|| Keys and tokens in `.env` | | After a restart |
#|
#|The `user`, `assistant`, `notifications`, `quiet_hours` and `limits` settings are checked and saved now. The milestones that act on them come later.
#|
#|### Changing settings while the app is running
#|
#|Use `lda config set`, a text editor or a tool of your own. The app looks at `config.toml` every second and applies a change within about two seconds. If the new file has a mistake, nothing changes and the log says what is wrong.
#|
#|A setting can change while running only if all three are true. The others wait for a restart.
#|
#|1. The app reads it each time it needs it.
#|2. Changing it cannot strand data or break something already open.
#|3. It is not a secret and does not decide who can reach the app.
#|
#|## Moving your data
#|
#|For example to an external drive:
#|
#|1. Stop the app.
#|2. Copy the data folder to its new place. `lda doctor` shows where it is now.
#|3. `lda config set storage.data_dir "E:\lda-data"`
#|4. `lda doctor`. When everything is fine, you can delete the old copy.
#|
#|If the drive is not connected, the app stops and says so. It never starts with an empty folder in place of your data.
#|
#|## When something goes wrong
#|
#|1. `lda runs list` shows what happened and when. `unfinished` means that the run is still going, or that the app was stopped in the middle.
#|2. `lda runs show RUN_ID` shows the steps, times, costs and the type of error.
#|3. Search for the same run ID in the `logs` folder for the messages and the place in the code.
#|
#|Run records are plain files, one for each run: `<data folder>\observability\<day>\<run ID>.jsonl`. A `README.txt` in that folder explains them.
#|
#|Logs and run records never hold your notes, messages or keys on purpose. Logs also hide text that looks like a key, an email address, or a card, phone or ID number. **Before you share a log, still read it:** a name or a password in an ordinary sentence cannot be recognised.
#|
#|## For developers
#|
#|```powershell
#|git config core.hooksPath .githooks    # once per clone: checks for secrets before each commit
#|uv run pytest                          # never uses the network or your real data
#|uv run ruff check .
#|uv run ruff format .
#|uv run mypy
#|```
#|
#|| Folder | Contents |
#||---|---|
#|| `src/lda/` | The application |
#|| `tests/` | Automated tests |
#|| `scripts/` | The demo and the secret check |
#|| `docs/` | Plans, decisions and status. Start with [docs/STATUS.md](docs/STATUS.md) |
#|
#|### Keeping secrets out of Git
#|
#|- Real keys go in a file named `.env`, which Git ignores. `.env.example` is an empty template.
#|- `.gitignore` also keeps out local data, logs, databases and the assignment files.
#|- Before each commit, `scripts/check_secrets.py` looks for keys, your email address and your Windows user folder. If it finds one, the commit stops. The tests run the same check on every project file, including new ones.
#|- If a real key was ever committed, replace it with a new one. Deleting it later does not remove it from the history.
#FILE 67c8efc51e95 pyproject.toml
#|[project]
#|name = "lda"
#|version = "0.1.0"
#|description = "Local Desktop Agent: the backend and agent layer of a private desktop assistant"
#|readme = "README.md"
#|requires-python = ">=3.12.10,<3.13"
#|# Packages the application needs. Each build step adds the ones it uses.
#|dependencies = [
#|    "pydantic==2.14.4",
#|    "python-dotenv==1.2.4",
#|    "tomlkit==0.15.3",
#|    "typer==0.29.3",
#|    "tzdata==2026.6",
#|    "tzlocal==5.4.5",
#|]
#|
#|[project.scripts]
#|lda = "lda.cli:main"
#|
#|[dependency-groups]
#|# Tools for developers. They are not installed for someone who only runs the app.
#|dev = [
#|    "mypy==2.4.1",
#|    "pip-audit==2.10.1",
#|    "pytest==9.2.0",
#|    "pytest-cov==7.1.0",
#|    "ruff==0.17.7",
#|]
#|
#|[build-system]
#|requires = ["hatchling==1.33.0"]
#|build-backend = "hatchling.build"
#|
#|[tool.hatch.build.targets.wheel]
#|packages = ["src/lda"]
#|
#|[tool.pytest.ini_options]
#|testpaths = ["tests"]
#|addopts = ["--strict-markers", "--strict-config"]
#|# A warning fails the test, so problems are fixed while they are small.
#|filterwarnings = ["error"]
#|
#|[tool.coverage.run]
#|source = ["lda"]
#|branch = true
#|
#|[tool.ruff]
#|line-length = 100
#|target-version = "py312"
#|
#|[tool.ruff.lint]
#|# Errors, unused code, import order, likely bugs, modern syntax, simpler code.
#|# TID251 is the list of banned functions below.
#|select = ["E", "F", "I", "B", "UP", "SIM", "TID251"]
#|
#|# Only lda/clock.py may read the time, so that tests can replace it.
#|[tool.ruff.lint.flake8-tidy-imports.banned-api]
#|"datetime.datetime.now".msg = "Use lda.clock.now()"
#|"datetime.datetime.utcnow".msg = "Use lda.clock.now()"
#|"datetime.datetime.today".msg = "Use lda.clock.now()"
#|"datetime.date.today".msg = "Use lda.clock.now()"
#|"time.time".msg = "Use lda.clock.now()"
#|"time.monotonic".msg = "Use lda.clock.monotonic()"
#|"time.perf_counter".msg = "Use lda.clock.monotonic()"
#|
#|[tool.ruff.lint.per-file-ignores]
#|"src/lda/clock.py" = ["TID251"]
#|
#|[tool.mypy]
#|strict = true
#|plugins = ["pydantic.mypy"]
#|files = ["src", "scripts", "tests"]
#FILE 8e5367fbd831 scripts/demo_m1.py
#|"""Plays Priya's story from milestone 1, with real commands in real processes.
#|
#|    uv run python scripts/demo_m1.py
#|
#|It uses a temporary folder, so it never touches your own settings or data, and it needs no
#|network and no LLM key. It checks every result itself and stops at the first wrong one.
#|"""
#|
#|from __future__ import annotations
#|
#|import json
#|import os
#|import subprocess
#|import sys
#|import tempfile
#|import time
#|from collections.abc import Callable
#|from datetime import datetime
#|from pathlib import Path
#|
#|from lda.domain import Event, LocalTime, Note, new_message, open_record
#|
#|PROJECT = Path(__file__).resolve().parents[1]
#|FIRST_NOTE = PROJECT / "tests" / "fixtures" / "records" / "v1" / "note.json"
#|# A made-up key, in two pieces so that this file passes the Git check.
#|KEY = "sk-" + "demo-FAKE0123456789FAKE0123456789"
#|
#|
#|class Demo:
#|    def __init__(self, folder: Path) -> None:
#|        self.folder = folder
#|        self.home = folder / "home"
#|        self.config = self.home / "config.toml"
#|        self.output = ""  # Everything that appeared on screen
#|        env = {name: value for name, value in os.environ.items() if not name.startswith("LDA_")}
#|        self.env = {**env, "LDA_HOME": str(self.home), "PYTHONIOENCODING": "utf-8"}
#|
#|    def title(self, text: str) -> None:
#|        print(f"\n=== {text} ===")
#|
#|    def check(self, what: str, is_true: bool) -> None:
#|        print(f"  [{'ok' if is_true else 'WRONG'}] {what}")
#|        if not is_true:
#|            raise SystemExit("The demo found a problem.")
#|
#|    def run(self, program: list[str], *, show: bool = True) -> str:
#|        result = subprocess.run(
#|            [sys.executable, *program],
#|            env=self.env,
#|            stdout=subprocess.PIPE,
#|            stderr=subprocess.STDOUT,
#|            encoding="utf-8",
#|        )
#|        self.output += result.stdout
#|        if show:
#|            print("".join(f"    {line}\n" for line in result.stdout.splitlines()), end="")
#|        return result.stdout
#|
#|    def lda(self, *words: str, show: bool = True) -> str:
#|        shown = " ".join(word.replace(KEY, "<her key>") for word in words)
#|        print(f"  > lda {shown}")
#|        return self.run(["-m", "lda", *words], show=show)
#|
#|    def wait_until(self, is_true: Callable[[], bool]) -> None:
#|        for _ in range(300):
#|            if is_true():
#|                return
#|            time.sleep(0.1)
#|        raise SystemExit("The demo waited too long.")
#|
#|    def recorded(self, name: str) -> bool:
#|        files = self.folder.rglob("observability/*/run_*.jsonl")
#|        return any(f'"name": "{name}"' in file.read_text("utf-8") for file in files)
#|
#|
#|def play(demo: Demo) -> None:
#|    demo.title("1. Sunday evening: Priya installs the assistant")
#|    demo.lda("init")
#|    env_file = demo.home / ".env"
#|    env_file.write_text(env_file.read_text().replace("OPENAI_API_KEY=", f"OPENAI_API_KEY={KEY}"))
#|    demo.check("everything is ready", "Everything is fine" in demo.lda("doctor"))
#|
#|    demo.title("2. She makes a typo in one setting")
#|    demo.config.write_text('[logging]\nlevl = "DEBUG"\n')
#|    answer = demo.lda("config", "check")
#|    demo.check("the app names the mistake and the fix", 'Did you mean "logging.level"?' in answer)
#|    demo.config.write_text('[logging]\nlevel = "INFO"\n')
#|
#|    demo.title("3. A week later she moves her data to an external drive")
#|    old, new = demo.home / "data", demo.folder / "external drive"
#|    note = Note.create(title="Venue ideas", body="Ask about parking.")
#|    (old / "note.json").write_text(json.dumps(note.to_dict()))
#|    old.rename(new)
#|    answer = demo.lda("doctor")
#|    demo.check("the app stops and does not start with empty data", "was not found" in answer)
#|    demo.check("no empty folder was made", not old.exists())
#|    demo.lda("config", "set", "storage.data_dir", str(new))
#|    demo.check("everything carries on as before", "Everything is fine" in demo.lda("doctor"))
#|    demo.check("her note is there", open_record(read(new / "note.json")) == note)
#|
#|    demo.title("4. She writes an event, and pastes a long message")
#|    flight = Event.create(
#|        title="Flight to London",
#|        starts=LocalTime.at(datetime(2026, 3, 26, 23, 30), "Asia/Kolkata"),
#|        ends=LocalTime.at(datetime(2026, 3, 27, 4, 45), "Europe/London"),
#|    )
#|    hours = (flight.ends.moment - flight.starts.moment).total_seconds() / 3600
#|    demo.check(f"the flight lands the next day, after {hours} hours", hours == 10.75)
#|    odd = "नमस्ते 🙂 \x00 \ud83d " * 1000
#|    message = new_message("conversation_1", "user", odd, max_chars=100_000)
#|    saved = json.dumps(message.to_dict(), ensure_ascii=False).encode()
#|    demo.check("the odd characters are saved", open_record(json.loads(saved)) == message)
#|
#|    demo.title("5. She tightens a setting from a tool of her own, while the app runs")
#|    app = subprocess.Popen(
#|        [sys.executable, "-m", "lda", "run"],
#|        env=demo.env,
#|        stdout=subprocess.DEVNULL,
#|        stderr=subprocess.PIPE,
#|        encoding="utf-8",
#|    )
#|    try:
#|        demo.wait_until(lambda: demo.recorded("run"))
#|        with demo.config.open("a", encoding="utf-8") as file:
#|            file.write("\n[limits]\nmax_message_chars = 5000\n")
#|        demo.wait_until(lambda: demo.recorded("settings.applied"))
#|        demo.check("the running app uses it without a restart", app.poll() is None)
#|    finally:
#|        app.kill()  # Scene 7 starts here: the app dies in the middle of its work
#|        screen = app.communicate()[1]
#|    demo.output += screen
#|    print("".join(f"    {line}\n" for line in screen.splitlines()), end="")
#|
#|    demo.title("6. Two releases later, her first note still opens")
#|    opened = open_record(read(FIRST_NOTE))
#|    demo.check(f"a note saved by version 1 opens: {opened.id}", isinstance(opened, Note))
#|    print("       (tests/test_records.py opens it with two later versions of a note)")
#|
#|    demo.title("7. Months later a teammate asks what happened")
#|    listed = demo.lda("runs", "list", "--failed")
#|    line = next(line for line in listed.splitlines() if "cli run " in line)
#|    demo.check("the run that was killed stands out", "unfinished" in line)
#|    run_id = next(word for word in line.split() if word.startswith("run_"))
#|    demo.check("and can be looked up", "app was stopped" in demo.lda("runs", "show", run_id))
#|
#|    demo.title("8. Tomas borrows the laptop, and should not stumble on her keys")
#|    demo.lda("config", "show", show=False)
#|    demo.lda("config", "set", "LDA_OPENAI_API_KEY", KEY)
#|    demo.lda("--set", f"logging.level={KEY}", "doctor", show=False)
#|    program = (
#|        "import logging, os, lda.app\n"
#|        "with lda.app.start() as app:\n"
#|        "    key = app.settings.current.secrets.provider_key('openai').get_secret_value()\n"
#|        "    try: raise ValueError(f'The provider refused {key}')\n"
#|        "    except ValueError: logging.getLogger('lda').exception('Failed with %s', key)"
#|    )
#|    demo.run(["-c", program], show=False)
#|    files = [path for path in demo.folder.rglob("*") if path.is_file()]
#|    logged = [path for path in files if path.parent.name == "logs"]
#|    demo.check(
#|        "an error that contains her key was logged",
#|        any(b"The provider refused ****" in path.read_bytes() for path in logged),
#|    )
#|    holding = [path.name for path in files if KEY.encode() in path.read_bytes()]
#|    demo.check(f"her key is only in .env, out of {len(files)} files", holding == [".env"])
#|    demo.check("her key never appeared on screen", KEY not in demo.output)
#|
#|
#|def read(path: Path) -> dict[str, object]:
#|    content: dict[str, object] = json.loads(path.read_text(encoding="utf-8"))
#|    return content
#|
#|
#|def main() -> None:
#|    sys.stdout.reconfigure(errors="backslashreplace")  # type: ignore[union-attr]
#|    with tempfile.TemporaryDirectory() as folder:
#|        play(Demo(Path(folder)))
#|    print("\nThe whole story works.")
#|
#|
#|if __name__ == "__main__":
#|    main()
#FILE 114db25739c0 src/lda/__init__.py
#|"""Local Desktop Agent: the backend and agent layer of a private desktop assistant."""
#|
#|__version__ = "0.1.0"
#FILE 72787f3fa1cd src/lda/__main__.py
#|"""Lets "python -m lda" do the same as "lda"."""
#|
#|from lda.cli import main
#|
#|main()
#FILE 7a6ffdb44c6c src/lda/app.py
#|"""Starts and stops the parts of the app in the right order.
#|
#|settings -> data folder -> run records -> logging -> react to changed settings
#|"""
#|
#|from __future__ import annotations
#|
#|import logging
#|from collections.abc import Iterable, Iterator
#|from contextlib import contextmanager
#|from dataclasses import dataclass
#|
#|from lda import logs, observability
#|from lda.observability.reader import delete_old_runs
#|from lda.settings.loader import LoadedSettings
#|from lda.settings.manager import Change, SettingsManager
#|from lda.storage.location import DataFolder, DataFolderError, Mode, open_data_folder
#|
#|log = logging.getLogger(__name__)
#|
#|
#|@dataclass
#|class App:
#|    settings: SettingsManager
#|    data: DataFolder | None  # None only if need_data is False and the folder has a problem
#|    data_problem: DataFolderError | None = None
#|
#|
#|@contextmanager
#|def start(
#|    overrides: Iterable[str] = (),
#|    *,
#|    need_data: bool = True,
#|    data_mode: Mode = "normal",
#|    quiet_screen: bool = False,
#|) -> Iterator[App]:
#|    """Start the app for the length of a "with" block.
#|
#|    need_data: False lets commands such as "lda config set" work while the data folder is
#|    missing. Otherwise the user could not correct its path.
#|    """
#|    manager = SettingsManager(overrides)
#|    settings = manager.current.settings
#|    app = App(manager, data=None)
#|    try:
#|        app.data = open_data_folder(manager.home, settings.storage.data_dir, data_mode)
#|    except DataFolderError as error:
#|        if need_data:
#|            raise
#|        app.data_problem = error
#|
#|    observability.configure(app.data.observability if app.data else None)
#|    logs.start_logging(
#|        app.data.logs if app.data else None,
#|        level=settings.logging.level,
#|        console_format=settings.logging.console_format,
#|        quiet_screen=quiet_screen,
#|    )
#|
#|    def react(now: LoadedSettings, change: Change) -> None:
#|        logs.set_level(now.settings.logging.level)
#|        delete_old_files(app)
#|
#|    manager.subscribe(react)
#|    try:
#|        delete_old_files(app)
#|        yield app
#|    finally:
#|        manager.stop()
#|        observability.configure(None)
#|        logs.stop_logging()
#|
#|
#|def delete_old_files(app: App) -> None:
#|    if app.data is None:
#|        return
#|    settings = app.settings.current.settings
#|    old_logs = logs.delete_old_logs(app.data.logs, settings.logging.retention_days)
#|    old_runs = delete_old_runs(app.data.observability, settings.observability.retention_days)
#|    if old_logs or old_runs:
#|        log.info("Deleted %s old log files and %s old days of run records.", old_logs, old_runs)
#FILE f44b8cf9a814 src/lda/cli.py
#|"""The commands a person types, such as "lda doctor".
#|
#|Commands only read what was typed and print answers. The work happens in the other modules.
#|
#|Exit codes: 0 worked, 1 a problem we can explain, 2 the command was typed wrongly,
#|3 something we did not plan for.
#|"""
#|
#|from __future__ import annotations
#|
#|import logging
#|import platform
#|import sys
#|import threading
#|from collections.abc import Iterator
#|from contextlib import contextmanager
#|from itertools import islice
#|from pathlib import Path
#|from typing import Annotated, Any
#|
#|import typer
#|
#|import lda
#|from lda import observability
#|from lda.app import App, start
#|from lda.errors import LdaError
#|from lda.files import one_at_a_time
#|from lda.observability.reader import PastRun, children_of, list_runs, read_run
#|from lda.settings.loader import CONFIG_FILE, ENV_FILE
#|from lda.settings.model import SETTINGS, value_of
#|from lda.settings.secrets import PROVIDER_KEYS, SECRET_NAMES
#|from lda.settings.sources import home_folder
#|from lda.settings.writer import create_if_missing, save_settings, starter_config, starter_env
#|from lda.storage.location import Mode
#|
#|log = logging.getLogger(__name__)
#|
#|# pretty_exceptions would print the values of variables, which could include a key.
#|cli = typer.Typer(
#|    help="Local Desktop Agent: a private assistant that runs on your own computer.",
#|    no_args_is_help=True,
#|    add_completion=False,
#|    pretty_exceptions_enable=False,
#|)
#|config = typer.Typer(help="See and change settings.", no_args_is_help=True)
#|runs = typer.Typer(help="See what the assistant did.", no_args_is_help=True)
#|cli.add_typer(config, name="config")
#|cli.add_typer(runs, name="runs")
#|
#|overrides: list[str] = []  # From --set, for this run only
#|
#|
#|def main() -> None:
#|    # The Windows console cannot show every character. Show a code instead of crashing.
#|    for stream in (sys.stdout, sys.stderr):
#|        stream.reconfigure(errors="backslashreplace")  # type: ignore[union-attr]
#|    cli()
#|
#|
#|@cli.callback()
#|def options(
#|    set_: Annotated[
#|        list[str] | None,
#|        typer.Option("--set", metavar="NAME=VALUE", help="Change a setting for this run only."),
#|    ] = None,
#|) -> None:
#|    overrides[:] = set_ or []
#|
#|
#|@contextmanager
#|def command(
#|    name: str, *, need_data: bool = True, data_mode: Mode = "normal", quiet_screen: bool = True
#|) -> Iterator[App]:
#|    """Everything a command needs: a started app, a run record and clear errors."""
#|    run_id = None
#|    try:
#|        with (
#|            start(
#|                overrides, need_data=need_data, data_mode=data_mode, quiet_screen=quiet_screen
#|            ) as app,
#|            observability.run("cli", name) as run,
#|        ):
#|            run_id = run.id
#|            try:
#|                yield app
#|            except (LdaError, KeyboardInterrupt):
#|                raise
#|            except Exception:
#|                log.exception("The command %s failed.", name)
#|                raise
#|    except LdaError as error:
#|        typer.echo(error.explain(), err=True)
#|        raise typer.Exit(1) from None
#|    except KeyboardInterrupt:
#|        raise typer.Exit(0) from None
#|    except Exception as error:
#|        typer.echo(
#|            f"Something went wrong that we did not plan for ({type(error).__name__}).", err=True
#|        )
#|        if run_id:
#|            typer.echo(f"The details are in the log, and in: lda runs show {run_id}", err=True)
#|        raise typer.Exit(3) from None
#|
#|
#|# --- Setting up ---------------------------------------------------------------------------
#|
#|
#|@cli.command()
#|def init(
#|    new_data: Annotated[
#|        bool, typer.Option("--new-data", help="Start again with an empty data folder.")
#|    ] = False,
#|    use_existing: Annotated[
#|        bool, typer.Option("--use-existing", help="Use the data already in the data folder.")
#|    ] = False,
#|) -> None:
#|    """Create the settings files and the data folder. Never replaces anything."""
#|    if new_data and use_existing:
#|        raise typer.BadParameter("Choose --new-data or --use-existing, not both.")
#|    try:
#|        home = home_folder()
#|        with one_at_a_time(home):
#|            for path, text in (
#|                (home / CONFIG_FILE, starter_config(home)),
#|                (home / ENV_FILE, starter_env()),
#|            ):
#|                created = create_if_missing(path, text)
#|                typer.echo(f"{'Created' if created else 'Kept   '}  {path}")
#|    except LdaError as error:
#|        typer.echo(error.explain(), err=True)
#|        raise typer.Exit(1) from None
#|
#|    mode: Mode = "new" if new_data else "adopt" if use_existing else "normal"
#|    with command("init", data_mode=mode) as app:
#|        assert app.data is not None
#|        typer.echo(f"Ready    {app.data.path}")
#|        show_warnings(app)
#|        typer.echo("\nNext: lda doctor")
#|
#|
#|@cli.command()
#|def doctor() -> None:
#|    """Check the set-up, and show where everything is."""
#|    try:
#|        home = home_folder()
#|        show_table([("App", lda.__version__), ("Python", platform.python_version())])
#|        show_table([("Home folder", home), ("Settings", home / CONFIG_FILE)])
#|        show_table([("Secrets", home / ENV_FILE)])
#|    except LdaError as error:
#|        typer.echo(error.explain(), err=True)
#|        raise typer.Exit(1) from None
#|
#|    with command("doctor", need_data=False) as app:
#|        if app.data:
#|            show_table(
#|                [
#|                    ("Data folder", app.data.path),
#|                    ("Logs", app.data.logs),
#|                    ("Run records", f"{app.data.observability}  (see: lda runs list)"),
#|                ]
#|            )
#|        secrets = app.settings.current.secrets
#|        ready = [name for name, variable in PROVIDER_KEYS.items() if secrets.is_set(variable)]
#|        show_table([("LLM keys", ", ".join(ready) or "none yet. Only assistants need one")])
#|        show_warnings(app)
#|        if app.data_problem:
#|            raise app.data_problem
#|        typer.echo("\nEverything is fine.")
#|
#|
#|def show_warnings(app: App) -> None:
#|    warnings = list(app.data.warnings) if app.data else []
#|    home = app.settings.home
#|    if sys.platform == "win32" and not home.is_relative_to(Path.home()):
#|        warnings.append(f"{home} is outside your user folder, so others may read your keys.")
#|    for warning in warnings:
#|        typer.echo(f"Warning: {warning}")
#|
#|
#|@cli.command()
#|def run() -> None:
#|    """Keep the app running until you press Ctrl+C. Changed settings apply by themselves.
#|
#|    For now this only watches the settings. M3 adds the local API here.
#|    """
#|    with command("run", quiet_screen=False) as app:
#|        app.settings.start()
#|        log.info("Running. Press Ctrl+C to stop.")
#|        show_warnings(app)
#|        forever = threading.Event()
#|        while not forever.wait(0.5):  # Short waits, because Windows delays Ctrl+C otherwise
#|            pass
#|
#|
#|# --- Settings -----------------------------------------------------------------------------
#|
#|
#|@config.command("show")
#|def config_show() -> None:
#|    """Show every setting, its value, where it came from and when a change applies."""
#|    with command("config.show", need_data=False) as app:
#|        loaded = app.settings.current
#|        rows: list[tuple[Any, ...]] = [("SETTING", "VALUE", "CHANGE APPLIES", "SET IN")]
#|        for name, info in SETTINGS.items():
#|            value = value_of(loaded.settings, name)
#|            shown = f"{value:%H:%M}" if hasattr(value, "hour") else str(value)
#|            applies = "at once" if info.applies == "live" else "after a restart"
#|            rows.append((name, shown, applies, loaded.where[name]))
#|        for name in sorted(SECRET_NAMES):
#|            is_set = loaded.secrets.is_set(name)
#|            rows.append(
#|                (
#|                    name,
#|                    "set" if is_set else "not set",
#|                    "after a restart",
#|                    loaded.where.get(name, ""),
#|                )
#|            )
#|        show_table(rows)
#|
#|
#|@config.command("set")
#|def config_set(name: str, value: str) -> None:
#|    """Check a setting and save it in config.toml."""
#|    with command("config.set", need_data=False) as app:
#|        hidden = save_settings(app.settings.home, {name: value})
#|        observability.record("config.saved", attrs={"settings": [name]})
#|        typer.echo(f"Saved {name}.")
#|        if name in hidden:
#|            typer.echo(f"It has no effect yet, because it is also set in: {hidden[name]}.")
#|        elif SETTINGS[name].applies == "restart":
#|            typer.echo("If the app is running, restart it to use the new value.")
#|        else:
#|            typer.echo("If the app is running, it uses the new value within two seconds.")
#|
#|
#|@config.command("check")
#|def config_check() -> None:
#|    """Check all settings without starting anything."""
#|    with command("config.check", need_data=False):
#|        typer.echo("Your settings are correct.")
#|
#|
#|# --- Run records --------------------------------------------------------------------------
#|
#|
#|@runs.command("list")
#|def runs_list(
#|    limit: Annotated[int, typer.Option(min=1, help="How many runs to show.")] = 20,
#|    failed: Annotated[bool, typer.Option("--failed", help="Leave out runs that worked.")] = False,
#|) -> None:
#|    """Show recent runs, newest first."""
#|    with command("runs.list") as app:
#|        assert app.data is not None
#|        found = (
#|            past
#|            for past in list_runs(app.data.observability)
#|            if past.id != observability.current_run_id() and not (failed and past.status == "ok")
#|        )
#|        rows: list[tuple[Any, ...]] = [("STARTED (UTC)", "RUN", "WHAT", "RESULT", "TIME", "COST")]
#|        for past in islice(found, limit):
#|            rows.append((past.started, past.id, what(past), past.status, took(past), cost(past)))
#|        show_table(rows)
#|
#|
#|@runs.command("show")
#|def runs_show(run_id: str) -> None:
#|    """Show everything that happened in one run."""
#|    with command("runs.show") as app:
#|        assert app.data is not None
#|        past = read_run(app.data.observability, run_id)
#|        result = past.status
#|        if result == "unfinished":
#|            result += " (still running, or the app was stopped before it ended)"
#|        facts = [("Run", past.id), ("What", what(past)), ("Started", past.started)]
#|        facts += [("Result", result), ("Time", took(past)), ("Cost", cost(past) or "none")]
#|        if past.parent_id:
#|            facts.append(("Started by", past.parent_id))
#|        for child in children_of(app.data.observability, run_id):
#|            facts.append(("Started", f"{child.id}  {what(child)}  {child.status}"))
#|        if past.damaged_lines:
#|            facts.append(("Damaged", f"{past.damaged_lines} lines could not be read"))
#|        show_table(facts)
#|        typer.echo()
#|
#|        rows: list[tuple[Any, ...]] = [("TIME (UTC)", "TYPE", "NAME", "STATUS", "MS", "DETAILS")]
#|        for entry in past.entries:
#|            details = {
#|                key: entry[key] for key in ("measures", "attrs", "cost", "error") if key in entry
#|            }
#|            text = "  ".join(f"{k}={v}" for part in details.values() for k, v in part.items())
#|            rows.append(
#|                (
#|                    str(entry.get("ts"))[11:23],
#|                    entry.get("type"),
#|                    entry.get("name"),
#|                    entry.get("status"),
#|                    entry.get("duration_ms", ""),
#|                    text,
#|                )
#|            )
#|        show_table(rows)
#|
#|
#|def what(past: PastRun) -> str:
#|    return f"{past.kind} {past.name}"
#|
#|
#|def took(past: PastRun) -> str:
#|    return "" if past.duration_ms is None else f"{past.duration_ms:.0f} ms"
#|
#|
#|def cost(past: PastRun) -> str:
#|    return ", ".join(f"{amount} {currency}" for currency, amount in past.costs.items())
#|
#|
#|def show_table(rows: list[tuple[Any, ...]]) -> None:
#|    """Print rows with their columns lined up. Two-column tables line up with each other."""
#|    widths = [max(len(str(row[i])) for row in rows) for i in range(len(rows[0]))]
#|    if len(widths) == 2:
#|        widths[0] = max(widths[0], 12)
#|    for row in rows:
#|        cells = [str(cell).ljust(width) for cell, width in zip(row, widths, strict=True)]
#|        typer.echo("  ".join(cells).rstrip())
#FILE 5c9125f099af src/lda/clock.py
#|"""The only place in the project that reads the time.
#|
#|Code calls clock.now() and clock.monotonic() instead of asking Python directly. Tests can
#|then swap these for a pretend clock and check things like "what happens at midnight".
#|"""
#|
#|from __future__ import annotations
#|
#|import time
#|from datetime import UTC, datetime
#|from functools import cache
#|from zoneinfo import available_timezones
#|
#|
#|def now() -> datetime:
#|    """The current moment, always in UTC. Use it to record when something happened."""
#|    return datetime.now(UTC)
#|
#|
#|def monotonic() -> float:
#|    """Seconds on a stopwatch that only goes forward. Use it to measure how long something took.
#|
#|    Subtracting two now() values can be wrong, even negative, if Windows corrects its clock
#|    in between.
#|    """
#|    return time.perf_counter()
#|
#|
#|def to_text(moment: datetime) -> str:
#|    """Write a moment in our one standard form, for example 2026-12-15T10:15:30.123Z."""
#|    if moment.tzinfo is None:
#|        raise ValueError("This time has no time zone, so it does not name an exact moment.")
#|    text = moment.astimezone(UTC).isoformat(timespec="milliseconds")
#|    return text.replace("+00:00", "Z")
#|
#|
#|@cache
#|def time_zones() -> frozenset[str]:
#|    """Every time zone name we accept, such as Asia/Kolkata."""
#|    return frozenset(available_timezones())
#FILE 899ef6678d7c src/lda/domain/__init__.py
#|"""The things the user owns: tasks, events, notes, conversations and messages.
#|
#|This package knows nothing about settings, logging or storage. M2 saves these records.
#|
#|Files in this package:
#|    records.py  what all records share, and how old versions are opened
#|    time.py     local times with a time zone
#|    models.py   the records themselves
#|"""
#|
#|from lda.domain.models import Conversation, Event, Message, Note, Task, new_message
#|from lda.domain.records import Record, RecordError, open_record
#|from lda.domain.time import LocalTime
#|
#|__all__ = [
#|    "Conversation",
#|    "Event",
#|    "LocalTime",
#|    "Message",
#|    "Note",
#|    "Record",
#|    "RecordError",
#|    "Task",
#|    "new_message",
#|    "open_record",
#|]
#FILE 56dae33ae8ce src/lda/domain/models.py
#|"""The records the user owns. The words are defined in docs/GLOSSARY.md."""
#|
#|from __future__ import annotations
#|
#|from datetime import date
#|from typing import Annotated, ClassVar, Literal, Self
#|
#|from pydantic import AfterValidator, BeforeValidator, model_validator
#|
#|from lda.domain.records import Record, RecordError
#|from lda.domain.time import LocalTime
#|from lda.text import make_storable
#|
#|
#|def _storable(value: object) -> object:
#|    # Runs before pydantic, which refuses text that contains broken characters.
#|    return make_storable(value) if isinstance(value, str) else value
#|
#|
#|def _not_empty(value: str) -> str:
#|    if not value.strip():
#|        raise ValueError("it cannot be empty")
#|    return value
#|
#|
#|Text = Annotated[str, BeforeValidator(_storable)]
#|Title = Annotated[Text, AfterValidator(_not_empty)]
#|
#|
#|class Task(Record):
#|    KIND: ClassVar[str] = "task"
#|
#|    title: Title
#|    details: Text = ""
#|    status: Literal["open", "done"] = "open"
#|    due: date | None = None
#|
#|
#|class Event(Record):
#|    KIND: ClassVar[str] = "event"
#|
#|    title: Title
#|    starts: LocalTime
#|    ends: LocalTime  # It has its own time zone: a flight can land in another country
#|    location: Text = ""
#|    details: Text = ""
#|
#|    @model_validator(mode="after")
#|    def _ends_after_it_starts(self) -> Self:
#|        # Compare exact moments. The local clock may show an earlier time at the end.
#|        if self.ends.moment <= self.starts.moment:
#|            raise ValueError("it must end after it starts")
#|        return self
#|
#|
#|class Note(Record):
#|    KIND: ClassVar[str] = "note"
#|
#|    title: Title
#|    body: Text = ""
#|
#|
#|class Conversation(Record):
#|    KIND: ClassVar[str] = "conversation"
#|
#|    title: Title
#|
#|
#|class Message(Record):
#|    KIND: ClassVar[str] = "message"
#|
#|    conversation_id: str
#|    role: Literal["user", "assistant", "system", "tool"]
#|    text: Text
#|
#|
#|def new_message(
#|    conversation_id: str,
#|    role: Literal["user", "assistant", "system", "tool"],
#|    text: str,
#|    *,
#|    max_chars: int,
#|) -> Message:
#|    """Create a message. max_chars comes from the live setting limits.max_message_chars.
#|
#|    The limit is checked here and not in Message, so that lowering it later does not make
#|    older, longer messages impossible to open.
#|    """
#|    if len(text) > max_chars:
#|        raise RecordError(
#|            f"This message has {len(text)} characters. The limit is {max_chars}.",
#|            hint="Shorten it, or raise the setting limits.max_message_chars.",
#|        )
#|    return Message.create(conversation_id=conversation_id, role=role, text=text)
#|
#|
#|RECORD_TYPES: dict[str, type[Record]] = {
#|    record_type.KIND: record_type for record_type in (Task, Event, Note, Conversation, Message)
#|}
#FILE b1b2b8465aed src/lda/domain/records.py
#|"""What every record has in common, and how records from older versions are opened.
#|
#|A saved record says which version of its layout it uses. When the layout changes, we raise
#|the version and add a small function that turns the old layout into the new one. Opening a
#|record runs these one after the other, so a note from the first release always opens:
#|
#|    version 1 --upgrade--> version 2 --upgrade--> version 3
#|
#|To change a record:
#|    1. change its fields in models.py
#|    2. raise its VERSION by one
#|    3. add a function to its UPGRADES, under the old version number
#|    4. save an example of the new version in tests/fixtures/records, and never edit old ones
#|"""
#|
#|from __future__ import annotations
#|
#|from collections.abc import Callable, Mapping
#|from copy import deepcopy
#|from datetime import UTC
#|from typing import Annotated, Any, ClassVar, Self
#|
#|from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, ValidationError
#|
#|from lda import clock
#|from lda.errors import LdaError
#|from lda.ids import new_record_id
#|
#|Upgrade = Callable[[dict[str, Any]], dict[str, Any]]
#|Moment = Annotated[AwareDatetime, AfterValidator(lambda value: value.astimezone(UTC))]
#|
#|
#|class RecordError(LdaError):
#|    """A record is wrong. The message names the fields but never repeats their content."""
#|
#|    code = "invalid_record"
#|
#|
#|class Record(BaseModel):
#|    # hide_input_in_errors: pydantic's own errors would otherwise contain the user's text.
#|    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
#|
#|    KIND: ClassVar[str]
#|    VERSION: ClassVar[int] = 1
#|    UPGRADES: ClassVar[Mapping[int, Upgrade]] = {}
#|
#|    id: str
#|    created_at: Moment
#|    updated_at: Moment
#|
#|    @classmethod
#|    def create(cls, **fields: Any) -> Self:
#|        """Make a new record, with a new ID and the current time."""
#|        now = clock.now()
#|        return build(
#|            cls, {"id": new_record_id(cls.KIND), "created_at": now, "updated_at": now, **fields}
#|        )
#|
#|    def change(self, **fields: Any) -> Self:
#|        """A copy with some fields changed. The original stays as it was."""
#|        return build(type(self), {**dict(self), "updated_at": clock.now(), **fields})
#|
#|    def to_dict(self) -> dict[str, Any]:
#|        """The form to save: plain values, with the kind and the version."""
#|        return {
#|            "kind": self.KIND,
#|            "schema_version": self.VERSION,
#|            **self.model_dump(mode="json"),
#|        }
#|
#|
#|def build[R: Record](record_type: type[R], fields: Mapping[str, Any]) -> R:
#|    problem = None
#|    try:
#|        return record_type.model_validate(dict(fields))
#|    except ValidationError as error:
#|        details = []
#|        for item in error.errors(include_input=False, include_url=False):
#|            field = ".".join(str(part) for part in item["loc"]) or record_type.KIND
#|            details.append(f"{field}: {item['msg'].removeprefix('Value error, ')}")
#|        problem = "; ".join(details)
#|    raise RecordError(f"This {record_type.KIND} is not valid. {problem}.")
#|
#|
#|def open_record(
#|    saved: Mapping[str, Any], types: Mapping[str, type[Record]] | None = None
#|) -> Record:
#|    """Turn a saved record into a current one, upgrading it if it is old."""
#|    if types is None:
#|        from lda.domain.models import RECORD_TYPES
#|
#|        types = RECORD_TYPES
#|    content = deepcopy(dict(saved))  # Never change what the caller has
#|    kind, version = content.pop("kind", None), content.pop("schema_version", None)
#|
#|    record_type = types.get(kind) if isinstance(kind, str) else None
#|    if record_type is None:
#|        raise RecordError("This record is of an unknown kind.")
#|    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
#|        raise RecordError(f"This {kind} does not say which version it is.")
#|    if version > record_type.VERSION:
#|        raise RecordError(
#|            f"This {kind} was saved by a newer version of the app.",
#|            hint="Update the app to open it. The saved copy has not been changed.",
#|        )
#|    for step in range(version, record_type.VERSION):
#|        content = record_type.UPGRADES[step](content)
#|    return build(record_type, content)
#FILE 93eb8e938d8a src/lda/domain/time.py
#|"""A time on a clock in a particular place.
#|
#|"9 am in London" must stay 9 am when the clocks change, so we store what the clock shows and
#|the name of the time zone, and work out the exact moment when it is needed.
#|"""
#|
#|from __future__ import annotations
#|
#|from datetime import UTC, datetime
#|from typing import Literal, Self
#|from zoneinfo import ZoneInfo
#|
#|from pydantic import BaseModel, ConfigDict, field_validator
#|
#|from lda import clock
#|from lda.errors import LdaError
#|
#|
#|class NoSuchTimeError(LdaError):
#|    code = "no_such_time"
#|
#|
#|class LocalTime(BaseModel):
#|    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
#|
#|    local: datetime  # What the clock on the wall shows
#|    zone: str  # For example "Asia/Kolkata"
#|    # When the clocks go back, one hour happens twice: 0 is the first time, 1 the second.
#|    fold: Literal[0, 1] = 0
#|
#|    @field_validator("local")
#|    @classmethod
#|    def _has_no_offset(cls, value: datetime) -> datetime:
#|        if value.tzinfo is not None:
#|            raise ValueError("give the local time without an offset, and the zone separately")
#|        return value
#|
#|    @field_validator("zone")
#|    @classmethod
#|    def _is_known(cls, value: str) -> str:
#|        if value not in clock.time_zones():
#|            raise ValueError("this is not a known time zone, such as Asia/Kolkata")
#|        return value
#|
#|    @classmethod
#|    def at(cls, local: datetime, zone: str, *, fold: Literal[0, 1] = 0) -> Self:
#|        """Use this for a new time. It also checks that the time really exists.
#|
#|        When the clocks go forward, one hour is skipped. Python accepts such a time without
#|        a word and means something else by it.
#|
#|        Opening a saved record does not make this check. Governments change time zone rules,
#|        and an event saved under the old rules must still open.
#|        """
#|        result = cls(local=local, zone=zone, fold=fold)
#|        if result.moment.astimezone(ZoneInfo(zone)).replace(tzinfo=None) != local:
#|            raise NoSuchTimeError(
#|                f"{local:%H:%M} on {local:%d %B %Y} does not exist in {zone}.",
#|                hint="The clocks go forward and skip that hour. Choose a time before or after it.",
#|            )
#|        return result
#|
#|    @property
#|    def moment(self) -> datetime:
#|        """The exact moment, in UTC. Use it to compare times in different places."""
#|        return self.local.replace(tzinfo=ZoneInfo(self.zone), fold=self.fold).astimezone(UTC)
#FILE 633669590373 src/lda/errors.py
#|"""The one kind of error this project raises on purpose.
#|
#|Every planned error says what went wrong, how to fix it, and has a short code that
#|programs can check. Anything else that is raised is a bug.
#|"""
#|
#|from __future__ import annotations
#|
#|
#|class LdaError(Exception):
#|    """Base for all planned errors. Each area of the project makes its own subclass.
#|
#|    Never put a secret, or text the user wrote, in the message or the hint: both can be
#|    shown on screen and written to logs.
#|    """
#|
#|    code = "error"
#|
#|    def __init__(self, message: str, *, hint: str | None = None) -> None:
#|        super().__init__(message)
#|        self.message = message
#|        self.hint = hint
#|
#|    def explain(self) -> str:
#|        """The full text to show a person."""
#|        return self.message if self.hint is None else f"{self.message}\n{self.hint}"
#FILE a6c20526a7db src/lda/files.py
#|"""Saving small files safely."""
#|
#|from __future__ import annotations
#|
#|import os
#|import secrets
#|import sys
#|import time
#|from collections.abc import Iterator
#|from contextlib import contextmanager
#|from pathlib import Path
#|
#|from lda.errors import LdaError
#|
#|if sys.platform == "win32":
#|    import msvcrt
#|else:
#|    import fcntl
#|
#|LOCK_FILE = "lda.lock"
#|LONGEST_WAIT = 200  # Attempts, 0.05 seconds apart: about ten seconds
#|
#|
#|class FileError(LdaError):
#|    code = "file"
#|
#|
#|def write_atomically(path: Path, content: bytes) -> None:
#|    """Replace a file in one step, so that nobody ever sees half of it.
#|
#|    The new content goes to a temporary file first. If the computer stops at any point, the
#|    file holds either all of the old content or all of the new.
#|    """
#|    temporary = path.with_name(f"{path.name}.{secrets.token_hex(4)}.tmp")
#|    try:
#|        with open(temporary, "wb") as file:
#|            file.write(content)
#|            file.flush()
#|            os.fsync(file.fileno())  # Wait until it is really on the disk
#|        _replace(temporary, path)
#|    finally:
#|        temporary.unlink(missing_ok=True)
#|
#|
#|def _replace(source: Path, target: Path) -> None:
#|    # Windows refuses while another program has the target open, usually for a moment only.
#|    for _ in range(20):
#|        try:
#|            os.replace(source, target)
#|            return
#|        except PermissionError:
#|            time.sleep(0.05)
#|    os.replace(source, target)
#|
#|
#|@contextmanager
#|def one_at_a_time(home: Path) -> Iterator[None]:
#|    """Let only one program at a time change the files in the home folder.
#|
#|    Without this, two programs could read the same file, each make a change, and the second
#|    would remove the change of the first. If a program is killed, the system opens the lock.
#|    """
#|    try:
#|        home.mkdir(parents=True, exist_ok=True)
#|        file = open(home / LOCK_FILE, "a+b")  # noqa: SIM115
#|    except OSError as error:
#|        raise FileError(
#|            f"Cannot write to {home}: {error.strerror}.",
#|            hint="Check that it is a folder and that you may write to it.",
#|        ) from None
#|    with file:
#|        for _ in range(LONGEST_WAIT):
#|            if _try_to_lock(file.fileno()):
#|                break
#|            time.sleep(0.05)
#|        else:
#|            raise FileError(
#|                "Another program is changing the settings.", hint="Try again in a moment."
#|            )
#|        yield  # Closing the file opens the lock
#|
#|
#|def _try_to_lock(file_number: int) -> bool:
#|    try:
#|        if sys.platform == "win32":
#|            os.lseek(file_number, 0, os.SEEK_SET)
#|            msvcrt.locking(file_number, msvcrt.LK_NBLCK, 1)
#|        else:
#|            fcntl.flock(file_number, fcntl.LOCK_EX | fcntl.LOCK_NB)
#|    except OSError:
#|        return False
#|    return True
#FILE 943a131a6a05 src/lda/ids.py
#|"""Unique IDs for runs and records."""
#|
#|from __future__ import annotations
#|
#|import re
#|import secrets
#|from datetime import UTC, date, datetime
#|
#|from lda import clock
#|from lda.errors import LdaError
#|
#|RUN_ID = re.compile(r"run_([0-9]{8}T[0-9]{6}Z)_[0-9a-f]{16}")
#|RUN_TIME_FORMAT = "%Y%m%dT%H%M%SZ"
#|KIND = re.compile(r"[a-z]+")
#|
#|
#|class InvalidIdError(LdaError):
#|    code = "invalid_id"
#|
#|
#|def new_run_id() -> str:
#|    """For example run_20261215T101530Z_9f2c4e7ab1d05836: when it started, then a random part."""
#|    return f"run_{clock.now().strftime(RUN_TIME_FORMAT)}_{secrets.token_hex(8)}"
#|
#|
#|def run_date(run_id: str) -> date:
#|    """The UTC day a run started, which is also the name of the folder that holds its file.
#|
#|    A run ID can be typed by a user and becomes part of a file path. Accepting only our exact
#|    format means something like "../../secrets" can never reach the disk.
#|    """
#|    match = RUN_ID.fullmatch(run_id)
#|    if match:
#|        try:
#|            return datetime.strptime(match[1], RUN_TIME_FORMAT).replace(tzinfo=UTC).date()
#|        except ValueError:
#|            pass  # The right shape but not a real date, such as month 13.
#|    raise InvalidIdError(
#|        "That is not a run ID.",
#|        hint="A run ID looks like run_20261215T101530Z_9f2c4e7ab1d05836.",
#|    )
#|
#|
#|def new_record_id(kind: str) -> str:
#|    """For example note_3f9a...: the kind in front makes an ID easy to recognise in a log."""
#|    if not KIND.fullmatch(kind):
#|        raise ValueError("The kind of record must be lowercase letters, such as 'note'.")
#|    return f"{kind}_{secrets.token_hex(16)}"
#FILE 572f554814e6 src/lda/logs.py
#|"""Logging: messages that help to find the cause of a problem.
#|
#|  Screen: short lines for people, or JSON if logging.console_format says so.
#|  File:   one JSON object on each line, in <data folder>/logs.
#|
#|Both carry the run ID, so a log line leads to the record of the run and back.
#|
#|Every line passes through safe_for_logs, which hides secrets and personal details. Even so,
#|our rule is to log IDs and sizes, never what the user wrote.
#|"""
#|
#|from __future__ import annotations
#|
#|import json
#|import logging
#|import os
#|import re
#|import sys
#|import traceback
#|from datetime import UTC, datetime, timedelta
#|from pathlib import Path
#|from typing import TextIO
#|
#|from lda import clock
#|from lda.observability import current_run_id
#|from lda.redaction import safe_for_logs
#|
#|LARGEST_FILE = 10_000_000  # bytes
#|FILE_NAME = re.compile(r"lda-[0-9]{8}T[0-9]{6}Z-[0-9]+-[0-9]+\.jsonl")
#|
#|
#|def message_of(record: logging.LogRecord) -> str:
#|    try:
#|        return safe_for_logs(record.getMessage())
#|    except Exception:
#|        # A mistake in our own log call must not lose the message or stop the app.
#|        return safe_for_logs(f"{record.msg} (the details could not be added)")
#|
#|
#|def error_of(record: logging.LogRecord) -> str | None:
#|    if not record.exc_info or record.exc_info[0] is None:
#|        return None
#|    lines = "".join(traceback.format_exception(*record.exc_info)).splitlines()
#|    return "\n".join(safe_for_logs(line) for line in lines)
#|
#|
#|class JsonFormatter(logging.Formatter):
#|    def format(self, record: logging.LogRecord) -> str:
#|        line = {
#|            "ts": clock.to_text(datetime.fromtimestamp(record.created, UTC)),
#|            "level": record.levelname,
#|            "logger": record.name,
#|            "run_id": current_run_id(),
#|            "message": message_of(record),
#|        }
#|        error = error_of(record)
#|        if error:
#|            line["error"] = error
#|        return json.dumps(line, ensure_ascii=False)
#|
#|
#|class HumanFormatter(logging.Formatter):
#|    def format(self, record: logging.LogRecord) -> str:
#|        time = datetime.fromtimestamp(record.created).strftime("%H:%M:%S")
#|        text = f"{time} {record.levelname:<7} {message_of(record)}"
#|        run_id = current_run_id()
#|        if run_id:
#|            text += f"  [{run_id}]"
#|        error = error_of(record)
#|        return f"{text}\n{error}" if error else text
#|
#|
#|class OurHandler(logging.Handler):
#|    def handleError(self, record: logging.LogRecord) -> None:  # noqa: N802
#|        """If a line cannot be written, carry on.
#|
#|        Python's usual behaviour is to print the original message on screen, before our
#|        protection has been applied to it.
#|        """
#|
#|
#|class ScreenHandler(OurHandler, logging.StreamHandler[TextIO]):
#|    pass
#|
#|
#|class FileHandler(OurHandler):
#|    """Writes to a file that belongs to this process only, and starts a new one when it is full.
#|
#|    Python's own rotation renames files, which Windows refuses while another program has the
#|    file open. Here nothing is ever renamed. The file is created with the first message, so
#|    short commands that log nothing leave nothing behind.
#|    """
#|
#|    def __init__(self, folder: Path, largest: int = LARGEST_FILE) -> None:
#|        super().__init__()
#|        self.folder = folder
#|        self.largest = largest
#|        self.part = 0
#|        self.stamp = f"{clock.now():%Y%m%dT%H%M%SZ}-{os.getpid()}"
#|        self.file: TextIO | None = None
#|
#|    def emit(self, record: logging.LogRecord) -> None:
#|        try:
#|            if self.file is None or self.file.tell() >= self.largest:
#|                self.open_next()
#|            assert self.file is not None
#|            self.file.write(self.format(record) + "\n")
#|            self.file.flush()
#|        except Exception:
#|            self.handleError(record)
#|
#|    def open_next(self) -> None:
#|        if self.file is not None:
#|            self.file.close()
#|            self.file = None
#|        self.part += 1
#|        path = self.folder / f"lda-{self.stamp}-{self.part}.jsonl"
#|        self.file = open(path, "a", encoding="utf-8", newline="\n")  # noqa: SIM115
#|
#|    def close(self) -> None:
#|        if self.file is not None:
#|            self.file.close()
#|            self.file = None
#|        super().close()
#|
#|
#|def start_logging(
#|    folder: Path | None, *, level: str, console_format: str, quiet_screen: bool = False
#|) -> None:
#|    """Set up logging for the whole program. Calling it again replaces the earlier set-up.
#|
#|    quiet_screen: show only warnings and errors on screen, for commands that print an answer.
#|    """
#|    stop_logging()
#|    screen = ScreenHandler(sys.stderr)
#|    screen.setFormatter(JsonFormatter() if console_format == "json" else HumanFormatter())
#|    if quiet_screen:
#|        screen.setLevel(logging.WARNING)
#|
#|    root = logging.getLogger()
#|    root.addHandler(screen)
#|    root.setLevel(logging.WARNING)  # Other libraries: only warnings and errors
#|    set_level(level)
#|    logging.captureWarnings(True)
#|
#|    if folder is not None:
#|        try:
#|            folder.mkdir(parents=True, exist_ok=True)
#|        except OSError as error:
#|            logging.getLogger(__name__).warning("Logs cannot be saved: %s", type(error).__name__)
#|            return
#|        file = FileHandler(folder)
#|        file.setFormatter(JsonFormatter())
#|        root.addHandler(file)
#|
#|
#|def stop_logging() -> None:
#|    root = logging.getLogger()
#|    for handler in list(root.handlers):
#|        if isinstance(handler, OurHandler):
#|            root.removeHandler(handler)
#|            handler.close()
#|    logging.captureWarnings(False)
#|
#|
#|def set_level(level: str) -> None:
#|    """How much detail our own code logs. Can be changed at any time."""
#|    logging.getLogger("lda").setLevel(level)
#|
#|
#|def delete_old_logs(folder: Path, keep_days: int) -> int:
#|    """Delete log files not written to for longer than the limit. Other files are left alone."""
#|    oldest = (clock.now() - timedelta(days=keep_days)).timestamp()
#|    deleted = 0
#|    for path in folder.glob("lda-*.jsonl"):
#|        try:
#|            if FILE_NAME.fullmatch(path.name) and path.stat().st_mtime < oldest:
#|                path.unlink()
#|                deleted += 1
#|        except OSError:
#|            continue  # In use by another process. It will be deleted next time.
#|    return deleted
#FILE 6a665d94073b src/lda/observability/__init__.py
#|"""Records what the system does: when, how long it took, how it ended and what it cost.
#|
#|This is the one global component that every part of the project uses:
#|
#|    from lda import observability
#|
#|    with observability.run("cli", "config.set") as run:
#|        with run.step("validate"):
#|            ...
#|        run.record("config.saved", attrs={"settings": ["logging.level"]})
#|
#|Each run has its own file: <data folder>/observability/<day>/<run id>.jsonl
#|
#|Files in this package:
#|    recorder.py  writes the records
#|    reader.py    finds and reads them
#|"""
#|
#|from lda.observability.recorder import (
#|    Cost,
#|    Run,
#|    configure,
#|    current_run_id,
#|    in_current_run,
#|    record,
#|    run,
#|)
#|
#|__all__ = ["Cost", "Run", "configure", "current_run_id", "in_current_run", "record", "run"]
#FILE 35748adbe6c4 src/lda/observability/reader.py
#|"""Finds and reads the records of past runs."""
#|
#|from __future__ import annotations
#|
#|import json
#|import re
#|import shutil
#|from collections.abc import Iterator
#|from dataclasses import dataclass, field
#|from datetime import date, timedelta
#|from decimal import Decimal, InvalidOperation
#|from pathlib import Path
#|from typing import Any
#|
#|from lda import clock
#|from lda.errors import LdaError
#|from lda.ids import RUN_ID, run_date
#|
#|DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
#|
#|
#|class RunNotFoundError(LdaError):
#|    code = "run_not_found"
#|
#|
#|@dataclass
#|class PastRun:
#|    id: str
#|    parent_id: str | None = None
#|    kind: str = "?"
#|    name: str = "?"
#|    # "unfinished" means there is no end: the run is still going, or the program was stopped.
#|    status: str = "unfinished"
#|    started: str = "?"
#|    duration_ms: float | None = None
#|    costs: dict[str, Decimal] = field(default_factory=dict)  # Total for each currency
#|    entries: list[dict[str, Any]] = field(default_factory=list)
#|    damaged_lines: int = 0
#|
#|
#|def read_run(folder: Path, run_id: str) -> PastRun:
#|    path = folder / run_date(run_id).isoformat() / f"{run_id}.jsonl"
#|    try:
#|        content = path.read_bytes()
#|    except FileNotFoundError:
#|        raise RunNotFoundError(
#|            "There is no record of that run.",
#|            hint="It may have been deleted because of observability.retention_days.",
#|        ) from None
#|
#|    result = PastRun(run_id)
#|    for line in content.splitlines():
#|        try:
#|            add_entry(result, json.loads(line))
#|        except (ValueError, KeyError, TypeError, AttributeError, InvalidOperation):
#|            # For example the last line, if the power failed while it was being written.
#|            result.damaged_lines += 1
#|    return result
#|
#|
#|def add_entry(result: PastRun, entry: dict[str, Any]) -> None:
#|    # Read the cost first: if it is damaged, the whole line is counted as damaged.
#|    cost: dict[str, str] = entry.get("cost") or {"amount": "0", "currency": ""}
#|    amount, currency = Decimal(cost["amount"]), cost["currency"]
#|    if entry["type"] == "start":
#|        result.kind, result.name, result.started = entry["kind"], entry["name"], entry["ts"]
#|        result.parent_id = entry["parent_run_id"]
#|    elif entry["type"] == "end":
#|        result.status, result.duration_ms = entry["status"], entry["duration_ms"]
#|    if currency:
#|        result.costs[currency] = result.costs.get(currency, Decimal(0)) + amount
#|    result.entries.append(entry)
#|
#|
#|def days(folder: Path) -> list[Path]:
#|    """The daily folders, newest first. Anything that is not ours is left out."""
#|    if not folder.is_dir():
#|        return []
#|    return sorted((day for day in folder.iterdir() if DAY.fullmatch(day.name)), reverse=True)
#|
#|
#|def list_runs(folder: Path) -> Iterator[PastRun]:
#|    """Past runs, newest first. Files are read one at a time, so stop whenever you like."""
#|    for day in days(folder):
#|        for path in sorted(day.glob("run_*.jsonl"), reverse=True):
#|            if RUN_ID.fullmatch(path.stem):
#|                yield read_run(folder, path.stem)
#|
#|
#|def children_of(folder: Path, run_id: str) -> list[PastRun]:
#|    """Runs started by this run, on the same day or the next."""
#|    first = run_date(run_id)
#|    nearby = {first.isoformat(), (first + timedelta(days=1)).isoformat()}
#|    wanted = f'"parent_run_id": "{run_id}"'.encode()
#|    return [
#|        read_run(folder, path.stem)
#|        for day in reversed(days(folder))
#|        if day.name in nearby
#|        for path in sorted(day.glob("run_*.jsonl"))
#|        # A quick look at the text first, so that only the right files are read properly.
#|        if RUN_ID.fullmatch(path.stem) and wanted in path.read_bytes()
#|    ]
#|
#|
#|def delete_old_runs(folder: Path, keep_days: int) -> int:
#|    """Delete whole days older than the limit, and return how many were deleted."""
#|    oldest = clock.now().date() - timedelta(days=keep_days)
#|    deleted = 0
#|    for day in days(folder):
#|        try:
#|            is_old = date.fromisoformat(day.name) < oldest
#|        except ValueError:
#|            continue  # It looks like a date but is not one, such as 2026-99-99
#|        if is_old:
#|            shutil.rmtree(day, ignore_errors=True)
#|            deleted += not day.exists()
#|    return deleted
#FILE 83c2d660cf09 src/lda/observability/recorder.py
#|"""Writes one file for each run, with one JSON entry on each line.
#|
#|A run is one thing the user or the system asked for: a command now, and later a request, a
#|job or an assistant at work. A run started inside another run remembers its parent.
#|
#|Two promises:
#|  - Recording never stops the work. If the disk is full, the app carries on.
#|  - No personal content. Entries hold IDs, numbers, times and labels from a fixed list.
#|"""
#|
#|from __future__ import annotations
#|
#|import asyncio
#|import json
#|import logging
#|import math
#|import re
#|import threading
#|from collections.abc import Callable, Iterator, Mapping, Sequence
#|from contextlib import contextmanager
#|from contextvars import ContextVar, copy_context
#|from dataclasses import dataclass
#|from decimal import Decimal
#|from functools import wraps
#|from pathlib import Path
#|from typing import IO, Any, Literal
#|
#|import lda
#|from lda import clock
#|from lda.errors import LdaError
#|from lda.ids import new_run_id, run_date
#|from lda.redaction import safe_for_logs
#|
#|ENTRY_VERSION = 1
#|
#|Status = Literal["started", "ok", "error", "cancelled", "waiting", "retrying"]
#|
#|# The only labels an entry may carry. Adding one is a decision: it must never hold anything
#|# the user wrote, such as a title, a message or a file name.
#|APPROVED_LABELS = frozenset({"app_version", "mode", "reason", "settings", "source", "waiting"})
#|
#|# The tests turn this on. A mistake in our own code, such as an unapproved label, then
#|# raises an error. In real use the entry is written without the mistake.
#|STRICT = False
#|
#|NAME = re.compile(r"[A-Za-z0-9_.:/{}-]{1,80}")
#|LONGEST_LABEL = 100
#|
#|GUIDE = """\
#|This folder records what the assistant did. Nothing here is sent anywhere.
#|
#|  <day>/<run id>.jsonl   one file for each run, one JSON entry on each line (days are in UTC)
#|
#|The easy way to read it:
#|  lda runs list            recent runs, newest first
#|  lda runs show <run id>   everything that happened in one run
#|
#|Entries hold times, durations, results and costs, never your notes, messages or keys.
#|It is safe to delete old days. The setting observability.retention_days does it for you.
#|"""
#|
#|log = logging.getLogger(__name__)
#|_current: ContextVar[Run | None] = ContextVar("current_run", default=None)
#|
#|
#|@dataclass(frozen=True)
#|class Cost:
#|    """An exact amount of money. It uses Decimal, because 0.1 + 0.2 is not 0.3 with floats."""
#|
#|    amount: Decimal
#|    currency: str = "USD"
#|
#|    def __post_init__(self) -> None:
#|        if not isinstance(self.amount, Decimal) or not self.amount.is_finite() or self.amount < 0:
#|            raise ValueError("A cost must be a Decimal that is zero or more.")
#|
#|
#|class Recorder:
#|    """Knows where files go, and copes when they cannot be written."""
#|
#|    def __init__(self, folder: Path | None) -> None:
#|        self.folder = folder
#|        self.lost = 0
#|        if folder is not None:
#|            try:
#|                folder.mkdir(parents=True, exist_ok=True)
#|                (folder / "README.txt").write_text(GUIDE, encoding="utf-8")
#|            except OSError as error:
#|                self.failed(error)
#|
#|    def failed(self, error: Exception) -> None:
#|        self.lost += 1
#|        if self.lost == 1:  # Say it once, not thousands of times
#|            log.warning("Run records cannot be saved: %s", type(error).__name__)
#|
#|
#|_recorder = Recorder(None)
#|
#|
#|def configure(folder: Path | None) -> Recorder:
#|    """Choose where records go. None means nowhere, for example when the drive is missing."""
#|    global _recorder
#|    _recorder = Recorder(folder)
#|    return _recorder
#|
#|
#|class Run:
#|    def __init__(self, recorder: Recorder, kind: str, name: str, parent_id: str | None) -> None:
#|        self.id = new_run_id()
#|        self.parent_id = parent_id
#|        self.kind = kind
#|        self.name = name
#|        self._recorder = recorder
#|        self._lock = threading.Lock()  # Several threads may work on one run
#|        self._file: IO[str] | None = None
#|        self._count = 0
#|
#|    def record(
#|        self,
#|        name: str,
#|        *,
#|        status: Status = "ok",
#|        duration_ms: float | None = None,
#|        cost: Cost | None = None,
#|        measures: Mapping[str, int | float] | None = None,
#|        attrs: Mapping[str, str | Sequence[str]] | None = None,
#|        error: BaseException | None = None,
#|    ) -> None:
#|        """Write one entry.
#|
#|        measures: numbers, such as counts, sizes or tokens.
#|        attrs: short labels. Only the names in APPROVED_LABELS are allowed.
#|        error: only its type and code are kept, because its message could hold user content.
#|        """
#|        self._write("event", name, status, duration_ms, cost, measures, attrs, error)
#|
#|    @contextmanager
#|    def step(self, name: str) -> Iterator[None]:
#|        """Time one part of the run and record how it ended."""
#|        started = clock.monotonic()
#|        try:
#|            yield
#|        except BaseException as error:
#|            self._write("step", name, result_of(error), since(started), error=error)
#|            raise
#|        self._write("step", name, "ok", since(started))
#|
#|    def _write(
#|        self,
#|        entry_type: str,
#|        name: str,
#|        status: Status,
#|        duration_ms: float | None = None,
#|        cost: Cost | None = None,
#|        measures: Mapping[str, int | float] | None = None,
#|        attrs: Mapping[str, str | Sequence[str]] | None = None,
#|        error: BaseException | None = None,
#|    ) -> None:
#|        if self._recorder.folder is None:
#|            return
#|        try:
#|            entry: dict[str, Any] = {
#|                "v": ENTRY_VERSION,
#|                "run_id": self.id,
#|                "parent_run_id": self.parent_id,
#|                "type": entry_type,
#|                "kind": self._checked_name(self.kind),
#|                "name": self._checked_name(name),
#|                "status": status,
#|            }
#|            if duration_ms is not None:
#|                entry["duration_ms"] = round(duration_ms, 3)
#|            if cost is not None:
#|                entry["cost"] = {"amount": format(cost.amount, "f"), "currency": cost.currency}
#|            if measures:
#|                entry["measures"] = self._checked_measures(measures)
#|            if attrs:
#|                entry["attrs"] = self._checked_labels(attrs)
#|            if error is not None:
#|                code = error.code if isinstance(error, LdaError) else "unexpected"
#|                entry["error"] = {"code": code, "type": type(error).__name__}
#|            with self._lock:
#|                # Numbered and timed inside the lock, so the order in the file is the real one.
#|                self._count += 1
#|                entry |= {"seq": self._count, "ts": clock.to_text(clock.now())}
#|                self._append(json.dumps(entry, ensure_ascii=False) + "\n")
#|        except Exception as problem:
#|            if STRICT and not isinstance(problem, OSError):
#|                raise
#|            self._recorder.failed(problem)
#|
#|    def _append(self, line: str) -> None:
#|        if self._file is None:
#|            assert self._recorder.folder is not None
#|            folder = self._recorder.folder / run_date(self.id).isoformat()
#|            folder.mkdir(parents=True, exist_ok=True)
#|            path = folder / f"{self.id}.jsonl"
#|            self._file = open(path, "a", encoding="utf-8", newline="\n")  # noqa: SIM115
#|        self._file.write(line)
#|        self._file.flush()  # So the entry survives if the program is killed
#|
#|    def close(self) -> None:
#|        with self._lock:
#|            if self._file is not None:
#|                try:
#|                    self._file.close()
#|                except OSError as error:
#|                    self._recorder.failed(error)
#|                self._file = None  # A late entry simply opens the file again
#|
#|    def _checked_name(self, name: str) -> str:
#|        if NAME.fullmatch(name):
#|            return name
#|        if STRICT:
#|            raise ValueError(f"Not a valid name for an entry: {name!r}")
#|        return "invalid_name"
#|
#|    def _checked_measures(self, measures: Mapping[str, int | float]) -> dict[str, int | float]:
#|        checked = {}
#|        for name, value in measures.items():
#|            is_number = isinstance(value, int | float) and not isinstance(value, bool)
#|            if is_number and math.isfinite(value) and NAME.fullmatch(name):
#|                checked[name] = value
#|            elif STRICT:
#|                raise ValueError(f"A measure must be a number with a simple name: {name!r}")
#|        return checked
#|
#|    def _checked_labels(
#|        self, attrs: Mapping[str, str | Sequence[str]]
#|    ) -> dict[str, str | list[str]]:
#|        checked: dict[str, str | list[str]] = {}
#|        for name, value in attrs.items():
#|            if name in APPROVED_LABELS:
#|                if isinstance(value, str):
#|                    checked[name] = short(value)
#|                else:
#|                    checked[name] = [short(item) for item in value]
#|            elif STRICT:
#|                raise ValueError(f"{name!r} is not in APPROVED_LABELS.")
#|        return checked
#|
#|
#|def short(text: str) -> str:
#|    return safe_for_logs(text)[:LONGEST_LABEL]
#|
#|
#|def since(started: float) -> float:
#|    return (clock.monotonic() - started) * 1000
#|
#|
#|def result_of(error: BaseException) -> Status:
#|    stopped = (asyncio.CancelledError, KeyboardInterrupt, GeneratorExit)
#|    return "cancelled" if isinstance(error, stopped) else "error"
#|
#|
#|@contextmanager
#|def run(kind: str, name: str, *, parent_id: str | None = None) -> Iterator[Run]:
#|    """Start a run. Everything recorded inside the "with" block belongs to it.
#|
#|    parent_id is needed only when the parent is no longer active, for example when a queued
#|    job starts long after the request that created it.
#|    """
#|    outer = _current.get()
#|    if parent_id is None and outer is not None:
#|        parent_id = outer.id
#|    this = Run(_recorder, kind, name, parent_id)
#|    started = clock.monotonic()
#|    # Written straight away: a run with a start but no end is how we notice a crash.
#|    this._write("start", name, "started", attrs={"app_version": lda.__version__})
#|    token = _current.set(this)
#|    try:
#|        yield this
#|    except BaseException as error:
#|        this._write("end", name, result_of(error), since(started), error=error)
#|        raise
#|    else:
#|        this._write("end", name, "ok", since(started))
#|    finally:
#|        _current.reset(token)
#|        this.close()
#|
#|
#|def record(name: str, **details: Any) -> None:
#|    """Record an entry in the current run, or in a small run of its own if there is none."""
#|    current = _current.get()
#|    if current is not None:
#|        current.record(name, **details)
#|    else:
#|        with run("app", name) as own:
#|            own.record(name, **details)
#|
#|
#|def current_run_id() -> str | None:
#|    current = _current.get()
#|    return current.id if current else None
#|
#|
#|def in_current_run[**P, R](function: Callable[P, R]) -> Callable[P, R]:
#|    """Wrap a function given to a thread pool, so that it still belongs to the current run.
#|
#|    asyncio tasks and asyncio.to_thread do this by themselves. Thread pools do not.
#|    """
#|    context = copy_context()
#|
#|    @wraps(function)
#|    def wrapped(*args: P.args, **kwargs: P.kwargs) -> R:
#|        # A copy for each call, because one context cannot be used by two threads at once.
#|        return context.copy().run(function, *args, **kwargs)
#|
#|    return wrapped
#FILE e3b0c44298fc src/lda/py.typed
#FILE 326173b5ac8b src/lda/redaction.py
#|"""Hides secrets and personal details in text.
#|
#|hide_secrets() is for anything shown to the user. Two methods work together:
#|  1. Exact: the user's real keys are registered at startup and replaced wherever they appear.
#|  2. By shape: text that looks like a key is replaced even if we have never seen it.
#|
#|safe_for_logs() also hides email addresses, long numbers (cards, phones, accounts) and ID
#|numbers, and keeps the text on one line. It hides too much rather than too little: an order
#|number can look exactly like a card number, and a log needs neither.
#|
#|Limit: names, and secrets in an ordinary sentence ("my password is ..."), have no
#|recognisable shape. That is why our code must never log what the user wrote.
#|"""
#|
#|from __future__ import annotations
#|
#|import json
#|import re
#|from urllib.parse import quote
#|
#|from lda.text import to_one_line
#|
#|HIDDEN = "****"
#|
#|# Replacing a very short value would damage ordinary text, for example every "abc".
#|SHORTEST_SECRET = 8
#|
#|# Each pattern may keep its first group, so "token=abc" becomes "token=****".
#|# They avoid open-ended repeats inside repeats, which can be very slow on long text.
#|SHAPES = [
#|    re.compile(r"()-----BEGIN [A-Z ]{0,30}PRIVATE KEY-----.*?(?:-----END [^-]*-----|\Z)", re.S),
#|    re.compile(r"()\bsk-[A-Za-z0-9_-]{16,}"),
#|    re.compile(r"()\bAIza[A-Za-z0-9_-]{30,}"),
#|    re.compile(r"()\b(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{30,}"),
#|    re.compile(r"()\bAKIA[A-Z0-9]{16}\b"),
#|    re.compile(r"()\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]*"),
#|    # Authorization: Bearer abc
#|    re.compile(r"(?i)(\b(?:bearer|basic)[ \t]{1,3})[A-Za-z0-9+/=_.~-]{8,}"),
#|    # https://name:password@host
#|    re.compile(r"(://[^\s:/@]{1,100}:)[^\s/@]{1,200}(?=@)"),
#|    # https://host/path?key=abc
#|    re.compile(r"(?i)([?&]key=)[^\s&\"']+"),
#|    # password = "abc", "api_key": "abc", LDA_API_TOKEN=abc. Does not match max_tokens=4000.
#|    re.compile(
#|        r"(?i)((?:api[_-]?key|token|secret|password|passwd)[\"']?[ \t]{0,3}[:=][ \t]{0,3})"
#|        r"(?:\"[^\"\n]*\"|'[^'\n]*'|[^\s,;&\"'}\])]+)"
#|    ),
#|]
#|
#|PERSONAL = [
#|    re.compile(r"[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63})+"),  # Email address
#|    # Bank account (IBAN), such as GB82 WEST 1234 5698 7654 32
#|    re.compile(r"\b[A-Z]{2}[0-9]{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b"),
#|    re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"),  # Indian tax number (PAN)
#|    re.compile(r"\b[A-Z][0-9]{7}\b"),  # Passport
#|    re.compile(r"(?i)\bcvv\W{0,3}\d{3,4}\b"),
#|    # Ten or more digits, with spaces, dashes or brackets between them: cards, phones, accounts
#|    # and Aadhaar. \d includes Hindi and other digits. The colon keeps "2026-12-15 10:30".
#|    re.compile(r"(?<!\w)\+?\d(?:[ ()-]{0,2}\d){9,}(?![\w:])"),
#|]
#|
#|
#|class Redactor:
#|    def __init__(self) -> None:
#|        self._known: tuple[str, ...] = ()
#|
#|    def register(self, secret: str) -> None:
#|        """Remember a real secret so that it is always hidden."""
#|        if len(secret) < SHORTEST_SECRET:
#|            raise ValueError(f"A secret must have at least {SHORTEST_SECRET} characters.")
#|        # The same secret looks different inside a web address or inside JSON.
#|        forms = {secret, quote(secret, safe=""), json.dumps(secret)[1:-1]}
#|        # Longest first, so a secret that contains another one is hidden completely.
#|        self._known = tuple(sorted({*self._known, *forms}, key=len, reverse=True))
#|
#|    def hide(self, text: str) -> str:
#|        for secret in self._known:
#|            text = text.replace(secret, HIDDEN)
#|        for shape in SHAPES:
#|            text = shape.sub(rf"\g<1>{HIDDEN}", text)
#|        return text
#|
#|
#|# The whole application shares this one, so a key registered once is hidden everywhere.
#|_shared = Redactor()
#|
#|
#|def register_secret(secret: str) -> None:
#|    _shared.register(secret)
#|
#|
#|def hide_secrets(text: str) -> str:
#|    return _shared.hide(text)
#|
#|
#|def safe_for_logs(text: str) -> str:
#|    """Hide secrets and personal details, and keep the text on one line."""
#|    text = hide_secrets(text)
#|    for pattern in PERSONAL:
#|        text = pattern.sub(HIDDEN, text)
#|    return to_one_line(text)
#FILE a2b0da2d1851 src/lda/settings/__init__.py
#|"""Settings: what they are, where they come from and which source wins.
#|
#|    from lda.settings import load_settings
#|
#|    loaded = load_settings()
#|    loaded.settings.logging.level
#|
#|Files in this package:
#|    model.py    every setting, its default and its rules
#|    sources.py  reads the settings file, .env, the environment and --set
#|    loader.py   combines the sources, checks everything and explains mistakes
#|    secrets.py  API keys and the local API token
#|    manager.py  the settings in use now, and changes while the app is running
#|    writer.py   saves a change to config.toml
#|"""
#|
#|from lda.settings.loader import LoadedSettings, SettingsError, load_settings
#|from lda.settings.model import Settings
#|from lda.settings.secrets import MissingKeyError, Secrets
#|
#|__all__ = [
#|    "LoadedSettings",
#|    "MissingKeyError",
#|    "Secrets",
#|    "Settings",
#|    "SettingsError",
#|    "load_settings",
#|]
#FILE 93bcb3fd01a5 src/lda/settings/loader.py
#|"""Combines every source of settings, checks them and explains all mistakes at once."""
#|
#|from __future__ import annotations
#|
#|import os
#|from collections.abc import Iterable, Mapping
#|from dataclasses import dataclass
#|from pathlib import Path
#|from typing import Any
#|
#|from pydantic import SecretStr, ValidationError
#|from tzlocal import get_localzone_name
#|
#|from lda.clock import time_zones
#|from lda.errors import LdaError
#|from lda.redaction import SHORTEST_SECRET, hide_secrets, register_secret
#|from lda.settings import sources
#|from lda.settings.model import SETTINGS, Settings
#|from lda.settings.secrets import Secrets, problem_with
#|from lda.settings.sources import Layer, Problem
#|from lda.text import to_one_line
#|
#|CONFIG_FILE = "config.toml"
#|ENV_FILE = ".env"
#|FILE_LAYER = 1  # Where config.toml is in the list that read_layers returns
#|
#|
#|class SettingsError(LdaError):
#|    """One or more settings are wrong. explain() lists every problem."""
#|
#|    code = "invalid_settings"
#|
#|    def __init__(self, problems: Iterable[Problem]) -> None:
#|        self.problems = tuple(problems)
#|        count = len(self.problems)
#|        super().__init__(f"{count} problem{'s' if count > 1 else ''} in your settings.")
#|
#|    def explain(self) -> str:
#|        parts = [self.message]
#|        for number, problem in enumerate(self.problems, start=1):
#|            lines = [f"{number}. {problem.what}", f"   Where: {problem.where}"]
#|            if problem.fix:
#|                lines.append(f"   Fix: {problem.fix}")
#|            # Names and paths come from the user, so make them safe to show.
#|            parts.append("\n".join(hide_secrets(to_one_line(line)) for line in lines))
#|        return "\n\n".join(parts)
#|
#|
#|@dataclass(frozen=True)
#|class LoadedSettings:
#|    home: Path
#|    settings: Settings
#|    secrets: Secrets
#|    where: Mapping[str, str]  # Where each setting or secret that is set came from
#|
#|
#|def load_settings(overrides: Iterable[str] = ()) -> LoadedSettings:
#|    """Read every source and combine them, or raise SettingsError."""
#|    home = sources.home_folder()
#|    return combine(home, read_layers(home, overrides))
#|
#|
#|def read_layers(home: Path, overrides: Iterable[str] = ()) -> list[Layer]:
#|    """Every source, lowest priority first."""
#|    return [
#|        default_layer(home),
#|        sources.read_config_file(home / CONFIG_FILE),  # Position FILE_LAYER
#|        sources.read_env_file(home / ENV_FILE),
#|        sources.read_environment(os.environ),
#|        sources.read_overrides(overrides),
#|    ]
#|
#|
#|def combine(home: Path, layers: list[Layer]) -> LoadedSettings:
#|    """Check every layer, then let the highest one win for each setting."""
#|    # Do this before anything can fail, so no error or log can show a key.
#|    for layer in layers:
#|        for secret in layer.secrets.values():
#|            if len(secret) >= SHORTEST_SECRET:
#|                register_secret(secret)
#|
#|    defaults = layers[0].settings
#|    problems = [problem for layer in layers for problem in check(layer, defaults)]
#|    if problems:
#|        raise SettingsError(problems)
#|
#|    values: dict[str, Any] = {}
#|    secrets: dict[str, str] = {}
#|    where = dict.fromkeys(SETTINGS, "default")
#|    for layer in layers:  # A later layer replaces values from an earlier one
#|        values |= layer.settings
#|        secrets |= layer.secrets
#|        where |= dict.fromkeys([*layer.settings, *layer.secrets], layer.where)
#|
#|    return LoadedSettings(
#|        home=home,
#|        settings=Settings.model_validate(nest(values)),
#|        secrets=Secrets({name: SecretStr(value) for name, value in secrets.items()}),
#|        where=where,
#|    )
#|
#|
#|def default_layer(home: Path) -> Layer:
#|    """The two defaults that depend on this computer. The others are in model.py."""
#|    return Layer(
#|        "default", settings={"storage.data_dir": home / "data", "user.timezone": detect_time_zone()}
#|    )
#|
#|
#|def detect_time_zone() -> str:
#|    try:
#|        name = get_localzone_name()
#|    except Exception:  # The library documents no fixed list of errors for odd computers.
#|        name = None
#|    return name if name in time_zones() else "UTC"
#|
#|
#|def check(layer: Layer, defaults: Mapping[str, Any]) -> list[Problem]:
#|    """All problems in one source, including values that a higher source would replace.
#|
#|    Checking each source on top of the defaults means any error must belong to that source.
#|    """
#|    problems = list(layer.problems)
#|    try:
#|        Settings.model_validate(nest({**defaults, **layer.settings}))
#|    except ValidationError as error:
#|        # Use only the location and our own hint. The rest of the error contains the value.
#|        for detail in error.errors():
#|            name = ".".join(str(part) for part in detail["loc"][:2])
#|            hint = str(detail.get("ctx", {}).get("error", "")) or None
#|            problems.append(
#|                Problem(f'"{name}" must be {SETTINGS[name].must_be}.', layer.where, hint)
#|            )
#|    for name, secret in layer.secrets.items():
#|        wrong = problem_with(name, secret)
#|        if wrong:
#|            problems.append(Problem(f"{name} {wrong}.", layer.where))
#|    return problems
#|
#|
#|def nest(values: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
#|    """Turn {"logging.level": "INFO"} into {"logging": {"level": "INFO"}}."""
#|    nested: dict[str, dict[str, Any]] = {}
#|    for name, value in values.items():
#|        group, field = name.split(".")
#|        nested.setdefault(group, {})[field] = value
#|    return nested
#FILE 656f98bd871b src/lda/settings/manager.py
#|"""Holds the settings in use now, and applies changes while the app is running.
#|
#|A background thread looks at config.toml once a second, so it does not matter whether the
#|change came from "lda config set", a text editor or the user's own tool.
#|
#|The rules:
#|  - A change is applied only after the file has stayed the same for two looks in a row, so a
#|    half-written file is never used.
#|  - The whole file is checked first. If anything is wrong, nothing changes.
#|  - "live" settings change together. "restart" settings keep their value until the next start.
#|  - .env and environment variables are read once, at startup.
#|
#|Code that uses a live setting must ask for manager.current each time, not keep a copy.
#|"""
#|
#|from __future__ import annotations
#|
#|import logging
#|import threading
#|from collections.abc import Callable, Iterable
#|from dataclasses import dataclass
#|
#|from lda import observability
#|from lda.settings import sources
#|from lda.settings.loader import (
#|    CONFIG_FILE,
#|    FILE_LAYER,
#|    LoadedSettings,
#|    SettingsError,
#|    combine,
#|    nest,
#|    read_layers,
#|)
#|from lda.settings.model import SETTINGS, Settings, value_of
#|
#|log = logging.getLogger(__name__)
#|
#|SECONDS_BETWEEN_LOOKS = 1.0
#|
#|
#|@dataclass(frozen=True)
#|class Change:
#|    applied: tuple[str, ...]  # Names of the settings that have just changed
#|    waiting: tuple[str, ...]  # Names of the settings that will change after a restart
#|
#|
#|Subscriber = Callable[[LoadedSettings, Change], None]
#|
#|
#|class SettingsManager:
#|    def __init__(self, overrides: Iterable[str] = ()) -> None:
#|        """Load the settings, or raise SettingsError."""
#|        self.home = sources.home_folder()
#|        self._path = self.home / CONFIG_FILE
#|        # Remember the content before reading it, so a change in between is noticed later.
#|        self._used = self._last_seen = self._content()
#|        self._layers = read_layers(self.home, overrides)
#|        self.current: LoadedSettings = combine(self.home, self._layers)
#|        self.problem: SettingsError | None = None  # Why the latest change was refused
#|        self._waiting: tuple[str, ...] = ()
#|        self._subscribers: list[Subscriber] = []
#|        self._stop = threading.Event()
#|        self._thread: threading.Thread | None = None
#|
#|    def subscribe(self, subscriber: Subscriber) -> None:
#|        """Ask to be told after live settings change."""
#|        self._subscribers.append(subscriber)
#|
#|    def start(self) -> None:
#|        self._thread = threading.Thread(target=self._watch, name="settings", daemon=True)
#|        self._thread.start()
#|
#|    def stop(self) -> None:
#|        self._stop.set()
#|        if self._thread is not None:
#|            self._thread.join()
#|
#|    def _watch(self) -> None:
#|        while not self._stop.wait(SECONDS_BETWEEN_LOOKS):
#|            try:
#|                self.look()
#|            except Exception:
#|                log.exception("Checking the settings file failed. It will be tried again.")
#|
#|    def look(self) -> Change | None:
#|        """Look at the file once, and apply it if it has changed and settled."""
#|        try:
#|            content = self._content()
#|        except OSError:
#|            return None  # Another program is using it. Look again next time.
#|        settled = content == self._last_seen
#|        self._last_seen = content
#|        if content == self._used or not settled:
#|            return None
#|        self._used = content
#|        return self._apply()
#|
#|    def _content(self) -> bytes | None:
#|        try:
#|            return self._path.read_bytes()
#|        except FileNotFoundError:
#|            return None
#|
#|    def _apply(self) -> Change | None:
#|        with observability.run("settings", "settings.changed") as run:
#|            layers = list(self._layers)
#|            layers[FILE_LAYER] = sources.read_config_file(self._path)
#|            try:
#|                wanted = combine(self.home, layers)
#|            except SettingsError as error:
#|                self.problem = error
#|                run.record("settings.refused", status="error", error=error)
#|                log.error("config.toml has a mistake, so the earlier settings stay in use.")
#|                for problem in error.problems:
#|                    log.error("%s %s", problem.what, problem.fix or "")
#|                return None
#|
#|            self.problem = None
#|            before = self.current
#|            self.current = keep_restart_settings(before, wanted)
#|            change = Change(
#|                applied=differences(before.settings, self.current.settings),
#|                waiting=differences(self.current.settings, wanted.settings),
#|            )
#|            newly_waiting = change.waiting != self._waiting
#|            self._waiting = change.waiting
#|            if not change.applied and not newly_waiting:
#|                return None  # For example, only a comment was edited
#|
#|            run.record(
#|                "settings.applied", attrs={"settings": change.applied, "waiting": change.waiting}
#|            )
#|            if change.applied:
#|                log.info("Settings changed: %s", ", ".join(change.applied))
#|            if change.waiting:
#|                log.warning("Restart to apply: %s", ", ".join(change.waiting))
#|            for subscriber in self._subscribers:
#|                try:
#|                    subscriber(self.current, change)
#|                except Exception:
#|                    log.exception("Part of the app could not react to the new settings.")
#|            return change
#|
#|
#|def keep_restart_settings(now: LoadedSettings, wanted: LoadedSettings) -> LoadedSettings:
#|    """The wanted settings, except that "restart" settings keep the value they have now."""
#|
#|    def source(name: str) -> LoadedSettings:
#|        return wanted if SETTINGS[name].applies == "live" else now
#|
#|    return LoadedSettings(
#|        home=now.home,
#|        settings=Settings.model_validate(
#|            nest({name: value_of(source(name).settings, name) for name in SETTINGS})
#|        ),
#|        secrets=now.secrets,
#|        where={**now.where, **{name: source(name).where[name] for name in SETTINGS}},
#|    )
#|
#|
#|def differences(first: Settings, second: Settings) -> tuple[str, ...]:
#|    return tuple(name for name in SETTINGS if value_of(first, name) != value_of(second, name))
#FILE d6128d7a6ca2 src/lda/settings/model.py
#|"""Every ordinary setting, in one place.
#|
#|To add a setting, add one line to a group below. Its name, checks, error message and
#|documentation all come from that line. Secrets are not here; see secrets.py.
#|"""
#|
#|from __future__ import annotations
#|
#|import os
#|import re
#|from collections.abc import Callable, Iterable
#|from dataclasses import dataclass
#|from datetime import time
#|from pathlib import Path
#|from typing import Annotated, Any, Literal
#|
#|from pydantic import BaseModel, BeforeValidator, ConfigDict, Field
#|
#|from lda.clock import time_zones
#|from lda.text import closest
#|
#|# "live" settings can change while the app runs. "restart" settings wait for the next start.
#|# A setting may be live only if all three are true:
#|#   1. the code reads it each time it is used, not once at startup
#|#   2. changing it cannot strand data or break something that is already open
#|#   3. it is not a secret and does not control who can reach the app
#|Applies = Literal["live", "restart"]
#|
#|
#|def setting(default: Any = ..., *, about: str, must_be: str, applies: Applies, **rules: Any) -> Any:
#|    """Declare a setting. "must_be" completes the sentence: "logging.level must be ..."."""
#|    extra: dict[str, Any] = {"must_be": must_be, "applies": applies}
#|    return Field(default, description=about, json_schema_extra=extra, **rules)
#|
#|
#|# --- Checks for particular kinds of value -------------------------------------------------
#|#
#|# A check returns the value to use, or raises ValueError. The text of the ValueError is an
#|# extra hint for the user, so it must never repeat the value: it could be a misplaced secret.
#|
#|
#|def choose(value: object, options: Iterable[str]) -> str:
#|    """Accept one of the options, ignoring capital letters."""
#|    if isinstance(value, str):
#|        for option in options:
#|            if option.casefold() == value.strip().casefold():
#|                return option
#|        suggestion = closest(value, options)
#|        if suggestion:
#|            raise ValueError(f'Did you mean "{suggestion}"?')
#|    raise ValueError
#|
#|
#|def one_of(*options: str) -> Callable[[object], str]:
#|    return lambda value: choose(value, options)
#|
#|
#|def check_time_zone(value: object) -> str:
#|    return choose(value, time_zones())
#|
#|
#|def check_not_true_or_false(value: object) -> object:
#|    # Python counts true as 1, so "retention_days = true" would quietly become one day.
#|    if isinstance(value, bool):
#|        raise ValueError
#|    return value
#|
#|
#|def check_time_of_day(value: object) -> time:
#|    if isinstance(value, time) and value.tzinfo is None:  # TOML can hold a time directly
#|        return value
#|    if isinstance(value, str):
#|        match = re.fullmatch(r"([01][0-9]|2[0-3]):([0-5][0-9])", value.strip())
#|        if match:
#|            return time(int(match[1]), int(match[2]))
#|    raise ValueError
#|
#|
#|def check_folder(value: object) -> Path:
#|    if isinstance(value, Path):
#|        value = str(value)
#|    if not isinstance(value, str) or not value.strip():
#|        raise ValueError
#|    if re.search(r"[\x00-\x1f]", value):
#|        # "D:\new" in double quotes is read as D:, a new line, then "ew".
#|        raise ValueError(
#|            r"In double quotes, \n and \t have a special meaning. "
#|            r"Use single quotes instead, for example 'D:\new'."
#|        )
#|    path = os.path.expandvars(os.path.expanduser(value.strip()))
#|    if re.search(r"%[^%\\/]+%", path):
#|        raise ValueError("It uses a %NAME% that does not exist on this computer.")
#|    # Path.is_absolute, because os.path.isabs accepts "\data" without a drive letter.
#|    if not Path(path).is_absolute():
#|        raise ValueError(r"Start from the drive, for example 'D:\lda-data'.")
#|    if os.name == "nt" and re.search(r'[<>"|?*]', path):
#|        raise ValueError('Windows does not allow < > " | ? or * in a folder name.')
#|    return Path(os.path.normpath(path))
#|
#|
#|WholeNumber = Annotated[int, BeforeValidator(check_not_true_or_false)]
#|TimeOfDay = Annotated[time, BeforeValidator(check_time_of_day)]
#|
#|
#|# --- The settings -------------------------------------------------------------------------
#|
#|
#|class Group(BaseModel):
#|    # forbid: an unknown name is an error.  frozen: nobody can change a setting by accident.
#|    model_config = ConfigDict(extra="forbid", frozen=True)
#|
#|
#|class Storage(Group):
#|    # No default here because it depends on the home folder. The loader supplies it.
#|    data_dir: Annotated[Path, BeforeValidator(check_folder)] = setting(
#|        about="Folder that holds all of your data",
#|        must_be="a full folder path",
#|        applies="restart",
#|    )
#|
#|
#|class Logging(Group):
#|    level: Annotated[str, BeforeValidator(one_of("DEBUG", "INFO", "WARNING", "ERROR"))] = setting(
#|        "INFO",
#|        about="How much detail to write to the log",
#|        must_be="DEBUG, INFO, WARNING or ERROR",
#|        applies="live",
#|    )
#|    console_format: Annotated[str, BeforeValidator(one_of("human", "json"))] = setting(
#|        "human",
#|        about="How log lines look on screen",
#|        must_be="human or json",
#|        applies="restart",
#|    )
#|    retention_days: WholeNumber = setting(
#|        30,
#|        about="How many days to keep logs",
#|        must_be="a whole number from 1 to 3650",
#|        applies="live",
#|        ge=1,
#|        le=3650,
#|    )
#|
#|
#|class Observability(Group):
#|    retention_days: WholeNumber = setting(
#|        90,
#|        about="How many days to keep the records of past runs",
#|        must_be="a whole number from 1 to 3650",
#|        applies="live",
#|        ge=1,
#|        le=3650,
#|    )
#|
#|
#|class User(Group):
#|    # No default here because it is detected from Windows. The loader supplies it.
#|    timezone: Annotated[str, BeforeValidator(check_time_zone)] = setting(
#|        about="Your time zone",
#|        must_be="a time zone name such as Asia/Kolkata or Europe/London",
#|        applies="live",
#|    )
#|    locale: str = setting(
#|        "en-IN",
#|        about="Your language and region",
#|        must_be="a language and region such as en-IN or en-GB",
#|        applies="live",
#|        pattern=r"^[a-z]{2,3}-[A-Z]{2}\z",
#|    )
#|    work_start: TimeOfDay = setting(
#|        time(9, 0),
#|        about="When your working day starts",
#|        must_be='a time from "00:00" to "23:59", in quotes',
#|        applies="live",
#|    )
#|    work_end: TimeOfDay = setting(
#|        time(18, 0),
#|        about="When your working day ends. Earlier than the start means after midnight",
#|        must_be='a time from "00:00" to "23:59", in quotes',
#|        applies="live",
#|    )
#|
#|
#|# The next three groups come from the seed data file settings-profiles.json. M1 stores and
#|# checks them; M4 (reminders) and M5 (assistants) act on them.
#|
#|
#|class Assistant(Group):
#|    tone: Annotated[
#|        str, BeforeValidator(one_of("neutral", "friendly", "friendly-professional"))
#|    ] = setting(
#|        "neutral",
#|        about="How the assistant sounds",
#|        must_be="neutral, friendly or friendly-professional",
#|        applies="live",
#|    )
#|    verbosity: Annotated[str, BeforeValidator(one_of("minimal", "normal", "detailed"))] = setting(
#|        "normal",
#|        about="How long answers are",
#|        must_be="minimal, normal or detailed",
#|        applies="live",
#|    )
#|    formality: Annotated[str, BeforeValidator(one_of("low", "medium", "high"))] = setting(
#|        "medium",
#|        about="How formal answers are",
#|        must_be="low, medium or high",
#|        applies="live",
#|    )
#|    persona: Annotated[
#|        str, BeforeValidator(one_of("executive-assistant", "terse-analyst", "tutor"))
#|    ] = setting(
#|        "executive-assistant",
#|        about="The role the assistant plays",
#|        must_be="executive-assistant, terse-analyst or tutor",
#|        applies="live",
#|    )
#|    model_preference: Annotated[str, BeforeValidator(one_of("fast", "balanced", "strong"))] = (
#|        setting(
#|            "balanced",
#|            about="What matters most when choosing a model",
#|            must_be="fast, balanced or strong",
#|            applies="live",
#|        )
#|    )
#|
#|
#|class Notifications(Group):
#|    reminders: Annotated[
#|        str, BeforeValidator(one_of("all", "urgent_only", "personal_only", "off"))
#|    ] = setting(
#|        "all",
#|        about="Which reminders to show",
#|        must_be="all, urgent_only, personal_only or off",
#|        applies="live",
#|    )
#|    digest: Annotated[str, BeforeValidator(one_of("off", "daily", "weekly"))] = setting(
#|        "daily",
#|        about="How often to send a summary",
#|        must_be="off, daily or weekly",
#|        applies="live",
#|    )
#|
#|
#|class QuietHours(Group):
#|    enabled: bool = setting(
#|        False,
#|        about="Whether to stay quiet during the hours below",
#|        must_be="true or false",
#|        applies="live",
#|    )
#|    start: TimeOfDay = setting(
#|        time(22, 0),
#|        about="When quiet hours start",
#|        must_be='a time from "00:00" to "23:59", in quotes',
#|        applies="live",
#|    )
#|    end: TimeOfDay = setting(
#|        time(8, 0),
#|        about="When quiet hours end. Earlier than the start means the next morning",
#|        must_be='a time from "00:00" to "23:59", in quotes',
#|        applies="live",
#|    )
#|
#|
#|class Limits(Group):
#|    max_message_chars: WholeNumber = setting(
#|        100_000,
#|        about="Longest message the assistant accepts, in characters",
#|        must_be="a whole number from 1000 to 10000000",
#|        applies="live",
#|        ge=1_000,
#|        le=10_000_000,
#|    )
#|
#|
#|class Settings(Group):
#|    storage: Storage
#|    logging: Logging = Logging()
#|    observability: Observability = Observability()
#|    user: User
#|    assistant: Assistant = Assistant()
#|    notifications: Notifications = Notifications()
#|    quiet_hours: QuietHours = QuietHours()
#|    limits: Limits = Limits()
#|
#|
#|# --- Looking up facts about a setting -----------------------------------------------------
#|
#|
#|@dataclass(frozen=True)
#|class SettingInfo:
#|    name: str  # For example "logging.level"
#|    about: str
#|    must_be: str
#|    applies: Applies
#|
#|
#|def _describe() -> dict[str, SettingInfo]:
#|    found = {}
#|    for group_name, group in Settings.model_fields.items():
#|        assert group.annotation is not None
#|        for field_name, field in group.annotation.model_fields.items():
#|            extra = field.json_schema_extra
#|            assert isinstance(extra, dict)
#|            name = f"{group_name}.{field_name}"
#|            found[name] = SettingInfo(
#|                name=name,
#|                about=field.description or "",
#|                must_be=str(extra["must_be"]),
#|                applies="live" if extra["applies"] == "live" else "restart",
#|            )
#|    return found
#|
#|
#|SETTINGS: dict[str, SettingInfo] = _describe()
#|GROUPS = frozenset(Settings.model_fields)
#|
#|
#|def value_of(settings: Settings, name: str) -> Any:
#|    group, field = name.split(".")
#|    return getattr(getattr(settings, group), field)
#FILE 6cb75688e784 src/lda/settings/secrets.py
#|"""API keys and the local API token.
#|
#|They come only from environment variables or the .env file, never from config.toml. They are
#|held in a type that prints as ********** so that printing one by accident shows nothing.
#|"""
#|
#|from __future__ import annotations
#|
#|from collections.abc import Mapping
#|from dataclasses import dataclass, field
#|
#|from pydantic import SecretStr
#|
#|from lda.errors import LdaError
#|
#|API_TOKEN = "LDA_API_TOKEN"
#|
#|# A fixed list, so that a typo such as LDA_OPNAI_API_KEY is reported instead of being
#|# accepted as the key of an unknown provider.
#|PROVIDER_KEYS = {
#|    "openai": "LDA_OPENAI_API_KEY",
#|    "anthropic": "LDA_ANTHROPIC_API_KEY",
#|    "google": "LDA_GOOGLE_API_KEY",
#|}
#|
#|SECRET_NAMES = frozenset({API_TOKEN, *PROVIDER_KEYS.values()})
#|
#|# The token guards the local API, so it must be hard to guess. We cannot choose how long a
#|# provider's keys are; 8 is the shortest that redaction can hide safely.
#|SHORTEST = {name: 8 for name in SECRET_NAMES} | {API_TOKEN: 16}
#|
#|
#|class MissingKeyError(LdaError):
#|    code = "missing_key"
#|
#|
#|def problem_with(name: str, value: str) -> str | None:
#|    """Say what is wrong with a secret, without ever repeating it."""
#|    if len(value) < SHORTEST[name]:
#|        return f"is too short. It needs at least {SHORTEST[name]} characters"
#|    if any(character in "\"'" or not "!" <= character <= "~" for character in value):
#|        return "contains a space, a quote mark or another character that keys never have"
#|    return None
#|
#|
#|@dataclass(frozen=True)
#|class Secrets:
#|    _values: Mapping[str, SecretStr] = field(default_factory=dict)
#|
#|    def is_set(self, name: str) -> bool:
#|        return name in self._values
#|
#|    @property
#|    def api_token(self) -> SecretStr:
#|        return self._get(API_TOKEN, "The local API needs a token.")
#|
#|    def provider_key(self, provider: str) -> SecretStr:
#|        """The key for one LLM provider.
#|
#|        The app starts without any key. This error appears only when something needs one.
#|        """
#|        return self._get(PROVIDER_KEYS[provider], f'There is no API key for "{provider}".')
#|
#|    def _get(self, name: str, message: str) -> SecretStr:
#|        if name not in self._values:
#|            raise MissingKeyError(
#|                message, hint=f"Add {name} to the .env file in your home folder, then restart."
#|            )
#|        return self._values[name]
#FILE c8d02e784154 src/lda/settings/sources.py
#|"""Reads each place a setting can come from.
#|
#|Every reader returns a Layer: the values it found, under standard names such as
#|"logging.level", plus any mistakes. Readers do not judge the values; the loader does that.
#|"""
#|
#|from __future__ import annotations
#|
#|import io
#|import os
#|import re
#|import tomllib
#|from collections.abc import Iterable, Iterator, Mapping
#|from dataclasses import dataclass, field
#|from pathlib import Path
#|from typing import Any
#|
#|from dotenv.parser import parse_stream
#|
#|from lda.errors import LdaError
#|from lda.settings.model import GROUPS, SETTINGS
#|from lda.settings.secrets import SECRET_NAMES
#|from lda.text import closest
#|
#|HOME_VARIABLE = "LDA_HOME"
#|PREFIX = "LDA_"
#|LOOKS_SECRET = re.compile(r"(?i)(?:(?:^|[._-])key|apikey|token|secret|password|passwd)$")
#|
#|# "logging.level" is LDA_LOGGING__LEVEL in the environment.
#|VARIABLES = {PREFIX + name.upper().replace(".", "__"): name for name in SETTINGS}
#|
#|
#|@dataclass(frozen=True)
#|class Problem:
#|    what: str
#|    where: str
#|    fix: str | None = None
#|
#|
#|@dataclass
#|class Layer:
#|    where: str  # Shown to the user, for example the path of the file
#|    settings: dict[str, Any] = field(default_factory=dict)
#|    secrets: dict[str, str] = field(default_factory=dict)
#|    problems: list[Problem] = field(default_factory=list)
#|
#|    def problem(self, what: str, fix: str | None = None, *, line: int | None = None) -> None:
#|        where = self.where if line is None else f"{self.where}, line {line}"
#|        self.problems.append(Problem(what, where, fix))
#|
#|
#|def home_folder() -> Path:
#|    """Where config.toml and .env live. LDA_HOME moves it, mainly for tests and developers."""
#|    chosen = os.environ.get(HOME_VARIABLE)
#|    if chosen:
#|        if not Path(chosen).is_absolute():
#|            raise LdaError(
#|                f"{HOME_VARIABLE} must be a full folder path.",
#|                hint=r"For example C:\lda-test.",
#|            )
#|        return Path(chosen)
#|    if os.name == "nt":
#|        # Local, not Roaming: company computers copy the Roaming folder to a server.
#|        return Path(os.environ["LOCALAPPDATA"]) / "lda"
#|    return Path.home() / ".local" / "share" / "lda"
#|
#|
#|# --- Reading a text file ------------------------------------------------------------------
#|
#|
#|def read_text(path: Path, layer: Layer) -> str | None:
#|    """The contents of a file, or None if there is no file or it cannot be read."""
#|    try:
#|        content = path.read_bytes()
#|    except FileNotFoundError:
#|        return None
#|    except OSError:
#|        layer.problem("This file cannot be opened.", "Check that it is a file you can read.")
#|        return None
#|    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
#|        layer.problem(
#|            "This file is saved as UTF-16, which is not supported.",
#|            "In Notepad, use Save as and choose the encoding UTF-8.",
#|        )
#|        return None
#|    try:
#|        return content.decode("utf-8-sig")  # Accepts the mark some Windows editors add
#|    except UnicodeDecodeError:
#|        layer.problem(
#|            "This file contains characters that are not UTF-8.",
#|            "In Notepad, use Save as and choose the encoding UTF-8.",
#|        )
#|        return None
#|
#|
#|# --- config.toml --------------------------------------------------------------------------
#|
#|
#|def read_config_file(path: Path) -> Layer:
#|    layer = Layer(str(path))
#|    text = read_text(path, layer)
#|    if text is not None:
#|        read_config_text(text, layer)
#|    return layer
#|
#|
#|def read_config_text(text: str, layer: Layer) -> None:
#|    try:
#|        document = tomllib.loads(text)
#|    except tomllib.TOMLDecodeError as error:
#|        fix = None
#|        if "\\" in str(error):
#|            fix = r"Put Windows paths in single quotes, for example 'D:\data'."
#|        layer.problem(f"This file is not valid TOML: {error}.", fix)
#|        return
#|
#|    for name, value in flatten(document):
#|        if name in layer.settings:
#|            layer.problem(f'"{name}" is set more than once.')
#|        elif name in SETTINGS:
#|            layer.settings[name] = value
#|        else:
#|            report_unknown_name(layer, name)
#|
#|
#|def flatten(document: Mapping[str, Any], prefix: str = "") -> Iterator[tuple[str, Any]]:
#|    """Turn {"logging": {"level": "INFO"}} into ("logging.level", "INFO")."""
#|    for key, value in document.items():
#|        name = prefix + key
#|        if not isinstance(value, dict):
#|            yield name, value
#|        elif value:
#|            yield from flatten(value, name + ".")
#|        elif name not in GROUPS:
#|            yield name, value  # An empty group with an unknown name is still a typo
#|
#|
#|def report_unknown_name(layer: Layer, name: str) -> None:
#|    if LOOKS_SECRET.search(name):
#|        layer.problem(
#|            f'"{name}" looks like a secret, and secrets are not allowed here.',
#|            "Put it in the .env file, using a name from .env.example.",
#|        )
#|    elif name in GROUPS:
#|        layer.problem(f'"{name}" is a group of settings, not a setting.', f"Write [{name}].")
#|    elif "." not in name and (group := closest(name, GROUPS)):
#|        layer.problem(f'"{name}" is not a group of settings.', f"Did you mean [{group}]?")
#|    else:
#|        layer.problem(f'"{name}" is not a setting.', suggest(name))
#|
#|
#|def suggest(name: str) -> str | None:
#|    match = closest(name, SETTINGS)
#|    if match is None:
#|        # Perhaps only the last part is right, such as "level" without "logging".
#|        last_parts = {setting.split(".")[1]: setting for setting in SETTINGS}
#|        last_part = closest(name.rpartition(".")[2], last_parts)
#|        match = last_parts[last_part] if last_part else None
#|    return f'Did you mean "{match}"?' if match else None
#|
#|
#|# --- .env and environment variables -------------------------------------------------------
#|
#|
#|def read_env_file(path: Path) -> Layer:
#|    layer = Layer(str(path))
#|    text = read_text(path, layer)
#|    if text is None:
#|        return layer
#|    seen = set()
#|    # We use the parser directly because dotenv's usual function skips broken lines.
#|    for item in parse_stream(io.StringIO(text)):
#|        line = item.original.line + leading_blank_lines(item.original.string)
#|        if item.error or (item.key is not None and item.value is None):
#|            layer.problem("This line is not in the form NAME=value.", line=line)
#|        elif item.key is not None and item.value is not None:
#|            name = item.key.upper()
#|            if name in seen:
#|                layer.problem(f"{name} is set more than once.", line=line)
#|            seen.add(name)
#|            add_variable(layer, name, item.value, line=line)
#|    return layer
#|
#|
#|def leading_blank_lines(text: str) -> int:
#|    return text[: len(text) - len(text.lstrip())].count("\n")
#|
#|
#|def read_environment(environment: Mapping[str, str]) -> Layer:
#|    layer = Layer("environment variables")
#|    for name, value in environment.items():
#|        name = name.upper()
#|        if name.startswith(PREFIX) and name != HOME_VARIABLE:
#|            add_variable(layer, name, value)
#|    return layer
#|
#|
#|def add_variable(layer: Layer, name: str, value: str, *, line: int | None = None) -> None:
#|    if name == HOME_VARIABLE:
#|        layer.problem(
#|            f"{HOME_VARIABLE} cannot be set here, because it decides where this file is.",
#|            "Set it as an environment variable.",
#|            line=line,
#|        )
#|    elif name not in VARIABLES and name not in SECRET_NAMES:
#|        match = closest(name, [*VARIABLES, *SECRET_NAMES])
#|        fix = f"Did you mean {match}?" if match else None
#|        layer.problem(f"{name} is not a setting.", fix, line=line)
#|    elif not value.strip():
#|        pass  # "NAME=" with nothing after it means "not set", as in .env.example
#|    elif name in SECRET_NAMES:
#|        layer.secrets[name] = value.strip()
#|    else:
#|        layer.settings[VARIABLES[name]] = value
#|
#|
#|# --- --set name=value ---------------------------------------------------------------------
#|
#|
#|def read_overrides(overrides: Iterable[str]) -> Layer:
#|    layer = Layer("--set")
#|    for override in overrides:
#|        name, equals, value = override.partition("=")
#|        name = name.strip()
#|        if not equals:
#|            layer.problem(
#|                "An override is not in the form name=value.",
#|                "For example: --set logging.level=DEBUG",
#|            )
#|        elif name in SETTINGS:
#|            layer.settings[name] = value
#|        else:
#|            report_unknown_name(layer, name)
#|    return layer
#FILE d656532c03a9 src/lda/settings/writer.py
#|"""Creates config.toml and .env, and saves changes to config.toml."""
#|
#|from __future__ import annotations
#|
#|import os
#|import secrets
#|from collections.abc import Mapping
#|from datetime import time
#|from pathlib import Path
#|from typing import Any
#|
#|import tomlkit
#|from tomlkit.items import Item
#|
#|from lda.files import FileError, one_at_a_time, write_atomically
#|from lda.settings.loader import (
#|    CONFIG_FILE,
#|    SettingsError,
#|    check,
#|    default_layer,
#|    load_settings,
#|    nest,
#|)
#|from lda.settings.model import GROUPS, SETTINGS, Settings, value_of
#|from lda.settings.secrets import API_TOKEN, PROVIDER_KEYS
#|from lda.settings.sources import Layer, read_config_text, read_text, report_unknown_name
#|
#|
#|def save_settings(home: Path, changes: Mapping[str, str]) -> dict[str, str]:
#|    """Check some changes and save them all together, or raise SettingsError and save nothing.
#|
#|    Returns the changes that have no effect yet, because a stronger source also sets them:
#|    the name of the setting, and where the stronger value is.
#|    """
#|    defaults = default_layer(home).settings
#|    change = Layer("the value you gave")
#|    for name, value in changes.items():
#|        if name in SETTINGS:
#|            change.settings[name] = value
#|        else:
#|            report_unknown_name(change, name)
#|    stop_if_wrong(change, defaults)
#|    checked = Settings.model_validate(nest({**defaults, **change.settings}))
#|
#|    path = home / CONFIG_FILE
#|    try:
#|        with one_at_a_time(home):
#|            write_changes(path, changes, checked, defaults)
#|    except OSError as error:
#|        raise FileError(
#|            f"Cannot save {path}: {error.strerror}.",
#|            hint="Check that it is not read-only or open in another program.",
#|        ) from None
#|    return hidden(path, changes)
#|
#|
#|def write_changes(
#|    path: Path, changes: Mapping[str, str], checked: Settings, defaults: Mapping[str, Any]
#|) -> None:
#|    while True:
#|        before = content_of(path)
#|        file = Layer(str(path))
#|        text = read_text(path, file) or ""
#|        if file.problems:
#|            raise SettingsError(file.problems)
#|        try:
#|            document = tomlkit.parse(text)
#|        except tomlkit.exceptions.ParseError:
#|            read_config_text(text, file)  # Explains the mistake in our own words
#|            raise SettingsError(file.problems) from None
#|        for name in changes:
#|            group, field = name.split(".")
#|            if group not in document:
#|                document[group] = tomlkit.table()
#|            document[group][field] = to_toml(value_of(checked, name))
#|
#|        new_text = tomlkit.dumps(document)
#|        # Check the result as a whole, so that we never save a file the app would refuse.
#|        read_config_text(new_text, file)
#|        stop_if_wrong(file, defaults)
#|
#|        # The lock does not stop a text editor. If the file has just changed, start again.
#|        if content_of(path) == before:
#|            write_atomically(path, new_text.encode())
#|            return
#|
#|
#|def stop_if_wrong(layer: Layer, defaults: Mapping[str, Any]) -> None:
#|    problems = check(layer, defaults)
#|    if problems:
#|        raise SettingsError(problems)
#|
#|
#|def content_of(path: Path) -> bytes | None:
#|    return path.read_bytes() if path.is_file() else None
#|
#|
#|def hidden(path: Path, names: Mapping[str, str]) -> dict[str, str]:
#|    try:
#|        where = load_settings().where
#|    except SettingsError:
#|        return {}  # A mistake in another place. It is reported when the app starts.
#|    return {name: where[name] for name in names if where[name] != str(path)}
#|
#|
#|def to_toml(value: Any) -> Item:
#|    if isinstance(value, time):
#|        return tomlkit.item(f"{value:%H:%M}")
#|    if isinstance(value, Path):
#|        text = str(value)
#|        # Single quotes keep a Windows path readable: 'D:\data' rather than "D:\\data".
#|        return tomlkit.string(text, literal="'" not in text)
#|    item: Item = tomlkit.item(value)
#|    return item
#|
#|
#|def starter_config(home: Path) -> str:
#|    """A config.toml that lists every setting, with the default values commented out."""
#|    defaults = Settings.model_validate(nest(default_layer(home).settings))
#|    lines = [
#|        "# Settings for Local Desktop Agent.",
#|        "# To change one, remove the # in front of it. Most changes apply within two seconds.",
#|        "# Secrets do not belong here. They go in the .env file next to this one.",
#|    ]
#|    for group in Settings.model_fields:
#|        lines += ["", f"[{group}]"]
#|        for name, info in SETTINGS.items():
#|            if name.startswith(f"{group}."):
#|                restart = " Needs a restart." if info.applies == "restart" else ""
#|                value = to_toml(value_of(defaults, name)).as_string()
#|                lines.append(f"# {info.about}. Must be {info.must_be}.{restart}")
#|                lines.append(f"# {name.removeprefix(f'{group}.')} = {value}")
#|    assert len(GROUPS) == len(Settings.model_fields)
#|    return "\n".join(lines) + "\n"
#|
#|
#|def starter_env() -> str:
#|    """A .env with a new random API token, and empty places for the provider keys."""
#|    keys = "\n".join(f"{name}=" for name in PROVIDER_KEYS.values())
#|    return (
#|        "# Secrets for Local Desktop Agent. Do not share this file.\n\n"
#|        "# Protects the local API. Made for you; any value of 16 or more characters works.\n"
#|        f"{API_TOKEN}={secrets.token_urlsafe(32)}\n\n"
#|        "# Keys for LLM providers. Fill in only the ones you use.\n"
#|        f"{keys}\n"
#|    )
#|
#|
#|def create_if_missing(path: Path, text: str) -> bool:
#|    """Create a file that only this user can read. Never replaces one that exists."""
#|    try:
#|        # 0o600 protects the file on Linux and macOS. On Windows, the folder does that.
#|        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
#|    except FileExistsError:
#|        return False
#|    with open(descriptor, "w", encoding="utf-8", newline="\n") as file:
#|        file.write(text)
#|    return True
#FILE f1a22f5bf9c8 src/lda/storage/__init__.py
#|"""Where the user's data is kept."""
#FILE a11b844cd8e7 src/lda/storage/location.py
#|"""Finds the data folder, and makes sure it is the right one.
#|
#|Two small files work together:
#|    <data folder>/.lda-data.json   gives the folder an ID
#|    <home>/state.json              remembers which ID we expect
#|
#|If the expected folder is missing, we stop. Creating an empty one in its place would look to
#|the user as if everything had been lost.
#|"""
#|
#|from __future__ import annotations
#|
#|import json
#|import os
#|import secrets
#|from dataclasses import dataclass
#|from pathlib import Path
#|from typing import Any, Literal
#|
#|from lda import clock
#|from lda.errors import LdaError
#|from lda.files import one_at_a_time, write_atomically
#|
#|ID_FILE = ".lda-data.json"
#|STATE_FILE = "state.json"
#|LAYOUT = 1  # Increase when the way files are arranged in the data folder changes
#|
#|CLOUD_FOLDERS = ("onedrive", "dropbox", "google drive", "googledrive", "iclouddrive")
#|
#|# What to do when the folder is not the one we expect:
#|#   normal   stop and explain
#|#   adopt    use the data that is in the chosen folder
#|#   new      start again with an empty folder
#|Mode = Literal["normal", "adopt", "new"]
#|
#|
#|class DataFolderError(LdaError):
#|    code = "data_folder"
#|
#|
#|@dataclass(frozen=True)
#|class DataFolder:
#|    path: Path
#|    id: str
#|    warnings: tuple[str, ...] = ()
#|
#|    @property
#|    def logs(self) -> Path:
#|        return self.path / "logs"
#|
#|    @property
#|    def observability(self) -> Path:
#|        return self.path / "observability"
#|
#|
#|def open_data_folder(home: Path, path: Path, mode: Mode = "normal") -> DataFolder:
#|    """Return the data folder, creating it only when that is safe."""
#|    if home.is_relative_to(path):
#|        raise DataFolderError(
#|            f"{path} holds your settings and keys, so it cannot be the data folder.",
#|            hint="Set storage.data_dir to another folder, for example one inside it.",
#|        )
#|    with one_at_a_time(home):
#|        return find_or_create(home, path, mode)
#|
#|
#|def find_or_create(home: Path, path: Path, mode: Mode) -> DataFolder:
#|    state, state_is_damaged = read_json(home / STATE_FILE, needs="data_id")
#|    expected_id = state["data_id"] if state else None
#|    folder_id = read_id(path, mode)
#|
#|    if folder_id is None:
#|        if (expected_id or state_is_damaged) and mode != "new":
#|            known_place = state.get("data_dir") if state else None
#|            moved = known_place and known_place != str(path)
#|            last_seen = f" It was last seen at {known_place}." if moved else ""
#|            raise DataFolderError(
#|                f"Your data was not found at {path}.{last_seen}",
#|                hint="Is the drive connected? If you moved the data, set storage.data_dir to its "
#|                "new place.\nTo start again with empty data, run: lda init --new-data",
#|            )
#|        folder_id = create(path)
#|    elif mode == "new":
#|        raise DataFolderError(
#|            f"{path} already holds data.", hint="Set storage.data_dir to an empty folder."
#|        )
#|    elif expected_id and folder_id != expected_id and mode != "adopt":
#|        raise DataFolderError(
#|            f"The data at {path} is not the data you used before.",
#|            hint="To use it anyway, run: lda init --use-existing",
#|        )
#|
#|    check_writable(path)
#|    if not state or (expected_id, state.get("data_dir")) != (folder_id, str(path)):
#|        write_json(home / STATE_FILE, {"data_id": folder_id, "data_dir": str(path)})
#|    return DataFolder(path, folder_id, tuple(find_warnings(path)))
#|
#|
#|def read_id(path: Path, mode: Mode) -> str | None:
#|    """The ID of a data folder, or None if this is not one."""
#|    content, damaged = read_json(path / ID_FILE, needs="id")
#|    if damaged and mode == "adopt":
#|        return write_id(path)
#|    if damaged:
#|        raise DataFolderError(
#|            f"The file {ID_FILE} in {path} is damaged.",
#|            hint="Your other files are not affected. To repair it, run: lda init --use-existing",
#|        )
#|    if content is None:
#|        return None
#|    layout = content.get("layout")
#|    if isinstance(layout, int) and layout > LAYOUT:
#|        raise DataFolderError(
#|            f"The data at {path} was made by a newer version of this app.",
#|            hint="Update the app, then try again.",
#|        )
#|    return str(content["id"])
#|
#|
#|def create(path: Path) -> str:
#|    if not Path(path.anchor).exists():
#|        raise DataFolderError(
#|            f"There is no drive {path.anchor}", hint="Connect the drive or change storage.data_dir."
#|        )
#|    try:
#|        if path.exists() and any(path.iterdir()):
#|            raise DataFolderError(
#|                f"{path} already holds other files.",
#|                hint="Choose an empty folder, so that our files never mix with yours.",
#|            )
#|        path.mkdir(parents=True, exist_ok=True)
#|        return write_id(path)
#|    except OSError as error:
#|        raise cannot_write(path, error) from None
#|
#|
#|def write_id(path: Path) -> str:
#|    folder_id = secrets.token_hex(16)
#|    created_at = clock.to_text(clock.now())
#|    write_json(path / ID_FILE, {"id": folder_id, "layout": LAYOUT, "created_at": created_at})
#|    return folder_id
#|
#|
#|def check_writable(path: Path) -> None:
#|    test_file = path / f".write-test-{secrets.token_hex(4)}"
#|    try:
#|        test_file.write_bytes(b"")
#|        test_file.unlink()
#|    except OSError as error:
#|        raise cannot_write(path, error) from None
#|
#|
#|def cannot_write(path: Path, error: OSError) -> DataFolderError:
#|    return DataFolderError(
#|        f"Cannot write to {path}: {error.strerror}.",
#|        hint="Check that the disk is not full or read-only, or change storage.data_dir.",
#|    )
#|
#|
#|def find_warnings(path: Path) -> list[str]:
#|    """Reasons why the data might leave this computer."""
#|    warnings = []
#|    if any(part.casefold().startswith(CLOUD_FOLDERS) for part in path.parts):
#|        warnings.append(f"{path} seems to be copied to the cloud, so your data leaves this PC.")
#|    if is_network_path(path):
#|        warnings.append(f"{path} is on a network, so your data leaves this PC.")
#|    return warnings
#|
#|
#|def is_network_path(path: Path) -> bool:
#|    if str(path).startswith("\\\\"):
#|        return True
#|    if os.name != "nt":
#|        return False
#|    import ctypes
#|
#|    network_drive = 4
#|    return bool(ctypes.windll.kernel32.GetDriveTypeW(path.anchor) == network_drive)
#|
#|
#|def read_json(path: Path, *, needs: str) -> tuple[dict[str, Any] | None, bool]:
#|    """The content, and whether the file exists but is damaged."""
#|    try:
#|        content = json.loads(path.read_bytes())
#|    except OSError:
#|        # Missing file, missing drive, or a drive that is not ready.
#|        return None, path.is_file()
#|    except ValueError:
#|        return None, True
#|    if isinstance(content, dict) and isinstance(content.get(needs), str):
#|        return content, False
#|    return None, True
#|
#|
#|def write_json(path: Path, content: dict[str, Any]) -> None:
#|    write_atomically(path, json.dumps(content, indent=2, ensure_ascii=False).encode())
#FILE 504d3e4419a0 src/lda/text.py
#|"""Safe handling of text that contains unusual characters."""
#|
#|from __future__ import annotations
#|
#|import re
#|from collections.abc import Iterable
#|from difflib import get_close_matches
#|
#|REPLACEMENT = "\N{REPLACEMENT CHARACTER}"  # Shown as a question mark in a diamond.
#|
#|# Characters that could change how a line of log or console output looks:
#|#   control characters, including new line and the one that starts colour codes
#|#   two special line separators
#|#   marks that reverse the direction of the text after them
#|#   broken halves of characters
#|# Ordinary joining marks are left alone: Hindi and many emoji need them.
#|UNSAFE_IN_ONE_LINE = re.compile(
#|    "[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069\ud800-\udfff]"
#|)
#|
#|
#|def make_storable(text: str) -> str:
#|    """Return the text unchanged, except for the few characters that cannot be saved.
#|
#|    Emoji and similar characters can arrive as two halves. Matching halves are joined again;
#|    a half on its own, or a null character, becomes the replacement character.
#|    """
#|    text = text.replace("\0", REPLACEMENT)
#|    try:
#|        text.encode("utf-8")
#|    except UnicodeEncodeError:
#|        text = text.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")
#|    return text
#|
#|
#|def to_one_line(text: str) -> str:
#|    r"""Show special characters as codes such as \n, so text stays on one line.
#|
#|    For logs and the console only. Never use it on text that will be saved for the user.
#|    """
#|    return UNSAFE_IN_ONE_LINE.sub(lambda match: ascii(match[0])[1:-1], text)
#|
#|
#|def closest(word: str, options: Iterable[str]) -> str | None:
#|    """The option the user most likely meant, or None if nothing is similar enough."""
#|    by_lowercase = {option.casefold(): option for option in options}
#|    matches = get_close_matches(word[:100].casefold(), by_lowercase, n=1, cutoff=0.7)
#|    return by_lowercase[matches[0]] if matches else None
#FILE 80332b5622cf tests/fixtures/records/v1/note.json
#|{
#|  "kind": "note",
#|  "schema_version": 1,
#|  "id": "note_20260316T090000Z_0123456789abcdef",
#|  "created_at": "2026-03-16T09:00:00Z",
#|  "updated_at": "2026-03-16T09:30:00Z",
#|  "title": "Offsite ideas",
#|  "body": "Ask about the venue.\nनमस्ते 🙂"
#|}
