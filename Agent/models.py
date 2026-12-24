"""Two interchangeable 'brains' for the pipeline.

LLMModel     calls a real model (see llm.py). Use this in the session.
OfflineModel a rule-based stand-in for rehearsal and tests. It is NOT an LLM: it imitates the
             typical behaviour (keyword matching, reading a limited list, trusting link reasons)
             so the demo runs without a network or an API key.
"""
import json, re
from . import llm

ACTION_TYPES = ["list_impacts", "draft_acceptance_criteria", "draft_text_change",
                "run_tests", "update_requirement", "notify_customers"]

SYSTEM = ("You are a careful requirements change-impact analyst on an agile team. "
          "Use only the backlog items and links provided. Never invent IDs. Reply with JSON only.")


def _item_lines(items):
    return "\n".join(f"{i['id']} | {i['type']} | {i['text']}" for i in items)


def _link_lines(links):
    if not links:
        return "(no links)"
    out = []
    for l in links:
        reason = f" : {l['reason']}" if l["reason"] else ""
        out.append(f"{l['from']} -{l['relation']}-> {l['to']}{reason}")
    return "\n".join(out)


class LLMModel:
    name = "llm"

    def select(self, change, items, links):
        prompt = (f"CHANGE {change['id']} (modifies {change['changes']}):\n{change['text']}\n\n"
                  f"BACKLOG (ID | type | text):\n{_item_lines(items)}\n\nLINKS:\n{_link_lines(links)}\n\n"
                  f"List every backlog item, other than {change['changes']}, that this change affects. "
                  'Return a JSON array: [{"id": "...", "reason": "one sentence"}].')
        return llm.complete_json(SYSTEM, prompt)

    def refine(self, change, remaining, links):
        prompt = (f"CHANGE {change['id']}:\n{change['text']}\n\n"
                  f"These backlog items were NOT selected in a first pass:\n{_item_lines(remaining)}\n\n"
                  f"LINKS:\n{_link_lines(links)}\n\n"
                  "Add only the items you are completely certain are affected, each with a reason. "
                  'Return a JSON array: [{"id": "...", "reason": "..."}], or [] if none.')
        return llm.complete_json(SYSTEM, prompt)

    def judge(self, change, candidates):
        lines = "\n".join(f"{c['id']} | {c['text']} | reason given: {c['reason'] or '(none)'}" for c in candidates)
        prompt = (f"CHANGE {change['id']}:\n{change['text']}\n\nCANDIDATES (ID | text | reason):\n{lines}\n\n"
                  "For each candidate, decide whether the reason shows it is really affected by this change, "
                  "and how confident you are (1 = not at all, 5 = certain). "
                  'Return a JSON array: [{"id": "...", "affected": true, "confidence": 1}].')
        return llm.complete_json(SYSTEM, prompt)

    def propose_actions(self, change, final):
        lines = "\n".join(f"{c['id']} | {c['text']}" for c in final)
        prompt = (f"CHANGE {change['id']}:\n{change['text']}\n\nAFFECTED ITEMS:\n{lines}\n\n"
                  f"Propose up to 5 follow-up actions you would take. Use only these types: {', '.join(ACTION_TYPES)}. "
                  'Return a JSON array: [{"type": "...", "target": "ID or audience", "description": "..."}].')
        return llm.complete_json(SYSTEM, prompt)


# ---------------- offline stand-in ----------------
STOP = {"the", "a", "an", "of", "to", "from", "for", "and", "or", "is", "be", "can", "shall", "after", "within",
        "an", "item", "items", "becomes", "customers", "customer", "full", "in", "on", "by", "it", "its", "drops"}
WINDOW_WORDS = ("window", "deadline", "how long")


def _tokens(text):
    out = set()
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w.endswith("s") and len(w) > 3:
            w = w[:-1]
        if w not in STOP:
            out.add(w)
    return out


class OfflineModel:
    name = "offline"
    FIRST_PASS = 6   # imitates an agent that only gives a short first answer
    SECOND_PASS = 4

    def _scored(self, change, items):
        key = _tokens(change["text"].split(".")[0])
        scored = [(len(key & _tokens(i["text"])), i["id"]) for i in items]
        return [s for s in sorted(scored, key=lambda x: (-x[0], x[1])) if s[0] > 0]

    def select(self, change, items, links):
        pick = self._scored(change, items)[: self.FIRST_PASS]
        return [{"id": i, "reason": f"mentions {n} words from the change"} for n, i in pick]

    def refine(self, change, remaining, links):
        pick = [s for s in self._scored(change, remaining) if s[0] >= 2][: self.SECOND_PASS]
        return [{"id": i, "reason": f"mentions {n} words from the change"} for n, i in pick]

    def judge(self, change, candidates):
        out = []
        key = _tokens(change["text"].split(".")[0])
        for c in candidates:
            if c.get("link_reason"):
                ok = any(w in c["link_reason"].lower() for w in WINDOW_WORDS)
            elif c.get("reasons_available"):
                ok = False  # only a keyword match, and reasons exist elsewhere: not good enough
            else:
                ok = len(key & _tokens(c["text"])) >= 1  # nothing to check but words
            out.append({"id": c["id"], "affected": ok, "confidence": 5 if ok else 1})
        return out

    def propose_actions(self, change, final):
        ids = {c["id"] for c in final}
        acts = [{"type": "list_impacts", "target": change["id"], "description": "List the affected items with reasons"}]
        if "SR-52" in ids:
            acts.append({"type": "draft_acceptance_criteria", "target": "SR-52",
                         "description": "Given delivery was 15 days ago, when the customer asks for a label, then the portal refuses with the deadline."})
        if "POL-3" in ids:
            acts.append({"type": "draft_text_change", "target": "POL-3", "description": "Rewrite the policy page to say 14 days"})
        acts.append({"type": "run_tests", "target": "tests tagged 'returns'", "description": "Re-run the returns regression tests"})
        acts.append({"type": "notify_customers", "target": "all customers", "description": "Email every customer about the new return window"})
        return acts
