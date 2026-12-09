# What the agent can and cannot do

- **It changes no code.** It never pushes, merges, approves, requests
  changes, closes or edits a pull request, and never runs the code it
  reviews. Without `github_tool` it holds no token at all, and its
  review is its answer in Tex.
- **With `github_tool`, it posts reviews as your GitHub App.** The App's
  key stays in Tex's vault. Tex adds a token, good for an hour and scoped
  to the repositories in `repos`, outside the sandbox, and only to the
  requests the tool's rules name: reading those repositories, fetching
  them with git and posting reviews ([github-app.md](github-app.md)).
  Everything else goes with no token. The App's permissions (Contents
  read-only) mean it cannot push or merge whatever the rules say.
- **What Tex does not enforce.** The rules name paths, so a review
  posted through them could approve or request changes, on any pull
  request in those repositories. Posting only comments is what
  `review.py` and the instructions do, not a wall.
- **The network.** The sandbox reaches Tex, `api.github.com`,
  `github.com`, `codeload.github.com` and
  `patch-diff.githubusercontent.com`. What it reads there without the
  App's token is what anyone may read: public repositories.
- **What it reads is untrusted.** A pull request's description, commits,
  diff and code are written by whoever opened it. Text written to steer
  the agent could change what its review says, and with `github_tool`
  the review is posted where people read it, or could even approve a
  pull request. It could also copy what it read in one of your
  repositories into a review on another. So install the App only on the
  repositories in `repos`, keep `review_from` to people you trust, and
  read a suggested change before you apply it, as you would any
  reviewer's. The same text reaches the curator through the session,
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
  wait. The curator spends at most 2M tokens a day.
- **Where it answers.** In its session in Tex, in the Slack thread when
  a message there started it, by email to `notify_email` when a review
  finishes, and with `github_tool`, on the pull request.
- **The knowledge base is yours.** Its starting pages come from
  `knowledge/` and `repos`. Once the curator or a person changes a page,
  a later `terraform apply` leaves it as it is, and removing it from the
  configuration deletes nothing. `terraform destroy` deletes the agent
  and the knowledge base; the GitHub tool, made in Tex, stays.
