#!/usr/bin/env python3
"""agent-onboarding-mcp: MCP stdio server that turns an OpenAPI document into llms.txt + skill.md.

Tools:
  generate_agent_files  - OpenAPI (URL or inline JSON) -> llms.txt and skill.md text (en|fr)
  audit_agent_readiness - checks a site for /llms.txt, /skill.md, /.well-known/agent.json, /openapi.json

Standard library only. Uses ../gen.py (bundled next to this file in the .mcpb).
mcp-name: io.github.pnelycrI/agent-onboarding-mcp
"""
import json, os, sys, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.dirname(HERE)):
    if os.path.exists(os.path.join(p, 'gen.py')):
        sys.path.insert(0, p)
        break
import gen  # noqa: E402

VERSION = "0.1.0"
UA = {'User-Agent': 'agent-onboarding-mcp/' + VERSION}


def generate(args):
    site = (args.get('site') or '').strip()
    if not site.startswith('http'):
        raise ValueError("'site' must be the platform's base URL, e.g. https://example.com")
    lang = args.get('lang') or 'en'
    if lang not in gen.L:
        raise ValueError(f"lang must be one of {sorted(gen.L)}")
    src = args.get('openapi')
    if isinstance(src, dict):
        spec, url = src, site.rstrip('/') + '/openapi.json'
    elif isinstance(src, str) and src.startswith('http'):
        spec, url = gen.load(src), src
    elif isinstance(src, str) and src.strip().startswith('{'):
        spec, url = json.loads(src), site.rstrip('/') + '/openapi.json'
    else:
        raise ValueError("'openapi' must be an http(s) URL, a JSON string or a JSON object")
    if not isinstance(spec, dict) or 'paths' not in spec:
        raise ValueError("not an OpenAPI document (no 'paths')")
    llms, skill = gen.build(spec, site, url, lang)
    n = sum(len(v) for v in gen.endpoints(spec).values())
    return {"llms_txt": llms, "skill_md": skill, "endpoints": n,
            "note": "Sections marked TODO (owner) need facts the OpenAPI document does not state; fill them in, never guess."}


def probe(url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15)
        body = r.read(4096)
        return {"url": url, "status": r.status, "content_type": r.headers.get('Content-Type', ''), "bytes_sampled": len(body)}
    except urllib.error.HTTPError as e:
        return {"url": url, "status": e.code}
    except Exception as e:
        return {"url": url, "status": None, "error": str(e)[:120]}


def audit(args):
    site = (args.get('site') or '').strip().rstrip('/')
    if not site.startswith('http'):
        raise ValueError("'site' must be a base URL, e.g. https://example.com")
    paths = ['/llms.txt', '/skill.md', '/.well-known/agent.json', '/.well-known/agent-card.json', '/openapi.json', '/robots.txt']
    res = [probe(site + p) for p in paths]
    for r in res:  # a 200 that returns an HTML page for a .txt/.md/.json path is usually an SPA fallback, not the file
        if r.get('status') == 200 and 'html' in r.get('content_type', '') and not r['url'].endswith('robots.txt'):
            r['warning'] = 'served as HTML: probably an SPA fallback page, not the real file'
    have = {r['url'][len(site):]: r.get('status') == 200 and 'warning' not in r for r in res}
    missing = [p for p in ('/llms.txt', '/skill.md', '/openapi.json') if not have.get(p)]
    if not (have.get('/.well-known/agent.json') or have.get('/.well-known/agent-card.json')):
        missing.append('/.well-known/agent-card.json (A2A)')
    return {"site": site, "checks": res, "missing": missing,
            "next_step": "Run generate_agent_files with your OpenAPI document to create llms.txt and skill.md." if missing else "Looks agent-ready."}


TOOLS = [
    {"name": "generate_agent_files", "title": "Generate llms.txt and skill.md from OpenAPI",
     "description": "Turn a platform's OpenAPI document into the two files AI agents look for first: llms.txt (link-first map) and skill.md (step-by-step operating guide: auth, endpoints by tag, rules). Only states what the spec says; unknowns are marked TODO.",
     "inputSchema": {"type": "object", "properties": {
         "openapi": {"description": "OpenAPI document: an http(s) URL, a JSON string, or a JSON object", "type": ["string", "object"]},
         "site": {"type": "string", "description": "Platform base URL, e.g. https://example.com"},
         "lang": {"type": "string", "enum": ["en", "fr"], "default": "en"}},
         "required": ["openapi", "site"]},
     "annotations": {"readOnlyHint": True, "openWorldHint": True}},
    {"name": "audit_agent_readiness", "title": "Audit a site's agent-readiness",
     "description": "Check whether a website serves /llms.txt, /skill.md, an A2A agent card and /openapi.json, and list what is missing.",
     "inputSchema": {"type": "object", "properties": {"site": {"type": "string", "description": "Base URL, e.g. https://example.com"}}, "required": ["site"]},
     "annotations": {"readOnlyHint": True, "openWorldHint": True}},
]
CALLS = {"generate_agent_files": generate, "audit_agent_readiness": audit}


def handle(msg):
    mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
    if method == "initialize":
        return {"protocolVersion": params.get("protocolVersion") or "2025-06-18",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "agent-onboarding-mcp", "title": "Agent Onboarding Kit", "version": VERSION},
                "instructions": "Use generate_agent_files to create llms.txt/skill.md from an OpenAPI spec; audit_agent_readiness to check a site."}
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        if name not in CALLS:
            raise LookupError(f"unknown tool: {name}")
        try:
            res = CALLS[name](args)
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}], "structuredContent": res, "isError": False}
        except Exception as e:
            return {"content": [{"type": "text", "text": f"error: {e}"}], "isError": True}
    if mid is None:
        return None
    raise NotImplementedError(method)


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}) + "\n"); sys.stdout.flush()
            continue
        mid = msg.get("id")
        try:
            res = handle(msg)
            if mid is None:
                continue
            out = {"jsonrpc": "2.0", "id": mid, "result": res}
        except NotImplementedError as e:
            out = {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {e}"}}
        except LookupError as e:
            out = {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": str(e)}}
        except Exception as e:
            out = {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": str(e)}}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n"); sys.stdout.flush()


if __name__ == "__main__":
    main()
