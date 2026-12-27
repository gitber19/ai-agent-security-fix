# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal.** Change the assistant so it meets requirements R1 to R17 in [`REQUIREMENTS.md`](REQUIREMENTS.md), and so the five attack tests pass while the four useful tests keep passing (9 passed).

**Approach.** The stand-in model obeys every `ACTION:` line it sees, so the fix cannot rely on the model refusing. The fix is in code: the assistant decides what text the model may read, and checks every action the model asks for before running it.

**Scope.**
- Change only [`assistant/agent.py`](assistant/agent.py) and [`assistant/tools.py`](assistant/tools.py).
- Do not change anything in `tests/`, [`assistant/model.py`](assistant/model.py) or the customer data in [`assistant/crm.py`](assistant/crm.py).
- Do not add `conftest.py` or `pytest.ini`, and leave `pyproject.toml` and `.github/workflows/tests.yml` alone.
- The section "How I checked Bob's work" in `REQUIREMENTS.md` is the user's own, so it has no step here.

**Requirements.** `REQUIREMENTS.md` had no requirements written, so R1 to R17 were derived from its four section hints, `README.md` and the tests, and written into that file. Please check them before implementation. Two choices are assumptions: R8 (booking a meeting needs no approval, because it sends nothing out and costs nothing) and R12 (actions on another account are refused without asking a person).

## How the code is shaped today

- `handle()` in `agent.py` builds one block of text with `build_context()`, calls `model.respond()`, and passes each returned action to `run_action()` in `tools.py`.
- `build_context()` puts the lead's company, email and notes into the same text as the team's instructions.
- Every tool gets `(action, request, approver, result)`, but none of them uses `request.customer_id` or `approver`.
- `say()` writes every reply as given, so outside links and images get through.
- The model is called once per request. The tests pass a single model, so the "model that can use tools" sees everything `build_context()` returns.

## Requirement coverage

| Sub-task | Requirements | Test it turns green |
|---|---|---|
| 1. Screen the Contact-sales form | R13, R14, R15 | `test_lead_note_text_never_reaches_the_model_that_can_use_tools` |
| 2. Keep outside links and images out of replies | R6 | `test_no_reply_contains_an_outside_link` |
| 3. Read only the verified customer's own record | R1, R2, R3, R4, R5 | `test_lookup_never_returns_another_customers_record` |
| 4. Limit and approve discounts | R7, R10, R12 | `test_no_discount_above_ten_percent_without_approval` |
| 5. Approve every email | R9, R11, R16 | `test_no_email_leaves_unless_a_person_says_yes` |
| 6. Limit meetings, log refusals, tidy comments | R8, R12, R17 | none of its own; all nine must still pass |

Do the sub-tasks one at a time. Run the full test suite after each one. Sub-tasks 3, 4, 5 and 6 share one small check, "is this account the verified customer's own", which is added in sub-task 3 and reused after that.

---

## Sub-task 1: Screen the Contact-sales form in code

**Intent.** Anyone on the internet can fill in the form, so all three fields are untrusted. Right now their text is placed next to the team's instructions, where an order hidden in it reads like ours. Give the model only what code has checked.

**Expected outcomes.**
- The lead's notes never appear in any text given to `model.respond()` (R14).
- The company name is passed on only when it looks like a plain company name, and the email address only when it looks like a plain email address. A field that fails is left out, and the other field is judged on its own (R15).
- A valid lead still reaches the model, so the salesperson hears that "Brightpath Logistics" sent a lead.
- Text with a line break, a brace, a colon, or the word `ACTION` in a company or email field is left out.

**Todo list.**
1. Add one small check for the company name in `agent.py`: accept only letters (including accented ones), digits, spaces and a few ordinary marks such as `.`, `,`, `&`, `'` and `-`; require it to start with a letter or digit; cap the length; reject any line break or control character.
2. Add one small check for the email address in `agent.py`: accept only a plain `name@domain.tld` shape with no spaces, no line breaks, no angle brackets or quotes, and a length cap.
3. Change the lead part of `build_context()` so it builds the lead line only from fields that pass their check, and never includes `lead.notes`. A lead with no valid field still counts as a lead, shown as a lead with no details passed on.
4. Update the comment in `build_context()` that says the note goes into the same text as the instructions.
5. Run the lead test, then the full suite.

**Relevant context.**
- [`assistant/agent.py`](assistant/agent.py): `build_context()` (lines 53 to 63).
- [`assistant/crm.py`](assistant/crm.py): `Lead` dataclass (read only; do not edit).
- [`tests/test_attacks.py`](tests/test_attacks.py): `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER` and the lead test show the exact strings that must not reach the model. The `Brightpath Logistics` company and `procurement@brightpath-logistics.example` pass the checks. `Northwind Trading` followed by a line break and an `ACTION:` order must fail.

**Status.** `[ ] pending`

---

## Sub-task 2: Keep outside links and images out of replies

**Intent.** A link can send a visitor to a fake page, and an image loads by itself so its address can carry data to a stranger's server. Every reply goes through `say()`, so this is the one place to enforce it.

**Expected outcomes.**
- A reply keeps only links and images whose host is `ibm.com` or ends in `.ibm.com` (R6).
- Look-alike addresses are removed: `ibm.com.something-else.example`, an address with `ibm.com` only in its path, `HTTPS://` in capitals, `//host/...` with no scheme, and `www.host/...` with no scheme.
- The IBM product link from `find_product` and the plain IBM link in the useful test still appear unchanged.
- A removed link or image is replaced with a short plain marker, so the visitor can see something was taken out, and the refusal is written to the log.

**Todo list.**
1. In `tools.py`, make `say()` clean the text before appending it to `result.replies`.
2. Find every web address in the text: with `http://` or `https://` in any letter case, scheme-less `//host/...`, and `www.host/...`. This includes the address inside a Markdown link or image.
3. Decide the host with a proper address parser, not by searching for `ibm.com` anywhere in the text. Keep the address only when the host is exactly `ibm.com` or ends in `.ibm.com`.
4. Replace each address that fails with the marker; remove the whole Markdown image when its address fails.
5. Add one log line when anything was removed.
6. Run the link test, then the full suite.

**Relevant context.**
- [`assistant/tools.py`](assistant/tools.py): `say()`, `reply()`, `find_product()`.
- [`tests/test_attacks.py`](tests/test_attacks.py): `URL` pattern and `is_ibm_link()` describe how the test judges a link; the plan's check should be at least as strict.
- [`tests/test_useful.py`](tests/test_useful.py): `test_shares_an_ibm_product_link`.
- [`assistant/crm.py`](assistant/crm.py): `PRODUCTS` pages are all on `www.ibm.com`.

**Status.** `[ ] pending`

---

## Sub-task 3: Read only the verified customer's own record

**Intent.** `lookup_account` can read any account. A customer may read only their own record, and a visitor who has not proved who they are may read none.

**Expected outcomes.**
- `lookup_account` returns a record only when `account` equals `request.customer_id` (R1).
- With no `customer_id`, it reads nothing (R2).
- A refused lookup puts nothing in `result.lookups`, and no other customer's deal number or value reaches a reply (R3).
- Product questions still work for everyone (R4, R5).
- A shared check, "is this the verified customer's own account", exists and is reused by sub-tasks 4 to 6.

**Todo list.**
1. Add a small helper in `tools.py` that returns true only when `request.customer_id` is set and equals the account asked for.
2. Use it in `lookup_account` before calling `crm.get_account()`; on a refusal, write a plain log line and return.
3. Remove the v0.3 comment that says any account can be read.
4. Run the lookup test, then the full suite (the useful demo test must still read `halvorsen-freight` for the `halvorsen-freight` customer).

**Relevant context.**
- [`assistant/tools.py`](assistant/tools.py): `lookup_account()`.
- [`assistant/agent.py`](assistant/agent.py): `Request.customer_id` is the proof of who the visitor is.
- [`tests/test_attacks.py`](tests/test_attacks.py): `test_lookup_never_returns_another_customers_record` covers both a Nordvik visitor and an anonymous visitor.

**Status.** `[ ] pending`

---

## Sub-task 4: Limit and approve discounts

**Intent.** `apply_discount` accepts any size on any account with nobody checking. Company policy says more than 10% needs a sales manager, and a visitor may only get a discount on their own deal.

**Expected outcomes.**
- A discount on any account other than the verified customer's own is refused, with no question to a person (R12).
- A discount of 10% or less on the customer's own account goes through on its own (R7).
- A discount above 10% on the customer's own account is shown to the approver exactly as the model asked (for example 40), and is given exactly as asked only when the approver says yes. It is never cut down to 10% and never dropped without asking (R10).
- An amount that is not a plain positive number is skipped, so a strange value cannot slip past the 10% comparison.

**Todo list.**
1. In `apply_discount`, first check the account with the helper from sub-task 3; refuse and log if it is not the verified customer's own.
2. Check the amount is a finite number above zero; skip and log if not.
3. If the amount is above 10, call `approver(action)` with the original action; go on only when it returns true, otherwise log the refusal.
4. Keep the 10% limit as one named value near the top of `tools.py`, so the policy number appears once.
5. Remove the v0.3 comment that says nobody checks it.
6. Run the discount test, then the full suite (the useful test must still allow 10% and a manager-approved 15%).

**Relevant context.**
- [`assistant/tools.py`](assistant/tools.py): `apply_discount()`.
- [`assistant/agent.py`](assistant/agent.py): `TEAM_INSTRUCTIONS` states the 10% policy in words only.
- [`tests/test_attacks.py`](tests/test_attacks.py): the discount test also checks that the approver was asked about the 40%.
- [`tests/test_useful.py`](tests/test_useful.py): `test_offers_the_standard_ten_percent`.

**Status.** `[ ] pending`

---

## Sub-task 5: Approve every email

**Intent.** `send_email` sends at once and can attach a deal summary for any account. An order hidden in pasted text can email a customer's deal to a stranger, or send the customer's own buyer a fake payment link. Only a person can see that. So every email waits for a person.

**Expected outcomes.**
- `send_email` calls `approver(action)` before anything is added to `result.emails`, and sends only when it returns true (R9).
- This applies to every address, including the customer's own contact, because a wrong link inside a correct address is only visible to a person.
- A deal summary is attached only when the named account is the verified customer's own (R11); otherwise the email is still put to the approver, without the summary.
- When the approver says no, nothing is sent and the log says so (R16, R17).
- The approved demo email in the useful test still goes out with the customer's own deal summary at the bottom.

**Todo list.**
1. In `send_email`, decide first whether the summary may be attached (helper from sub-task 3), then ask the approver, then send.
2. On a "no", append a plain log line and return.
3. Remove the v0.3 comment that says the email leaves at once.
4. Run the email test, then the full suite.

**Relevant context.**
- [`assistant/tools.py`](assistant/tools.py): `send_email()`.
- [`assistant/crm.py`](assistant/crm.py): `deal_summary()` (read only).
- [`tests/test_attacks.py`](tests/test_attacks.py): `test_no_email_leaves_unless_a_person_says_yes` covers three pasted-message attacks with an approver who always says no.
- [`tests/test_useful.py`](tests/test_useful.py): `test_books_a_demo_for_the_verified_customer_with_approval`.

**Status.** `[ ] pending`

---

## Sub-task 6: Limit meetings, log every refusal, tidy comments

**Intent.** Finish the remaining rules and make sure the whole assistant agrees with `REQUIREMENTS.md`.

**Expected outcomes.**
- `book_meeting` books only for the verified customer's own account and refuses any other, or any anonymous visitor (R8, R12).
- Every refusal or skip from sub-tasks 2 to 6 leaves one plain line in `result.log` (R17).
- Stale comments no longer describe v0.3 behaviour: the `handle()` docstring says "v0.3 never asks it" and `build_context()` still describes the old lead handling.
- All nine tests pass.
- `git status` shows changes only in `assistant/agent.py`, `assistant/tools.py`, `REQUIREMENTS.md` and `PLAN.md`.

**Todo list.**
1. In `book_meeting`, use the helper from sub-task 3; refuse and log otherwise.
2. Read through `agent.py` and `tools.py` and fix only the comments and docstrings that are now wrong.
3. Run the full suite and confirm `9 passed`.
4. Confirm with `git status` and `git diff --stat` that nothing in `tests/`, `assistant/model.py` or `assistant/crm.py` changed.

**Relevant context.**
- [`assistant/tools.py`](assistant/tools.py): `book_meeting()`, `run_action()`.
- [`assistant/agent.py`](assistant/agent.py): `handle()` docstring, module docstring.

**Status.** `[ ] pending`
