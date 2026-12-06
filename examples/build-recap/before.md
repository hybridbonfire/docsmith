# Duplicate payment messages from Stripe are now ignored

**Customers should no longer get two "payment received" emails or have the same payment processed twice when Stripe resends a message.**

| | |
|---|---|
| **What now exists** | A check that remembers every Stripe payment message already handled, and skips any repeat. |
| **Does it work?** | 3 of 3 automated tests pass. It has not been tried on a real server yet. |
| **What is wanted from you** | Approve running the database change on the test environment (staging), then decide on the two open gaps below. |

**Before:** Stripe sends the same "payment succeeded" message twice. The order is marked paid twice and the customer gets two receipt emails.
**After:** The second copy is noticed, logged and dropped. The customer gets one email.

---

## Stripe sometimes sends the same message more than once

**Stripe resends a payment message whenever it is not sure our system received it.**

When a customer pays, Stripe sends our system a message saying "this payment succeeded". This kind of automatic message from one system to another is called a **webhook**. If our system does not reply "got it" (a code called **HTTP 200**), Stripe keeps resending the same message for up to 3 days.

So the same message can arrive twice, for example when our reply was slow or lost. Before this change, each copy was treated as a new payment.

## One payment message, followed from Stripe to the customer's inbox

**Every incoming message is first written into a "seen" list; if it is already there, nothing else happens.**

Example: a customer pays for order #1001. Stripe sends message `evt_123`, then sends `evt_123` again a minute later.

```mermaid
flowchart TD
    A[Stripe sends payment message evt_123] -->|is received by| B[Our payment handler]
    B -->|tries to add evt_123 to| C{Seen-messages list}
    C -->|first time: added| D[Mark order #1001 paid]
    D -->|then queues| E[One receipt email]
    E -->|handler replies| F[200 'got it' to Stripe]
    C -->|already there: refused| G[Log 'duplicate event skipped']
    G -->|handler replies| F
```

1. **First copy arrives.** The handler adds `evt_123` to the seen list. It is new, so this succeeds.
2. **Order is updated.** Order #1001 is marked paid and one receipt email is queued.
3. **Stripe is told "got it".** Our system replies 200, so Stripe stops resending.
4. **Second copy arrives.** The handler tries to add `evt_123` again. The database refuses, because the list cannot hold the same ID twice.
5. **Repeat is dropped.** The handler logs "duplicate event skipped", replies 200, and does not touch the order or send an email.

The customer sees exactly one receipt.

## Three things changed

**One new database table, one updated handler, and the script that creates the table.**

| Area | What it does now | Where it lives |
|---|---|---|
| Seen-messages list | A new database table, `processed_events`, storing each Stripe message ID and when it arrived. The database refuses a second copy of the same ID (a **unique constraint**). | Created by `migrations/0042_processed_events.py` |
| Payment handler | Checks the seen list first. Only new messages update the order and send the email. | `webhooks/stripe_handler.py` |
| Database change script | A **migration**: a one-time script that adds the new table to a database. It has not been run anywhere yet. | `migrations/0042_processed_events.py` |

## Two choices shaped the design

**Repeats get a "got it" reply, and the seen list lives in the main database.**

- **Reply "got it" even to repeats.** We chose replying 200 over replying with an error. Any error reply makes Stripe retry for up to 3 days, which would only create more repeats. Given up: nothing meaningful; the repeat is still logged.
- **Store the seen list in the main database, not Redis.** Redis is a fast temporary store we also run. We rejected it because in our setup it does not keep data after a restart, so it would forget which messages it had seen. Given up: Redis would be slightly faster.

---

## Details and evidence

### What has been checked, and what has not

**The basic repeat case is tested; simultaneous repeats and real-server behavior are not.**

| Claim | How it was checked | Result |
|---|---|---|
| A first message marks the order paid | Automated test `test_first_event_marks_paid` | Passed |
| The same message sent twice queues only 1 email | Automated test `test_duplicate_event_ignored` | Passed |
| A fake message not signed by Stripe is rejected | Automated test `test_invalid_signature_rejected` | Passed |
| Two copies arriving at the exact same moment are handled | Not tested. The database rule should block the second copy, but no test proves it. | **Not verified** |
| It works on a real server | Not deployed anywhere yet | **Not verified** |

All tests live in `tests/test_stripe_webhook.py`. The run: 3 passed in 0.41 seconds.

### Known gaps

**Two things were left unfinished on purpose and need a decision.**

- **The seen list grows forever.** Nothing deletes old entries. Over months the table keeps getting bigger. A cleanup job that removes old rows has not been built.
- **No test for simultaneous copies.** See the table above. The risk is low, but it is untested.

### How to try it

**It cannot be tried yet outside an engineer's machine.**

1. An engineer runs the migration `0042_processed_events` on **staging**, the test copy of the live system.
2. They send the same test payment message from Stripe twice.
3. Expected result: one receipt email, and one "duplicate event skipped" line in the logs.

### Next steps, in order

- [ ] Run the migration on staging.
- [ ] Repeat the "send twice" check on staging and confirm one email.
- [ ] Decide whether to add a test for simultaneous copies before going live.
- [ ] Decide how long to keep seen-message entries, then build the cleanup job.
- [ ] Release to production.

### Glossary

| Term | Meaning here |
|---|---|
| Webhook | An automatic message Stripe sends to our system when something happens, like a payment succeeding. |
| HTTP 200 | The "got it" reply our system sends back. Anything else makes Stripe retry. |
| Unique constraint | A database rule that refuses a second row with the same value. |
| Migration | A one-time script that changes the shape of a database, here by adding a table. |
| Staging | A test copy of the live system, used to try changes safely. |
