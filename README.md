# Project 25 - Test Plan Skills Creator

An AI-powered test plan generator that fetches Jira tickets, analyzes their requirements, and produces structured, comprehensive test plans — then uploads them to Confluence.

## Features

- **Jira Integration** – Fetches ticket details (epics, stories, bugs) via REST API, including child issues and linked tickets
- **Smart Domain Detection** – Auto-detects the domain (dropdown, login, form, API, upload, table, search, navigation, button, modal) from ticket content
- **Domain-Specific Test Cases** – Generates targeted test cases per domain covering functional, integration, regression, edge case, security, performance, and UI/UX
- **Confluence Upload** – Publishes formatted test plans to Confluence with tables, color-coded priorities, and structured sections
- **CLI-First** – Fully scriptable pipeline: fetch → generate → upload

## Project Structure

```
Project25_TestPlanSkillscreator/
├── SKILL.md                        # Skill definition and workflow instructions
├── check_confluence.py             # Utility to verify Confluence connectivity
├── list_atlassian_tools.py         # Lists available MCP Atlassian tools
├── ticket_details.json             # Sample: fetched Jira ticket (KAN-5)
├── test_plan.json                  # Sample: generated test plan (KAN-21 - Login)
├── test_plan_KAN5.json             # Sample: generated test plan (KAN-5 - Dropdown)
└── scripts/
    ├── fetch_jira_ticket.py        # Fetches ticket from Jira → ticket_details.json
    ├── generate_test_plan.py       # Analyzes ticket → generates test_plan.json
    └── upload_to_confluence.py     # Uploads test plan to Confluence page
```

## Workflow

```
┌──────────────┐     ┌──────────────────┐     ┌─────────────────────┐
│  Jira Ticket │ ──→ │  Fetch & Analyze │ ──→ │  Generate Test Plan │
│   (KAN-21)   │     │   ticket_details │     │     test_plan.json   │
└──────────────┘     └──────────────────┘     └──────────┬──────────┘
                                                         │
                                              ┌──────────▼──────────┐
                                              │  Upload to Confluence│
                                              │   Formatted Page     │
                                              └─────────────────────┘
```

### Step-by-Step

1. **Fetch** – `python scripts/fetch_jira_ticket.py KAN-21` → produces `ticket_details.json`
2. **Generate** – `python scripts/generate_test_plan.py ticket_details.json test_plan.json` → produces structured test plan
3. **Upload** – `python scripts/upload_to_confluence.py test_plan.json` → creates Confluence page

## Prerequisites

```bash
pip install jira atlassian-python-api
```

| Variable | Default |
|---|---|
| `JIRA_URL` | `https://testhimanshu0512.atlassian.net` |
| `JIRA_EMAIL` | (set via env) |
| `JIRA_API_TOKEN` | (set via env) |
| `CONFLUENCE_URL` | `https://testhimanshu0512.atlassian.net/wiki` |
| `CONFLUENCE_TOKEN` | (set via env) |

Override any via environment variables.

## Usage

```bash
# Step 1: Fetch Jira ticket
python scripts/fetch_jira_ticket.py KAN-21

# Step 2: Generate test plan
python scripts/generate_test_plan.py ticket_details.json test_plan.json

# Step 3: Upload to Confluence
python scripts/upload_to_confluence.py test_plan.json
```

Full URLs are accepted too:
```bash
python scripts/fetch_jira_ticket.py https://testhimanshu0512.atlassian.net/browse/KAN-21
```

## Test Plan Output Format

```json
{
  "title": "Test Plan: Feature Name",
  "ticket": { "id": "KAN-21", "summary": "...", "type": "Epic" },
  "overview": "...",
  "test_scope": {
    "in_scope": [...],
    "out_of_scope": [...]
  },
  "test_cases": [
    {
      "id": "TC-001",
      "category": "functional|integration|regression|edge|security|performance|ui",
      "title": "...",
      "description": "...",
      "preconditions": [...],
      "steps": [...],
      "expected_result": "...",
      "priority": "High|Medium|Low",
      "test_data": "..."
    }
  ],
  "test_summary": {
    "total_test_cases": 25,
    "by_category": { "functional": 8, "integration": 4, ... },
    "by_priority": { "High": 10, "Medium": 10, "Low": 5 }
  }
}
```

### Test Categories

| Category | Description |
|---|---|
| `functional` | Core feature behavior, happy path, validation |
| `integration` | Interaction with other components/services |
| `regression` | Existing functionality not broken by changes |
| `edge` | Boundary conditions, corner cases, unusual inputs |
| `security` | XSS, SQL injection, CSRF, auth, HTTPS |
| `performance` | Load times, response times, concurrency |
| `ui` | Responsive design, accessibility, keyboard nav, screen reader |

## Prompts Used

### Skill Prompt (SKILL.md)

The following system prompt governs the AI agent's behavior when generating test plans:

> **Skill Name:** `create-Test-Plan-Generator`
>
> Generates comprehensive test plans from Jira tickets and uploads them to Confluence.
>
> Use this skill whenever the user:
> - Provides a Jira ticket ID or URL and asks for a test plan
> - Mentions "test plan", "test planning", "test strategy", "QA planning", or "test coverage" in context of a Jira issue
> - Says "generate test cases for this ticket" or "write a test plan for this story"
> - Asks to "upload test results to Confluence" or "put the test plan on Confluence"
> - References any Jira epic/story/bug and wants structured testing documentation
>
> This skill handles the complete pipeline: Jira ticket analysis → structured test plan generation → Confluence page creation.

### Domain Detection Prompt Logic

The generator analyzes ticket content and classifies it into one of 11 domains:

```
dropdown  → ["dropdown", "select", "option", "list"]
login     → ["login", "authentication", "sign in", "signin", "log in", "password", "credential", "mfa", "sso"]
form      → ["form", "input", "textfield", "text field", "checkbox", "radio", "textarea"]
api       → ["api", "endpoint", "rest", "graphql", "request", "response", "status code"]
upload    → ["upload", "file", "attachment", "drag and drop"]
table     → ["table", "grid", "datatable", "row", "column", "pagination"]
navigation→ ["nav", "menu", "sidebar", "breadcrumb", "header", "footer"]
search    → ["search", "filter", "query", "autocomplete"]
button    → ["button", "click", "submit", "action"]
modal     → ["modal", "dialog", "popup", "overlay", "toast"]
performance→ ["performance", "load time", "slow", "latency", "timeout"]
```

The domain with the highest keyword match score is selected, and domain-specific test case generators produce targeted test scenarios.

### Test Case Generation Structure

Each domain has a dedicated generator function that produces test cases covering:

1. **Functional** – Happy path, validation, core interactions
2. **Integration** – Component/service dependencies
3. **Regression** – Session persistence, viewport consistency, state management
4. **Edge Cases** – Empty/null states, boundary values, rapid interactions
5. **Security** – XSS, SQL injection, CSRF, input tampering, session hardening
6. **Performance** – Load times, concurrency, large datasets
7. **UI/UX** – Responsive design, keyboard navigation, ARIA, screen readers, cross-browser

### Confluence Upload Prompt

When uploading, the content is formatted as Confluence Storage Format (XHTML) with:
- **Info panel** for ticket metadata (ID, type, priority, generation timestamp)
- **Sectioned layout**: Overview → Scope → Test Cases (tables grouped by category) → Detailed Steps → Summary
- **Color-coded priorities**: High (#DE350B red), Medium (#FF991F orange), Low (#00875A green)
- **Structured tables** per category with ID, Title, Description, and Priority columns

## Example Output

### Input: KAN-5 (Dropdown defect)
```
Ticket: KAN-5 - [DEFECT] TC-005 Dropdown Options Not Rendered Correctly
Domain detected: dropdown
Generated: 29 test cases
  - Functional: 8  |  Regression: 3  |  Edge: 5
  - Integration: 2 |  Security: 2    |  UI: 7  |  Performance: 2
```

### Input: KAN-21 (Login epic)
```
Ticket: KAN-21 - VWO Login Dashboard - Complete Authentication & UX Platform
Domain detected: login
Generated: 55 test cases
  - Functional: 19  |  Integration: 5  |  Regression: 4
  - Edge: 5         |  Security: 7     |  Performance: 4  |  UI: 11
```

## Confluence Page Structure

Generated pages include:

1. **Header** – Title with ticket ID
2. **Info Panel** – Jira ticket link, type, priority, generation date
3. **Overview** – Context and purpose
4. **Test Scope** – In-scope and out-of-scope bullet lists
5. **Test Cases Table** – Per-category tables with ID, title, description, priority
6. **Detailed Test Steps** – Per test case: preconditions, step-by-step instructions, expected results, test data
7. **Summary** – Total counts by category and priority with color coding
