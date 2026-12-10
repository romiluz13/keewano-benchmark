"""Minimal Keewano MCP client (Streamable HTTP, k-token header). Token is read from a file, never printed."""
import json, time, urllib.request, os
URL = "https://api.keewano.com/mcp"
PROJECT = os.environ["KW_PROJECT_ID"]  # your Keewano project id
TOKEN_FILE = os.environ.get("KW_TOKEN_FILE", "kw_token.txt")  # personal access token, one line, never committed
_id = [0]
def call(method, params=None, timeout=120):
    _id[0] += 1
    body = json.dumps({"jsonrpc": "2.0", "id": _id[0], "method": method, "params": params or {}}).encode()
    req = urllib.request.Request(URL, data=body, headers={
        "k-token": open(TOKEN_FILE).read().strip(), "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode()
    wall = (time.perf_counter() - t0) * 1000
    return json.loads(raw), wall
def tool(name, args, timeout=120):
    d, wall = call("tools/call", {"name": name, "arguments": args}, timeout)
    return d, wall
def sql(q, maxRows=1000):
    d, wall = tool("run_sql_query", {"projectId": PROJECT, "sqlQuery": q, "maxRows": maxRows})
    return d, wall
def lua(script, filters=None):
    a = {"projectId": PROJECT, "luaScript": script, "filters": filters or []}
    return tool("run_script_query", a)
