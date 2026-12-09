This knowledge base is how this team reviews code, kept so the pull
request reviewer flags what the team would and leaves what it would not.

- `conventions.md`: what to flag and what to leave, each a line, with
  the session or person that taught it and the date. When a person
  answers a review ("that's on purpose", "this is the formatter's job",
  "you missed the lock"), turn it into a convention, stated generally
  enough to apply to the next pull request, and file it under the right
  heading. A convention a person later overrides is struck through with
  the date, not deleted.
- `repos/<owner>/<name>.md`: one page a repository. What the code does,
  how it is tested, its conventions that differ from the team's, the
  parts where mistakes have cost most, and who to ask. Fill it from what
  reviews found and people said.
- `index.md` lists the pages, and the ten newest conventions.

Cite the session that taught each fact. When a person and a session
disagree, the person wins, and the page says so. Never copy code longer
than a few lines, a secret, a token or a customer's personal data into
a page.
