# Pull request reviewer

An engineering agent that reviews pull requests the way your most
careful reviewer does: it reads the diff and the code around it, and
flags what would break, each with the file, the line and a case that
fails, and leaves out the rest. When someone answers a review ("that's
on purpose, the client retries"), a curator files it in the team's
conventions, so the next review knows. It runs on
[Tex](https://trytex.ai), defined here as Terraform.

## Try it on a public pull request

You need a Tex org and [Terraform](https://developer.hashicorp.com/terraform/install) 1.11 or later.
To run an agent, the org also needs credit (Org settings, Billing, from $5).
Model tokens can go on your own API key instead (Org settings, Model keys), but
run minutes still use credit.

1. In Tex, as an admin, open Org settings, API tokens, and make a token.
2. Apply it as it is. Nothing runs until you message the agent, and it
   needs no GitHub access for public repositories:

   ```sh
   git clone https://github.com/try-tex-ai/tex-engineering-pr-reviewer
   cd tex-engineering-pr-reviewer
   export TEX_API_KEY=...   # the token
   terraform init
   terraform apply
   ```

   The plan warns that the project General does not have the knowledge base
   yet. The same apply gives it.

   Applied an earlier copy? After you pull, run `terraform init` once,
   then apply.

3. In Tex, open pr-reviewer and send it
   `Review https://github.com/sinatra/sinatra/pull/2114`.
   Sinatra merged that pull request and later reverted it, because an app
   mounted at a path no longer answered at that path.

## Use it on your repositories

```sh
cp terraform.tfvars.example terraform.tfvars
```

Then set:

- **`repos`:** your repositories, as `owner/name`. Each gets a page in
  the knowledge base, which the curator fills in from reviews.
- **`github_tool`:** your Tex org's GitHub tool, backed by a read-only
  GitHub App you make, so the agent reads private repositories.
  [docs/github-app.md](docs/github-app.md) walks through it.
- **`review_pull_requests = true`:** a review when a pull request is
  opened or marked ready, from authors in `review_from`. In Tex, as an
  admin, open Org settings, GitHub, set a webhook secret and copy the
  webhook's address. On each repository in GitHub, **Settings, Webhooks,
  Add webhook**: that address as the Payload URL, content type
  `application/json`, the same secret, and **Let me select individual
  events**, Pull requests only. In Tex's Org settings, Roles, under **What
  roles may use**, give GitHub's events to member, which is everyone: a
  member may then start agents of their own on them.
- **`slack_channel`:** the channel's id. Install Tex's Slack app in
  Org settings, Slack. On that page, under **Channels**, add the channel and
  give it to member, which is everyone: a member may then have agents of
  their own listen there. In Slack, `/invite @Tex` to the channel. A
  message that mentions Tex
  with a pull request's link starts a review, answered in its thread.
  Only members of your Tex org, matched by their Slack email, can start
  one, and when several agents listen in the channel, the word after the
  mention names the agent.
- **`notify_email`:** members emailed when a review finishes.

Edit `conventions.md` in the knowledge base to say what your team
flags and what it leaves, or let the curator learn it from your answers.

## Sample

The agent's answer to the message above, from a real run on 2026-12-17.
It posted nothing on GitHub. […] marks what we cut.

> **2 findings** in "`PATH_INFO` can never be empty." (sinatra/sinatra#2114, at 163aab8). This PR is already merged, so these would be follow-ups.
>
> 1. **Risk** `lib/sinatra/base.rb:1101`: removing `route = '/' if route.empty? && …` breaks `get '/'` for any app mounted under a path. Rack's own `Rack::URLMap` (used by `map` in `config.ru`, and documented in `README.md:2711`) splits the request so that `PATH_INFO` is whatever comes after the mount point. For `GET /a` under `map('/a') { run App }`, that leaves `SCRIPT_NAME="/a"` and `PATH_INFO=""`.
>    - **Before:** `""` was treated as `/`, so `get '/'` answered.
>    - **Now:** the pattern `/` doesn't match `""`, so `GET /a` returns 404. Only `/a/` still works.
>
>    So the title is true when a server talks to the app directly, but not behind Rack's own routing. The description ("Fixes #2113") doesn't mention this, and the CHANGELOG line doesn't say that `/mount` stops matching `get '/'`.
>
>    Fix: keep the fallback but drop the setting:
>    ```ruby
>    route = '/' if route.empty?
>    ```
>    If dropping that fallback is the intent, say so in the CHANGELOG under a breaking-change heading.
>
>    I couldn't read rack's `urlmap.rb` here (fetch refused), so the `PATH_INFO=""` behaviour is from my memory of rack 3, not from code I saw. A test in `test/routing_test.rb` would settle it: mount an app with `get('/')` via `Rack::Builder` + `map('/test')` and request `/test`. The test at `test/routing_test.rb:1595` almost does this already, but it only requests `/test/foo`.
>
> 2. **Risk** `test/routing_test.rb:245`: both empty-`PATH_INFO` tests are deleted and nothing replaces them. […] The test from finding 1 would cover it without going through Lint. Also, anyone who calls `settings.empty_path_info?` without having `set` it now gets `NoMethodError`, because the default `set :empty_path_info, nil` is gone (`lib/sinatra/base.rb:2003`).
>
> Checked: the diff; in the checkout, `process_route` and `route` in `lib/sinatra/base.rb`, the routing tests, `rack-protection/` (it handles empty `PATH_INFO` in `path_traversal.rb:17`), and the README's mounting docs.

## How it works

```text
main.tf                          the knowledge base, its curator and the agent
variables.tf                     repos, the GitHub tool, the webhook, Slack, email
agents/pr-reviewer.md            the agent's instructions
skills/review-format/            Markdown: how a review reads
skills/github-pr/fetch.sh        Bash: the pull request's details, diff and a checkout of its head
skills/github-pr/diff.py         Python: the diff's files and line numbers, to cite
knowledge/                       the knowledge base's starting pages: conventions, one page a repository
docs/github-app.md               the read-only GitHub App and Tex tool for private repositories
```

The agent reads the knowledge base at `/knowledge_base` and never writes
it: the curator does, after each session. The starting pages are a seed:
once the curator or a person changes one, a later `terraform apply`
leaves it as it is. A repository added to `repos` later gets its page, and
the curator adds it to `index.md` once it has changed that page.

Each skill loads read-only, as a Claude Code, Codex or Pi skill. The sandbox
has bash, git, curl and Python 3.

## What it is not

It reviews; it does not fix, approve, merge or comment. Its review is
its answer in Tex, in Slack or by email, for a person to post: Tex can
hold an MCP tool's writes for a person's approval, but not a write
through a CLI, so this example makes none. It never runs the code it
reviews, so it finds what reading finds: it will not catch what only a
test run shows, and your CI still has to pass.

[docs/safety.md](docs/safety.md) says what the agent can reach and spend.

## License

MIT
