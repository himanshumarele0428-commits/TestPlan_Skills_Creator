"""
fetch_jira_ticket.py - Fetches Jira ticket details and saves to JSON.

Usage: python fetch_jira_ticket.py <TICKET_ID>
Output: ticket_details.json
"""
import json, sys, io, os
from jira import JIRA

# Encode output properly on Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

JIRA_URL = os.environ.get("JIRA_URL", "https://testhimanshu0512.atlassian.net")
JIRA_EMAIL = os.environ.get("JIRA_EMAIL", "")
JIRA_TOKEN = os.environ.get("JIRA_API_TOKEN", "")


def fetch_ticket(ticket_id: str, output_file: str = "ticket_details.json"):
    client = JIRA(server=JIRA_URL, basic_auth=(JIRA_EMAIL, JIRA_TOKEN))
    issue = client.issue(ticket_id)

    # Extract fields
    ticket = {
        "id": issue.key,
        "summary": issue.fields.summary,
        "description": issue.fields.description or "",
        "issue_type": issue.fields.issuetype.name,
        "priority": issue.fields.priority.name if issue.fields.priority else "None",
        "status": issue.fields.status.name,
        "labels": issue.fields.labels or [],
        "project": issue.fields.project.key,
        "created": issue.fields.created,
        "updated": issue.fields.updated,
        "url": f"{JIRA_URL}/browse/{issue.key}",
        # Extract acceptance criteria from description (common patterns)
        "acceptance_criteria": _extract_acceptance_criteria(issue.fields.description or ""),
    }

    # Fetch child issues if this is an Epic
    if ticket["issue_type"].lower() == "epic":
        try:
            children = client.search_issues(
                f'"Epic Link" = {ticket_id}',
                fields="summary,issuetype,priority,status",
                maxResults=50,
            )
            ticket["children"] = [
                {
                    "id": c.key,
                    "summary": c.fields.summary,
                    "type": c.fields.issuetype.name,
                    "priority": c.fields.priority.name if c.fields.priority else "None",
                    "status": c.fields.status.name,
                }
                for c in children
            ]
        except Exception:
            ticket["children"] = []

    # Fetch linked issues
    try:
        links = []
        for link in issue.fields.issuelinks:
            if hasattr(link, "outwardIssue"):
                linked = link.outwardIssue
                links.append({"id": linked.key, "summary": linked.fields.summary, "type": link.type.name})
            elif hasattr(link, "inwardIssue"):
                linked = link.inwardIssue
                links.append({"id": linked.key, "summary": linked.fields.summary, "type": link.type.name})
        ticket["linked_issues"] = links
    except Exception:
        ticket["linked_issues"] = []

    # Save
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(ticket, f, indent=2, ensure_ascii=False)

    print(f"Ticket {ticket_id} fetched and saved to {output_file}")
    print(f"  Type: {ticket['issue_type']}")
    print(f"  Summary: {ticket['summary']}")
    print(f"  Priority: {ticket['priority']}")
    print(f"  Status: {ticket['status']}")
    if ticket.get("children"):
        print(f"  Children: {len(ticket['children'])} issues")
    if ticket.get("linked_issues"):
        print(f"  Links: {len(ticket['linked_issues'])} linked issues")

    return ticket


def _extract_acceptance_criteria(description: str) -> list[str]:
    """Extract acceptance criteria from Jira description (common patterns)."""
    import re
    ac_list = []

    # Pattern 1: "**Acceptance Criteria:**" or "h3. Acceptance Criteria" or "AC:"
    patterns = [
        r"\*Acceptance\s*Criteria[:\*]*\s*\n(.*?)(?=\n\s*\n|\Z)",
        r"h\d\.\s*Acceptance\s*Criteria\s*\n(.*?)(?=\n\s*\n|\Z)",
        r"Acceptance\s*Criteria[:\s]*\n(.*?)(?=\n\s*\n|\Z)",
    ]

    for pattern in patterns:
        match = re.search(pattern, description, re.IGNORECASE | re.DOTALL)
        if match:
            text = match.group(1).strip()
            # Split by bullets or numbered items
            items = re.split(r"\n\s*[\*\-\#]\s*", text)
            ac_list = [item.strip() for item in items if item.strip()]
            break

    return ac_list


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python fetch_jira_ticket.py <TICKET_ID>")
        sys.exit(1)

    ticket_id = sys.argv[1].strip()
    # Handle full URL input
    if "atlassian.net/browse/" in ticket_id:
        ticket_id = ticket_id.split("atlassian.net/browse/")[-1].strip("/")

    fetch_ticket(ticket_id)
