import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from atlassian import Confluence

CONFLUENCE_URL = os.environ.get("CONFLUENCE_URL", "https://testhimanshu0512.atlassian.net/wiki")
CONFLUENCE_EMAIL = os.environ.get("CONFLUENCE_EMAIL", "")
CONFLUENCE_TOKEN = os.environ.get("CONFLUENCE_TOKEN", "")

try:
    confluence = Confluence(
        url=CONFLUENCE_URL,
        username=CONFLUENCE_EMAIL,
        password=CONFLUENCE_TOKEN,
        cloud=True
    )
    spaces = confluence.get_all_spaces(start=0, limit=10)
    print("Connected to Confluence!")
    print(f"Found {spaces.get('size', 0)} spaces:")
    for s in spaces.get('results', []):
        print(f"  - {s['name']} (key: {s['key']})")
except Exception as e:
    print(f"Error: {e}")
