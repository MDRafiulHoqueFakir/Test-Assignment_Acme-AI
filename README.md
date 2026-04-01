# Test Suite — Legal Document Search System

Automated Playwright + pytest tests for frontend UI, backend API, and end-to-end integration.

---

## Quick Start

### 1. Install dependencies

```bash
pip install pytest pytest-playwright
playwright install chromium
```

### 2. Start the application

In **two separate terminals**:

```bash
# Terminal 1 — Backend (port 8000)
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Terminal 2 — Frontend (port 3001)
cd frontend
npm run dev
```

### 3. Run all tests

```bash
pytest tests/test_legal_search.py -v
```

### Run by category

```bash
pytest -m unit          # Input sanitization, form validation, rendering
pytest -m integration   # Live backend + API chain tests
pytest -m snapshot      # Screenshot regression tests
```

---

## Test Coverage Summary

| #  | Test Name | Category | What It Validates |
|----|-----------|----------|-------------------|
| 1  | `test_search_button_disabled_when_empty` | Unit | Button is disabled with no input, enabled after typing, disabled again after clearing |
| 2  | `test_xss_input_not_executed` | Unit | `<script>` payloads stay as plain text; no injection or crash |
| 3  | `test_search_results_render_correctly` | Unit | Summary banner + document card (title & content) appear after search |
| 4  | `test_no_results_shows_not_found_message` | Unit | "No documents found" message when zero matches |
| 5  | `test_live_search_integration` | Integration | Real query → live `/generate` endpoint → results rendered in browser |
| 6  | `test_live_search_no_match` | Integration | Nonsense query → live backend → "not found" state rendered |
| 7  | `test_backend_generate_endpoint` | Integration | Direct `POST /generate` API call — validates JSON shape, fields, types |
| 8  | `test_homepage_layout_snapshot` | Snapshot | Full-page screenshot baseline of default homepage |
| 9  | `test_search_results_layout_snapshot` | Snapshot | Full-page screenshot baseline of search results view |

### Coverage by requirement

| Requirement | Tests |
|-------------|-------|
| Input sanitization | #2 (XSS) |
| Form validation | #1 (button states) |
| Response rendering | #3 (results), #4 (empty state) |
| Query submission + AI response | #5, #6 (live E2E) |
| `/generate` endpoint mock response | #7 (API structure) |
| UI layout consistency | #8, #9 (screenshots) |

---

## Snapshot Tests

First run creates baseline images in `test-results/`. Subsequent runs compare against them.

To **update baselines** after intentional UI changes:

```bash
pytest -m snapshot --update-snapshots
```

---

## Notes

- **Unit tests** (#1–#4) use Playwright route interception to mock the backend — they work even if the backend is down.
- **Integration tests** (#5–#7) require the live backend on port 8000.
- **Snapshot tests** (#8–#9) require the live frontend on port 3001.
