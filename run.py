#!/usr/bin/env python3
"""Run the change-impact agent on the demo backlog.

  python run.py --profile bare                 # all five traps
  python run.py --profile confirmed            # all five solutions
  python run.py --compare                      # both, side by side (the live demo)
  python run.py --profile confirmed --no-second-pass   # switch one solution off
  add --model llm to use a real model (see README for keys)
"""
import argparse, datetime, sys
from pathlib import Path
from agent import data, pipeline
from agent.models import LLMModel, OfflineModel

W = 100


def show(title, res, sc, ctx, change):
    print("=" * W)
    print(f"{title}   [{res['log']['model']} model]")
    print(res["log"]["settings"])
    print("-" * W)
    for name, ids in res["log"]["steps"]:
        print(f"  {name:<34} {ids if isinstance(ids, str) else ', '.join(ids) or '(none)'}")
    print("-" * W)
    print(f"  {'ITEM':<8}{'TYPE':<18}{'WHY (reason the agent used)':<62}{'OK?':>6}")
    gold = set(change["impacted"])
    for c in sorted(res["final"], key=lambda c: c["id"]):
        mark = "yes" if c["id"] in gold else "FALSE"
        flag = " [unchecked AI link]" if c.get("link_status") == "draft" else ""
        print(f"  {c['id']:<8}{ctx.items[c['id']]['type']:<18}{(c['reason'] + flag)[:60]:<62}{mark:>6}")
    print("-" * W)
    print(f"  Found {sc['found']:.0%} of the {sc['gold']} truly affected items   |   "
          f"Reviewed {sc['returned']} items ({sc['review']:.0%} of the backlog)")
    print(f"  False alarms: {', '.join(sc['false_alarms']) or 'none'}")
    print(f"  Missed:       {', '.join(sc['missed']) or 'none'}")
    print("-" * W)
    print("  PROPOSED ACTIONS")
    for a in res["actions"]:
        print(f"  {a['scope']:<7}{a['type']:<27}{a['target'][:22]:<24}{a['status']}")
    print()


def report_md(title, res, sc, change):
    lines = [f"## {title}", "", f"`{res['log']['settings']}`", "", "| Step | Items |", "|---|---|"]
    lines += [f"| {n} | {ids if isinstance(ids, str) else ', '.join(ids) or '(none)'} |" for n, ids in res["log"]["steps"]]
    lines += ["", "| Item | Reason | Truly affected? |", "|---|---|---|"]
    lines += [f"| {c['id']} | {c['reason']} | {'yes' if c['id'] in change['impacted'] else 'no (false alarm)'} |" for c in res["final"]]
    lines += ["", f"Found {sc['found']:.0%} · reviewed {sc['review']:.0%} of the backlog · false alarms: {', '.join(sc['false_alarms']) or 'none'} · missed: {', '.join(sc['missed']) or 'none'}", "",
              "| Scope | Action | Target | Result |", "|---|---|---|---|"]
    lines += [f"| {a['scope']} | {a['type']} | {a['target']} | {a['status']} |" for a in res["actions"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--change", default="CR-7")
    p.add_argument("--profile", choices=["bare", "confirmed"], default="confirmed")
    p.add_argument("--compare", action="store_true", help="run bare and confirmed back to back")
    p.add_argument("--model", choices=["offline", "llm"], default="offline")
    for flag, help_ in [("no-reasons", "trap 1: strip reasons from links"),
                        ("no-second-pass", "trap 2: skip the 'what did you skip?' pass"),
                        ("no-nontech", "trap 3: remove non-technical items"),
                        ("include-unconfirmed", "trap 4: let the agent read unchecked AI links"),
                        ("no-scopes", "trap 5: let the agent act without scope checks")]:
        p.add_argument(f"--{flag}", action="store_true", help=help_)
    p.add_argument("--save", action="store_true", help="also write a markdown report to runs/")
    a = p.parse_args(argv)

    model = LLMModel() if a.model == "llm" else OfflineModel()
    change = data.load_change(a.change)
    runs = [("BARE BACKLOG (all five traps)", data.Settings.profile("bare")),
            ("CONFIRMED CONTEXT (all five solutions)", data.Settings.profile("confirmed"))] if a.compare else \
           [(f"PROFILE: {a.profile}", data.Settings.profile(a.profile))]
    if not a.compare:
        s = runs[0][1]
        s.reasons &= not a.no_reasons
        s.second_pass &= not a.no_second_pass
        s.nontech &= not a.no_nontech
        s.include_unconfirmed |= a.include_unconfirmed
        s.enforce_scopes &= not a.no_scopes
    print(f"\nCHANGE {change['id']}: {change['text']}\n")
    md = []
    results = []
    for title, settings in runs:
        ctx = data.load(settings)
        res = pipeline.run(ctx, change, model)
        sc = pipeline.score(res, change, ctx, total=len(data.load(data.Settings()).items) - 1)
        show(title, res, sc, ctx, change)
        md.append(report_md(title, res, sc, change))
        results.append((title, sc))
    if a.compare:
        (t1, s1), (t2, s2) = results
        print("=" * W)
        print(f"  SAME AGENT, SAME CHANGE.   Found: {s1['found']:.0%} -> {s2['found']:.0%}   |   "
              f"False alarms: {len(s1['false_alarms'])} -> {len(s2['false_alarms'])}")
        print("  The difference is the context, not the model.")
        print("=" * W)
    if a.save:
        out = Path("runs"); out.mkdir(exist_ok=True)
        f = out / f"{datetime.datetime.now():%Y%m%d-%H%M%S}_{change['id']}.md"
        f.write_text(f"# {change['id']}\n\n{change['text']}\n\n" + "\n".join(md), encoding="utf-8")
        print(f"Report saved to {f}")


if __name__ == "__main__":
    sys.exit(main())
