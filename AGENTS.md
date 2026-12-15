# Instructions for AI assistants and new developers

1. Read [docs/STATUS.md](docs/STATUS.md) first. It says where the project is and what comes next.
2. Read [docs/PROJECT.md](docs/PROJECT.md) for the rules that always apply.
3. Read the current milestone's `PLAN.md` and `IMPLEMENTATION.md`.

## Working rules

- Python 3.12.10 on Windows 11.
- Work on one build step at a time, in order. Each step ends with passing tests.
- Do not start a milestone until its plan is written and the project owner has approved it.
- Never write secrets or personal data into code, documents, tests, logs or commits.
- Tests never use the network, a live LLM or the real home folder.
- Use the words in [docs/GLOSSARY.md](docs/GLOSSARY.md).
- The project owner must be able to explain every piece of code without notes. Prefer simple code, and explain it as you go.

## Keeping the documents current

| When | Update |
|---|---|
| A build step is finished, or a session ends | `docs/STATUS.md` |
| We choose between options | `docs/DECISIONS.md` |
| The brief is unclear or we assume something | `docs/GAP_LOG.md` |
| A new project term appears | `docs/GLOSSARY.md` |
| A milestone starts | `docs/mN/PLAN.md` (one page) and `docs/mN/IMPLEMENTATION.md` |
| A milestone ends | `docs/mN/DESIGN_NOTE.md` (one page) |
