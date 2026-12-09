# Posting reviews as your GitHub App

Without a GitHub tool, the agent reads public pull requests and answers
in Tex. To have it read your private repositories and post each review
on the pull request, give your Tex org a GitHub tool backed by a GitHub
App you own. Reviews then come from the App (`<your app>[bot]`), never
from a person's account, and the App's key stays in Tex's vault: the
sandbox never holds a token.

The tool is made in Tex, not in this Terraform, since the provider does
not yet take a GitHub App's key. `github_tool` names it.

## 1. Create the App

On GitHub, your organization's **Settings, Developer settings, GitHub
Apps, New GitHub App**:

| Field | Value |
|---|---|
| GitHub App name | your choice, such as `Acme Reviews` |
| Homepage URL | your site |
| Webhook, Active | **off**: Tex calls GitHub; the App gets no events |
| Where can this GitHub App be installed? | Only on this account |

Repository permissions, everything else at No access:

| Permission | Access |
|---|---|
| Contents | Read-only |
| Pull requests | Read and write |
| Metadata | Read-only |

With Contents read-only, the App cannot push or merge, whatever the
agent is told. Create it, copy its **Client ID**, and under Private
keys **Generate a private key**: a `.pem` file downloads.

## 2. Install it

**Install App**, your organization, **Only select repositories**, the
repositories in `repos` and no others. The page you land on ends in
`/installations/<id>`: that number is the installation id.

## 3. Make the tool in Tex

In Tex, **Tools, New tool**, a service the agent's CLIs call. The rules
below are for one repository, `acme/app`; repeat each rule for every
repository in `repos`.

- **Name:** `github-reviews`, which `github_tool` names.
- **Hosts:** the requests Tex sends with the App's token:

  ```text
  api.github.com others anonymous
  GET /repos/acme/app/**
  POST /repos/acme/app/pulls/*/reviews
  github.com basic x-access-token others anonymous
  GET /acme/app.git/info/refs
  POST /acme/app.git/git-upload-pack
  GET /acme/app/pull/*
  ```

  That is reading the repository and its pull requests, fetching it with
  git, its pull requests' `.diff`, and posting reviews. Any other request
  goes with no token, as anyone's would: it can read public repositories,
  and every write fails.
- **Allow:** `*.githubusercontent.com`
- **Credential:** a GitHub App, with token URL
  `https://api.github.com/app/installations/<installation id>/access_tokens`,
  the App's Client ID, and as token scopes the names of the repositories
  in `repos` without their owner (`app` for `acme/app`), so each
  session's token reaches those repositories and no other the App is
  installed on.

Save, then on the tool's page paste the whole `.pem` under **Private
key** and save. Delete the downloaded file.

What the rules cannot hold back: they name paths, not what a request
asks for. A review the agent posts through them could approve or request
changes, though `review.py` and its instructions post only comments, and
it could go on any pull request in those repositories. If your branch
protection counts approvals, an approval from the App would count; the
instructions forbid one, and text in a pull request written to steer the
agent is how one could come about (docs/safety.md).

The same tool through Tex's API, with an admin's token:

```sh
curl -X PUT https://app.trytex.ai/v1/mcp-servers/github-reviews \
  -H "Authorization: Bearer $TEX_API_KEY" -H 'Content-Type: application/json' \
  -d @- <<'TOOL'
{
  "cli": {
    "hosts": [
      {"host": "api.github.com", "others": "anonymous", "requests": [
        {"method": "GET", "path": "/repos/acme/app/**"},
        {"method": "POST", "path": "/repos/acme/app/pulls/*/reviews"}]},
      {"host": "github.com", "auth": {"basic": "x-access-token"}, "others": "anonymous", "requests": [
        {"method": "GET", "path": "/acme/app.git/info/refs"},
        {"method": "POST", "path": "/acme/app.git/git-upload-pack"},
        {"method": "GET", "path": "/acme/app/pull/*"}]}
    ],
    "allow": ["*.githubusercontent.com"]
  },
  "credential": {
    "kind": "github-app",
    "token_url": "https://api.github.com/app/installations/<installation id>/access_tokens",
    "client_id": "<Client ID>",
    "scopes": ["app"]
  }
}
TOOL
curl -X PUT https://app.trytex.ai/v1/mcp-servers/github-reviews/credential \
  -H "Authorization: Bearer $TEX_API_KEY" -H 'Content-Type: application/json' \
  --data-binary @<(python3 -c 'import json,sys; print(json.dumps({"value": open(sys.argv[1]).read()}))' app.pem)
```

## 4. Point the agent at it

```hcl
github_tool = "github-reviews"
```

and `terraform apply`. The next review it does is posted on the pull
request.
