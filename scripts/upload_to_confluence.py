"""
upload_to_confluence.py - Uploads a generated test plan to Confluence as a new page.

Usage: python upload_to_confluence.py test_plan.json

Creates a well-formatted Confluence page in the appropriate space.
"""
import json, sys, io, os, re
from atlassian import Confluence

if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

CONFLUENCE_URL = os.environ.get("CONFLUENCE_URL", "https://testhimanshu0512.atlassian.net/wiki")
CONFLUENCE_EMAIL = os.environ.get("CONFLUENCE_EMAIL", "")
CONFLUENCE_TOKEN = os.environ.get("CONFLUENCE_TOKEN", "")


def load_test_plan(filepath: str) -> dict:
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def build_confluence_storage(plan: dict) -> str:
    """Build Confluence Storage Format (XHTML) content."""
    ticket = plan.get("ticket", {})
    summary = plan.get("test_summary", {})

    # Category ordering for display
    category_order = ["functional", "integration", "regression", "edge", "security", "performance", "ui"]
    category_labels = {
        "functional": "Functional",
        "integration": "Integration",
        "regression": "Regression",
        "edge": "Edge Case",
        "security": "Security",
        "performance": "Performance",
        "ui": "UI/UX & Accessibility",
    }

    # Priority colors
    priority_color = {"High": "#DE350B", "Medium": "#FF991F", "Low": "#00875A"}

    # Group test cases by category
    test_cases = plan.get("test_cases", [])
    by_category = {}
    for tc in test_cases:
        cat = tc.get("category", "other")
        by_category.setdefault(cat, []).append(tc)

    # Build HTML
    html_parts = []

    # Header
    html_parts.append(f'<h1>Test Plan: {_escape(ticket.get("summary", ""))} [{ticket.get("id", "")}]</h1>')

    # Ticket Info
    html_parts.append('<ac:structured-macro ac:name="info" ac:schema-version="1">')
    html_parts.append('<ac:rich-text-body>')
    html_parts.append(f'<p><strong>Jira Ticket:</strong> <a href="{ticket.get("url", "#")}">{ticket.get("id", "")}</a></p>')
    html_parts.append(f'<p><strong>Type:</strong> {ticket.get("type", "")}</p>')
    html_parts.append(f'<p><strong>Priority:</strong> {ticket.get("priority", "")}</p>')
    html_parts.append(f'<p><strong>Generated:</strong> {plan.get("generated_at", "")}</p>')
    html_parts.append('</ac:rich-text-body>')
    html_parts.append('</ac:structured-macro>')

    # Overview
    html_parts.append(f'<h2>1. Overview</h2>')
    html_parts.append(f'<p>{_escape(plan.get("overview", ""))}</p>')

    # Scope
    html_parts.append(f'<h2>2. Test Scope</h2>')
    html_parts.append(f'<h3>In Scope</h3>')
    html_parts.append('<ul>')
    for item in plan.get("test_scope", {}).get("in_scope", []):
        html_parts.append(f'<li>{_escape(item)}</li>')
    html_parts.append('</ul>')

    html_parts.append(f'<h3>Out of Scope</h3>')
    html_parts.append('<ul>')
    for item in plan.get("test_scope", {}).get("out_of_scope", []):
        html_parts.append(f'<li>{_escape(item)}</li>')
    html_parts.append('</ul>')

    # Test Cases by Category
    html_parts.append(f'<h2>3. Test Cases</h2>')

    for cat in category_order:
        if cat not in by_category:
            continue

        cat_label = category_labels.get(cat, cat.title())
        count = summary.get("by_category", {}).get(cat, len(by_category[cat]))
        html_parts.append(f'<h3>3.{category_order.index(cat)+1} {cat_label} Tests ({count})</h3>')

        # Table
        html_parts.append('<table>')
        html_parts.append('<thead><tr>')
        html_parts.append('<th>ID</th><th>Title</th><th>Description</th><th>Priority</th>')
        html_parts.append('</tr></thead>')
        html_parts.append('<tbody>')

        for tc in by_category[cat]:
            tc_id = tc.get("id", "")
            title = _escape(tc.get("title", ""))
            desc = _escape(tc.get("description", ""))
            pri = tc.get("priority", "Medium")
            color = priority_color.get(pri, "#172B4D")

            html_parts.append('<tr>')
            html_parts.append(f'<td><code>{tc_id}</code></td>')
            html_parts.append(f'<td>{title}</td>')
            html_parts.append(f'<td>{desc}</td>')
            html_parts.append(f'<td><span style="color:{color};font-weight:bold;">{pri}</span></td>')
            html_parts.append('</tr>')

        html_parts.append('</tbody></table>')

    # Detailed test cases
    html_parts.append(f'<h2>4. Detailed Test Steps</h2>')

    for cat in category_order:
        if cat not in by_category:
            continue

        cat_label = category_labels.get(cat, cat.title())
        html_parts.append(f'<h3>{cat_label} Tests</h3>')

        for tc in by_category[cat]:
            tc_id = tc.get("id", "")
            title = _escape(tc.get("title", ""))
            desc = _escape(tc.get("description", ""))
            pri = tc.get("priority", "Medium")

            html_parts.append(f'<h4>{tc_id}: {title} <span style="color:{priority_color.get(pri, "#172B4D")};">[{pri}]</span></h4>')
            html_parts.append(f'<p><strong>Description:</strong> {desc}</p>')

            # Preconditions
            preconds = tc.get("preconditions", [])
            if preconds:
                html_parts.append('<p><strong>Preconditions:</strong></p><ul>')
                for p in preconds:
                    html_parts.append(f'<li>{_escape(p)}</li>')
                html_parts.append('</ul>')

            # Steps
            steps = tc.get("steps", [])
            if steps:
                html_parts.append('<p><strong>Steps:</strong></p><ol>')
                for s in steps:
                    html_parts.append(f'<li>{_escape(s)}</li>')
                html_parts.append('</ol>')

            # Expected result
            expected = tc.get("expected_result", "")
            if expected:
                html_parts.append(f'<p><strong>Expected Result:</strong> {_escape(expected)}</p>')

            # Test data
            td = tc.get("test_data", "")
            if td and td != "N/A":
                html_parts.append(f'<p><strong>Test Data:</strong> <code>{_escape(td)}</code></p>')

            html_parts.append('<hr>')

    # Summary
    html_parts.append(f'<h2>5. Test Summary</h2>')
    html_parts.append(f'<p><strong>Total Test Cases:</strong> {summary.get("total_test_cases", 0)}</p>')

    # Summary tables
    html_parts.append('<h3>By Category</h3>')
    html_parts.append('<table><thead><tr><th>Category</th><th>Count</th></tr></thead><tbody>')
    for cat in category_order:
        count = summary.get("by_category", {}).get(cat, 0)
        if count > 0:
            html_parts.append(f'<tr><td>{category_labels.get(cat, cat)}</td><td>{count}</td></tr>')
    html_parts.append('</tbody></table>')

    html_parts.append('<h3>By Priority</h3>')
    html_parts.append('<table><thead><tr><th>Priority</th><th>Count</th></tr></thead><tbody>')
    for pri in ["High", "Medium", "Low"]:
        count = summary.get("by_priority", {}).get(pri, 0)
        if count > 0:
            html_parts.append(f'<tr><td><span style="color:{priority_color.get(pri)};font-weight:bold;">{pri}</span></td><td>{count}</td></tr>')
    html_parts.append('</tbody></table>')

    return "\n".join(html_parts)


def _escape(text: str) -> str:
    """Escape HTML entities."""
    if not text:
        return ""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def upload_to_confluence(plan: dict, space_key: str = None):
    """Create a Confluence page with the test plan."""
    ticket_id = plan.get("ticket", {}).get("id", "")
    ticket_summary = plan.get("ticket", {}).get("summary", "")

    # Determine space from ticket project (e.g., KAN-21 → KAN space)
    if space_key is None:
        space_key = ticket_id.split("-")[0] if "-" in ticket_id else "KAN"

    page_title = f"Test Plan: {ticket_summary} [{ticket_id}]"

    # Build Confluence storage content
    content = build_confluence_storage(plan)

    try:
        confluence = Confluence(
            url=CONFLUENCE_URL,
            username=CONFLUENCE_EMAIL,
            password=CONFLUENCE_TOKEN,
            cloud=True,
        )

        # Check if page already exists
        existing = confluence.get_page_by_title(space_key, page_title)
        if existing:
            print(f"Page already exists: {existing['id']}")
            confluence.update_page(
                page_id=existing["id"],
                title=page_title,
                body=content,
                representation="storage",
                minor_edit=False,
            )
            page_url = f"{CONFLUENCE_URL}/spaces/{space_key}/pages/{existing['id']}"
            print(f"Updated existing page: {page_url}")
        else:
            page = confluence.create_page(
                space=space_key,
                title=page_title,
                body=content,
                representation="storage",
            )
            page_url = f"{CONFLUENCE_URL}/spaces/{space_key}/pages/{page['id']}"
            print(f"Created new page: {page_url}")

        return page_url

    except Exception as e:
        print(f"Error uploading to Confluence: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python upload_to_confluence.py test_plan.json [space_key]")
        sys.exit(1)

    plan_file = sys.argv[1]
    space_key = sys.argv[2] if len(sys.argv) > 2 else None

    plan = load_test_plan(plan_file)
    url = upload_to_confluence(plan, space_key)

    if url:
        print(f"\nConfluence Page: {url}")
    else:
        print("\nFailed to upload to Confluence.")
        sys.exit(1)
