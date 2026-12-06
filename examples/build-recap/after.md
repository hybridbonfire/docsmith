# Repeat Stripe notifications now get skipped

Stripe sometimes sends the same "payment succeeded" notification more than once. Our system now remembers every notification it has handled and skips any repeat, so the customer gets one order update and one receipt email.

The code is written and its 3 tests pass. It is **not deployed**, and two gaps are open.

**What you need to decide:** approve the staging step, and decide whether the two gaps must close before release. The build notes name no owner and no date for these, so please set both.

## Why customers saw duplicates

Stripe tells our system about a successful payment by sending it a notification. Engineers call this notification a webhook.

Stripe expects a "success" reply to each notification. If it gets any other reply, it sends the same notification again, and it keeps trying for up to 3 days.

An inference from the original request, not a fact in the build notes: the old code treated every copy as a new payment. Each copy then updated the order and sent another "payment received" email.

## How the system spots a repeat

Every Stripe notification carries its own ID. Claude added a database table, `processed_events`, that stores each ID and the time it arrived.

The table has a rule that it never stores the same ID twice. Engineers call this rule a unique constraint. The code that receives notifications, called the handler, uses that rule as its test:

1. The handler tries to store the notification's ID before it does anything else.
2. If the database stores the ID, the notification is new. The handler marks the order paid and queues the receipt email.
3. If the database refuses the ID, the notification is a repeat. The handler writes "duplicate event skipped" to the log and changes nothing.
4. In both cases the handler replies "success" to Stripe.

```mermaid
sequenceDiagram
    participant S as Stripe
    participant H as Handler
    participant D as Database
    participant E as Email queue
    S->>H: sends "payment succeeded" notification
    H->>D: tries to store the notification ID
    alt ID is new
        D-->>H: stores the ID
        H->>D: marks the order paid
        H->>E: queues one receipt email
        H-->>S: replies "success" (HTTP 200)
    else ID is already stored
        D-->>H: refuses the repeated ID
        H->>H: logs "duplicate event skipped"
        H-->>S: replies "success" (HTTP 200)
    end
```

The diagram shows that a repeat stops at the database. It never reaches the order or the email queue.

One caveat on scope. The original request was to stop double charges and double emails. The build notes describe the fix as skipping the order update and the email, and they do not describe the charge itself. Ask the engineer to confirm that the repeated order update is what caused the double charge.

## Why a repeat still gets "success"

Replying "success" to a repeat looks odd, but it is deliberate. Stripe resends a notification after any reply that is not a success, for up to 3 days.

An error reply would therefore make Stripe send the same repeat again and again. A "success" reply (HTTP 200 in engineering terms) tells Stripe to stop.

## Why the IDs live in the database

Claude chose a database table over Redis, a fast in-memory store, because Redis does not keep its data through a restart in our setup. After a restart, Redis would forget every ID, and the next repeat would count as new.

The database keeps its data through a restart. A repeat that arrives after a restart still gets skipped.

The cost of this choice is that the table keeps every ID and nothing removes old ones yet. That is the second gap below.

## What the three tests prove

All 3 tests passed. This is the result recorded in the build notes:

```text
tests/test_stripe_webhook.py::test_first_event_marks_paid PASSED
tests/test_stripe_webhook.py::test_duplicate_event_ignored PASSED
tests/test_stripe_webhook.py::test_invalid_signature_rejected PASSED
3 passed in 0.41s
```

| Test | What it proves |
|---|---|
| `test_first_event_marks_paid` | A new notification marks the order paid. |
| `test_duplicate_event_ignored` | The same notification sent twice queues 1 email. |
| `test_invalid_signature_rejected` | A notification with an invalid signature is rejected. |

A signature is the mark that shows a notification really came from Stripe. That description is an inference, because the notes give only the test name.

These 3 tests are the only proof so far. The change is not deployed.

## Three things remain before release

| Open item | Status | What it means for you |
|---|---|---|
| Two copies arriving at the same moment | Not verified | The database rule should block the second copy. No test proves it. |
| Cleanup of old IDs | Not built | The table grows forever until a cleanup job exists. |
| Deployment | Not deployed | The database change must run on staging first. |

Staging is the test copy of the live system. The database change is a script, called a migration, that creates the new table.

Decisions for you:

1. Approve running the migration on staging.
2. Decide whether a same-moment test is required before release.
3. Decide whether the cleanup job must ship with this change or can follow later.

## Reference: what changed in the code

| Item | What it is |
|---|---|
| `processed_events` table | Columns `event_id` (unique) and `received_at`. |
| `webhooks/stripe_handler.py` | The handler, changed to check the ID on `payment_intent.succeeded`. |
| `migrations/0042_processed_events.py` | The migration that creates the table. |
| `tests/test_stripe_webhook.py` | The 3 tests listed above. |
