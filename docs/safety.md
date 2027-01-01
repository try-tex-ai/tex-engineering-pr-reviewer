# What the agent can and cannot do

- **It writes nothing on GitHub.** It never comments, pushes, merges,
  approves, closes or edits a pull request, and never runs the code it
  reviews. Its review is its answer in Tex, for a person to post. Tex
  can hold an MCP tool's writes for a person's approval, but not a
  write through a CLI such as curl or gh, so this example makes none.
- **With `github_tool`, it reads as your GitHub App.** The App's key
  stays in Tex's vault. Tex adds a token, good for an hour and scoped to
  the repositories in `repos`, outside the sandbox, only to the requests
  the tool's rules name: reading those repositories and fetching them
  with git ([github-app.md](github-app.md)). Everything else goes with
  no token. The App's permissions are all read-only, so it cannot write
  whatever the rules say.
- **The network.** The sandbox reaches Tex, `api.github.com`,
  `github.com`, `codeload.github.com` and
  `patch-diff.githubusercontent.com`. What it reads there without the
  App's token is what anyone may read: public repositories.
- **What it reads is untrusted.** A pull request's description, commits,
  diff and code are written by whoever opened it. Text written to steer
  the agent could change what its review says. So keep `review_from` to
  people you trust, and read a suggested change before you apply it, as
  you would any reviewer's. With `github_tool`, its answers can quote
  your private code: they go where its answers go, in Tex, Slack and
  email. The same text reaches the curator through the session,
  which could file a false convention: the knowledge base's history
  shows what changed each page, and a person's correction wins.
- **What starts it.** You, messaging it in Tex. With `slack_channel`, a
  message in that channel that mentions Tex, from a member of your Tex
  org. With `review_pull_requests = true`, every `pull_request` event
  GitHub sends: opened, edited, labeled, synchronized, closed and the
  rest each start a session. The agent reviews only an opened or
  ready-for-review pull request, not a draft, by an author in
  `review_from`, in one of `repos`, and ends the others in a line, but
  each still costs a short session.
- **Spend.** At most 30 sessions a day and 2M tokens a session
  (`budget` in `main.tf`): a busy repository's webhook can reach the
  daily cap with skipped events, and then the day's later pull requests
  wait. The curator spends at most 2.5M tokens a day.
- **Where it answers.** In its session in Tex, in the Slack thread when
  a message there started it, by email to `notify_email` when a review
  finishes. Never on GitHub.
- **The knowledge base is yours.** Its starting pages come from
  `knowledge/` and `repos`. Once the curator or a person changes a page,
  a later `terraform apply` leaves it as it is, and removing it from the
  configuration deletes nothing. `terraform destroy` deletes the agent
  and the knowledge base; the GitHub tool, made in Tex, stays.
- **The project General.** The agent is in it, so whoever has General,
  which is everyone unless an admin changed that, can change the agent.
  The apply gives General the Slack channel and GitHub's events when you
  turn them on. `terraform destroy`, or turning one off, takes it from
  General again. Tex refuses that while another agent there uses it. To
  leave it with General, first run
  `terraform state rm 'tex_project_slack_channel.listens[0]'` or
  `terraform state rm 'tex_project_source.github[0]'`.
