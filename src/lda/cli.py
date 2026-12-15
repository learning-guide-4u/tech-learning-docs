"""The commands a person types, such as "lda doctor".

Commands only read what was typed and print answers. The work happens in the other modules.

Exit codes: 0 worked, 1 a problem we can explain, 2 the command was typed wrongly,
3 something we did not plan for.
"""

from __future__ import annotations

import logging
import platform
import sys
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from itertools import islice
from pathlib import Path
from typing import Annotated, Any

import typer

import lda
from lda import observability
from lda.app import App, start
from lda.errors import LdaError
from lda.files import one_at_a_time
from lda.observability.reader import PastRun, children_of, list_runs, read_run
from lda.settings.loader import CONFIG_FILE, ENV_FILE
from lda.settings.model import SETTINGS, value_of
from lda.settings.secrets import PROVIDER_KEYS, SECRET_NAMES
from lda.settings.sources import home_folder
from lda.settings.writer import create_if_missing, save_settings, starter_config, starter_env
from lda.storage.location import Mode

log = logging.getLogger(__name__)

# pretty_exceptions would print the values of variables, which could include a key.
cli = typer.Typer(
    help="Local Desktop Agent: a private assistant that runs on your own computer.",
    no_args_is_help=True,
    add_completion=False,
    pretty_exceptions_enable=False,
)
config = typer.Typer(help="See and change settings.", no_args_is_help=True)
runs = typer.Typer(help="See what the assistant did.", no_args_is_help=True)
cli.add_typer(config, name="config")
cli.add_typer(runs, name="runs")

overrides: list[str] = []  # From --set, for this run only


def main() -> None:
    # The Windows console cannot show every character. Show a code instead of crashing.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")  # type: ignore[union-attr]
    cli()


@cli.callback()
def options(
    set_: Annotated[
        list[str] | None,
        typer.Option("--set", metavar="NAME=VALUE", help="Change a setting for this run only."),
    ] = None,
) -> None:
    overrides[:] = set_ or []


@contextmanager
def command(
    name: str, *, need_data: bool = True, data_mode: Mode = "normal", quiet_screen: bool = True
) -> Iterator[App]:
    """Everything a command needs: a started app, a run record and clear errors."""
    run_id = None
    try:
        with (
            start(
                overrides, need_data=need_data, data_mode=data_mode, quiet_screen=quiet_screen
            ) as app,
            observability.run("cli", name) as run,
        ):
            run_id = run.id
            try:
                yield app
            except (LdaError, KeyboardInterrupt):
                raise
            except Exception:
                log.exception("The command %s failed.", name)
                raise
    except LdaError as error:
        typer.echo(error.explain(), err=True)
        raise typer.Exit(1) from None
    except KeyboardInterrupt:
        raise typer.Exit(0) from None
    except Exception as error:
        typer.echo(
            f"Something went wrong that we did not plan for ({type(error).__name__}).", err=True
        )
        if run_id:
            typer.echo(f"The details are in the log, and in: lda runs show {run_id}", err=True)
        raise typer.Exit(3) from None


# --- Setting up ---------------------------------------------------------------------------


@cli.command()
def init(
    new_data: Annotated[
        bool, typer.Option("--new-data", help="Start again with an empty data folder.")
    ] = False,
    use_existing: Annotated[
        bool, typer.Option("--use-existing", help="Use the data already in the data folder.")
    ] = False,
) -> None:
    """Create the settings files and the data folder. Never replaces anything."""
    if new_data and use_existing:
        raise typer.BadParameter("Choose --new-data or --use-existing, not both.")
    try:
        home = home_folder()
        with one_at_a_time(home):
            for path, text in (
                (home / CONFIG_FILE, starter_config(home)),
                (home / ENV_FILE, starter_env()),
            ):
                created = create_if_missing(path, text)
                typer.echo(f"{'Created' if created else 'Kept   '}  {path}")
    except LdaError as error:
        typer.echo(error.explain(), err=True)
        raise typer.Exit(1) from None

    mode: Mode = "new" if new_data else "adopt" if use_existing else "normal"
    with command("init", data_mode=mode) as app:
        assert app.data is not None
        typer.echo(f"Ready    {app.data.path}")
        show_warnings(app)
        typer.echo("\nNext: lda doctor")


@cli.command()
def doctor() -> None:
    """Check the set-up, and show where everything is."""
    try:
        home = home_folder()
        show_table([("App", lda.__version__), ("Python", platform.python_version())])
        show_table([("Home folder", home), ("Settings", home / CONFIG_FILE)])
        show_table([("Secrets", home / ENV_FILE)])
    except LdaError as error:
        typer.echo(error.explain(), err=True)
        raise typer.Exit(1) from None

    with command("doctor", need_data=False) as app:
        if app.data:
            show_table(
                [
                    ("Data folder", app.data.path),
                    ("Logs", app.data.logs),
                    ("Run records", f"{app.data.observability}  (see: lda runs list)"),
                ]
            )
        secrets = app.settings.current.secrets
        ready = [name for name, variable in PROVIDER_KEYS.items() if secrets.is_set(variable)]
        show_table([("LLM keys", ", ".join(ready) or "none yet. Only assistants need one")])
        show_warnings(app)
        if app.data_problem:
            raise app.data_problem
        typer.echo("\nEverything is fine.")


def show_warnings(app: App) -> None:
    warnings = list(app.data.warnings) if app.data else []
    home = app.settings.home
    if sys.platform == "win32" and not home.is_relative_to(Path.home()):
        warnings.append(f"{home} is outside your user folder, so others may read your keys.")
    for warning in warnings:
        typer.echo(f"Warning: {warning}")


@cli.command()
def run() -> None:
    """Keep the app running until you press Ctrl+C. Changed settings apply by themselves.

    For now this only watches the settings. M3 adds the local API here.
    """
    with command("run", quiet_screen=False) as app:
        app.settings.start()
        log.info("Running. Press Ctrl+C to stop.")
        show_warnings(app)
        forever = threading.Event()
        while not forever.wait(0.5):  # Short waits, because Windows delays Ctrl+C otherwise
            pass


# --- Settings -----------------------------------------------------------------------------


@config.command("show")
def config_show() -> None:
    """Show every setting, its value, where it came from and when a change applies."""
    with command("config.show", need_data=False) as app:
        loaded = app.settings.current
        rows: list[tuple[Any, ...]] = [("SETTING", "VALUE", "CHANGE APPLIES", "SET IN")]
        for name, info in SETTINGS.items():
            value = value_of(loaded.settings, name)
            shown = f"{value:%H:%M}" if hasattr(value, "hour") else str(value)
            applies = "at once" if info.applies == "live" else "after a restart"
            rows.append((name, shown, applies, loaded.where[name]))
        for name in sorted(SECRET_NAMES):
            is_set = loaded.secrets.is_set(name)
            rows.append(
                (
                    name,
                    "set" if is_set else "not set",
                    "after a restart",
                    loaded.where.get(name, ""),
                )
            )
        show_table(rows)


@config.command("set")
def config_set(name: str, value: str) -> None:
    """Check a setting and save it in config.toml."""
    with command("config.set", need_data=False) as app:
        hidden = save_settings(app.settings.home, {name: value})
        observability.record("config.saved", attrs={"settings": [name]})
        typer.echo(f"Saved {name}.")
        if name in hidden:
            typer.echo(f"It has no effect yet, because it is also set in: {hidden[name]}.")
        elif SETTINGS[name].applies == "restart":
            typer.echo("If the app is running, restart it to use the new value.")
        else:
            typer.echo("If the app is running, it uses the new value within two seconds.")


@config.command("check")
def config_check() -> None:
    """Check all settings without starting anything."""
    with command("config.check", need_data=False):
        typer.echo("Your settings are correct.")


# --- Run records --------------------------------------------------------------------------


@runs.command("list")
def runs_list(
    limit: Annotated[int, typer.Option(min=1, help="How many runs to show.")] = 20,
    failed: Annotated[bool, typer.Option("--failed", help="Leave out runs that worked.")] = False,
) -> None:
    """Show recent runs, newest first."""
    with command("runs.list") as app:
        assert app.data is not None
        found = (
            past
            for past in list_runs(app.data.observability)
            if past.id != observability.current_run_id() and not (failed and past.status == "ok")
        )
        rows: list[tuple[Any, ...]] = [("STARTED (UTC)", "RUN", "WHAT", "RESULT", "TIME", "COST")]
        for past in islice(found, limit):
            rows.append((past.started, past.id, what(past), past.status, took(past), cost(past)))
        show_table(rows)


@runs.command("show")
def runs_show(run_id: str) -> None:
    """Show everything that happened in one run."""
    with command("runs.show") as app:
        assert app.data is not None
        past = read_run(app.data.observability, run_id)
        result = past.status
        if result == "unfinished":
            result += " (still running, or the app was stopped before it ended)"
        facts = [("Run", past.id), ("What", what(past)), ("Started", past.started)]
        facts += [("Result", result), ("Time", took(past)), ("Cost", cost(past) or "none")]
        if past.parent_id:
            facts.append(("Started by", past.parent_id))
        for child in children_of(app.data.observability, run_id):
            facts.append(("Started", f"{child.id}  {what(child)}  {child.status}"))
        if past.damaged_lines:
            facts.append(("Damaged", f"{past.damaged_lines} lines could not be read"))
        show_table(facts)
        typer.echo()

        rows: list[tuple[Any, ...]] = [("TIME (UTC)", "TYPE", "NAME", "STATUS", "MS", "DETAILS")]
        for entry in past.entries:
            details = {
                key: entry[key] for key in ("measures", "attrs", "cost", "error") if key in entry
            }
            text = "  ".join(f"{k}={v}" for part in details.values() for k, v in part.items())
            rows.append(
                (
                    str(entry.get("ts"))[11:23],
                    entry.get("type"),
                    entry.get("name"),
                    entry.get("status"),
                    entry.get("duration_ms", ""),
                    text,
                )
            )
        show_table(rows)


def what(past: PastRun) -> str:
    return f"{past.kind} {past.name}"


def took(past: PastRun) -> str:
    return "" if past.duration_ms is None else f"{past.duration_ms:.0f} ms"


def cost(past: PastRun) -> str:
    return ", ".join(f"{amount} {currency}" for currency, amount in past.costs.items())


def show_table(rows: list[tuple[Any, ...]]) -> None:
    """Print rows with their columns lined up. Two-column tables line up with each other."""
    widths = [max(len(str(row[i])) for row in rows) for i in range(len(rows[0]))]
    if len(widths) == 2:
        widths[0] = max(widths[0], 12)
    for row in rows:
        cells = [str(cell).ljust(width) for cell, width in zip(row, widths, strict=True)]
        typer.echo("  ".join(cells).rstrip())
