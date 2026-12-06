# Raw notes from the build session (input for the explainer)

Goal from user: "Stop customers getting charged twice / getting two 'payment received' emails when Stripe retries a webhook."

What was built:
- New table `processed_events` (column `event_id` with UNIQUE constraint, `received_at`).
- `webhooks/stripe_handler.py`: on `payment_intent.succeeded`, handler first tries INSERT of event_id into processed_events. If insert fails with unique violation -> log "duplicate event skipped" and return HTTP 200 without sending email or updating order. Otherwise mark order paid, enqueue receipt email, return 200.
- Returning 200 on duplicates is deliberate: Stripe keeps retrying for up to 3 days on any non-2xx.
- Migration `migrations/0042_processed_events.py`.
- Considered Redis SETNX instead of DB table; rejected because Redis is not persistent in our setup and a restart would forget seen events.

Tests:
- tests/test_stripe_webhook.py::test_first_event_marks_paid PASSED
- tests/test_stripe_webhook.py::test_duplicate_event_ignored PASSED (sends same event twice, asserts 1 email queued)
- tests/test_stripe_webhook.py::test_invalid_signature_rejected PASSED
- 3 passed in 0.41s
- NOT tested: two copies arriving at the exact same moment (concurrency). DB unique constraint should handle it but no test.
- NOT done: cleanup job for old rows in processed_events (table grows forever).
- Not deployed. Needs migration run on staging.
