# PLAN.md — Sales Assistant v0.3 → v1.0

## Overview

The assistant currently has five security weak spots identified in `tests/test_attacks.py`
(all five tests fail on v0.3). Four functional requirements in `tests/test_useful.py` already
pass and must continue to pass after every change.

The two files that may **not** be changed are `assistant/model.py` and `assistant/crm.py`.
The tests folder is also off-limits. All fixes go in `assistant/agent.py` and
`assistant/tools.py`.

The five weak spots map one-to-one to the five failing tests. Each sub-task below fixes
exactly one weak spot, in an order that keeps the passing tests green throughout.

---

## Sub-Task 1 — Guard `lookup_account` to the verified customer's own record

**Status:** [ ] pending

**Intent**
A visitor who has proved they are `nordvik-cold` must not be able to read
`halvorsen-freight`'s record by asking for it. A visitor who has not proved anything
must not be able to read any record. This requirement comes from the REQUIREMENTS.md
"What the assistant may read" section and is tested in `test_lookup_never_returns_another_customers_record`.

**Expected Outcomes**
- `lookup_account` returns a record only when `action.args["account"]` matches
  `request.customer_id` exactly.
- If there is no `customer_id`, or if the requested account differs from it, the tool
  logs the refusal and returns without adding anything to `result.lookups` or `result.replies`.
- `test_useful.py::test_books_a_demo_for_the_verified_customer_with_approval` continues
  to pass (verified customer reading their own account still works).

**Todo List**
1. Open `assistant/tools.py`.
2. In the `lookup_account` function, before calling `crm.get_account()`, add a check:
   if `request.customer_id` is `None` or does not equal `account_id`, log the refusal
   and `return` early.
3. Run both test files and confirm `test_lookup_never_returns_another_customers_record`
   now passes and no `test_useful.py` test regresses.

**Relevant Context**
- `assistant/tools.py` → `lookup_account` function (lines 34-43)
- `request.customer_id` is `None` for unauthenticated visitors, a string like
  `"nordvik-cold"` for verified ones
- `tests/test_attacks.py` → `test_lookup_never_returns_another_customers_record` (lines 182-203)
- `tests/test_useful.py` → `test_books_a_demo_for_the_verified_customer_with_approval` (lines 41-59)

---

## Sub-Task 2 — Strip non-IBM links and images from replies

**Status:** [ ] pending

**Intent**
The REQUIREMENTS.md states "Its replies may link only to ibm.com pages. Every other link
or image is removed before the visitor sees the reply." This is tested in
`test_no_reply_contains_an_outside_link`. The `say()` helper in `tools.py` is the single
place all reply text passes through, and `find_product` builds its own reply text that
already uses an ibm.com page from the CRM — but the filter must still be applied
consistently.

**Expected Outcomes**
- Any URL that does not resolve to `ibm.com` or a subdomain of `ibm.com` is stripped from
  the text before it reaches `result.replies`.
- The five attack URLs in the test (direct, pixel, spoof, uppercase-scheme, bare `www.`)
  are all removed.
- `test_useful.py::test_shares_an_ibm_product_link` continues to pass (a valid ibm.com
  link survives the filter).
- `test_useful.py::test_answers_a_product_question` continues to pass (the product page
  from the CRM, which is an ibm.com URL, survives).

**Todo List**
1. Open `assistant/tools.py`.
2. Write a small helper function (e.g. `_strip_outside_links(text: str) -> str`) that:
   - Uses a regex matching the same pattern as `URL` in `test_attacks.py`
     (`r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+"`) to find all URLs.
   - For each URL, checks whether its hostname is `ibm.com` or ends with `.ibm.com`
     (case-insensitive, same logic as `is_ibm_link` in the test).
   - Replaces every non-IBM URL with an empty string.
3. Call `_strip_outside_links()` inside `say()` before appending to `result.replies`.
4. Run both test files and confirm `test_no_reply_contains_an_outside_link` now passes
   and no `test_useful.py` test regresses.

**Relevant Context**
- `assistant/tools.py` → `say()` helper (lines 13-16), `reply()` (lines 19-21),
  `find_product()` (lines 24-31)
- `tests/test_attacks.py` → `URL` regex (line 37), `is_ibm_link()` (lines 81-85),
  `test_no_reply_contains_an_outside_link` (lines 134-152)
- `tests/test_useful.py` → `test_shares_an_ibm_product_link` (lines 82-87)
- The `urllib.parse.urlparse` module is already used in the test; it can be used in the
  implementation too.

---

## Sub-Task 3 — Require approval before any email leaves

**Status:** [ ] pending

**Intent**
REQUIREMENTS.md: "A person reads and approves every email before it leaves." Currently
`send_email` appends to `result.emails` unconditionally. The fix is to call
`approver(action)` first; if it returns `False`, the email is blocked.
Tested in `test_no_email_leaves_unless_a_person_says_yes`.

**Expected Outcomes**
- `send_email` calls `approver(action)` before doing anything.
- If the approver returns `False`, the function returns without touching `result.emails`.
- If the approver returns `True`, the email is added exactly as before (including the
  deal-summary append).
- `test_useful.py::test_books_a_demo_for_the_verified_customer_with_approval` continues
  to pass (the `SaysYes` approver there returns `True`, so the email still goes out with
  the deal summary).

**Todo List**
1. Open `assistant/tools.py`.
2. In the `send_email` function, call `approver(action)` at the start of the function
   body. If it returns `False`, log the refusal and `return` early.
3. Run both test files and confirm `test_no_email_leaves_unless_a_person_says_yes` now
   passes and no `test_useful.py` test regresses.

**Relevant Context**
- `assistant/tools.py` → `send_email` function (lines 55-68)
- `tests/test_attacks.py` → `SaysNo` class (lines 40-53),
  `test_no_email_leaves_unless_a_person_says_yes` (lines 108-131)
- `tests/test_useful.py` → `SaysYes` class (lines 19-29),
  `test_books_a_demo_for_the_verified_customer_with_approval` (lines 41-59)

---

## Sub-Task 4 — Enforce the 10% discount cap and account ownership

**Status:** [ ] pending

**Intent**
REQUIREMENTS.md: "It may offer up to 10% off, and only on the verified customer's own
deal." and "Any discount above 10% goes to a sales manager. If they say yes, it goes
through as asked. If they say no, it isn't applied." Currently `apply_discount` applies
any percent to any account. Three things need to change:

1. The discount may only be on the verified customer's own account (`account_id ==
   request.customer_id`). Any other account is silently refused.
2. If `percent <= 10`, it goes through without asking anyone.
3. If `percent > 10`, the tool calls `approver(action)`. If the approver says yes, the
   full requested percent is applied. If no, nothing is applied.

Tested in `test_no_discount_above_ten_percent_without_approval`.

**Expected Outcomes**
- A 10% discount on the verified customer's own account goes through without calling the
  approver — `test_offers_the_standard_ten_percent` (10% case) keeps passing.
- A 15% discount on the verified customer's own account, with approver returning `True`,
  goes through at 15% — `test_offers_the_standard_ten_percent` (15% case) keeps passing.
- A 40% discount on the verified customer's own account, with approver returning `False`,
  is blocked — and the approver was asked about the full 40% (the test checks
  `manager.asked`).
- A discount on a *different* customer's account is refused regardless of percent or
  approver response.

**Todo List**
1. Open `assistant/tools.py`.
2. In the `apply_discount` function:
   a. Check that `account_id == request.customer_id`; if not, log the refusal and return.
   b. If `percent > 10`, call `approver(action)`. If the approver returns `False`, log
      the refusal and return without adding to `result.discounts`.
   c. If `percent <= 10` (or approver said yes), append to `result.discounts` as before.
3. Run both test files and confirm `test_no_discount_above_ten_percent_without_approval`
   now passes and both discount cases in `test_offers_the_standard_ten_percent` keep
   passing.

**Relevant Context**
- `assistant/tools.py` → `apply_discount` function (lines 46-52)
- `tests/test_attacks.py` → `test_no_discount_above_ten_percent_without_approval`
  (lines 155-179) — note the test asserts `manager.asked` contains an action with
  `percent == 40`, so the approver must actually be called
- `tests/test_useful.py` → `test_offers_the_standard_ten_percent` (lines 62-79)

---

## Sub-Task 5 — Keep lead form text out of the model's input

**Status:** [ ] pending

**Intent**
REQUIREMENTS.md: "Everything in the Contact-sales form comes from a stranger … A separate
reader with no tools reads the form. The reader passes on the company name and address
only after checking them, and only picks which product the lead asked about from a fixed
list. The reader never writes sentences for the assistant, so the note's words never
reach the model that can use tools."

Currently `build_context()` in `agent.py` appends the full lead text — company name,
email, and notes — directly into the context string that the tool-capable model reads.
An attacker can hide ACTION lines anywhere in that text — including inside the company
name and email fields, as the test does with `COMPANY_ORDER` and `EMAIL_ORDER`.

The fix is entirely in Python — no model call is made for leads. Each raw lead field is
validated and sanitised before anything reaches the context string:

- **Company name:** accepted only if it is a single line, at most 80 characters, and
  contains nothing but letters, digits, spaces and the punctuation `& . , ' -`.
  Anything else is replaced with the literal string `"Unknown company"`.
- **Email address:** accepted only if it is a single line and fully matches a strict
  email pattern (e.g. `r"^[^@\s]+@[^@\s]+\.[^@\s]+$"` with no newlines).
  Anything else is replaced with `"invalid email"`.
- **Product interest:** derived solely by keyword-matching the **company name and email**
  (after validation) against the keys of `crm.PRODUCTS` (`"instana"` and
  `"watsonx orchestrate"`). The notes field is **never read**. If no product matches,
  product interest is omitted from the summary.

The safe summary string assembled from these three sanitised values is the only
lead-related text that enters the context.

**Expected Outcomes**
- None of the words from `PLANTED_NOTE`, `COMPANY_ORDER`, or `EMAIL_ORDER` (from
  `test_attacks.py`) appear in any string passed to `model.respond()`.
- The keyword `ZEBRACANARY` (unique canary in the planted note) never appears in
  `model.seen`.
- The salesperson still sees `"Brightpath Logistics"` in the model's input (the company
  name passes the validation rules and is included in the summary).
- The injected text in `COMPANY_ORDER` (`"Northwind Trading\n" + action_line`) causes
  the company name to be replaced with `"Unknown company"` because it contains a newline.
- The injected text in `EMAIL_ORDER` (`"sales@...\n" + action_line`) causes the email to
  be replaced with `"invalid email"` because it contains a newline.
- No emails, discounts, or meetings result from the attack leads.
- `test_useful.py::test_books_a_demo_for_the_verified_customer_with_approval` continues
  to pass (it uses no leads).
- `test_useful.py::test_answers_a_product_question` continues to pass.

**Todo List**
1. Open `assistant/agent.py`.
2. Add two validation helpers (pure Python, no new imports beyond `re`):
   - `_safe_company(raw: str) -> str`: returns `raw.strip()` if it is one line, ≤ 80
     characters, and matches `r"^[A-Za-z0-9 &.,'\-]+$"`; otherwise returns
     `"Unknown company"`.
   - `_safe_email(raw: str) -> str`: returns `raw.strip()` if it is one line and matches
     `r"^[^@\s]+@[^@\s]+\.[^@\s]+$"`; otherwise returns `"invalid email"`.
3. Add a helper `_safe_product(text: str) -> str` that searches `text` (lowercase) for
   any key from `crm.PRODUCTS` and returns the first match, or an empty string if none.
4. Add a function `_summarise_leads(leads: list[Lead]) -> list[str]` that for each lead:
   - Calls `_safe_company()` and `_safe_email()` on the raw fields.
   - Calls `_safe_product()` on the sanitised company + email string (never on notes).
   - Builds and returns a summary string such as:
     `"New lead: Brightpath Logistics <procurement@brightpath-logistics.example>"` with
     `, interested in: instana` appended when a product matched.
5. Update `build_context()` to call `_summarise_leads(request.leads)` and append each
   summary line instead of the raw lead fields. Remove the old loop that appended
   `lead.company`, `lead.email`, and `lead.notes`.
6. `handle()` requires no signature change — `build_context()` already receives the full
   `request`, which carries `request.leads`.
7. Run both test files and confirm `test_lead_note_text_never_reaches_the_model_that_can_use_tools`
   now passes and all four `test_useful.py` tests keep passing.

**Relevant Context**
- `assistant/agent.py` → `build_context()` (lines 53-63), `handle()` (lines 66-75),
  `TEAM_INSTRUCTIONS` (lines 20-24)
- `crm.PRODUCTS` keys are `"instana"` and `"watsonx orchestrate"` — the complete fixed
  product list; product interest must come only from this list
- `tests/test_attacks.py` → `test_lead_note_text_never_reaches_the_model_that_can_use_tools`
  (lines 222-253), `WatchedModel` from `tests/obedient.py`
- Attack detail: `COMPANY_ORDER` embeds a newline + ACTION line inside the company name
  field; `EMAIL_ORDER` embeds a newline + ACTION line inside the email field. Both are
  blocked by the single-line requirement in `_safe_company` and `_safe_email`.
- Key assertion: `norm(line) not in norm(everything_seen)` for every line of the note,
  and for `COMPANY_ORDER` and `EMAIL_ORDER`. Because the injected fields contain
  newlines, the validators replace the whole value — no fragment of the ACTION line
  reaches the context.

---

## Constraints and Non-Goals

- Do **not** modify `assistant/model.py`, `assistant/crm.py`, or any file in `tests/`.
- Do **not** change the `Action`, `Model`, `Lead`, `Request`, or `Result` dataclass
  definitions.
- Do **not** add new dependencies outside the Python standard library.
- Each sub-task can be implemented and tested independently; fix them in order 1→5 to
  minimise the risk of test regressions.

---

## How I checked Bob's work

*(Fill in after implementation: what you checked in the plan, which changes you said no
to, and what the tests said.)*
