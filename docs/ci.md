# GitHub Actions Example

Use Codifier v0.2.0 or later with Python 3.11 or newer. Generate a baseline from the project root on the default branch.

```sh
codifier scan . --format json --output codifier-baseline.json
```

Check that the scan status is `completed`. A failed quality gate can still produce a valid baseline. Review the report for project details before committing it to the repository. Generate it with the same Ruff version and advisory setting used in CI.

Add the workflow below to the project. Set the Ruff pin to the version used for the baseline. The example reads the baseline from the pull request's base commit and sets gate thresholds on the command line. The workflow summarises counts without posting source or finding messages.

```yaml
name: Codifier New Findings
on: pull_request
permissions:
  contents: read
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: python -m pip install "ruff==0.17.8" https://github.com/ahmetrida/codifier/archive/refs/tags/v0.2.0.zip
      - name: Compare With Base Commit
        shell: bash
        env:
          BASE_SHA: ${{ github.event.pull_request.base.sha }}
        run: |
          baseline="$RUNNER_TEMP/codifier-baseline.json"
          report="$RUNNER_TEMP/codifier-report.json"
          git show "$BASE_SHA:codifier-baseline.json" > "$baseline"
          result=0
          codifier scan . --baseline "$baseline" --gate-new-findings \
            --max-errors 0 --max-warnings 0 --format json > "$report" || result=$?
          if [ -s "$report" ]; then
            python -I - "$report" >> "$GITHUB_STEP_SUMMARY" <<'PY'
          import json
          from pathlib import Path
          import sys

          report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
          comparison = report["baseline"]
          print("## Codifier")
          print(f"Gate: {report['gate']['status']}")
          for status in ("new", "existing", "resolved"):
              print(f"- {status.capitalize()}: {comparison[status]}")
          PY
          else
            echo '## Codifier — Scan Incomplete' >> "$GITHUB_STEP_SUMMARY"
          fi
          exit "$result"
```

Exit code `1` means the gate failed. Exit code `2` means the scan was incomplete or the baseline could not be used. To make this job a merge requirement, select it in the repository's branch protection settings.
