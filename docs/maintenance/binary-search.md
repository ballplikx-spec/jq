# Binary search maintenance

Run the focused isolation check from the repository root:

```sh
python3 work/R07-T039/check.py
```

The check reads the maintained reference from `.meta/config.json`, copies the exercise (including dotfiles) to a temporary repository, substitutes the reference only into the scratch solution path, and invokes `bash bin/validate_one_exercise exercises/practice/binary-search`. It exercises the one-element, middle, and beginning cases along with every other enabled Bats case. It also checks that a deliberately incorrect reference is rejected, an empty selection fails, the test count is non-zero, and learner solution hashes remain unchanged. Temporary data is removed automatically.

Requirements: jq 1.8, Bash, Bats, GNU grep, and Python 3. The learner starter file remains unsolved.
