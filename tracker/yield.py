from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

HERE = Path(__file__).resolve().parent

SCORE_NOTE_RE = re.compile(r"(?:rank|score)\s*[:=]\s*(\d+(?:\.\d+)?)", re.IGNORECASE)

CHANNEL_ALIASES = {
    "referral": "referral",
    "ref": "referral",
    "referred": "referral",
    "warm intro": "referral",
    "warm_intro": "referral",
    "intro": "referral",
    "linkedin dm": "linkedin dm",
    "linkedin_dm": "linkedin dm",
    "linkedin": "linkedin dm",
    "dm": "linkedin dm",
    "li dm": "linkedin dm",
    "inmail": "linkedin dm",
    "cold email": "cold email",
    "cold_email": "cold email",
    "email": "cold email",
    "cold outreach": "cold email",
    "cold_outreach": "cold email",
    "post lead": "post lead",
    "post_lead": "post lead",
    "post": "post lead",
    "job post": "post lead",
    "job_post": "post lead",
    "social": "post lead",
    "ats form": "ats form",
    "ats_form": "ats form",
    "ats": "ats form",
    "application": "ats form",
    "career page": "ats form",
    "careers": "ats form",
    "job board": "ats form",
}

INTERVIEW_OUTCOMES = {
    "interview",
    "interviewed",
    "screen",
    "phone_screen",
    "technical",
    "onsite",
    "final",
    "offer",
    "accepted",
}

REPLY_OUTCOMES = {
    "reply",
    "replied",
    "response",
    "responded",
    "callback",
    "engaged",
    "referred",
    "chat",
}

BAND_ORDER = ("80+", "60-79", "40-59", "<40")


@dataclass
class Tally:
    pending: int = 0
    resolved: int = 0
    replied: int = 0
    interviewed: int = 0

    def add_outcome(self, outcome: str) -> None:
        cleaned = outcome.strip().lower().replace("-", "_").replace(" ", "_")
        if not cleaned:
            self.pending += 1
            return
        self.resolved += 1
        if cleaned in INTERVIEW_OUTCOMES or "interview" in cleaned or "offer" in cleaned:
            self.interviewed += 1
            self.replied += 1
        elif cleaned in REPLY_OUTCOMES or "repli" in cleaned or "respon" in cleaned:
            self.replied += 1


def format_rate(count: int, total: int) -> str:
    if total < 5:
        return f"{count} of {total}"
    return f"{count} of {total} ({round(100 * count / total)}%)"


def normalize_channel(raw: str, default: str) -> str:
    cleaned = " ".join(raw.strip().lower().split())
    if not cleaned:
        return default
    if cleaned in CHANNEL_ALIASES:
        return CHANNEL_ALIASES[cleaned]
    underscored = cleaned.replace("-", " ").replace("_", " ")
    return CHANNEL_ALIASES.get(underscored, cleaned)


def extract_score_band(row: dict[str, str]) -> str | None:
    raw_score = (row.get("score") or row.get("rank_score") or "").strip()
    value: float | None = None
    if raw_score:
        try:
            value = float(raw_score)
        except ValueError:
            value = None
    if value is None:
        notes = row.get("notes") or ""
        match = SCORE_NOTE_RE.search(notes)
        if match:
            try:
                value = float(match.group(1))
            except ValueError:
                value = None
    if value is None:
        return None
    if value >= 80:
        return "80+"
    if value >= 60:
        return "60-79"
    if value >= 40:
        return "40-59"
    return "<40"


def summarize_rows(
    app_rows: Iterable[dict[str, str]],
    outreach_rows: Iterable[dict[str, str]],
) -> tuple[dict[str, Tally], dict[str, Tally]]:
    by_channel: dict[str, Tally] = {}
    by_band: dict[str, Tally] = {}

    def record(row: dict[str, str], default_channel: str) -> None:
        raw_channel = row.get("channel") or row.get("source") or ""
        channel = normalize_channel(raw_channel, default_channel)
        outcome = row.get("outcome") or ""
        if channel not in by_channel:
            by_channel[channel] = Tally()
        by_channel[channel].add_outcome(outcome)

        band = extract_score_band(row)
        if band is not None:
            if band not in by_band:
                by_band[band] = Tally()
            by_band[band].add_outcome(outcome)

    for row in app_rows:
        record(row, "ats form")
    for row in outreach_rows:
        record(row, "cold email")

    return by_channel, by_band


def render_report(
    by_channel: dict[str, Tally],
    by_band: dict[str, Tally],
) -> str:
    if not by_channel and not by_band:
        return "Channel Yield Report\nNo rows found."

    lines = ["Channel Yield Report", "", "By channel:"]
    for channel in sorted(by_channel):
        t = by_channel[channel]
        lines.append(
            f"- {channel}: replied {format_rate(t.replied, t.resolved)}, "
            f"interviewed {format_rate(t.interviewed, t.resolved)}, pending {t.pending}"
        )

    if by_band:
        lines.extend(["", "By score band:"])
        ordered_bands = [b for b in BAND_ORDER if b in by_band]
        for b in sorted(by_band):
            if b not in ordered_bands:
                ordered_bands.append(b)
        for band in ordered_bands:
            t = by_band[band]
            lines.append(
                f"- {band}: replied {format_rate(t.replied, t.resolved)}, "
                f"interviewed {format_rate(t.interviewed, t.resolved)}, pending {t.pending}"
            )

    return "\n".join(lines)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Report reply and interview yield by channel and rank score band."
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=HERE,
        help="Directory containing applications.csv and/or outreach-log.csv",
    )
    args = parser.parse_args(argv)
    base_dir: Path = args.dir

    apps_path = base_dir / "applications.csv"
    outreach_path = base_dir / "outreach-log.csv"

    if not apps_path.exists() and not outreach_path.exists():
        print(
            f"No applications.csv or outreach-log.csv found in {base_dir}. "
            "Copy the .template.csv files in tracker/ to get started.",
            file=sys.stderr,
        )
        return 2

    app_rows = _read_csv(apps_path) if apps_path.exists() else []
    outreach_rows = _read_csv(outreach_path) if outreach_path.exists() else []

    by_channel, by_band = summarize_rows(app_rows, outreach_rows)
    print(render_report(by_channel, by_band))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
