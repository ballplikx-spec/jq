# Run-length encoding regression note

The contract distinguishes a run of length one from a repeated run: single characters are emitted without a count, while longer runs receive a decimal count. A useful mutation is to invert the reference's `$count == "1"` condition so that it prefixes singletons and omits counts for repeated runs. The existing cases `run-length encode a string:single characters only are encoded without count` and `run-length encode a string:string with no single characters` reject that mutant.

Run `python3 work/R07-T043/check.py` to validate the maintained reference and the deliberate mutation in an isolated copy. The check must not alter the learner solution.
