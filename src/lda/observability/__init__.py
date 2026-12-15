"""Records what the system does: when, how long it took, how it ended and what it cost.

This is the one global component that every part of the project uses:

    from lda import observability

    with observability.run("cli", "config.set") as run:
        with run.step("validate"):
            ...
        run.record("config.saved", attrs={"settings": ["logging.level"]})

Each run has its own file: <data folder>/observability/<day>/<run id>.jsonl

Files in this package:
    recorder.py  writes the records
    reader.py    finds and reads them
"""

from lda.observability.recorder import (
    Cost,
    Run,
    configure,
    current_run_id,
    in_current_run,
    record,
    run,
)

__all__ = ["Cost", "Run", "configure", "current_run_id", "in_current_run", "record", "run"]
