# Tournament test generation

The maintained inputs are:

- `.meta/tests.toml`: selected canonical case UUIDs, descriptions, and inclusion metadata.
- `.meta/template.j2`: Bats rendering template.
- `bin/test-generator`: generator entry point.
- `exercises/practice/tournament/test-tournament.bats`: generated output; do not hand-edit it.

With the Exercism problem-specifications checkout available at `~/.cache/exercism/configlet/problem-specifications`, run:

```sh
python3 bin/test-generator --no-pull tournament
```

The three anchor cases map to the following behaviors: no matches prints only the standings header; a win awards three points and a loss zero; reversing the home/away perspective represents the same result as a loss for the other team. The generator filters canonical cases using the UUIDs and `include`/ `reimplements` metadata in `.meta/tests.toml`, then renders `.meta/template.j2`.

Run `python3 work/R07-T042/check.py` to generate twice in clean scratch copies and compare output after normalizing only the generated timestamp. A missing canonical-data cache is reported as a prerequisite failure, not mistaken for a successful reproducibility check.
