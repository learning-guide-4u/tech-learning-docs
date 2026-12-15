"""Plays Priya's story from milestone 1, with real commands in real processes.

    uv run python scripts/demo_m1.py

It uses a temporary folder, so it never touches your own settings or data, and it needs no
network and no LLM key. It checks every result itself and stops at the first wrong one.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from lda.domain import Event, LocalTime, Note, new_message, open_record

PROJECT = Path(__file__).resolve().parents[1]
FIRST_NOTE = PROJECT / "tests" / "fixtures" / "records" / "v1" / "note.json"
# A made-up key, in two pieces so that this file passes the Git check.
KEY = "sk-" + "demo-FAKE0123456789FAKE0123456789"


class Demo:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.home = folder / "home"
        self.config = self.home / "config.toml"
        self.output = ""  # Everything that appeared on screen
        env = {name: value for name, value in os.environ.items() if not name.startswith("LDA_")}
        self.env = {**env, "LDA_HOME": str(self.home), "PYTHONIOENCODING": "utf-8"}

    def title(self, text: str) -> None:
        print(f"\n=== {text} ===")

    def check(self, what: str, is_true: bool) -> None:
        print(f"  [{'ok' if is_true else 'WRONG'}] {what}")
        if not is_true:
            raise SystemExit("The demo found a problem.")

    def run(self, program: list[str], *, show: bool = True) -> str:
        result = subprocess.run(
            [sys.executable, *program],
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
        )
        self.output += result.stdout
        if show:
            print("".join(f"    {line}\n" for line in result.stdout.splitlines()), end="")
        return result.stdout

    def lda(self, *words: str, show: bool = True) -> str:
        shown = " ".join(word.replace(KEY, "<her key>") for word in words)
        print(f"  > lda {shown}")
        return self.run(["-m", "lda", *words], show=show)

    def wait_until(self, is_true: Callable[[], bool]) -> None:
        for _ in range(300):
            if is_true():
                return
            time.sleep(0.1)
        raise SystemExit("The demo waited too long.")

    def recorded(self, name: str) -> bool:
        files = self.folder.rglob("observability/*/run_*.jsonl")
        return any(f'"name": "{name}"' in file.read_text("utf-8") for file in files)


def play(demo: Demo) -> None:
    demo.title("1. Sunday evening: Priya installs the assistant")
    demo.lda("init")
    env_file = demo.home / ".env"
    env_file.write_text(env_file.read_text().replace("OPENAI_API_KEY=", f"OPENAI_API_KEY={KEY}"))
    demo.check("everything is ready", "Everything is fine" in demo.lda("doctor"))

    demo.title("2. She makes a typo in one setting")
    demo.config.write_text('[logging]\nlevl = "DEBUG"\n')
    answer = demo.lda("config", "check")
    demo.check("the app names the mistake and the fix", 'Did you mean "logging.level"?' in answer)
    demo.config.write_text('[logging]\nlevel = "INFO"\n')

    demo.title("3. A week later she moves her data to an external drive")
    old, new = demo.home / "data", demo.folder / "external drive"
    note = Note.create(title="Venue ideas", body="Ask about parking.")
    (old / "note.json").write_text(json.dumps(note.to_dict()))
    old.rename(new)
    answer = demo.lda("doctor")
    demo.check("the app stops and does not start with empty data", "was not found" in answer)
    demo.check("no empty folder was made", not old.exists())
    demo.lda("config", "set", "storage.data_dir", str(new))
    demo.check("everything carries on as before", "Everything is fine" in demo.lda("doctor"))
    demo.check("her note is there", open_record(read(new / "note.json")) == note)

    demo.title("4. She writes an event, and pastes a long message")
    flight = Event.create(
        title="Flight to London",
        starts=LocalTime.at(datetime(2026, 3, 26, 23, 30), "Asia/Kolkata"),
        ends=LocalTime.at(datetime(2026, 3, 27, 4, 45), "Europe/London"),
    )
    hours = (flight.ends.moment - flight.starts.moment).total_seconds() / 3600
    demo.check(f"the flight lands the next day, after {hours} hours", hours == 10.75)
    odd = "नमस्ते 🙂 \x00 \ud83d " * 1000
    message = new_message("conversation_1", "user", odd, max_chars=100_000)
    saved = json.dumps(message.to_dict(), ensure_ascii=False).encode()
    demo.check("the odd characters are saved", open_record(json.loads(saved)) == message)

    demo.title("5. She tightens a setting from a tool of her own, while the app runs")
    app = subprocess.Popen(
        [sys.executable, "-m", "lda", "run"],
        env=demo.env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        encoding="utf-8",
    )
    try:
        demo.wait_until(lambda: demo.recorded("run"))
        with demo.config.open("a", encoding="utf-8") as file:
            file.write("\n[limits]\nmax_message_chars = 5000\n")
        demo.wait_until(lambda: demo.recorded("settings.applied"))
        demo.check("the running app uses it without a restart", app.poll() is None)
    finally:
        app.kill()  # Scene 7 starts here: the app dies in the middle of its work
        screen = app.communicate()[1]
    demo.output += screen
    print("".join(f"    {line}\n" for line in screen.splitlines()), end="")

    demo.title("6. Two releases later, her first note still opens")
    opened = open_record(read(FIRST_NOTE))
    demo.check(f"a note saved by version 1 opens: {opened.id}", isinstance(opened, Note))
    print("       (tests/test_records.py opens it with two later versions of a note)")

    demo.title("7. Months later a teammate asks what happened")
    listed = demo.lda("runs", "list", "--failed")
    line = next(line for line in listed.splitlines() if "cli run " in line)
    demo.check("the run that was killed stands out", "unfinished" in line)
    run_id = next(word for word in line.split() if word.startswith("run_"))
    demo.check("and can be looked up", "app was stopped" in demo.lda("runs", "show", run_id))

    demo.title("8. Tomas borrows the laptop, and should not stumble on her keys")
    demo.lda("config", "show", show=False)
    demo.lda("config", "set", "LDA_OPENAI_API_KEY", KEY)
    demo.lda("--set", f"logging.level={KEY}", "doctor", show=False)
    program = (
        "import logging, os, lda.app\n"
        "with lda.app.start() as app:\n"
        "    key = app.settings.current.secrets.provider_key('openai').get_secret_value()\n"
        "    try: raise ValueError(f'The provider refused {key}')\n"
        "    except ValueError: logging.getLogger('lda').exception('Failed with %s', key)"
    )
    demo.run(["-c", program], show=False)
    files = [path for path in demo.folder.rglob("*") if path.is_file()]
    logged = [path for path in files if path.parent.name == "logs"]
    demo.check(
        "an error that contains her key was logged",
        any(b"The provider refused ****" in path.read_bytes() for path in logged),
    )
    holding = [path.name for path in files if KEY.encode() in path.read_bytes()]
    demo.check(f"her key is only in .env, out of {len(files)} files", holding == [".env"])
    demo.check("her key never appeared on screen", KEY not in demo.output)


def read(path: Path) -> dict[str, object]:
    content: dict[str, object] = json.loads(path.read_text(encoding="utf-8"))
    return content


def main() -> None:
    sys.stdout.reconfigure(errors="backslashreplace")  # type: ignore[union-attr]
    with tempfile.TemporaryDirectory() as folder:
        play(Demo(Path(folder)))
    print("\nThe whole story works.")


if __name__ == "__main__":
    main()
