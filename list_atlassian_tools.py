import json, subprocess, io, sys, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

jira_env = {
    "JIRA_URL": os.environ.get("JIRA_URL", "https://testhimanshu0512.atlassian.net"),
    "JIRA_USERNAME": os.environ.get("JIRA_EMAIL", ""),
    "JIRA_API_TOKEN": os.environ.get("JIRA_API_TOKEN", "")
}
env = {**__import__('os').environ, **jira_env}

proc = subprocess.Popen(
    "uvx mcp-atlassian",
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    text=True, shell=True, env=env, encoding='utf-8'
)

# Initialize
init = {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}
proc.stdin.write(json.dumps(init) + "\n")
proc.stdin.flush()

# Skip init response
for _ in range(5):
    line = proc.stdout.readline()
    try:
        data = json.loads(line)
        if data.get("id") == 1:
            break
    except:
        continue

# Tools list
tools_req = {"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
proc.stdin.write(json.dumps(tools_req) + "\n")
proc.stdin.flush()

for _ in range(10):
    line = proc.stdout.readline()
    if not line: break
    try:
        data = json.loads(line)
        if data.get("id") == 2:
            tools = data.get("result", {}).get("tools", [])
            print(f"\nFound {len(tools)} tools:\n")
            for t in tools:
                name = t.get("name", "?")
                desc = t.get("description", "?")
                schema = t.get("inputSchema", {})
                props = schema.get("properties", {})
                print(f"  {name}")
                print(f"    {desc[:120]}")
                if props:
                    print(f"    Params: {', '.join(props.keys())}")
                print()
            break
    except:
        continue

proc.terminate()
