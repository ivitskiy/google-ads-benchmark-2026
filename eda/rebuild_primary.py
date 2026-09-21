#!/usr/bin/env python3
"""Run the existing primary ETL into a new scratch directory, preserving data/.

Requires the owner's private warehouse and their build environment (duckdb).
Only the two path assignments are changed in memory; SQL is unchanged.
This does not rebuild industry_meta_benchmark.csv or guarantee byte identity.
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def redirected_tree(source, database, output):
    tree = ast.parse(source)
    replacements = {"DB": str(database), "OUT": str(output / "data")}
    found = set()
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in replacements:
                if name in found:
                    raise ValueError(f"Duplicate ETL path assignment: {name}")
                node.value = ast.Constant(replacements[name])
                found.add(name)
    if found != set(replacements):
        raise ValueError("ETL path assignments changed; refusing to run")
    return ast.fix_missing_locations(tree)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path, help="existing private corpus.duckdb snapshot")
    parser.add_argument("--output", required=True, type=Path, help="new or empty scratch directory outside this repository")
    args = parser.parse_args()
    database, output = args.db.expanduser().resolve(), args.output.expanduser().resolve()
    if output == ROOT or ROOT in output.parents or output in ROOT.parents:
        parser.error("--output must be a scratch directory outside this repository")
    if not database.is_file():
        parser.error("--db must be an existing warehouse file")
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error("--output must be new or empty")
    source_path = ROOT / "etl/dataset_build.py"
    tree = redirected_tree(source_path.read_text(encoding="utf-8"), database, output)
    try:
        import duckdb
    except ImportError:
        parser.error("duckdb is required; use the owner's recorded ETL environment (original version is not pinned)")
    print(f"Python/ETL runtime: duckdb {duckdb.__version__}; output: {output}")
    (output / "data").mkdir(parents=True)
    (output / "meta").mkdir()
    scope = {"__name__": "__main__", "__file__": str(source_path)}
    try:
        exec(compile(tree, str(source_path), "exec"), scope)
    finally:
        if "con" in scope:
            scope["con"].close()


if __name__ == "__main__":
    main()
