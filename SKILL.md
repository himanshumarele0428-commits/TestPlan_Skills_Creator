---
name: create-Test-Plan-Generator
description: |
  Generates comprehensive test plans from Jira tickets and uploads them to Confluence.
  
  Use this skill whenever the user:
  - Provides a Jira ticket ID or URL and asks for a test plan
  - Mentions "test plan", "test planning", "test strategy", "QA planning", or "test coverage" in context of a Jira issue
  - Says "generate test cases for this ticket" or "write a test plan for this story"
  - Asks to "upload test results to Confluence" or "put the test plan on Confluence"
  - References any Jira epic/story/bug and wants structured testing documentation
  
  This skill handles the complete pipeline: Jira ticket analysis → structured test plan generation → Confluence page creation.
---

# Test Plan Generator from Jira Ticket

## Overview

This skill generates comprehensive, structured test plans from Jira tickets (epics, stories, bugs) and publishes them to Confluence. It fetches the ticket details, analyzes the requirements, and produces a test plan that covers functional, regression, integration, edge case, and security testing.

## Quick Start

When the user provides a Jira ticket (ID like `KAN-21` or full URL like `https://testhimanshu0512.atlassian.net/browse/KAN-21`):

1. Extract the ticket ID from the user's input
2. Run the fetch script to get ticket details
3. Run the generation script to produce a structured test plan
4. Present the generated test plan to the user
5. Ask the user if they want to upload it to Confluence
6. If yes, run the upload script

## Step-by-Step Workflow

### Step 1: Fetch the Jira Ticket

Run the fetch script with the ticket ID:

```bash
python <skill-dir>/scripts/fetch_jira_ticket.py <TICKET_ID>
```

This produces `ticket_details.json` with the ticket's summary, description, issue type, priority, status, and labels.

### Step 2: Generate the Test Plan

Run the generation script:

```bash
python <skill-dir>/scripts/generate_test_plan.py ticket_details.json test_plan.json
```

This analyzes the ticket content and produces a structured test plan in `test_plan.json` with these sections:

```json
{
  "title": "Test Plan: [Epic/Story Name]",
  "ticket": { "id": "KAN-21", "summary": "...", "type": "Epic" },
  "overview": "Brief description of what's being tested",
  "test_scope": {
    "in_scope": ["list of in-scope areas"],
    "out_of_scope": ["list of out-of-scope areas"]
  },
  "test_cases": [
    {
      "id": "TC-001",
      "category": "functional|integration|regression|edge|security|performance|ui",
      "title": "Test case title",
      "description": "What this test validates",
      "preconditions": ["Prerequisites"],
      "steps": ["Step 1", "Step 2"],
      "expected_result": "What should happen",
      "priority": "High|Medium|Low",
      "test_data": "Any test data needed"
    }
  ],
  "test_summary": {
    "total_test_cases": 25,
    "by_category": { "functional": 8, "integration": 4 },
    "by_priority": { "High": 10, "Medium": 10, "Low": 5 }
  }
}
```

### Step 3: Present the Test Plan to the User

Display a summary of the generated test plan:
- Total test cases generated
- Breakdown by category and priority
- Key test scenarios highlighted

Ask the user: "Would you like me to upload this test plan to Confluence?"

### Step 4: Upload to Confluence

If the user confirms, run the upload script:

```bash
python <skill-dir>/scripts/upload_to_confluence.py test_plan.json
```

This creates a Confluence page in the space matching the Jira project key (e.g., KAN ticket → KAN space). The page uses the format:

**Title:** `Test Plan: {Ticket Summary} [{Ticket ID}]`

The page content is formatted in Confluence storage format with:
- Executive summary
- Scope definition
- Test cases organized by category in tables
- Summary statistics

### Step 5: Report the Result

After upload, provide the user with:
- The Confluence page URL
- Total test cases generated
- A brief summary of what was uploaded

## Configuration

The scripts use these defaults (from environment or hardcoded in Project25_TestPlanSkillscreator):

| Variable | Default |
|---|---|
| `JIRA_URL` | `https://testhimanshu0512.atlassian.net` |
| `JIRA_EMAIL` | (set via env) |
| `JIRA_API_TOKEN` | (set via env) |
| `CONFLUENCE_URL` | `https://testhimanshu0512.atlassian.net/wiki` |
| `CONFLUENCE_SPACE` | Same as Jira project key |

## Bundled Scripts

All scripts are in `<skill-dir>/scripts/`:

| Script | Purpose |
|---|---|
| `fetch_jira_ticket.py` | Fetches Jira ticket details via REST API |
| `generate_test_plan.py` | Analyzes ticket and generates structured test plan |
| `upload_to_confluence.py` | Creates a Confluence page with the test plan |
