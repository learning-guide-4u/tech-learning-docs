# M1 design note: Foundation

What we built, the choices that matter and what it cannot do. Details are in [IMPLEMENTATION.md](IMPLEMENTATION.md), reasons in [DECISIONS.md](../DECISIONS.md).

## What it does

```text
lda command ─> app.py ─┬─> settings       5 sources ─> check ─> one winner; watches config.toml
                       ├─> storage        finds the data folder by its ID
                       ├─> logs           screen and file, secrets hidden
                       └─> observability  one file per run
               domain     tasks, events, notes, conversations, messages (used from M2)
```

## The choices that matter

| Choice | Why | What we gave up |
|---|---|---|
| The more temporary a source, the higher it ranks | Easy to remember, and a one-time change leaves no trace | |
| Any wrong setting stops the start | Guessing a folder or a limit could harm data | The app does not start with a half-correct file |
| Watch the file once a second instead of sending commands to the app | Works with any editor or tool, and needs no server in M1 | Up to two seconds of delay |
| A change needs two equal looks, then applies as a whole | A half-written file is never used | |
| The data folder has an ID, and we remember which one we expect | A missing drive is noticed, and a new drive letter is not a problem | One more small file to look after |
| Run records hold numbers and approved labels only | They can be shown to a teammate | The text of an error is only in the log |
| One file per run, named by its ID | Found without searching; a crash damages one run at most | Many small files (G18, to review in M3) |
| Logs hide too much rather than too little | An order number can look exactly like a card number | Some harmless numbers are hidden |
| Records carry a version and upgrade one step at a time | A note from the first day always opens | A small function for every change of layout |

## What it cannot do

- **Protect against Priya's own login.** A program or person using it can read `.env`. We prevent stumbling on keys, not a determined attacker.
- **Recognise a name or a password in a sentence.** The real protection is that our code does not log what the user wrote.
- **Survive a power cut without any loss.** The last lines of a run may be missing. What was written before stays readable.
- **Understand requests in words**, such as "undo that" or "use the Tutor persona for the next hour". The settings exist; understanding the words needs an assistant (M5) and undo needs a history (M2).

## How we know it works

- The automated tests cover every deliverable. They are stopped from using the network or the real home folder.
- `scripts/demo_m1.py` plays Priya's story with real processes, including one that is killed.
- We broke the code on purpose in 42 places. The tests caught 36, and we added tests for the other six.
- A fresh clone was set up with only the README.
- A final check with the real commands in awkward situations found three more problems. They are fixed and tested (D28, D29).

## What later milestones get

Settings with `manager.current`, `observability.run()`, `open_data_folder()`, versioned records, `LdaError`, a clock that tests can move, and tests that cannot reach real data.
