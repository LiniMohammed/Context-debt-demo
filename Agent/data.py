"""Load the backlog and apply the switches that create (or remove) context debt."""
import csv, json
from dataclasses import dataclass, field
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


@dataclass
class Settings:
    reasons: bool = True              # Solution 1: links carry a reason
    second_pass: bool = True          # Solution 2: ask "what did you skip?"
    nontech: bool = True              # Solution 3: non-technical work is in the backlog
    include_unconfirmed: bool = False # Solution 4 off when True: agents read unchecked AI drafts
    enforce_scopes: bool = True       # Solution 5: actions are checked against scopes

    @classmethod
    def profile(cls, name):
        if name == "bare":
            return cls(reasons=False, second_pass=False, nontech=False, include_unconfirmed=True, enforce_scopes=False)
        if name == "confirmed":
            return cls()
        raise ValueError(f"unknown profile: {name}")

    def describe(self):
        on = lambda b: "on" if b else "OFF"
        return (f"1 reasons on links: {on(self.reasons)} | 2 second pass: {on(self.second_pass)} | "
                f"3 non-technical items: {on(self.nontech)} | 4 confirmed links only: {on(not self.include_unconfirmed)} | "
                f"5 scopes: {on(self.enforce_scopes)}")


@dataclass
class Context:
    items: dict                       # id -> {id, type, technical, text}
    links: list                       # [{from, to, relation, reason, status, author}]
    settings: Settings
    scopes: dict = field(default_factory=dict)


def load(settings: Settings, data_dir: Path = DATA) -> Context:
    items = {r["id"]: r for r in csv.DictReader(open(data_dir / "backlog.csv", encoding="utf-8"))}
    links = list(csv.DictReader(open(data_dir / "links.csv", encoding="utf-8")))
    if not settings.nontech:
        items = {k: v for k, v in items.items() if v["technical"] == "yes"}
    links = [l for l in links if l["from"] in items and l["to"] in items]
    if not settings.include_unconfirmed:
        links = [l for l in links if l["status"] == "confirmed"]
    if not settings.reasons:
        links = [{**l, "reason": ""} for l in links]
    scopes = json.load(open(data_dir / "scopes.json", encoding="utf-8"))
    return Context(items, links, settings, scopes)


def load_change(change_id: str, data_dir: Path = DATA) -> dict:
    for c in json.load(open(data_dir / "changes.json", encoding="utf-8")):
        if c["id"] == change_id:
            return c
    raise KeyError(change_id)
