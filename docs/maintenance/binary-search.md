# Binary search maintenance

Run the focused isolation check from the repository root:

```sh
python3 work/R07-T039/check.py
```

The checker reads the maintained reference from `.meta/config.json`, copies the exercise (including its bundled Bats helper files) to a temporary directory, and runs Bats directly against that copy. Running Bats directly avoids relying on Bash 4-only shell features in the general-purpose validation wrapper, which is important on macOS systems that still provide Bash 3.2.

It runs every enabled test by setting `BATS_RUN_SKIPPED=true`, checks the TAP plan against the number of declared Bats tests, and requires the reference to pass. It also applies a deliberate one-line mutation to the reference and requires the suite to fail. A separate empty-suite case verifies that the assignment runner rejects a TAP plan of `1..0`; Bats itself can return success for an empty suite, so the non-zero-test guard is explicit.

The checker hashes learner solution files before and after each run and writes a machine-readable report under `work/R07-T039/evidence/`. Requirements: Python 3, jq, and Bats. The learner starter file is never overwritten, and all scratch directories are removed automatically.
