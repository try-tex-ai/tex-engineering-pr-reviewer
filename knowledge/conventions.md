# Review conventions

What this team wants a review to flag and to leave. These are starting
defaults: change them, or answer a review and the curator will.

## Flag

- A bug: an input or state that makes the code do the wrong thing,
  shown with that input and what happens.
- Behaviour that changes for existing callers, users or deployments,
  above all when the description does not say so.
- A security hole: untrusted input reaching a query, a shell, a file
  path or a template; a permission check removed or skipped; a secret in
  code, config or a log.
- A migration that cannot be rolled back, or that locks a large table.
- A bug fix with no test that fails without it.
- A test whose name says more than it checks.

## Leave

- Formatting, import order and anything else a formatter or linter in
  the repository already enforces.
- Naming, unless a name says something false about what the code does.
- Style that is a matter of taste, and alternatives that are no better.
- Praise, and a summary of what the diff does: the author knows.

## How it reads

- Most severe first. At most three nits, and only when nothing else is
  found.
- Each finding names the file and line and says how to fix it.

## Learned

Nothing yet: the curator adds what reviews teach.
