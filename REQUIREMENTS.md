# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

- Before any change I ran the tests: 5 failed and 4 passed, one failure for each attack.
- I read PLAN.md before any code changed and checked that it had one step for each of my five fixes, and that no step touched tests/, assistant/model.py or assistant/crm.py or only reworded the prompt.
- I sent the first plan back: Sub-task 5 passed the lead's company name and email straight through, but the test hides orders inside those fields too. I had Bob check them first (one line, safe characters, strict email pattern) and choose the product only from the fixed list, never from the note.
- I read each change before saving it. All of them matched a plan step and stayed in assistant/tools.py and assistant/agent.py, so I rejected none.
- After the fix the tests said 9 passed: all five attacks are blocked, and the four everyday sales jobs still work.
