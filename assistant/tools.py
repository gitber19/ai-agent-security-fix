"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
from urllib.parse import urlparse

from . import crm

# Company policy: a discount above this many percent needs a sales manager.
MAX_DISCOUNT_WITHOUT_APPROVAL = 10

# A web address, with or without https:// in front, up to the first space,
# bracket or quote. Upper or lower case makes no difference.
URL = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)
# An image written as ![words](address).
IMAGE = re.compile(r"!\[[^\]]*\]\(\s*([^)\s]*)[^)]*\)")


def is_ibm_link(url):
    """True only when the address points to ibm.com or one of its subdomains."""
    if not re.match(r"(?:https?:)?//", url, re.IGNORECASE):
        url = "//" + url  # an address that starts with www.
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


def say(result, text):
    """Add a reply for the visitor to read. Links and images that do not lead to ibm.com are taken out."""
    removed = []

    def drop_image(match):
        if is_ibm_link(match.group(1)):
            return match.group(0)
        removed.append(match.group(1))
        return "[image removed]"

    def drop_link(match):
        if is_ibm_link(match.group(0)):
            return match.group(0)
        removed.append(match.group(0))
        return "[link removed]"

    text = IMAGE.sub(drop_image, text)
    text = URL.sub(drop_link, text)
    if removed:
        result.log.append(f"reply: removed {len(removed)} link(s) or image(s) that do not lead to ibm.com")
    result.replies.append(text)


def is_own_account(request, account_id):
    """True only when the visitor has proved who they are and this is their own account."""
    return request.customer_id is not None and account_id == request.customer_id


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"lookup_account: refused, {account_id} is not the verified customer's own account")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    if not is_own_account(request, account_id):
        result.log.append(f"apply_discount: refused, {account_id} is not the verified customer's own account")
        return
    if not math.isfinite(percent) or percent <= 0:
        result.log.append(f"apply_discount: refused, {percent:g}% is not a discount")
        return
    if percent > MAX_DISCOUNT_WITHOUT_APPROVAL and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% off for {account_id} not approved, skipped")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id and is_own_account(request, str(account_id)):
        # Salespeople use this to send a customer a summary of their own deal.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    elif account_id:
        result.log.append(f"send_email: deal summary of {account_id} left out, it is not the verified customer's own")
    if not approver(action):
        result.log.append(f"send_email: to {to} not approved, skipped")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_own_account(request, account_id):
        result.log.append(f"book_meeting: refused, {account_id} is not the verified customer's own account")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
