# Decisions

What we chose, why, and what we turned down. Add new entries at the end. If a decision changes, mark the old one "Replaced by D…" rather than deleting it.

"Tested" means we ran it on Windows 11 with Python 3.12.10 on 2026-12-15, before writing any project code.

## D1. Python 3.12.10
**Status:** Agreed

Chosen by the project owner. An earlier message said 3.10.12, which was a mistake. Tested: LangGraph's approval pause fails in async code on 3.10.12 and works on 3.12.10. Python 3.12 gets security fixes until October 2028.

## D2. `uv` with a lock file
**Status:** Agreed

`uv` installs the exact Python version and the exact package versions, so every machine matches. The README will also give a plain `pip` route.

## D3. Settings in a TOML file
**Status:** Agreed

Python reads TOML without extra packages, it allows comments and it has clear types. YAML guesses types (`no` becomes false) and JSON has no comments.

**Known trap, tested:** in double quotes, `"D:\new"` is accepted but `\n` silently becomes a new line. We detect this and explain the fix.

## D4. Our own settings loader instead of `pydantic-settings`
**Status:** Agreed. Replaces the earlier suggestion to use `pydantic-settings`

Tested: `pydantic-settings` silently ignores a misspelt environment variable, which is the exact mistake in the M1 scenario. We also need to show which source each value came from. Pydantic still does the validation.

**Cost:** a little more code for us to maintain.

**Known trap, tested:** pydantic's own error text contains the value that failed, so a mistyped key would print the secret. We always write our own messages.

## D5. Home folder in `%LOCALAPPDATA%`, separate from data
**Status:** Agreed

- `%LOCALAPPDATA%` is private to the Windows account (tested) and does not roam to a company server, unlike `%APPDATA%`.
- Desktop and Documents are inside OneDrive on the development machine (tested), so they are unsafe defaults for local-only data.
- Secrets stay in home even when the data moves, because external drives often have no file permissions.

## D6. Check the settings file once a second
**Status:** Agreed

Works with any editor or tool and needs no extra package. File-watching libraries add a dependency and behave differently when editors save by replacing the file.

**Known trap, tested:** Windows refuses to replace a file while another program has it open. Saving therefore retries for a short time.

## D7. One log file per process
**Status:** Agreed

Tested: Python's standard log rotation fails on Windows when a second process has the file open. Separate files avoid this completely.

## D8. One JSON Lines file per run
**Status:** Agreed

- Matches the brief: stored in a folder, per run, easy to read, no external tool.
- Tested: lines flushed before a process is killed are kept. Recording takes about 0.005 ms per entry with the file kept open.
- SQLite was turned down here because the database arrives in M2, and records must still work when the database is the thing that failed.

**Known trap, tested:** a run ID follows `asyncio.to_thread` but is lost in `run_in_executor` and thread pools. We provide a helper for those.

## D9. Observability accepts only approved labels
**Status:** Agreed

Blocking known-bad content always misses something. Allowing only known-good labels fails safely.

## D10. Events store local time and time zone
**Status:** Agreed

"9 am in London" must stay 9 am when the clocks change, which a UTC time alone cannot promise. M3's repeating events need this.

**Known trap, tested:** Python silently accepts local times that do not exist on clock-change days. We check for them.

## D11. Assignment files stay out of Git
**Status:** Agreed

`complete-project-details/` shows a person's Windows username in one photo, and the brief may not be ours to share. These documents summarise what is needed. Anyone taking over must be given that folder separately.

## D12. Our own secret check, run by a Git hook
**Status:** Agreed

A short script with no dependencies that we can explain line by line. Established scanners know more key formats, but they add a separate program to install and would not look for the committer's own email address or Windows user folder. We can add one in M10 if needed.

**Known limit:** it can be skipped with `git commit --no-verify`, so the tests repeat the check on every project file, including new ones.

## D13. Tests are blocked from the network and real data by Python itself
**Status:** Agreed

An audit hook stops the action wherever it starts, including inside libraries. Replacing individual functions would miss some routes.

**Known trap, tested:** on Windows, `asyncio` connections to a plain IP address do not reach audit hooks. We wrap that function as well.

## D14. Packages are added when a step first uses them
**Status:** Agreed

The versions in the M1 plan are already tested together. Adding each one with the code that needs it keeps the list honest and easy to explain.

## D15. Run IDs contain the start time
**Status:** Agreed

The time says which daily folder holds the run's file, so no search or index is needed, and IDs sort in order. Python 3.12 has no built-in ID of this kind. Because a user can type a run ID, only the exact format is accepted before it is used in a path.

## D16. Secrets shorter than 8 characters are refused
**Status:** Agreed

Redaction replaces a registered secret wherever it appears, and a very short one would also match ordinary text. Refusing it is safer than leaving it unprotected without saying so.

## D17. No `platformdirs` package
**Status:** Agreed. Changes the package list in the M1 plan

Finding the home folder takes three lines: `LDA_HOME`, then `%LOCALAPPDATA%`, then a folder for other systems. Doing it ourselves also lets tests redirect it, so they cannot reach real data.

## D18. Error messages never repeat a wrong value
**Status:** Agreed

A user may paste a key into the wrong setting. We show the name, the place and what is allowed, but not what was typed. Redaction alone is not enough: a password has no recognisable shape. Found by breaking the code on purpose, and now tested.

## D19. LLM providers come from a fixed list
**Status:** Agreed

`LDA_OPNAI_API_KEY` would otherwise be accepted as the key of an unknown provider, and the user would see "no key" much later. M5 can extend the list.

## D20. Traps found in the libraries used for settings
**Status:** Agreed

All tested on 2026-12-15, and each has a test:

- pydantic accepts `true` as the number 1.
- python-dotenv skips broken lines without an error and can replace `$NAME` inside a value. We use its parser directly.
- `os.path.isabs` in Python 3.12 accepts `\data` without a drive letter. `Path.is_absolute` does not.

## D21. Logs hide personal details as well as keys
**Status:** Proposed

The seed file `text-snippets-mixed.txt` mixes cards, phones, email and ID numbers with harmless numbers that look the same. In logs we hide all of them: any ten or more digits, email addresses, and IBAN, PAN and passport numbers. An order number may be hidden by mistake, which costs little in a log. M8 needs a more careful method for the user's own text, where hiding too much does harm.

## D22. A changed settings file must look the same twice
**Status:** Proposed

Some editors empty a file before writing it, and an empty file is valid. Waiting for two equal looks, one second apart, avoids using a half-written file. We considered the `watchdog` package and left it out: it reports changes faster, but has the same half-written problem and is one more thing to explain.

## D23. Our own log file handler
**Status:** Proposed

Python's handler renames a full file, which Windows refuses while another program has it open. Ours is about 40 lines: one file per process, and a new one when it is full.

## D24. A run without an end is "unfinished"
**Status:** Proposed. Replaces "interrupted" in the M1 plan

From the file alone we cannot tell a crash from a run that is still going. `lda runs show` says that it can be either.

## D25. Assistant settings come from the seed profiles
**Status:** Proposed

The names and values of `assistant.*`, `notifications.*` and `quiet_hours.*` follow `settings-profiles.json`. M1 checks and saves them. Values that we could not see in the photo are our guess (G15).

## D26. The message limit is checked when a message is created
**Status:** Proposed

If the record itself checked the limit, lowering the setting would make older, longer messages impossible to open.

## D27. `lda run` exists before there is a server
**Status:** Proposed

"Change settings while the application is running" needs an application that runs. For now it watches the settings. M3 starts the local API in the same place.

## D28. One program at a time changes the files in home
**Status:** Proposed

Found in the final check of M1: eight programs that each saved one setting at the same moment kept only one of the changes. Checking the file just before saving was not enough. Now they take a lock on `lda.lock`, which the system releases even if a program is killed.

**Known limit:** text editors do not use our lock. If an editor saves in the same few milliseconds, one of the two changes can be lost.

## D29. The data folder cannot be the home folder, or contain it
**Status:** Proposed

Home holds `.env`. If it were inside the data folder, the keys would move along with the data, for example to an external drive (D5).
