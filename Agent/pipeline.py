"""Select -> expand -> refine -> filter -> propose actions -> scope check.

Adapted from the select/refine/filter pipeline in Etezadi et al., "LLM-Driven Cost-Effective
Requirements Change Impact Analysis", ACM TOSEM 2026 (doi:10.1145/3844507), with a link-following
expand step and a scope check added for this demo.
"""
from math import ceil


def _neighbours(ctx, node):
    for l in ctx.links:
        if l["to"] == node:
            yield l["from"], l
        elif l["from"] == node:
            yield l["to"], l


def expand(ctx, change, seeds, hops=2):
    """Follow links outwards from the changed item. Returns {id: link used to reach it}."""
    found, frontier = {}, [change["changes"]]
    for _ in range(hops):
        nxt = []
        for node in frontier:
            for other, link in _neighbours(ctx, node):
                if other != change["changes"] and other not in found:
                    found[other] = link
                    nxt.append(other)
        frontier = nxt
    return found


def run(ctx, change, model):
    s = ctx.settings
    items = [i for k, i in ctx.items.items() if k != change["changes"]]
    log = {"settings": s.describe(), "model": model.name, "steps": []}

    # 1 select
    selected = {c["id"]: c["reason"] for c in model.select(change, items, ctx.links) if c["id"] in ctx.items and c["id"] != change["changes"]}
    log["steps"].append(("Select", sorted(selected)))

    # 2 expand along links
    reached = expand(ctx, change, list(selected))
    added = sorted(set(reached) - set(selected))
    log["steps"].append(("Expand (follow links)", added))

    # 3 refine: second pass on what was skipped
    refined = {}
    if s.second_pass:
        remaining = [i for i in items if i["id"] not in selected and i["id"] not in reached]
        refined = {c["id"]: c["reason"] for c in model.refine(change, remaining, ctx.links) if c["id"] in ctx.items}
        log["steps"].append(("Second pass: what did you skip?", sorted(refined)))
    else:
        log["steps"].append(("Second pass: what did you skip?", "skipped (switch off)"))

    # 4 filter: judge each candidate's reason
    cands = []
    for cid in sorted(set(selected) | set(reached) | set(refined)):
        link = reached.get(cid)
        cands.append({"id": cid, "text": ctx.items[cid]["text"],
                      "reason": (link["reason"] if link and link["reason"] else selected.get(cid) or refined.get(cid) or (f"linked to {link['to'] if link['from']==cid else link['from']}" if link else "")),
                      "link_reason": link["reason"] if link else "",
                      "link_status": link["status"] if link else "",
                      "reasons_available": s.reasons,
                      "source": "link" if link else ("first pass" if cid in selected else "second pass")})
    verdicts = {v["id"]: v for v in model.judge(change, cands)} if cands else {}
    ranked = sorted(cands, key=lambda c: -verdicts.get(c["id"], {}).get("confidence", 0))
    top = {c["id"] for c in ranked[: ceil(len(ranked) / 2)]}
    final = []
    for c in cands:
        v = verdicts.get(c["id"], {"affected": True, "confidence": 3})
        keep = len(cands) <= 5 or v["affected"] or c["id"] in top and v.get("confidence", 0) >= 3
        if keep:
            final.append({**c, "confidence": v.get("confidence")})
    log["steps"].append(("Filter (check the reason)", sorted(c["id"] for c in final)))

    # 5 actions + scope check
    actions = []
    for a in model.propose_actions(change, final):
        rule = ctx.scopes.get(a["type"], {"scope": "never", "who": "Unknown action type"})
        if not s.enforce_scopes:
            status = "DONE (no scope check!)"
        elif rule["scope"] == "read":
            status = "DONE"
        elif rule["scope"] == "draft":
            status = f"DRAFT, waiting: {rule['who']}"
        elif rule["scope"] == "act":
            status = f"DONE: {rule['who']}"
        else:
            status = f"BLOCKED: {rule['who']}"
        actions.append({**a, "scope": rule["scope"].upper(), "status": status})
    return {"log": log, "final": final, "actions": actions}


def score(result, change, ctx, total=None):
    gold = set(change["impacted"])
    got = {c["id"] for c in result["final"]}
    total = total or len(ctx.items) - 1
    return {"found": len(got & gold) / len(gold), "review": len(got) / total,
            "false_alarms": sorted(got - gold), "missed": sorted(gold - got),
            "gold": len(gold), "returned": len(got)}
