# Vendored code

Third-party source kept inside intermission. `vendor.toml` records where each package
came from, and `tests/test_vendor.py` checks the files against that record.

## nano_onto

[nano-onto](https://github.com/JayLZhou/nano-ontology) is the ontology engine. It
is not on PyPI, so its `nano_onto/` package is copied here from one upstream
commit. Its license is `nano_onto.LICENSE`.

## Rules

- `nano_onto/` holds upstream files only. Our own files (this README,
  `vendor.toml`, the license copy) stay beside it, never inside it.
- Only `intermission.ontology` imports from this folder.
- Write our code outside this folder. Change a vendored file only when there is
  no other way. Then edit it in place (no patch files) and add it to `changes`
  in `vendor.toml` with the reason. The test fails when a changed file is not
  listed, and when a listed file is not changed.
- This folder is excluded from ruff and ty (see `pyproject.toml`).

## See what we changed

```sh
git diff vendor/nano-onto/1a9e6fd:src/tk_octo/_vendor/nano_onto HEAD:src/intermission/_vendor/nano_onto
```

The tag marks the commit that added the unmodified upstream files. An empty diff
means the vendored code is unmodified. The command names both folders because
the package was called `tk_octo` when the tag was made, and it compares the
last commit, so commit a change before you check it.

## Update to a newer upstream commit

1. Start a branch from the current vendor tag:
   `git switch -c vendor-update vendor/nano-onto/<old>`.
2. Replace `nano_onto/` wholesale with upstream's `nano_onto/` at the new commit.
   Commit only that folder and tag the commit `vendor/nano-onto/<new>`.
3. Merge that branch into the working branch. Git carries our changes over, and
   a conflict shows where upstream touched a file we changed.
4. Update `vendor.toml`: `commit`, `version`, `fetched`, `tag`, `license_blob`,
   the `files` table, and `changes` if a change is no longer needed. Copy
   upstream's `LICENSE` over `nano_onto.LICENSE` again.

Merge these branches with a merge commit, not a squash. The commit that holds
only upstream files has to stay in the history for step 3 to work.

## Regenerate the blob ids

In a clone of upstream:

```sh
git ls-tree -r <commit> nano_onto |
  awk '{sub(/^nano_onto\//, "", $4); printf "\"%s\" = \"%s\"\n", $4, $3}'
git ls-tree <commit> LICENSE
```

The first command prints the `files` table. The second prints the blob id for
`license_blob`.
