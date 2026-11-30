# Binary search maintenance

Run the focused isolation check from the repository root:

```sh
python3 work/R07-T039/check.py
```

The checker reads the maintained reference from `.meta/config.json`, copies the exercise and its bundled Bats helpers into a temporary repository, and invokes `bin/validate_one_exercise` only inside that copy. It runs every enabled test by setting `BATS_RUN_SKIPPED=true`, checks the TAP plan against the number of declared Bats tests, and requires the reference to pass.

It also applies a deliberate one-line mutation to the reference and requires the suite to fail. A separate empty-suite case verifies that the assignment runner rejects a TAP plan of `1..0`. This explicit guard matters because the validator's local mode can return success for an empty Bats suite. The checker hashes learner solution files before and after each run and writes a machine-readable report under `work/R07-T039/evidence/`.

Requirements: Python 3, jq, Bash, Bats, and GNU grep (the validator uses `grep -P`). The learner starter file is never overwritten. All scratch directories are removed automatically.
