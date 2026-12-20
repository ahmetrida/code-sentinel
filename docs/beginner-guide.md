# Beginner Guide

## What Is Code Sentinel?

Code Sentinel reads Python files and points out things worth a closer look. It can flag likely bugs, security concerns, and repeated code. Think of each finding as a review note. It gives a file, a line where available, and a suggested next step.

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
.\.venv\Scripts\python.exe -m pip install https://github.com/ahmetrida/code-sentinel/releases/download/v0.1.0/code_sentinel-0.1.0-py3-none-any.whl
.\.venv\Scripts\code-sentinel.exe scan . --format html --output report.html
```

### macOS And Linux

```sh
cd "/path/to/project"
python3 --version
python3 -m venv .venv
./.venv/bin/python -m pip install https://github.com/ahmetrida/code-sentinel/releases/download/v0.1.0/code_sentinel-0.1.0-py3-none-any.whl
./.venv/bin/code-sentinel scan . --format html --output report.html
```

The version command should show Python 3.11 or newer. The install downloads Code Sentinel and its Python packages. The scan itself runs offline by default. The dot after `scan` means “scan the folder I am in.”

## Read The Report

In your file manager, double-click `report.html` to open it in a browser. If the scan flags an issue, look under **Findings** for the file, line, explanation, and suggested action. A failed quality gate means the report crossed a limit. The default limit is zero errors or warnings. Review the findings before making changes.

Line coverage shows **Unavailable** until a coverage XML file is supplied. To run again, pick a new output name such as `report-2.html`. Code Sentinel protects existing report files from being overwritten.

For more options, see [README Usage](../README.md#quick-start).
