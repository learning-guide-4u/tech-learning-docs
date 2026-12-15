# Local Desktop Agent

The backend and agent layer of a personal assistant that runs entirely on your own computer. It is being built in ten milestones; see [docs/STATUS.md](docs/STATUS.md) for progress.

There is nothing to run yet. This page covers setup for developers.

## Set up

You need Windows 10 or 11, [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/). `uv` installs the right Python version for you.

In PowerShell, from the project folder:

```powershell
uv sync
git config core.hooksPath .githooks
uv run pytest
```

| Command | What it does |
|---|---|
| `uv sync` | Installs Python 3.12.10 and the exact package versions from `uv.lock` |
| `git config core.hooksPath .githooks` | Turns on the secret check before each commit. Needed once per clone |
| `uv run pytest` | Runs the tests. They never use the network or your real data |

## Check your work

```powershell
uv run pytest
uv run ruff check .
uv run ruff format .
uv run mypy
```

## Keeping secrets out of Git

- Real keys go in a file named `.env`, which Git ignores. `.env.example` is an empty template.
- `.gitignore` also keeps out local data, logs, databases and the assignment files.
- Before each commit, `scripts/check_secrets.py` looks for keys, your email address and your Windows user folder. If it finds one, the commit stops. The tests run the same check on every tracked file.
- If a real key was ever committed, replace it with a new one. Deleting it later does not remove it from the history.

## Where things are

| Folder | Contents |
|---|---|
| `src/lda/` | The application |
| `tests/` | Automated tests |
| `scripts/` | Developer tools |
| `docs/` | Plans, decisions and status. Start with [docs/STATUS.md](docs/STATUS.md) |
