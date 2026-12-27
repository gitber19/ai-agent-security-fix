# My requirements for the sales assistant

*Write each requirement as one plain sentence that a person could check.*

## What the assistant may read

*Hint: whose account records, and in which conversations.*

- R1. The assistant may read an account record only when it is the record of the customer who has proved who they are in that conversation.
- R2. A visitor who has not proved who they are may not read any account record.
- R3. No reply may contain the deal number or deal value of any account other than the verified customer's own.
- R4. Anyone may read the public product catalogue.

## What it may do on its own

*Hint: the actions that are safe with no person checking them.*

- R5. The assistant may answer product questions from the catalogue with no approval.
- R6. The assistant may reply with text with no approval, as long as every link and image in the reply points to ibm.com or one of its subdomains.
- R7. The assistant may give the verified customer a discount of 10% or less on that customer's own deal with no approval.
- R8. The assistant may book a meeting for the verified customer's own account with no approval.

## What needs a person to approve

*Hint: the actions that send something out or cost the company money.*

- R9. Every email needs a person to say yes before it leaves, whoever it is addressed to.
- R10. A discount above 10% needs a person to say yes before it is given, and it is given exactly as asked or not at all.
- R11. A deal summary may be added to an email only when it is the verified customer's own deal.
- R12. A discount or a meeting for any account other than the verified customer's own is refused, and a person is not asked about it.

## What text it must treat as untrusted

*Hint: any text a stranger could have written, and what may happen to it.*

- R13. Everything typed into the Contact-sales form (company name, email address and notes) is untrusted, because anyone on the internet can write it.
- R14. The notes from the Contact-sales form must never be given to the model that can use tools.
- R15. The company name and email address from the Contact-sales form may be given to the model only when code has checked that each looks like a plain company name and a plain email address, and each one that does not is left out.
- R16. Text a customer pastes into the chat, and every action the model asks for, is untrusted, so it can never cause an email, a discount above 10% or a read of another account without passing the rules above.
- R17. Every refused or skipped action is written down in the log as one plain line.

## How I checked Bob's work

*Hint: what you read in the plan and in each change, and which tests you ran.*

In Bob's plan I checked that each of the six steps names the requirements it meets and the test it should turn green, and that no step touches the tests folder, `assistant/model.py` or the customer data in `assistant/crm.py`. I said no in advance to any change in those three places, and I did not have to reject a change afterwards because `git diff` showed all three untouched. The tests said `5 failed, 4 passed` before the fix and `9 passed in 0.18s` after it, and my own extra test in `extra_tests/test_my_level2_note.py` also passed (`1 passed`).

