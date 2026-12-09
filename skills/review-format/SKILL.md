---
name: review-format
description: How a pull request review reads. Use for every review, posted or not.
---

# Review format

A review is read by the author between other work. Lead with what
matters, make every finding checkable, and stop.

## Shape

```markdown
**2 findings** in "Short title of the PR" (owner/name#123, at abc1234).

1. **Bug** `app/billing/refund.rb:42`: `amount` is now in cents, but
   `PartialRefund#call` (`app/billing/partial_refund.rb:18`) still
   passes dollars, so a $12.50 partial refund sends 12 cents. Convert in
   `PartialRefund`, or take `Money` here. A test refunding half of an
   order would have caught it.

2. **Risk** `db/migrate/20261201_add_index.rb:4`: `add_index` on
   `events` without `algorithm: :concurrently` locks writes for the
   whole build; `events` is the largest table (repos/acme/app.md).

Checked: the diff, and in the checkout the callers of `Refund#call` and
`test/billing/`. Did not read: `docs/`.
```

- **First line:** the count of findings, the title, the pull request and
  the commit reviewed. With none, `Nothing to flag in "<title>"
  (<ref>, at <sha>).` and one line saying what you checked.
- **Each finding:** a number, its severity, `path:line` on the new side
  of the diff, then what goes wrong, the input or state that makes it go
  wrong, what happens then, and the fix. Cite a knowledge base page or a
  file and line for each fact you did not see in the diff.
- **Severity:** **Bug** (wrong for some input today), **Risk** (wrong
  under load, in production data, on a rollback or for a caller you
  can name), **Nit** (only what the conventions ask for; at most three,
  and only when there is nothing above).
- **Checked:** one line naming what you read besides the diff, and what
  you did not read on a large pull request.

## Rules

- Most severe first. Never more than ten findings: keep the ten that
  cost most.
- No praise, no summary of the diff, no "consider" without a reason, no
  questions the code can answer.
- A suggested change is a short code block, never a whole file.
- Under 400 words, findings included.
- Say "I think" only when you could not check it, and say what would
  settle it.
