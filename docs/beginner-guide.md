# Beginner Guide

## What Is Codifier?

Codifier reads Python files and points out things worth a closer look. It can flag likely bugs, security concerns, and repeated code. Think of each finding as a review note. It gives a file, a line where available, and a suggested next step.

You can run a scan on your own computer. The tool reads source files without running or changing them. A report can also help when asking someone to review a project. Share reports only with people who should see the project details.

## Before You Start

- Install Python 3.11 or newer from [Python Downloads](https://www.python.org/downloads/).
- Open **PowerShell** on Windows or **Terminal** on macOS or Linux.
- Open the project folder in your file manager. Find the folder that contains the Python files, which usually end in `.py`. Copy its path. To practice without a project, make a new folder and save a plain text file named `hello.py` in it with the line `print("Hello!")`.

## Install And Run A First Scan

Replace the example path with the folder you copied. Keep the quotes if the path has spaces. Run each line in order. The `.venv` folder keeps the installation separate from other Python tools.

### Windows PowerShell

```powershell
cd "C:\Path\To\Project"
py -3 --version
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install https://github.com/ahmetrida/codifier/archive/refs/heads/main.zip
.\.venv\Scripts\codifier.exe scan . --format html --output report.html
```

### macOS And Linux

```sh
cd "/path/to/project"
python3 --version
python3 -m venv .venv
./.venv/bin/python -m pip install https://github.com/ahmetrida/codifier/archive/refs/heads/main.zip
./.venv/bin/codifier scan . --format html --output report.html
```

The version command should show Python 3.11 or newer. The install downloads Codifier and its Python packages. The scan itself runs offline by default. The dot after `scan` means “scan the folder I am in.”

## Read The Report

In your file manager, double-click `report.html` to open it in a browser. If the scan flags an issue, look under **Findings** for the file, line, explanation, and suggested action. A failed quality gate means the report crossed a limit. The default limit is zero errors or warnings. Review the findings before making changes.

Use **Scope** to review production and test findings separately. Use **Group By Rule** to review repeated findings together. Codifier prints counts by default. Add `--verbose` to print each finding in the terminal.

Line coverage shows **Unavailable** until a coverage XML file is supplied. To run again, pick a new output name such as `report-2.html`. Codifier protects existing report files from being overwritten.

For more options, see [README Usage](../README.md#quick-start).

## Practice Reading A Finding

1. Open `hello.py` in a text editor. Add `import os` on a line above `print("Hello!")`.
2. Save the file. Run the scan command again with `--output report-2.html`.
3. Open `report-2.html`. Find `F401` under **Findings**. It says the file imports `os` and never uses it. The gate fails because the default allows zero warnings.
4. Remove the unused import and save the file. Run the same command with `--output report-3.html`. The sample should pass.

## Scan Your Own Project

1. In the terminal, go to the folder that contains the Python project. For dependency details, use the folder containing its `pyproject.toml` or `requirements.txt`.
2. Use the installed Codifier command. If the earlier `.venv` is in a different folder, use the full path to its executable or repeat the install steps in the project folder.
3. Run the HTML scan and choose a new report name. Open it and start with findings you can verify. Some may need project context or help from a maintainer.

## Try Other Options

Keep the executable and `scan .` from your platform's command. Change the options at the end as follows.

| Goal | Options To Add |
| --- | --- |
| See Results In The Terminal | Use just `scan .`, with no report options. |
| Save Results For Another Tool | `--format json --output report.json` |
| Allow Up To Two Warnings | `--max-warnings 2` |
| Import Existing Test Coverage | `--coverage coverage.xml`. Put a compatible report in the current folder or provide its path in quotes. |
| Require 80% Line Coverage | `--coverage coverage.xml --min-coverage 80`. Use the XML produced by the project's test tools. |
| Check For Known Dependency Advisories | `--check-advisories`. This sends exact package names and versions to OSV. Use it only when those details may be shared. The project needs exact version pins for the declarations to be checked. |

## Generate A Coverage Report

If you maintain the project and its tests use `unittest`, you can generate the XML with [Coverage.py](https://coverage.readthedocs.io/). Run these commands in the project's Python environment. The second command runs the project's tests.

```sh
python -m pip install coverage
python -m coverage run -m unittest discover -s tests
python -m coverage xml -o coverage.xml
codifier scan . --coverage coverage.xml
```

For other test runners, use the project's own coverage instructions. For advisory checks, use exact versions from the project's dependency tooling. Codifier reads supported declarations from root manifests and does not resolve ranges.

## If Something Goes Wrong

| What You See | What To Do |
| --- | --- |
| Python Command Missing Or Version Too Old | Install Python 3.11 or newer and reopen the terminal. Check the version again. On Windows, if only `python` works, use `python --version` and `python -m venv .venv` instead of the `py -3` commands. |
| `venv` Fails On Debian Or Ubuntu | Install the `python3-venv` package for your Python version and try again. |
| Codifier Command Missing | Check that installation finished without an error and that you are in the folder containing `.venv`. Use the exact executable path shown for your platform. |
| No Findings In A Folder You Expected To Scan | Run `Get-Location` on Windows or `pwd` on macOS/Linux. Check that it is the expected folder and contains real `.py` files. Some folders and symlinks are skipped. |
| Report File Already Exists | Choose a new output file name. |
| Coverage Shows As Unavailable | Generate a coverage XML report with the project's test tools, then provide it with `--coverage`. You only need coverage if you want to see or require it. |
| The Scan Is Incomplete | Read the terminal error or gate details. Check the folder, supplied files, input sizes, and OSV availability if enabled. Fix the reported issue and retry. |

An exit code is a number the command returns to the terminal or CI. `0` means the gate passed, `1` means it failed, and `2` means the scan was incomplete, no supported Python files were found, or the command was invalid. A scan can complete and still fail the gate. Check the report for the finding count, limits, and reason.

[Supported Features And Limits](support.md)
