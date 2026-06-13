#!/usr/bin/env python3
import os
import sys
import argparse
import subprocess
from pathlib import Path

# Mapping of file extensions to Typst syntax highlighting language identifiers
LANG_MAPPING = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "jsx",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".rs": "rust",
    ".go": "go",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".hpp": "cpp",
    ".java": "java",
    ".kt": "kotlin",
    ".swift": "swift",
    ".rb": "ruby",
    ".php": "php",
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "bash",
    ".html": "html",
    ".css": "css",
    ".scss": "scss",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".md": "markdown",
    ".typ": "typst",
    ".sql": "sql",
    ".dockerfile": "dockerfile",
    "Dockerfile": "dockerfile",
}

def is_binary(path: Path) -> bool:
    """Check if a file is binary by reading its first 1024 bytes."""
    try:
        with open(path, "rb") as f:
            chunk = f.read(1024)
            if b"\x00" in chunk:
                return True
            text_chars = bytearray({7, 8, 9, 10, 12, 13, 27} | set(range(0x20, 0x100)) - {0x7f})
            non_text = sum(1 for byte in chunk if byte not in text_chars)
            if len(chunk) > 0 and non_text / len(chunk) > 0.30:
                return True
    except Exception:
        return True
    return False

def get_git_files(repo_path: Path) -> list[Path]:
    """Get all non-ignored, tracked and untracked files using git ls-files."""
    try:
        result = subprocess.run(
            ["git", "ls-files", "-c", "-o", "--exclude-standard"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            check=True
        )
        files = []
        for line in result.stdout.splitlines():
            if line.strip():
                files.append(repo_path / line.strip())
        return files
    except subprocess.CalledProcessError:
        return []

def get_all_files_fallback(dir_path: Path, include_hidden: bool = False) -> list[Path]:
    """Fallback if git is not available: walk directory."""
    files = []
    ignore_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", "target", "build", "dist"}
    for root, dirs, filenames in os.walk(dir_path):
        if not include_hidden:
            dirs[:] = [d for d in dirs if d not in ignore_dirs and not d.startswith(".")]
            for f in filenames:
                if f.startswith("."):
                    continue
                files.append(Path(root) / f)
        else:
            dirs[:] = [d for d in dirs if d not in ignore_dirs]
            for f in filenames:
                files.append(Path(root) / f)
    return files

def build_tree_str(files: list[Path], root_path: Path, mention_env: bool = False) -> str:
    """Build an indented list string suitable for the dtree package."""
    tree = {}
    for file in files:
        try:
            rel = file.relative_to(root_path)
            parts = rel.parts
            curr = tree
            for part in parts:
                if part not in curr:
                    curr[part] = {}
                curr = curr[part]
        except Exception:
            continue

    def dict_to_bullets(d, indent=1):
        lines = []
        sorted_keys = sorted(d.keys(), key=lambda k: (len(d[k]) != 0, k.lower()))
        for key in sorted_keys:
            is_dir = len(d[key]) > 0
            name = f"{key}/" if is_dir else key
            if name == ".env" and mention_env:
                name = ".env # Configure this file yourself"
            # dtree expects indentation without '-' bullet prefix
            lines.append("  " * indent + name)
            if is_dir:
                lines.extend(dict_to_bullets(d[key], indent + 1))
        return lines

    bullets = [f"{root_path.name}/"]
    bullets.extend(dict_to_bullets(tree, indent=1))
    return "\n".join(bullets)

def simulate_env_content(path: Path) -> str:
    """Read a .env file and strip all variable values, leaving only keys and comments."""
    lines = []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line_strip = line.strip()
                if line_strip.startswith("#") or not line_strip:
                    lines.append(line)
                elif "=" in line:
                    key, _ = line.split("=", 1)
                    lines.append(f"{key}=\n")
                else:
                    lines.append(line)
    except Exception as e:
        return f"# Error simulating .env: {e}"
    
    content_str = "".join(lines)
    escaped = content_str.replace("\\", "\\\\").replace('"', '\\"').replace('$', '\\$')
    return escaped

def main():
    parser = argparse.ArgumentParser(description="Scan codebase and generate a Typst file containing source code.")
    parser.add_argument("--dir", "-d", default=".", help="Directory to scan (default: current directory)")
    parser.add_argument("--output", "-o", default="codebase.typ", help="Output Typst file path (default: codebase.typ)")
    parser.add_argument("--extensions", "-e", help="Comma-separated file extensions to include (e.g. py,js,rs).")
    parser.add_argument("--embed", action="store_true", help="Embed source code directly inside the typst file.")
    parser.add_argument("--no-tree", action="store_true", help="Do not include the file tree for each section.")
    parser.add_argument("--interactive", "-i", action="store_true", help="Prompt the user for each directory header interactively (default: auto header using folder names).")
    parser.add_argument("--include-hidden", action="store_true", help="Include hidden files and directories starting with '.' (default: False).")
    parser.add_argument("--no-gitignore", action="store_true", help="Do not respect .gitignore rules and scan all files in the directory (default: False).")
    parser.add_argument("--simulate-env", action="store_true", help="Include simulated .env file with values stripped at the top of the listings.")
    parser.add_argument("--mention-env", action="store_true", help="Mention .env in the directory tree list with a configuration note.")

    args = parser.parse_args()

    root_path = Path(args.dir).resolve()
    output_path = Path(args.output).resolve()

    if not root_path.exists():
        print(f"Error: Directory '{root_path}' does not exist.", file=sys.stderr)
        sys.exit(1)

    print(f"Scanning directory: {root_path}")
    
    # Get initial list of files
    if args.no_gitignore:
        print("Not using gitignore rules. Scanning filesystem directly...")
        raw_files = get_all_files_fallback(root_path, include_hidden=args.include_hidden)
    else:
        raw_files = get_git_files(root_path)
        if not raw_files:
            print("Not a git repository or git fails. Scanning filesystem directly...")
            raw_files = get_all_files_fallback(root_path, include_hidden=args.include_hidden)

    # Ensure .env is included if requested, even if ignored by git
    if args.simulate_env or args.mention_env:
        env_path = root_path / ".env"
        if env_path.exists() and env_path.is_file():
            if env_path not in raw_files:
                raw_files.append(env_path)

    # 1. Filter out files in "doc" directories or binary files
    filtered_files = []
    allowed_exts = {f".{ext.strip().lower().lstrip('.')}" for ext in args.extensions.split(",")} if args.extensions else None

    for f in raw_files:
        if f.is_dir() or f == output_path:
            continue
        
        # Calculate relative path to check for "doc" components
        try:
            rel = f.relative_to(root_path)
        except ValueError:
            continue

        # Ignore hidden files/directories unless explicitly requested
        if not args.include_hidden:
            is_special_env = (f.name == ".env" and (args.simulate_env or args.mention_env))
            if any(part.startswith(".") for part in rel.parts) and not is_special_env:
                continue

        # Ignore "doc" directory at any level
        if "doc" in rel.parts:
            continue

        ext = f.suffix.lower()
        if allowed_exts:
            if ext not in allowed_exts and f.name != ".env":
                continue
        else:
            if ext not in LANG_MAPPING and f.name != "Dockerfile" and f.name != ".env":
                continue

        if is_binary(f):
            continue

        filtered_files.append(f)

    if not filtered_files:
        print("No matching source files found.")
        sys.exit(0)

    # Group files by top-level directory or "Root Files"
    groups = {}
    for f in filtered_files:
        rel = f.relative_to(root_path)
        if len(rel.parts) > 1:
            group_key = rel.parts[0]
        else:
            group_key = "."  # Root files
        
        if group_key not in groups:
            groups[group_key] = []
        groups[group_key].append(f)

    # Determine headers for each group
    group_headers = {}
    sorted_group_keys = sorted(groups.keys(), key=lambda k: (k != ".", k.lower()))

    for g_key in sorted_group_keys:
        if g_key == ".":
            # Handle root files
            display_name = "Root Files"
        else:
            display_name = g_key

        if not args.interactive:
            group_headers[g_key] = display_name
        else:
            # Prompt the user for the header
            try:
                user_input = input(f"Enter header for '{display_name}/' (Press Enter to SKIP/IGNORE this directory): ").strip()
                if user_input:
                    group_headers[g_key] = user_input
                else:
                    print(f"Skipping directory: {display_name}/")
            except KeyboardInterrupt:
                print("\nCancelled by user.")
                sys.exit(1)

    # Setup Typst document content
    typst_content = []
    typst_content.append("""// Generated by codebase_to_typst.py
#set page(
  paper: "a4",
  margin: (x: 1.5cm, y: 2cm),
  header: align(right)[
    #text(8pt, fill: luma(120))[Codebase Documentation]
  ],
  footer: [
    #align(center)[#text(8pt, fill: luma(120))[#context counter(page).display()]]
  ]
)
#set text(font: "Liberation Sans", size: 10pt)
#set par(justify: true)

// Stylized file block definition
#let show-file(path, content, lang) = {
  block(
    width: 100%,
    stroke: 0.5pt + luma(180),
    inset: 10pt,
    radius: 4pt,
    fill: luma(250),
    breakable: true,
    [
      #place(top + right, dx: 4pt, dy: -4pt)[
        #box(fill: luma(230), inset: (x: 5pt, y: 3pt), radius: 2pt)[
          #text(size: 7pt, weight: "bold", fill: luma(80), upper(lang))
        ]
      ]
      #text(weight: "bold", font: "Liberation Mono", size: 0.9em, fill: rgb("#1d3557"), path)
      #v(6pt)
      #line(length: 100%, stroke: 0.5pt + luma(220))
      #v(4pt)
      #set text(font: "Liberation Mono", size: 8.5pt)
      #raw(content, lang: lang, block: true)
    ]
  )
}

// Stylized directory tree block definition
#let show-directory-tree(content) = {
  block(
    width: 100%,
    stroke: 0.5pt + luma(180),
    inset: 10pt,
    radius: 4pt,
    fill: luma(250),
    [
      #text(weight: "bold", font: "Liberation Sans", size: 0.9em, fill: rgb("#1d3557"))[Directory Structure]
      #v(6pt)
      #line(length: 100%, stroke: 0.5pt + luma(220))
      #v(6pt)
      #content
    ]
  )
}

#import "@preview/dtree:0.1.1": *
""")

    # Process and write the selected groups to the Typst file
    first_group = True
    for g_key in sorted_group_keys:
        if g_key not in group_headers:
            continue
        
        header_text = group_headers[g_key]
        group_files = groups[g_key]
        group_files.sort(key=lambda p: str(p.relative_to(root_path)).lower())

        if not first_group:
            typst_content.append("#pagebreak()\n")
        first_group = False

        typst_content.append(f"= {header_text}\n")

        if not args.no_tree:
            # We want the tree paths relative to the project root to keep the folder name at the top of the tree
            tree_str = build_tree_str(group_files, root_path, mention_env=args.mention_env)
            typst_content.append("#show-directory-tree(dtree(```\n" + tree_str.strip() + "\n```))\n")
            typst_content.append("#v(1cm)\n")

        typst_content.append("== Source Code\n")
        
        # Handle .env simulation rendering
        env_file_obj = None
        if g_key == ".":
            if args.simulate_env:
                for idx, f in enumerate(group_files):
                    if f.name == ".env":
                        env_file_obj = group_files.pop(idx)
                        break
            else:
                group_files = [f for f in group_files if f.name != ".env"]

        if env_file_obj:
            sim_content = simulate_env_content(env_file_obj)
            typst_content.append(f'#show-file(".env", "{sim_content}", "env")\n#v(1cm)\n')

        for f in group_files:
            rel_path = f.relative_to(root_path)
            lang = LANG_MAPPING.get(f.suffix.lower(), "text")
            if f.name == "Dockerfile":
                lang = "dockerfile"

            if args.embed:
                try:
                    content_str = f.read_text(encoding="utf-8", errors="replace")
                    escaped_content = content_str.replace("\\", "\\\\").replace('"', '\\"').replace('$', '\\$')
                    typst_content.append(f'#show-file("{rel_path}", "{escaped_content}", "{lang}")\n#v(1cm)\n')
                except Exception as e:
                    print(f"  Error reading {rel_path}: {e}", file=sys.stderr)
            else:
                try:
                    rel_to_output = os.path.relpath(f, output_path.parent)
                    typst_content.append(f'#show-file("{rel_path}", read("{rel_to_output}"), "{lang}")\n#v(1cm)\n')
                except Exception as e:
                    print(f"  Error calculating path for {rel_path}: {e}", file=sys.stderr)

    output_path.write_text("".join(typst_content), encoding="utf-8")
    print(f"\nSuccessfully generated {output_path}")

if __name__ == "__main__":
    main()
