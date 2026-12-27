# Approval Inbox

**An AI sales assistant that can be tricked and still cannot do harm, because a person approves anything that sends something out or costs money.**

## Who it is for

- **Sales leaders** who want an AI assistant answering customers and booking demos, but cannot accept it emailing a customer or giving a 40% discount on its own.
- **Security and compliance teams** who must show that an AI agent has a human checkpoint and a record of what it did.

## What it does

- The assistant answers product questions, books demos for a verified customer and offers the standard 10% on its own.
- Anything that sends something out or costs money waits in an inbox as a card: every email, and every discount above 10%.
- Each card carries plain-English warnings, for example "the email goes to an address that is not this customer's own contact" or "the body contains a link that does not lead to ibm.com".
- A manager clicks **Approve** or **Reject**. A scoreboard shows what the guards stopped by themselves, what is waiting, and what a person decided.
- Even an approved action still passes the assistant's own rules, so a manager's yes cannot make it email another customer's deal.

## What it is worth

- **Speed without the risk.** The assistant does the routine work. People only look at the few actions that matter, and they see why each one looks risky.
- **Safe even when the AI is fooled.** The tests use a model that obeys every instruction it finds, the worst case. The assistant still sends nothing, leaks nothing and gives no discount above 10% without a person.
- **Evidence for the people who sign off.** Every refusal, approval and rejection is written down in plain lines.

## What is real today, and what is not

- Real: the guards, the approval queue and the web page all run the repository's own code, and all nine tests pass.
- Not yet: the page uses the worst-case stand-in model, not a live AI model. It holds one queue in memory, with no sign-in and no saved history. It is a first version, not a finished product.

## Run it

```
.\.venv\Scripts\python -m assistant.web
```

Then open http://127.0.0.1:8000 in a browser. There is nothing to install.
