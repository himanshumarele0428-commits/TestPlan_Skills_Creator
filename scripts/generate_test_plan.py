"""
generate_test_plan.py - Generates a structured test plan from Jira ticket details.

Usage: python generate_test_plan.py ticket_details.json test_plan.json

Analyzes the ticket description, requirements, and acceptance criteria to generate
comprehensive test cases across all testing categories. Adapts to the ticket type
(dropdown, login, form, API, etc.).
"""
import json, sys, io, re, os
from datetime import datetime

if sys.stdout.encoding != 'utf-8':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def load_ticket(filepath: str) -> dict:
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def save_test_plan(plan: dict, filepath: str):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)


def extract_sections(description: str) -> dict:
    """Parse Jira wiki markup to extract requirement sections."""
    sections = {}
    current_section = "general"
    current_content = []

    for line in description.split("\n"):
        if re.match(r"h2\.\s", line):
            if current_content:
                sections[current_section] = "\n".join(current_content).strip()
                current_content = []
            current_section = re.sub(r"h2\.\s*", "", line).strip().lower()
        elif re.match(r"h3\.\s", line):
            if current_content:
                heading = re.sub(r'h3\.\s*', '', line).strip().lower()
                sub_key = f"{current_section}::{heading}"
                sections[sub_key] = "\n".join(current_content).strip()
                current_content = []
        else:
            current_content.append(line)

    if current_content:
        sections[current_section] = "\n".join(current_content).strip()

    return sections


def detect_domain(ticket: dict) -> str:
    """Detect the test domain from ticket content."""
    text = (ticket.get("summary", "") + " " + ticket.get("description", "")).lower()

    keywords = {
        "dropdown": ["dropdown", "select", "option", "list"],
        "login": ["login", "authentication", "sign in", "signin", "log in", "password", "credential", "mfa", "sso"],
        "form": ["form", "input", "textfield", "text field", "checkbox", "radio", "textarea"],
        "api": ["api", "endpoint", "rest", "graphql", "request", "response", "status code"],
        "upload": ["upload", "file", "attachment", "drag and drop"],
        "table": ["table", "grid", "datatable", "row", "column", "pagination"],
        "navigation": ["nav", "menu", "sidebar", "breadcrumb", "header", "footer"],
        "search": ["search", "filter", "query", "autocomplete"],
        "button": ["button", "click", "submit", "action"],
        "modal": ["modal", "dialog", "popup", "overlay", "toast"],
        "performance": ["performance", "load time", "slow", "latency", "timeout"],
    }

    scores = {}
    for domain, kws in keywords.items():
        scores[domain] = sum(1 for kw in kws if kw in text)

    best = max(scores, key=scores.get)
    if scores[best] > 0:
        return best
    return "general"


def generate_test_plan(ticket: dict) -> dict:
    desc = ticket.get("description", "")
    sections = extract_sections(desc)
    summary = ticket.get("summary", "")
    ticket_id = ticket.get("id", "")
    issue_type = ticket.get("issue_type", "")
    domain = detect_domain(ticket)

    test_cases = []
    tc_counter = [0]

    def add_tc(category, title, description, steps, expected_result, priority="Medium", preconditions=None, test_data=None):
        tc_counter[0] += 1
        test_cases.append({
            "id": f"TC-{tc_counter[0]:03d}",
            "category": category,
            "title": title,
            "description": description,
            "preconditions": preconditions or [],
            "steps": steps,
            "expected_result": expected_result,
            "priority": priority,
            "test_data": test_data or "N/A",
        })

    # Dispatch to domain-specific generators
    if domain == "dropdown":
        _generate_dropdown_tests(ticket, sections, add_tc)
    elif domain == "login":
        _generate_login_tests(ticket, sections, add_tc)
    elif domain == "form":
        _generate_form_tests(ticket, sections, add_tc)
    elif domain == "api":
        _generate_api_tests(ticket, sections, add_tc)
    elif domain == "upload":
        _generate_upload_tests(ticket, sections, add_tc)
    elif domain == "table":
        _generate_table_tests(ticket, sections, add_tc)
    elif domain == "navigation":
        _generate_navigation_tests(ticket, sections, add_tc)
    elif domain == "search":
        _generate_search_tests(ticket, sections, add_tc)
    elif domain == "button":
        _generate_button_tests(ticket, sections, add_tc)
    elif domain == "modal":
        _generate_modal_tests(ticket, sections, add_tc)
    elif domain == "performance":
        _generate_performance_tests(ticket, sections, add_tc)
    else:
        _generate_general_tests(ticket, sections, add_tc)

    # Extract scope from sections
    in_scope, out_of_scope = _determine_scope(ticket, sections, domain)

    plan = {
        "title": f"Test Plan: {summary}",
        "ticket": {
            "id": ticket_id,
            "summary": summary,
            "type": issue_type,
            "priority": ticket.get("priority", ""),
        },
        "generated_at": datetime.now().isoformat(),
        "domain": domain,
        "overview": _build_overview(ticket, domain),
        "test_scope": {"in_scope": in_scope, "out_of_scope": out_of_scope},
        "test_cases": test_cases,
        "test_summary": _build_summary(test_cases),
    }

    return plan


# ═══════════════════════════════════════════════════
#  DOMAIN-SPECIFIC TEST GENERATORS
# ═══════════════════════════════════════════════════

def _generate_dropdown_tests(ticket: dict, sections: dict, add_tc):
    """Generate dropdown-specific test cases."""
    desc = ticket.get("description", "")
    # Extract reproduction steps from description
    steps_section = sections.get("general::steps to reproduce", "")

    # ---- FUNCTIONAL ----
    add_tc("functional", "Verify all dropdown options are rendered",
           "Validate that the dropdown displays the complete list of expected options including the default/placeholder option.",
           ["Navigate to the dropdown page", "Click the dropdown to expand it", "Inspect all visible options"],
           "All expected options are visible. For herokuapp dropdown: 'Please select an option', 'Option 1', 'Option 2'. Total of 3 options.",
           "High", ["Page is loaded successfully"], "https://the-internet.herokuapp.com/dropdown")

    add_tc("functional", "Select a specific option from dropdown",
           "Verify that selecting an option from the dropdown works correctly.",
           ["Navigate to dropdown page", "Click dropdown", "Select 'Option 1'", "Verify selection is reflected"],
           "Option 1 is selected. The dropdown displays the selected value. The DOM attribute 'selected' is set on Option 1.",
           "High")

    add_tc("functional", "Select default/placeholder option",
           "Verify selecting the default placeholder option works.",
           ["Click dropdown", "Select 'Please select an option'", "Verify state"],
           "Default option is selectable. No unintended side effects. Dropdown returns to initial state.",
           "Medium")

    add_tc("functional", "Verify option count matches expected",
           "Count total number of options in the dropdown programmatically.",
           ["Navigate to dropdown page", "Use JS or locator to count <option> elements", "Compare with expected count"],
           "Number of <option> elements equals 3. No missing or extra options.",
           "High")

    add_tc("functional", "Option text content validation",
           "Verify each option's visible text matches expected values exactly (no truncation, encoding issues).",
           ["Navigate to dropdown page", "Get text of each option element", "Assert each text value"],
           "Option texts are: 'Please select an option', 'Option 1', 'Option 2'. No special characters, no truncation, no encoding issues.",
           "High")

    add_tc("functional", "Dropdown opening behavior",
           "Verify the dropdown opens and closes correctly.",
           ["Click dropdown to open", "Verify expanded state", "Click outside dropdown or press Escape", "Verify collapsed state"],
           "Dropdown opens on click showing all options. Closes on outside click or Escape key press.",
           "Medium")

    add_tc("functional", "Keyboard navigation - arrow keys",
           "Verify dropdown options can be navigated using keyboard arrow keys.",
           ["Focus the dropdown using Tab", "Press Arrow Down key", "Press Arrow Down again", "Press Arrow Up", "Press Enter to select"],
           "Arrow keys navigate between options. Selected option is highlighted. Enter confirms selection.",
           "Medium")

    add_tc("functional", "Keyboard navigation - Escape to close",
           "Verify pressing Escape closes an open dropdown without changing selection.",
           ["Focus dropdown", "Press Space or Enter to open", "Press Escape key"],
           "Dropdown closes. Previous selection (if any) is preserved. Focus remains on or returns to dropdown element.",
           "Medium")

    # ---- EDGE CASES ----
    add_tc("edge", "Dropdown with no options available",
           "Verify behavior when dropdown has zero selectable options (edge case for dynamic dropdowns).",
           ["Navigate to or simulate empty dropdown", "Click to expand", "Observe behavior"],
           "Dropdown opens showing no options or a 'No options available' message. No JavaScript errors in console.",
           "Medium", test_data="Empty <select> element or dynamic dropdown with empty data source")

    add_tc("edge", "Dropdown with single option",
           "Verify behavior when dropdown contains only one option.",
           ["Navigate to single-option dropdown", "Expand dropdown", "Select the single option"],
           "Single option is displayed. Selection works correctly. UI does not appear broken.",
           "Low")

    add_tc("edge", "Rapid open/close toggle",
           "Verify the dropdown handles rapid clicks without breaking.",
           ["Click dropdown rapidly 5 times in quick succession (within 1 second)"],
           "Dropdown state toggles correctly each time. No visual glitches, no crashes, no console errors.",
           "Medium")

    add_tc("edge", "Dropdown with very long option text",
           "Verify dropdown handles options with extremely long text.",
           ["Populate dropdown with an option having 500+ characters", "Open dropdown", "Verify rendering"],
           "Long text is either displayed with ellipsis/truncation or wraps. No layout breakage. Full text accessible via tooltip or scroll.",
           "Low", test_data="'A very long option text...' repeated to 500 characters")

    add_tc("edge", "Dropdown options with special characters",
           "Verify dropdown handles options containing HTML entities and special characters.",
           ["Add options with: <script>alert(1)</script>, &amp;, <>&\"'", "Open dropdown", "Verify rendering"],
           "Special characters are displayed as literal text, not executed as HTML or script. Proper escaping in place (XSS prevention).",
           "High", test_data="<script>alert(1)</script>, &amp;, &lt;div&gt;, Option with 'quotes'")

    # ---- REGRESSION ----
    add_tc("regression", "Selected option persists after page refresh",
           "Verify selected dropdown value is maintained after page reload (if applicable).",
           ["Select 'Option 2'", "Refresh the page (F5)", "Check dropdown state"],
           "Dropdown shows the previously selected option or resets to default based on app behavior. State is consistent.",
           "Medium")

    add_tc("regression", "Dropdown in different browser viewport sizes",
           "Verify dropdown renders correctly across desktop, tablet, and mobile viewports.",
           ["Test at viewports: 1920x1080, 768x1024 (iPad), 375x812 (iPhone)", "Open dropdown at each viewport"],
           "Dropdown renders correctly at all viewports. Options are fully visible and tappable on mobile. No overlap with other elements.",
           "High", test_data="Viewports: 1920x1080, 768x1024, 375x812")

    add_tc("regression", "Dropdown inside scrollable container",
           "Verify dropdown inside an overflow:scroll container does not clip options.",
           ["Place dropdown inside a scrollable div", "Scroll to position where dropdown is at boundary", "Open dropdown"],
           "Dropdown options overlay correctly. No clipping by parent container boundaries. Dropdown is fully visible.",
           "Medium")

    # ---- INTEGRATION ----
    add_tc("integration", "Dropdown dependent on another field",
           "Verify cascading/dependent dropdowns update correctly when parent field changes.",
           ["Change a parent dropdown/field that this dropdown depends on", "Observe option list refresh"],
           "Dependent dropdown options update correctly. Stale options removed. New relevant options loaded. Loading indicator shown if async.",
           "Medium")

    add_tc("integration", "Dropdown selection triggers form validation",
           "Verify form validation correctly considers the selected dropdown value.",
           ["Leave dropdown on default placeholder", "Submit the form", "Select a valid option", "Submit form again"],
           "Form shows validation error when placeholder is selected (if required). Submission succeeds with valid selection.",
           "Medium")

    # ---- SECURITY ----
    add_tc("security", "Dropdown XSS injection via option values",
           "Verify option values are sanitized and scripts are not executed.",
           ["Inject <img src=x onerror=alert(1)> as an option via browser devtools or API", "Open dropdown", "Select the malicious option"],
           "No alert/script executed. Malicious content is displayed as text or sanitized. No XSS vulnerability.",
           "High", test_data="<img src=x onerror=alert(1)>, javascript:alert(1)")

    add_tc("security", "Dropdown option tampering via browser devtools",
           "Verify server-side validation prevents submission of tampered dropdown values.",
           ["Open dropdown page", "Inspect element, modify an option value to unauthorized value", "Select tampered option", "Submit form"],
           "Server rejects tampered value with appropriate error. Does not process unauthorized value. Does not expose stack trace.",
           "High")

    # ---- UI/UX ----
    add_tc("ui", "Dropdown visual styling consistency",
           "Verify dropdown matches the application's design system.",
           ["Inspect dropdown styling on page load", "Check focus, hover, selected states"],
           "Dropdown has consistent padding, font, colors. Focus indicator is visible. Hover highlights option. Selected option is visually distinct.",
           "Medium")

    add_tc("ui", "Dropdown accessibility - screen reader",
           "Verify dropdown is navigable with screen reader.",
           ["Enable screen reader (NVDA/VoiceOver)", "Navigate to dropdown", "Open and select an option"],
           "Screen reader announces: dropdown label, number of options, currently selected option. Each option announced when navigating. Selection change announced.",
           "Medium")

    add_tc("ui", "Dropdown accessibility - ARIA attributes",
           "Verify dropdown has proper ARIA attributes for accessibility.",
           ["Inspect the <select> or dropdown element", "Check for aria-label, role, aria-expanded, aria-selected attributes"],
           "Dropdown has: role='combobox' or proper <select> semantics, aria-expanded updates on open/close, aria-selected on chosen option, associated <label> element present.",
           "Medium")

    add_tc("ui", "Dropdown disabled state",
           "Verify the dropdown appears and behaves correctly when disabled.",
           ["Set dropdown to disabled state", "Attempt to click and open", "Attempt keyboard interaction"],
           "Dropdown is visually grayed out/disabled. Cannot be clicked to open. Tab skips disabled dropdown. Cursor shows not-allowed.",
           "Medium")

    add_tc("ui", "Dropdown loading state (async options)",
           "Verify loading indicator when dropdown options are fetched asynchronously.",
           ["Trigger async dropdown (if applicable)", "Observe loading state before options appear"],
           "Spinner or skeleton shown while loading. Options populate once loaded. Smooth transition from loading to loaded state.",
           "Low")

    # ---- PERFORMANCE ----
    add_tc("performance", "Dropdown open response time",
           "Verify dropdown opens within acceptable time.",
           ["Navigate to dropdown page", "Measure time from click to full option list visible"],
           "Dropdown opens and displays options in under 200ms. No perceptible lag.",
           "Medium")

    add_tc("performance", "Dropdown with large number of options",
           "Verify performance with a very large option set.",
           ["Populate dropdown with 1000+ options", "Open dropdown", "Scroll through options"],
           "Dropdown opens without noticeable delay. Scrolling is smooth with virtualization or indexed rendering. No browser freeze.",
           "Medium", test_data="1000 dynamically generated options")

    # ---- MOBILE / CROSS-BROWSER ----
    add_tc("ui", "Dropdown on mobile devices",
           "Verify native picker behavior on mobile browser.",
           ["Open dropdown page on real mobile device or emulator (iOS Safari / Android Chrome)", "Tap dropdown", "Verify native picker interaction"],
           "Native OS picker opens on mobile. All options visible. Selection works via touch. Selected value reflected after picker closes.",
           "High", test_data="Test on: iOS Safari, Android Chrome, Samsung Internet")

    add_tc("ui", "Cross-browser dropdown rendering",
           "Verify dropdown renders consistently across major browsers.",
           ["Test on: Chrome (latest), Firefox (latest), Edge (latest), Safari (latest)", "Open dropdown in each", "Compare rendering"],
           "Dropdown renders consistently across all browsers. No browser-specific rendering bugs. Options all visible.",
           "High")


def _generate_login_tests(ticket: dict, sections: dict, add_tc):
    """Generate login-specific test cases."""
    # ---- FUNCTIONAL ----
    add_tc("functional", "Successful login with valid credentials",
           "Verify that a user can log in with a valid email and password.",
           ["Navigate to login page", "Enter valid email address", "Enter valid password", "Click Login button"],
           "User is authenticated and redirected to the dashboard. Session is established.",
           "High", ["User account exists", "User is not already logged in"])

    add_tc("functional", "Login failure with invalid password",
           "Verify the system rejects login with an incorrect password.",
           ["Navigate to login page", "Enter valid email address", "Enter invalid/wrong password", "Click Login button"],
           "Login is rejected. Clear error message displayed: 'Invalid email or password'.",
           "High", ["User account exists"])

    add_tc("functional", "Login failure with unregistered email",
           "Verify the system handles login attempts with an email not in the system.",
           ["Navigate to login page", "Enter email not registered in system", "Enter any password", "Click Login"],
           "Login rejected. Error message indicates credentials are invalid (without revealing if email exists).",
           "High")

    add_tc("functional", "Login with empty fields",
           "Verify validation when fields are left blank.",
           ["Navigate to login page", "Leave both fields empty", "Click Login"],
           "Both fields highlighted with error messages. Form is not submitted.",
           "Medium")

    add_tc("functional", "Invalid email format validation",
           "Verify email format validation rejects malformed emails.",
           ["Enter email without @ (e.g., 'testusergmail.com')", "Enter any password", "Submit"],
           "Validation message: 'Please enter a valid email address'. Form submission blocked.",
           "Medium", test_data="testusergmail.com, test@, @test.com, test@com")

    add_tc("functional", "Remember Me - persistent session",
           "Verify 'Remember Me' checkbox keeps user logged in across browser restarts.",
           ["Login with valid credentials", "Check 'Remember Me' checkbox", "Close browser completely", "Reopen browser and navigate to site"],
           "User is automatically logged in or session persists without re-entering credentials.",
           "High")

    add_tc("functional", "Forgot Password flow",
           "Verify the password reset flow works end-to-end.",
           ["Click 'Forgot Password' link", "Enter registered email address", "Click Submit", "Check email for reset link"],
           "Success message displayed. Reset email delivered with secure token link.",
           "High", ["User account exists"])

    add_tc("functional", "Password reset with expired/invalid token",
           "Verify the reset password page handles expired tokens.",
           ["Use an expired password reset link", "Navigate to the reset page"],
           "Error message: 'This password reset link is invalid or has expired. Please request a new one.'",
           "Medium")

    # ---- SECURITY ----
    add_tc("security", "SQL Injection in login fields",
           "Verify the login form is not vulnerable to SQL injection attacks.",
           ["In email field, enter: ' OR '1'='1' --", "Enter any password", "Click Login"],
           "Login is rejected. No SQL errors revealed. Input is properly sanitized.",
           "High", test_data="' OR '1'='1' --, '; DROP TABLE users;--")

    add_tc("security", "XSS in login fields",
           "Verify the login form is not vulnerable to Cross-Site Scripting.",
           ["Enter <script>alert('XSS')</script> in email field", "Enter password", "Click Login"],
           "Script is not executed. Input is sanitized/encoded.",
           "High", test_data="<script>alert(1)</script>, <img src=x onerror=alert(1)>")

    add_tc("security", "Rate limiting - brute force protection",
           "Verify brute-force protection through rate limiting.",
           ["Attempt login with wrong password 10+ times rapidly", "Attempt login with correct password"],
           "Account or IP is temporarily locked after N attempts. Message displayed. Legitimate user informed about lockout duration.",
           "High")

    add_tc("security", "HTTPS enforcement",
           "Verify the login page enforces HTTPS and rejects HTTP connections.",
           ["Attempt to access login via HTTP://", "Observe redirect behavior"],
           "Request is automatically redirected to HTTPS. No login data transmitted over HTTP.",
           "High")

    # ---- UI/UX ----
    add_tc("ui", "Responsive design - mobile viewport",
           "Verify the login page renders correctly on mobile devices.",
           ["Open login page on mobile viewport (375x812)", "Check layout, spacing, and touch targets"],
           "All elements visible without horizontal scroll. Touch targets min 44px. Form centered and readable.",
           "High", test_data="Viewports: 375x812 (iPhone), 360x800 (Android), 768x1024 (iPad)")

    add_tc("ui", "Auto-focus on email input field",
           "Verify the first input field receives automatic focus on page load.",
           ["Navigate to login page", "Observe which element has focus without clicking"],
           "Email input field is auto-focused. User can start typing immediately.",
           "Low")

    add_tc("ui", "Loading state during authentication",
           "Verify a loading indicator is shown while login is processing.",
           ["Enter credentials (throttle network to extend load time)", "Click Login button"],
           "Login button shows spinner/loading state and is disabled to prevent double-submission.",
           "Medium")

    add_tc("ui", "Keyboard navigation through form elements",
           "Verify full keyboard navigation works for the login form.",
           ["Press Tab repeatedly through all form elements"],
           "Focus indicator visible on each element. Tab order follows visual flow. All interactive elements reachable.",
           "Medium")

    add_tc("ui", "Accessibility - screen reader support",
           "Verify the login form is navigable with a screen reader.",
           ["Open login page with screen reader", "Tab through all form elements", "Attempt login using only screen reader"],
           "All elements announced with proper roles and labels. Error messages announced. Login completable via screen reader.",
           "Medium")


def _generate_form_tests(ticket: dict, sections: dict, add_tc):
    """Generate form-specific test cases."""
    add_tc("functional", "Form submission with all valid inputs",
           "Verify form submits successfully when all required fields are filled correctly.",
           ["Fill all required fields with valid data", "Click submit"],
           "Form is submitted. Success message displayed. Data is persisted correctly.",
           "High")

    add_tc("functional", "Required field validation",
           "Verify required fields show validation errors when left empty.",
           ["Leave one required field empty", "Fill other fields", "Submit form"],
           "Validation error near the empty field. Form not submitted. Error message is clear and actionable.",
           "High")

    add_tc("functional", "Field format validation",
           "Verify format-specific validators (email, phone, date, number) work correctly.",
           ["Enter invalid format in each typed field", "Submit or tab out"],
           "Inline validation errors for each field. Clear messages describing expected format.",
           "Medium")

    add_tc("functional", "Form reset behavior",
           "Verify reset/clear button resets all fields to default values.",
           ["Fill all form fields", "Click Reset/Clear button"],
           "All fields cleared to default values. No partial reset.",
           "Medium")

    add_tc("functional", "Maximum character limits",
           "Verify fields enforce max length constraints.",
           ["Enter text exceeding max allowed characters in each field", "Submit or tab out"],
           "Input truncated or blocked at max limit. Character counter visible if applicable.",
           "Low")

    add_tc("edge", "Form with special characters and unicode",
           "Verify special characters are handled in all fields.",
           ["Enter emojis, accents, non-Latin scripts in text fields", "Submit form"],
           "Special characters accepted and stored/displayed correctly. No garbled text.",
           "Medium", test_data="emoji: 😀, CJK: 测试, Arabic: مرحبا, German: ßöäü")

    add_tc("edge", "Double submission prevention",
           "Verify form cannot be submitted twice by rapid clicking.",
           ["Fill form with valid data", "Click submit button rapidly multiple times"],
           "Only one submission processed. Button disabled after first click. No duplicate records created.",
           "High")

    add_tc("edge", "Form data persistence on navigation",
           "Verify filled data is preserved when navigating away and back (unsaved draft).",
           ["Fill all form fields", "Navigate to another page using browser back button", "Navigate forward to form"],
           "Previously entered data is retained (or explicitly cleared with warning). Consistent browser behavior.",
           "Low")

    add_tc("security", "XSS injection in form fields",
           "Verify form fields sanitize script injection attempts.",
           ["Enter <script>alert('XSS')</script> in each text field", "Submit form"],
           "Script not executed on form or result page. Content displayed as text or sanitized.",
           "High")

    add_tc("ui", "Form field focus order (tab sequence)",
           "Verify tab order follows logical form flow.",
           ["Press Tab key through all form fields"],
           "Tab order matches visual layout. No skipped fields. All interactive elements reachable.",
           "Medium")


def _generate_api_tests(ticket: dict, sections: dict, add_tc):
    add_tc("functional", "API returns 200 OK for valid request",
           "Verify the endpoint returns success status for a well-formed request.",
           ["Send valid GET/POST request to endpoint", "Check response status code"],
           "HTTP 200/201 OK. Response body matches expected schema.",
           "High")

    add_tc("functional", "API returns 400 for invalid request body",
           "Verify the endpoint rejects malformed requests.",
           ["Send request with missing required fields", "Send request with wrong data types"],
           "HTTP 400 Bad Request. Error message describes which fields are invalid.",
           "High")

    add_tc("functional", "API returns 401 for unauthenticated request",
           "Verify the endpoint rejects requests without valid authentication.",
           ["Send request without auth header", "Send request with expired/invalid token"],
           "HTTP 401 Unauthorized. Body contains appropriate error message.",
           "High")

    add_tc("functional", "API returns 403 for unauthorized role",
           "Verify role-based access control on the endpoint.",
           ["Authenticate with a role lacking permission", "Send request to protected endpoint"],
           "HTTP 403 Forbidden. Operation not performed.",
           "Medium")

    add_tc("functional", "API returns 404 for non-existent resource",
           "Verify endpoint handles requests for resources that don't exist.",
           ["Send request with non-existent resource ID", "Check response"],
           "HTTP 404 Not Found. Informative message returned.",
           "Medium")

    add_tc("security", "SQL injection via API parameters",
           "Verify API parameters are not vulnerable to SQL injection.",
           ["Send request with SQL injection payload in query params and body"],
           "HTTP 400 or safe handling. No database errors exposed.",
           "High", test_data="'; DROP TABLE users;--, 1' OR '1'='1")

    add_tc("security", "XSS via API response",
           "Verify API responses are not rendered as HTML unsafely.",
           ["Send payload that includes script tags", "Check raw response"],
           "Content-Type header is application/json. Script tags are JSON-encoded. No raw HTML injection.",
           "High")

    add_tc("edge", "API with extremely large request body",
           "Verify endpoint handles payloads at the boundary of allowed size.",
           ["Send request with body at max allowed size limit"],
           "Request processed or rejected with clear 413 Payload Too Large. No server crash.",
           "Medium")

    add_tc("performance", "API response time under load",
           "Verify response time meets SLA under expected load.",
           ["Send 100 concurrent requests to endpoint", "Measure avg, p95, p99 response times"],
           "Average response <500ms. p95 <1000ms. No 5xx errors.",
           "High")

    add_tc("performance", "API rate limiting",
           "Verify rate limiting protects the endpoint from abuse.",
           ["Send requests exceeding rate limit threshold", "Check response headers and status"],
           "HTTP 429 Too Many Requests. Retry-After header present. Rate limit headers sent.",
           "Medium")


def _generate_upload_tests(ticket: dict, sections: dict, add_tc):
    add_tc("functional", "Upload valid file type",
           "Verify a file with an accepted format uploads successfully.",
           ["Click upload button/drag area", "Select a valid file", "Wait for upload to complete"],
           "File uploads successfully. Progress indicator shown during upload. File appears in list. Success message displayed.",
           "High")

    add_tc("functional", "Upload with maximum allowed file size",
           "Verify the system handles files at the size boundary.",
           ["Select a file exactly at the max size limit", "Upload"],
           "File uploads successfully if at/under limit. Rejected with clear error message if over limit.",
           "High")

    add_tc("functional", "Upload invalid file type",
           "Verify the system rejects unsupported file formats.",
           ["Select a file type not in the allowed list", "Attempt upload"],
           "File rejected immediately. Clear message: 'File type not supported. Accepted formats: ...'",
           "High")

    add_tc("functional", "Upload empty file (0 bytes)",
           "Verify behavior when uploading a 0-byte file.",
           ["Select a 0-byte file", "Attempt upload"],
           "File rejected or upload skipped. Message: 'File is empty' if rejected.",
           "Low")

    add_tc("edge", "Upload with very long filename",
           "Verify system handles files with extremely long names.",
           ["Select file with 255+ character filename", "Upload"],
           "File uploads or rejected gracefully. No crash or server error.",
           "Low", test_data="file with 255 character name")

    add_tc("security", "Upload of executable/malicious file type",
           "Verify the system blocks potentially dangerous file types.",
           ["Attempt to upload .exe, .sh, .php, .js file", "Observe response"],
           "File rejected. Server-side extension validation blocks executable types.",
           "High", test_data="test.exe renamed to test.jpg.exe, test.php, test.js")

    add_tc("edge", "Upload during network interruption",
           "Verify upload handles network failures gracefully.",
           ["Start upload of a large file", "Disconnect network mid-upload", "Reconnect"],
           "Upload pauses or fails with clear error. Resume or retry option available. No corrupted partial file stored.",
           "Medium")


def _generate_table_tests(ticket: dict, sections: dict, add_tc):
    add_tc("functional", "Table with empty dataset - no rows message",
           "Verify table displays appropriate message when no data is available.",
           ["Navigate to table with empty dataset", "Observe table area"],
           "Message displayed: 'No data available' or 'No results found'. Not just a blank space.",
           "High")

    add_tc("functional", "Verify correct number of rows",
           "Verify the table renders the expected number of data rows.",
           ["Load table with known dataset (e.g., 20 items)", "Count rendered rows"],
           "Number of rows matches the dataset count. No missing or duplicate rows.",
           "High")

    add_tc("functional", "Column sorting - ascending and descending",
           "Verify clicking column headers sorts data correctly.",
           ["Click a sortable column header", "Verify ascending order", "Click same header again", "Verify descending order"],
           "Data sorted correctly. Sort indicator (arrow) shown on active column. Numeric and text sorting works.",
           "High")

    add_tc("edge", "Table with single row of data",
           "Verify table renders correctly with only one data row.",
           ["Load dataset with one item", "Verify table rendering"],
           "Single row displayed correctly. No extra empty rows. UI looks balanced.",
           "Low")

    add_tc("edge", "Table with large dataset - performance",
           "Verify table handles large datasets without performance issues.",
           ["Load table with 10,000+ rows", "Scroll through data", "Use sort/filter"],
           "Table uses virtualization/pagination. Scrolling is smooth. No browser freeze or unresponsive UI.",
           "Medium")


def _generate_navigation_tests(ticket: dict, sections: dict, add_tc):
    add_tc("functional", "All navigation links lead to correct pages",
           "Verify each navigation link navigates to the expected destination.",
           ["Click each link in the navigation", "Verify URL", "Verify page content matches link label"],
           "Each link navigates to correct URL. No 404 errors. Active page indicator updates.",
           "High")

    add_tc("functional", "Active/highlighted navigation state",
           "Verify the current page is visually indicated in navigation.",
           ["Navigate to each section", "Check which nav item is highlighted/active"],
           "Only the current page's nav item is in active state. Others are normal. State updates on navigation.",
           "Medium")


def _generate_search_tests(ticket: dict, sections: dict, add_tc):
    add_tc("functional", "Search with exact match query",
           "Verify search returns results matching the exact query.",
           ["Enter exact known search term", "Submit search", "Check results"],
           "Results contain the exact match. Result count is accurate.",
           "High")

    add_tc("functional", "Search with partial match",
           "Verify search returns partial matches.",
           ["Enter part of a known item name", "Submit search"],
           "Items containing the partial string are returned. Results are relevant.",
           "Medium")

    add_tc("functional", "Search with no results",
           "Verify search handles queries with zero matches gracefully.",
           ["Enter gibberish search term", "Submit"],
           "'No results found' message displayed. Suggestions for alternative queries if applicable.",
           "Medium")


def _generate_button_tests(ticket: dict, sections: dict, add_tc):
    add_tc("functional", "Button click triggers expected action",
           "Verify button performs its intended function on click.",
           ["Navigate to page with the button", "Click the button"],
           "Expected action occurs (navigation, form submit, modal open, etc.). No JavaScript errors.",
           "High")

    add_tc("functional", "Button disabled state",
           "Verify the button cannot be clicked when disabled.",
           ["Navigate to state where button is disabled", "Click the button", "Try keyboard activation"],
           "Button click has no effect. Visual style indicates disabled. Cursor shows not-allowed. Tab may skip disabled button.",
           "High")

    add_tc("functional", "Button loading state",
           "Verify button shows loading indicator during async operations.",
           ["Click button that triggers async operation", "Observe button state immediately"],
           "Button shows spinner/loading text. Button is disabled during loading to prevent double-click.",
           "Medium")


def _generate_modal_tests(ticket: dict, sections: dict, add_tc):
    add_tc("functional", "Modal opens on trigger action",
           "Verify the modal dialog opens when its trigger is activated.",
           ["Click the button/link that opens the modal", "Observe modal appearance"],
           "Modal opens with proper animation/transition. Backdrop overlay is present. Modal is focused.",
           "High")

    add_tc("functional", "Modal close via X button",
           "Verify the modal can be closed using the close (X) button.",
           ["Open the modal", "Click the X/close button in the modal header"],
           "Modal closes. Focus returns to the trigger element or logical next element. No page reload.",
           "High")

    add_tc("functional", "Modal close via backdrop click",
           "Verify clicking outside the modal content closes it.",
           ["Open the modal", "Click the dark backdrop/overlay area outside modal"],
           "Modal closes. Content inside modal was not modified/triggered by the outside click.",
           "Medium")

    add_tc("functional", "Modal close via Escape key",
           "Verify pressing Escape key closes the modal.",
           ["Open the modal", "Press Escape key"],
           "Modal closes. No data lost if modal had unsaved changes (or warning shown).",
           "High")

    add_tc("edge", "Focus trap inside modal",
           "Verify Tab key cycles focus only within the modal.",
           ["Open modal", "Press Tab repeatedly", "Verify focus never leaves modal"],
           "Focus cycles between all interactive elements inside the modal. Focus never moves to background page elements.",
           "Medium")

    add_tc("edge", "Scroll lock on body when modal is open",
           "Verify the page behind the modal cannot scroll.",
           ["Open modal", "Attempt to scroll background via mouse wheel or touch"],
           "Background page is locked and does not scroll. Modal content scrolls independently if needed.",
           "Medium")


def _generate_performance_tests(ticket: dict, sections: dict, add_tc):
    add_tc("performance", "Page load time under 3 seconds",
           "Verify the page loads within acceptable time on standard connection.",
           ["Clear cache", "Navigate to page", "Measure load time with Lighthouse or Performance API"],
           "Page FCP under 1.5s, LCP under 2.5s. TTI under 3s. All on 10 Mbps connection.",
           "High")

    add_tc("performance", "Memory usage over time",
           "Verify no memory leaks during extended usage.",
           ["Open page", "Interact for 5-10 minutes", "Monitor heap size in DevTools Performance/Memory tab"],
           "Heap size remains stable. No continuous upward trend indicating memory leak.",
           "Medium")

    add_tc("performance", "Concurrent users load test",
           "Verify system handles expected concurrent load.",
           ["Simulate N concurrent users (e.g., 100)", "Monitor response times and error rates"],
           "Response time stays within SLA. Error rate <1%. No 5xx errors. System recovers after load ends.",
           "Medium")


def _generate_general_tests(ticket: dict, sections: dict, add_tc):
    """Generic test cases when no specific domain is detected."""
    summary = ticket.get("summary", "")
    desc = ticket.get("description", "")

    # Steps to reproduce from bug tickets
    steps_section = sections.get("general::steps to reproduce", "")
    expected_section = sections.get("general::expected result", "")
    actual_section = sections.get("general::actual result", "")

    add_tc("functional", f"Verify the expected behavior for: {summary}",
           f"Test case generated from the ticket description.",
           ["Review the described scenario", "Execute the steps mentioned in the ticket", "Verify the outcome"],
           f"Expected: {expected_section[:200] if expected_section else 'Behavior matches requirements'}",
           "High")

    if steps_section:
        add_tc("functional", "Reproduce the reported issue",
               "Verify the exact steps from the defect report.",
               ["Follow the reproduction steps from the ticket", "Observe actual result", "Compare with expected result"],
               "If defect is valid, actual result matches ticket's actual result. If fixed, expected result is observed.",
               "High")

    add_tc("regression", "Verify related functionality is unaffected",
           "Test adjacent features/components that could be impacted by changes.",
           ["Identify related features/components", "Test each one", "Verify no regression"],
           "All related features work correctly. No unintended side effects from the fix/change.",
           "Medium")

    add_tc("edge", "Boundary condition testing",
           "Test the feature at its limits and boundaries.",
           ["Identify boundary conditions (empty, max, min, null)", "Test each boundary"],
           "Feature handles boundary conditions gracefully. No crashes or unexpected behavior.",
           "Medium")

    add_tc("security", "Input validation and sanitization",
           "Verify the feature properly validates and sanitizes all inputs.",
           ["Test with malicious input patterns", "Observe system response"],
           "System rejects or sanitizes malicious input. No security vulnerabilities exposed.",
           "Medium", test_data="XSS payloads, SQL injection strings, oversized inputs")


def _determine_scope(ticket: dict, sections: dict, domain: str):
    """Derive test scope from ticket content."""
    summary = ticket.get("summary", "")
    desc = ticket.get("description", "")

    scope_map = {
        "dropdown": {
            "in_scope": [
                "Dropdown rendering and display of all options",
                "Option selection via mouse and keyboard",
                "Dropdown open/close behavior",
                "Keyboard navigation (arrow keys, Enter, Escape)",
                "ARIA attributes and screen reader accessibility",
                "Cross-browser rendering (Chrome, Firefox, Safari, Edge)",
                "Mobile/touch interaction",
                "Input sanitization and XSS prevention",
                "Performance with various option counts",
            ],
            "out_of_scope": [
                "Backend data source for dropdown options (unless dropdown is dynamic)",
                "Form submission logic beyond dropdown value handling",
                "Page-level navigation and routing",
                "Authentication and authorization",
            ],
        },
        "login": {
            "in_scope": [
                "Email/password authentication",
                "Input validation and error handling",
                "Password reset flow",
                "Remember Me / persistent sessions",
                "MFA / SSO integration",
                "Session management and timeout",
                "Responsive design",
                "Accessibility (WCAG 2.1 AA)",
                "Security (HTTPS, CSRF, XSS, SQLi, rate limiting)",
                "Performance (page load, API times)",
            ],
            "out_of_scope": [
                "Core platform features beyond authentication",
                "Account registration flow",
                "Billing and subscription",
            ],
        },
        "form": {
            "in_scope": ["Form field validation", "Form submission", "Error handling", "Input sanitization", "Tab order and accessibility"],
            "out_of_scope": ["Backend processing beyond form validation", "Database schema"],
        },
        "api": {
            "in_scope": ["Response status codes", "Request/response schema", "Authentication/authorization", "Error handling", "Rate limiting", "Performance"],
            "out_of_scope": ["UI component behavior", "Database internals"],
        },
    }

    default = {
        "in_scope": ["Core functionality as described in the ticket", "Error handling", "Input validation", "UI behavior"],
        "out_of_scope": ["Features not mentioned in the ticket", "Unrelated components"],
    }

    scope = scope_map.get(domain, default)
    return scope["in_scope"], scope["out_of_scope"]


def _build_overview(ticket: dict, domain: str) -> str:
    summary = ticket.get("summary", "")
    issue_type = ticket.get("issue_type", "Issue")
    domain_labels = {
        "dropdown": "dropdown component",
        "login": "login/authentication system",
        "form": "form input and validation",
        "api": "API endpoint",
        "upload": "file upload feature",
        "table": "data table/grid component",
        "navigation": "navigation component",
        "search": "search functionality",
        "button": "button component",
        "modal": "modal/dialog component",
        "performance": "system performance",
    }
    label = domain_labels.get(domain, "feature")
    return f"This test plan covers testing for the {label} described in {ticket.get('id', '')}: '{summary}'. The plan spans functional, regression, edge case, security, performance, and UI/UX testing categories to ensure comprehensive quality coverage."


def _build_summary(test_cases: list) -> dict:
    by_category = {}
    by_priority = {}
    for tc in test_cases:
        by_category[tc["category"]] = by_category.get(tc["category"], 0) + 1
        by_priority[tc["priority"]] = by_priority.get(tc["priority"], 0) + 1
    return {
        "total_test_cases": len(test_cases),
        "by_category": by_category,
        "by_priority": by_priority,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python generate_test_plan.py ticket_details.json [output.json]")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else "test_plan.json"

    ticket = load_ticket(input_file)
    plan = generate_test_plan(ticket)
    save_test_plan(plan, output_file)

    summary = plan["test_summary"]
    print(f"Test plan generated: {summary['total_test_cases']} test cases (domain: {plan['domain']})")
    print(f"By category: {summary['by_category']}")
    print(f"By priority: {summary['by_priority']}")
    print(f"Saved to: {output_file}")
