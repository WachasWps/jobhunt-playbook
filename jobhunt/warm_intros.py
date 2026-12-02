from __future__ import annotations

import argparse
import csv
import difflib
from pathlib import Path
import re
import sys

_LEGAL_SUFFIXES = {
    "inc",
    "incorporated",
    "llc",
    "ltd",
    "limited",
    "corp",
    "corporation",
    "co",
    "company",
    "plc",
    "gmbh",
    "ag",
    "sa",
    "bv",
    "pvt",
    "private",
    "lp",
    "llp",
}


def normalize_company(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", name.lower())
    tokens = [tok for tok in cleaned.split() if tok not in _LEGAL_SUFFIXES]
    return " ".join(tokens)


def companies_match(a: str, b: str) -> bool:
    na = normalize_company(a)
    nb = normalize_company(b)
    if not na or not nb:
        return False
    if na == nb:
        return True
    if len(na.split()) == 1 and len(nb.split()) == 1:
        return False
    return difflib.SequenceMatcher(None, na, nb).ratio() >= 0.88


def read_connections(path: Path) -> list[dict[str, str]]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    header_idx: int | None = None
    for idx, line in enumerate(lines):
        if "First Name" in line and "Company" in line:
            header_idx = idx
            break
    if header_idx is None:
        return []
    reader = csv.DictReader(lines[header_idx:])
    return [dict(row) for row in reader]


def read_target_companies(root: Path) -> list[tuple[str, str]]:
    rel_paths = [
        Path("tracker/applications.csv"),
        Path("tracker/outreach-log.csv"),
        Path("jobhunt/data/jobs_ranked.csv"),
    ]
    targets: list[tuple[str, str]] = []
    for rel in rel_paths:
        csv_path = root / rel
        if not csv_path.is_file():
            continue
        with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                company = (row.get("company") or row.get("Company") or "").strip()
                role = (
                    row.get("role")
                    or row.get("title")
                    or row.get("person_role")
                    or ""
                ).strip()
                if company:
                    targets.append((company, role))
    return targets


def find_warm_intros(
    connections: list[dict[str, str]],
    targets: list[tuple[str, str]],
) -> list[dict[str, str]]:
    matches: list[dict[str, str]] = []
    seen: set[tuple[str, str, str, str]] = set()
    for target_company, role in targets:
        for conn in connections:
            conn_company = (conn.get("Company") or "").strip()
            if not conn_company or not companies_match(target_company, conn_company):
                continue
            first = (conn.get("First Name") or "").strip()
            last = (conn.get("Last Name") or "").strip()
            name = " ".join(part for part in (first, last) if part)
            position = (conn.get("Position") or "").strip()
            key = (target_company, name, position, role)
            if key in seen:
                continue
            seen.add(key)
            matches.append(
                {
                    "company": target_company,
                    "name": name,
                    "position": position,
                    "role": role,
                }
            )
    return matches


def format_matches(matches: list[dict[str, str]]) -> str:
    if not matches:
        return "No warm intros found."
    return "\n".join(
        f"{m['company']} | {m['name']} | {m['position']} | {m['role']}"
        for m in matches
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Find warm intros in LinkedIn Connections.csv for target companies."
    )
    parser.add_argument(
        "--connections",
        default="Connections.csv",
        help="Path to LinkedIn Connections.csv export",
    )
    parser.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parent.parent),
        help="Repository root containing tracker and jobhunt data",
    )
    args = parser.parse_args(argv)

    connections_path = Path(args.connections)
    if not connections_path.is_file():
        print(
            f"Error: connections file not found: {connections_path}",
            file=sys.stderr,
        )
        return 2

    connections = read_connections(connections_path)
    targets = read_target_companies(Path(args.root))
    matches = find_warm_intros(connections, targets)
    print(format_matches(matches))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
