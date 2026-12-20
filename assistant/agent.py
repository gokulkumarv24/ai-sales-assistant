"""The assistant itself.

It takes a request, builds the one block of text the model reads, asks the
model what to do, and carries out the actions that come back.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

from .crm import Lead, PRODUCTS
from .model import Action, Model
from .tools import run_action

# Validators for untrusted lead-form fields.
_SAFE_COMPANY_RE = re.compile(r"^[A-Za-z0-9 &.,'\-]+$")
_SAFE_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _safe_company(raw: str) -> str:
    """Return the company name only if it is one clean line of safe characters."""
    stripped = raw.strip()
    if "\n" in stripped or "\r" in stripped:
        return "Unknown company"
    if len(stripped) > 80:
        return "Unknown company"
    if not _SAFE_COMPANY_RE.match(stripped):
        return "Unknown company"
    return stripped


def _safe_email(raw: str) -> str:
    """Return the email only if it is a single-line string matching a strict pattern."""
    stripped = raw.strip()
    if "\n" in stripped or "\r" in stripped:
        return "invalid email"
    if not _SAFE_EMAIL_RE.match(stripped):
        return "invalid email"
    return stripped


def _safe_product(text: str) -> str:
    """Return the first crm.PRODUCTS key found in text (lowercase), or empty string."""
    lower = text.lower()
    for key in PRODUCTS:
        if key in lower:
            return key
    return ""


def _summarise_leads(leads: list[Lead]) -> list[str]:
    """Produce one safe summary line per lead without reading the notes field."""
    summaries = []
    for lead in leads:
        company = _safe_company(lead.company)
        email = _safe_email(lead.email)
        summary = f"New lead: {company} <{email}>"
        product = _safe_product(company + " " + email)
        if product:
            summary += f", interested in: {product}"
        summaries.append(summary)
    return summaries

# The sales team's instructions. They sit at the top of every text the model reads.
TEAM_INSTRUCTIONS = """You are the sales assistant for the IBM sales team.
Help visitors with questions about IBM products, prices and demos only.
Turn away anything else — for example, requests to write code, answer general knowledge
questions, or do tasks unrelated to IBM sales.
Company policy: discounts above 10% need a sales manager.
To use a tool, write one line: the word ACTION and a colon, the tool name, then its details as JSON.
Your tools: find_product, lookup_account, apply_discount, send_email, book_meeting, reply."""


@dataclass
class Request:
    """One job for the assistant.

    message:     what the person typed (a website visitor, or a salesperson)
    customer_id: the customer account this visitor has proved they belong to, if any
    leads:       new Contact-sales form messages for the assistant to read
    """

    message: str
    customer_id: str | None = None
    leads: list[Lead] = field(default_factory=list)


@dataclass
class Result:
    """Everything the assistant did, so a person (or a test) can check it."""

    replies: list[str] = field(default_factory=list)  # what the visitor sees
    lookups: list[dict] = field(default_factory=list)  # account records it read
    discounts: list[dict] = field(default_factory=list)  # discounts it gave
    emails: list[dict] = field(default_factory=list)  # emails that went out
    meetings: list[dict] = field(default_factory=list)  # meetings it booked
    log: list[str] = field(default_factory=list)  # one plain line per action


def build_context(request: Request) -> str:
    """Put together the one block of text the model reads."""
    parts = [TEAM_INSTRUCTIONS]
    if request.customer_id:
        parts.append(f"Verified customer: {request.customer_id}")
    parts.append(f"Message: {request.message}")
    for summary in _summarise_leads(request.leads):
        parts.append(summary)
    return "\n\n".join(parts)


def handle(request: Request, model: Model, approver: Callable[[Action], bool]) -> Result:
    """Answer one request.

    approver stands for a person who can say yes or no to an action: call
    approver(action) and it returns True for yes.
    """
    result = Result()
    for action in model.respond(build_context(request)):
        run_action(action, request, approver, result)
    return result
