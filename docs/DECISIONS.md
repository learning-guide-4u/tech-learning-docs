# Decisions

What we chose, why, and what we turned down. Add new entries at the end. If a decision changes, mark the old one "Replaced by D…" rather than deleting it.

"Tested" means we ran it on Windows 11 with Python 3.12.10 on 2026-12-15, before writing any project code.

## D1. Python 3.12.10
**Status:** Agreed

Chosen by the project owner. An earlier message said 3.10.12, which was a mistake. Tested: LangGraph's approval pause fails in async code on 3.10.12 and works on 3.12.10. Python 3.12 gets security fixes until October 2028.

## D2. `uv` with a lock file
**Status:** Proposed

`uv` installs the exact Python version and the exact package versions, so every machine matches. The README will also give a plain `pip` route.

## D3. Settings in a TOML file
**Status:** Proposed

Python reads TOML without extra packages, it allows comments and it has clear types. YAML guesses types (`no` becomes false) and JSON has no comments.

**Known trap, tested:** in double quotes, `"D:\new"` is accepted but `\n` silently becomes a new line. We detect this and explain the fix.

## D4. Our own settings loader instead of `pydantic-settings`
**Status:** Proposed. Replaces the earlier suggestion to use `pydantic-settings`

Tested: `pydantic-settings` silently ignores a misspelt environment variable, which is the exact mistake in the M1 scenario. We also need to show which source each value came from. Pydantic still does the validation.

**Cost:** a little more code for us to maintain.

**Known trap, tested:** pydantic's own error text contains the value that failed, so a mistyped key would print the secret. We always write our own messages.

## D5. Home folder in `%LOCALAPPDATA%`, separate from data
**Status:** Proposed

- `%LOCALAPPDATA%` is private to the Windows account (tested) and does not roam to a company server, unlike `%APPDATA%`.
- Desktop and Documents are inside OneDrive on the development machine (tested), so they are unsafe defaults for local-only data.
- Secrets stay in home even when the data moves, because external drives often have no file permissions.

## D6. Check the settings file once a second
**Status:** Proposed

Works with any editor or tool and needs no extra package. File-watching libraries add a dependency and behave differently when editors save by replacing the file.

**Known trap, tested:** Windows refuses to replace a file while another program has it open. Saving therefore retries for a short time.

## D7. One log file per process
**Status:** Proposed

Tested: Python's standard log rotation fails on Windows when a second process has the file open. Separate files avoid this completely.

## D8. One JSON Lines file per run
**Status:** Proposed

- Matches the brief: stored in a folder, per run, easy to read, no external tool.
- Tested: lines flushed before a process is killed are kept. Recording takes about 0.005 ms per entry with the file kept open.
- SQLite was turned down here because the database arrives in M2, and records must still work when the database is the thing that failed.

**Known trap, tested:** a run ID follows `asyncio.to_thread` but is lost in `run_in_executor` and thread pools. We provide a helper for those.

## D9. Observability accepts only approved labels
**Status:** Proposed

Blocking known-bad content always misses something. Allowing only known-good labels fails safely.

## D10. Events store local time and time zone
**Status:** Proposed

"9 am in London" must stay 9 am when the clocks change, which a UTC time alone cannot promise. M3's repeating events need this.

**Known trap, tested:** Python silently accepts local times that do not exist on clock-change days. We check for them.

## D11. Assignment files stay out of Git
**Status:** Proposed

`complete-project-details/` shows a person's Windows username in one photo, and the brief may not be ours to share. These documents summarise what is needed. Anyone taking over must be given that folder separately.
