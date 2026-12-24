"""Minimal LLM client (standard library only). Provider is chosen with CDD_PROVIDER.

  openai     OPENAI_API_KEY, optional CDD_MODEL (default gpt-4o)
  azure      AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_DEPLOYMENT, optional AZURE_OPENAI_API_VERSION
  anthropic  ANTHROPIC_API_KEY, optional CDD_MODEL
"""
import json, os, re, urllib.request

TIMEOUT = 120


def _post(url, headers, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"content-type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read())


def complete(system: str, user: str) -> str:
    provider = os.environ.get("CDD_PROVIDER", "openai").lower()
    if provider == "openai":
        body = {"model": os.environ.get("CDD_MODEL", "gpt-4o"), "temperature": 0,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        out = _post("https://api.openai.com/v1/chat/completions",
                    {"authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}, body)
        return out["choices"][0]["message"]["content"]
    if provider == "azure":
        ep = os.environ["AZURE_OPENAI_ENDPOINT"].rstrip("/")
        dep = os.environ["AZURE_OPENAI_DEPLOYMENT"]
        ver = os.environ.get("AZURE_OPENAI_API_VERSION", "2024-06-01")
        body = {"temperature": 0, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        out = _post(f"{ep}/openai/deployments/{dep}/chat/completions?api-version={ver}",
                    {"api-key": os.environ["AZURE_OPENAI_API_KEY"]}, body)
        return out["choices"][0]["message"]["content"]
    if provider == "anthropic":
        body = {"model": os.environ.get("CDD_MODEL", "claude-sonnet-5-5"), "max_tokens": 2000, "temperature": 0,
                "system": system, "messages": [{"role": "user", "content": user}]}
        out = _post("https://api.anthropic.com/v1/messages",
                    {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"}, body)
        return "".join(b.get("text", "") for b in out["content"])
    raise ValueError(f"unknown CDD_PROVIDER: {provider}")


def complete_json(system: str, user: str):
    """Ask for JSON and parse the first JSON array or object in the reply."""
    text = complete(system, user)
    m = re.search(r"(\[.*\]|\{.*\})", text, re.S)
    if not m:
        raise ValueError(f"model did not return JSON:\n{text}")
    return json.loads(m.group(1))
