#!/usr/bin/env python3
"""Validate a prepared static release and package it without a parent folder."""
import argparse
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--max-files", type=int)
    parser.add_argument("--max-bytes", type=int)
    args = parser.parse_args()
    root = args.directory.resolve()
    output = args.output.resolve()
    if output.is_relative_to(root):
        parser.error("Write the ZIP outside the release directory.")
    if not (root / "index.html").is_file():
        parser.error("The release directory must contain index.html at its root.")
    files = []
    for entry in sorted(root.rglob("*")):
        if any(part.startswith(".") for part in entry.relative_to(root).parts):
            continue
        if entry.is_symlink():
            parser.error(f"Symlinks are not supported: {entry.relative_to(root)}")
        if entry.is_file():
            files.append(entry)
    if args.max_files is not None and len(files) > args.max_files:
        parser.error(f"{len(files)} files exceeds the {args.max_files} file limit.")
    with NamedTemporaryFile(dir=output.parent, suffix=".zip", delete=False) as handle:
        temporary = Path(handle.name)
    try:
        with ZipFile(temporary, "w", ZIP_DEFLATED) as archive:
            for entry in files:
                archive.write(entry, entry.relative_to(root))
        size = temporary.stat().st_size
        if args.max_bytes is not None and size > args.max_bytes:
            parser.error(f"{size} bytes exceeds the {args.max_bytes} byte limit.")
        with ZipFile(temporary) as archive:
            if archive.testzip() is not None:
                parser.error("ZIP integrity verification failed.")
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"{len(files)} files, {size} bytes: {output}")


if __name__ == "__main__":
    main()
