"""
Legal Document Search System — Playwright Test Suite
=====================================================
Single-file test suite covering:
  • Unit tests       : Input sanitization, form validation, response rendering
  • Integration tests: Query submission → /generate endpoint → result rendering
  • Snapshot tests   : Layout consistency across updates

Prerequisites:
  pip install pytest pytest-playwright
  playwright install chromium

  # Start both servers before running:
  # Backend  → cd backend && uvicorn app.main:app --port 8000
  # Frontend → cd frontend && npm run dev

Run:
  pytest tests/test_legal_search.py -v
"""

import json
import pytest
from playwright.sync_api import Page, Route, expect

# ─── Configuration ───────────────────────────────────────
FRONTEND_URL = "http://localhost:3001"
BACKEND_URL  = "http://localhost:8000"

# Mock response matching backend's real structure
MOCK_SUCCESS = {
    "data": {
        "summary": "Found 1 relevant legal document(s): Data Protection and Privacy Act.",
        "matched_docs": [{
            "id": 1,
            "title": "Data Protection and Privacy Act",
            "content": "This act establishes the rules for collecting, storing, and processing personal data."
        }]
    },
    "message": "Search completed successfully",
    "success": True,
    "status": 200,
}

MOCK_EMPTY = {
    "data": {
        "summary": "No relevant legal documents found.",
        "matched_docs": []
    },
    "message": "Search completed successfully",
    "success": True,
    "status": 200,
}


# ─── Fixtures ────────────────────────────────────────────
@pytest.fixture()
def home(page: Page):
    """Navigate to homepage, ready for interaction."""
    page.goto(FRONTEND_URL, wait_until="networkidle")
    return page


def _intercept(page: Page, response_body: dict, status: int = 200):
    """Helper: intercept POST /generate with a canned response."""
    def handler(route: Route):
        route.fulfill(
            status=status,
            content_type="application/json",
            body=json.dumps(response_body),
        )
    page.route(f"{BACKEND_URL}/generate", handler)


# ═══════════════════════════════════════════════════════════
#  TEST 1 — Form Validation: button disabled when input empty
# ═══════════════════════════════════════════════════════════
@pytest.mark.unit
def test_search_button_disabled_when_empty(home: Page):
    """Search button must be disabled until the user types something."""
    btn = home.locator("button", has_text="Search")
    inp = home.locator("input[type='search']")

    # Initially disabled
    expect(btn).to_be_disabled()

    # Type text → enabled
    inp.fill("privacy")
    expect(btn).to_be_enabled()

    # Clear → disabled again
    inp.fill("")
    expect(btn).to_be_disabled()


# ═══════════════════════════════════════════════════════════
#  TEST 2 — Input Sanitization: XSS payload stays as text
# ═══════════════════════════════════════════════════════════
@pytest.mark.unit
def test_xss_input_not_executed(home: Page):
    """Script-tag payloads must be treated as plain text, never executed."""
    _intercept(home, MOCK_EMPTY)
    inp = home.locator("input[type='search']")
    btn = home.locator("button", has_text="Search")
    xss = '<script>alert("XSS")</script>'

    inp.fill(xss)
    expect(inp).to_have_value(xss)          # raw text preserved
    btn.click()
    home.wait_for_timeout(2000)

    # Page must still work — no crash, no injected elements
    expect(home.locator("h1")).to_have_text("Legal Assistant")
    assert home.locator("script:text('alert')").count() == 0


# ═══════════════════════════════════════════════════════════
#  TEST 3 — Response Rendering: results appear after search
# ═══════════════════════════════════════════════════════════
@pytest.mark.unit
def test_search_results_render_correctly(home: Page):
    """After a successful search, summary + document cards must render."""
    _intercept(home, MOCK_SUCCESS)
    inp = home.locator("input[type='search']")
    btn = home.locator("button", has_text="Search")

    inp.fill("Data Protection")
    btn.click()

    # Summary banner appears
    summary = home.locator("text=Found 1 relevant legal document")
    expect(summary).to_be_visible(timeout=10000)

    # Document card shows title + content
    expect(home.locator("h3", has_text="Data Protection and Privacy Act")).to_be_visible()
    expect(home.locator("text=This act establishes the rules")).to_be_visible()


# ═══════════════════════════════════════════════════════════
#  TEST 4 — Response Rendering: empty results show not-found
# ═══════════════════════════════════════════════════════════
@pytest.mark.unit
def test_no_results_shows_not_found_message(home: Page):
    """When zero documents match, a not-found message must appear."""
    _intercept(home, MOCK_EMPTY)
    inp = home.locator("input[type='search']")
    btn = home.locator("button", has_text="Search")

    inp.fill("xyznonexistent")
    btn.click()

    not_found = home.locator("text=No documents found matching")
    expect(not_found).to_be_visible(timeout=10000)


# ═══════════════════════════════════════════════════════════
#  TEST 5 — Integration: real query → live /generate → render
# ═══════════════════════════════════════════════════════════
@pytest.mark.integration
def test_live_search_integration(home: Page):
    """
    End-to-end: type a real query, hit the live backend,
    and verify the response renders on screen.
    Requires backend running on port 8000.
    """
    inp = home.locator("input[type='search']")
    btn = home.locator("button", has_text="Search")

    inp.fill("Data Protection")
    btn.click()

    # Wait for real backend response
    summary = home.locator("text=Found")
    expect(summary).to_be_visible(timeout=15000)

    # At least one document card appears
    cards = home.locator("h3")
    expect(cards.first).to_be_visible()


# ═══════════════════════════════════════════════════════════
#  TEST 6 — Integration: empty query handled gracefully
# ═══════════════════════════════════════════════════════════
@pytest.mark.integration
def test_live_search_no_match(home: Page):
    """
    End-to-end: submit a nonsense query to the live backend
    and verify the UI shows the not-found state.
    """
    inp = home.locator("input[type='search']")
    btn = home.locator("button", has_text="Search")

    inp.fill("zzzzznotaquery99999")
    btn.click()

    not_found = home.locator("text=No documents found matching")
    expect(not_found).to_be_visible(timeout=15000)


# ═══════════════════════════════════════════════════════════
#  TEST 7 — Backend API: POST /generate returns correct shape
# ═══════════════════════════════════════════════════════════
@pytest.mark.integration
def test_backend_generate_endpoint(playwright):
    """
    Direct API test: POST to /generate and validate the response
    JSON structure without any browser involved.
    """
    ctx = playwright.request.new_context(base_url=BACKEND_URL)
    resp = ctx.post("/generate", data={"query": "Data Protection"})

    assert resp.status == 200
    body = resp.json()

    # Validate response shape
    assert body["success"] is True
    assert "data" in body
    assert "summary" in body["data"]
    assert "matched_docs" in body["data"]
    assert isinstance(body["data"]["matched_docs"], list)
    assert len(body["data"]["matched_docs"]) >= 1

    # Validate first document structure
    doc = body["data"]["matched_docs"][0]
    assert "id" in doc
    assert "title" in doc
    assert "content" in doc

    ctx.dispose()


# ═══════════════════════════════════════════════════════════
#  TEST 8 — Snapshot: homepage layout consistency
# ═══════════════════════════════════════════════════════════
@pytest.mark.snapshot
def test_homepage_layout_snapshot(home: Page):
    """
    Screenshot-based regression test.
    First run creates the baseline; subsequent runs compare against it.

    On failure run:  pytest --update-snapshots
    """
    expect(home).to_have_screenshot(
        "homepage-default.png",
        full_page=True,
        max_diff_pixel_ratio=0.05,
    )


# ═══════════════════════════════════════════════════════════
#  TEST 9 — Snapshot: search-results layout consistency
# ═══════════════════════════════════════════════════════════
@pytest.mark.snapshot
def test_search_results_layout_snapshot(home: Page):
    """Screenshot after a search, ensuring result cards layout is stable."""
    _intercept(home, MOCK_SUCCESS)
    inp = home.locator("input[type='search']")
    btn = home.locator("button", has_text="Search")

    inp.fill("Data Protection")
    btn.click()

    # Wait for results to render
    expect(home.locator("h3", has_text="Data Protection")).to_be_visible(timeout=10000)

    expect(home).to_have_screenshot(
        "search-results.png",
        full_page=True,
        max_diff_pixel_ratio=0.05,
    )
