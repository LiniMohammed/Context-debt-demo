# Context Debt demo: a change-impact agent on a backlog

A small, runnable agent that answers the hardest backlog question: **"If we change this, what breaks?"**

It shows the five traps from the talk *Context Debt: Five Traps When AI Agents Join Your Agile Team*, and the five solutions, by running the **same agent on the same change** with the context switched on or off.

```
SAME AGENT, SAME CHANGE.   Found: 50% -> 100%   |   False alarms: 6 -> 0
The difference is the context, not the model.
```

All data is an invented online-store backlog. No real organization's requirements are included.

## Quick start (no API key needed)

Needs Python 3.9 or later. No packages to install.

```bash
python run.py --compare          # bare backlog vs confirmed context, back to back
python run.py --profile bare     # all five traps
python run.py --profile confirmed --save   # all five solutions, plus a markdown report in runs/
python tests/test_demo.py        # checks the demo still tells the right story
```

By default it uses the **offline stand-in**: a simple rule-based imitation of typical agent behaviour, for rehearsal and tests. **It is not an LLM.** For the real thing, add `--model llm` (below).

## The five switches

| Trap | Switch that creates it | Solution (on by default in `confirmed`) |
|---|---|---|
| 1 · Confident and wrong | `--no-reasons` | Every link carries a one-sentence reason; the filter checks the reason, not the words |
| 2 · Lost in the backlog | `--no-second-pass` | A second pass asks: "what did you skip?" |
| 3 · Invisible work | `--no-nontech` | Policy, customer messages, procedures, training and finance are backlog items with links |
| 4 · Context nobody checked | `--include-unconfirmed` | The agent reads only confirmed links; AI drafts are ignored |
| 5 · Deciding what people own | `--no-scopes` | Every proposed action is checked against `data/scopes.json`: read, draft, act or never |

`--profile bare` turns all five traps on. Combine `--profile confirmed` with one switch to show a single trap, for example:

```bash
python run.py --profile confirmed --no-reasons
```

## Using a real model

Set a provider and key, then add `--model llm`.

| Provider | Environment variables |
|---|---|
| OpenAI | `CDD_PROVIDER=openai`, `OPENAI_API_KEY`, optional `CDD_MODEL` (default `gpt-4o`, the model in the research) |
| Azure OpenAI | `CDD_PROVIDER=azure`, `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT`, optional `AZURE_OPENAI_API_VERSION` |
| Anthropic | `CDD_PROVIDER=anthropic`, `ANTHROPIC_API_KEY`, optional `CDD_MODEL` |

```bash
export CDD_PROVIDER=openai OPENAI_API_KEY=...
python run.py --compare --model llm --save
```

Each run makes four model calls (select, second pass, filter, propose actions). Real models vary from run to run: run it several times before you present, and keep a recording as backup.

## How it works

```
change ─► 1 SELECT        model reads the whole backlog and picks affected items, with reasons
        ─► 2 EXPAND        follow links out from the changed item (2 hops)
        ─► 3 SECOND PASS   "here is what you skipped; add only what you are certain of"
        ─► 4 FILTER        judge each candidate's reason; keep if affected, or ranked in the top half
        ─► 5 ACTIONS       model proposes follow-ups; each is checked against scopes.json
```

Steps 1, 3 and 4 adapt the select / refine / filter pipeline in Etezadi, Abualhaija, Arora and Briand, *LLM-Driven Cost-Effective Requirements Change Impact Analysis*, ACM TOSEM 2026, doi:10.1145/3844507. Their code: doi:10.6084/m9.figshare.30468719. The link-following expand step and the scope check are additions for this demo.

The run is scored against the known answer in `data/changes.json`:
- **Found:** share of truly affected items returned.
- **Reviewed:** share of the backlog a person must look at.

These are the same two measures as the paper.

## Data files

| File | Columns |
|---|---|
| `data/backlog.csv` | `id, type, technical (yes/no), text` |
| `data/links.csv` | `from, to, relation, reason, status (confirmed/draft), author (person/ai)` |
| `data/changes.json` | change `id`, the item it `changes`, `text`, and the `impacted` IDs (the answer key) |
| `data/scopes.json` | action type → `scope` (read / draft / act / never) and who decides |

## Adapting it to your own backlog

1. Export items and links from your tool (Jira, Azure DevOps, Jama, Polarion…) into the two CSV files. Most tools can export links. Add the `reason` column by hand for one area to start.
2. Add 10–20 past changes to `changes.json` with the items they really affected. That is your test set.
3. Run `--profile bare` and `--profile confirmed` with `--model llm` and compare **Found** and **Reviewed**.
4. Keep the agent read-only. Connect it to live tools only through approved, read-only access, and only with your organization's approval for the model and the data.

## Licence

MIT, see `LICENSE`. The backlog is invented for teaching.
