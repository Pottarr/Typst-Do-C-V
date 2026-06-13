# Typst Do C V

> A python script to Do (Ctrl) C (Ctrl) V for fellow SE students in Typst.

If you are a Software Engineering student who needs to generate source code appendix documents or reports for your projects, this tool is for you. It automatically scans your codebase, formats it into a beautiful Typst document with syntax highlighting, visual directory trees, and page layout systems, and ensures that your confidential credentials stay safe.

---

## Features

- **Zero Dependencies**: Runs entirely on the Python Standard Library (no `pip install` required).
- **Gitignore Respect**: Automatically excludes ignored files (like databases, cache, node_modules) by default.
- **Hidden File Control**: Filters out hidden files/folders (starting with `.`) by default, with an override option.
- **Connected Vector Tree Layout**: Renders file system hierarchies using the `@preview/dtree` library, giving you perfectly connected vector lines.
- **Dynamic Linking or Hard Embedding**:
  - *Dynamic Linked* (Default): Uses Typst's `read()` function to render code directly from disk, keeping the compiled PDF automatically updated as you code.
  - *Embedded* (`--embed`): Physically copies and escapes the code text directly inside the `.typ` file for easy distribution.
- **Interactive Header Customization**: Let you name each directory section header (e.g., mapping `frontend` to "Client Side Interface") or easily skip directories interactively.
- **Credential Protection**: Auto-detects `.env` files, strips out secret values (e.g. `API_KEY=123` $\rightarrow$ `API_KEY=`), and displays them safely at the very top of your listings.

---

## Installation & Requirements

1. **Python 3.5+**
2. **Typst compiler** (to render the PDF)

Clone or copy `codebase_to_typst.py` into your working folder or environment.

---

## Usage Guide

Run the script from your terminal:
```bash
python3 codebase_to_typst.py [OPTIONS]
```

### Options Breakdown

| Argument | Short | Default | Description |
| :--- | :--- | :--- | :--- |
| `--dir` | `-d` | `.` | Directory to scan for source files. |
| `--output` | `-o` | `codebase.typ` | Output Typst file path. |
| `--extensions` | `-e` | **All** | Comma-separated list of file extensions to include (e.g. `py,js,rs`). |
| `--embed` | | **Off** | Embed source code text directly instead of linking dynamically with `read()`. |
| `--no-tree` | | **Off** | Omit directory tree layouts at the start of each section. |
| `--interactive` | `-i` | **Off** | Interactively prompt for section names or skip directories. |
| `--include-hidden`| | **Off** | Include hidden files and folders starting with `.`. |
| `--no-gitignore` | | **Off** | Bypasses `.gitignore` parsing, scanning every source file on disk. |
| `--simulate-env` | | **Off** | Strip variable values in `.env` and render the mock file at the top of the listings. |
| `--mention-env` | | **Off** | Include `.env` in the directory tree with a `# Configure this file yourself` note. |

---

## Useful Command Combinations

### 1. The Standard Dynamic Build (Highly Recommended)
*Generates a lightweight Typst file that updates in real-time as you code:*
```bash
python3 codebase_to_typst.py -d ./my-project -o codebase.typ --mention-env --simulate-env
```
* **PDF Compilation Command:**
  ```bash
  typst compile --root . codebase.typ
  ```
  *(Note: `--root .` gives Typst permission to dynamically read source files outside of `codebase.typ`'s immediate folder).*

### 2. The Self-Contained Deliverable
*For when you need to send just the `.typ` file to your professor/group-members without sharing the codebase directories:*
```bash
python3 codebase_to_typst.py -d ./my-project -o codebase_embedded.typ --embed --simulate-env
```
* **PDF Compilation Command:**
  ```bash
  typst compile codebase_embedded.typ
  ```

### 3. Interactive Filtering
*Name your section titles manually and skip folders you don't need in the final document:*
```bash
python3 codebase_to_typst.py -d ./my-project -o codebase.typ -i
```
* **Interactive Prompt Example:**
  ```text
  Enter header for 'backend/' (Press Enter to SKIP/IGNORE this directory): Server Application Layer
  Enter header for 'frontend/' (Press Enter to SKIP/IGNORE this directory): Client Web Client
  Enter header for 'tests/' (Press Enter to SKIP/IGNORE this directory): 
  Skipping directory: tests/
  ```

### 4. Language-Specific Scan
*Include only python and javascript code, ignoring all other files:*
```bash
python3 codebase_to_typst.py -d ./my-project -o codebase.typ -e py,js
```

---

## Integrating into Your Main Report

Once you generate `codebase.typ`, you can connect it to your main project report document (e.g. `report.typ`):

```typst
// report.typ

= Software Engineering Assignment 1
By Student A and Student B

Some report introduction text...

#pagebreak()

// Include the generated codebase appendix
#include "codebase.typ"
```
