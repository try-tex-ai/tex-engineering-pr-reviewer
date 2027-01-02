# Reading private repositories as your GitHub App

Without a GitHub tool, the agent reads public pull requests. To have it
read your private repositories, give your Tex org a GitHub tool backed by
a GitHub App you own, with read-only permissions. It reads as the App,
never as a person, and the App's key stays in Tex's vault: the sandbox
never holds a token. The agent still writes nothing on GitHub: its
review is its answer in Tex, for a person to post.

Make the tool in Tex as below, or as a `tex_tool` with a `github-app`
credential (provider 0.6.0 or later). `github_tool` names it.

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
| Pull requests | Read-only |
| Metadata | Read-only |

Every permission read-only: the App cannot write anything on GitHub,
whatever the agent is told. Create it, copy its **Client ID**, and under Private
keys **Generate a private key**: a `.pem` file downloads.

## 2. Install it

**Install App**, your organization, **Only select repositories**, the
repositories in `repos` and no others. The page you land on ends in
`/installations/<id>`: that number is the installation id.

## 3. Make the tool in Tex

In Tex, **Org settings, Tools, New tool**, a service the agent's CLIs call. The rules
below are for one repository, `acme/app`; repeat each rule for every
repository in `repos`.

- **Name:** `github-reviews`, which `github_tool` names.
- **Hosts:** the requests Tex sends with the App's token:

  ```text
  api.github.com others anonymous
  GET /repos/acme/app/**
  github.com basic x-access-token others anonymous
  GET /acme/app.git/info/refs
  POST /acme/app.git/git-upload-pack
  GET /acme/app/pull/*
  ```

  That is reading the repository and its pull requests, fetching it with
  git, and its pull requests' `.diff`. Any other request goes with no
  token, as anyone's would: it can read public repositories, and every
  write fails.
- **Allow:** `*.githubusercontent.com`
- **Credential:** a GitHub App, with token URL
  `https://api.github.com/app/installations/<installation id>/access_tokens`,
  the App's Client ID, and as token scopes the names of the repositories
  in `repos` without their owner (`app` for `acme/app`), so each
  session's token reaches those repositories and no other the App is
  installed on.

Save, then on the tool's page paste the whole `.pem` under **Private
key** and save. Delete the downloaded file.

The same tool through Tex's API, with an admin's token:

```sh
curl -X PUT https://app.trytex.ai/v1/mcp-servers/github-reviews \
  -H "Authorization: Bearer $TEX_API_KEY" -H 'Content-Type: application/json' \
  -d @- <<'TOOL'
{
  "cli": {
    "hosts": [
      {"host": "api.github.com", "others": "anonymous", "requests": [
        {"method": "GET", "path": "/repos/acme/app/**"}]},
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

Either way, then open Org settings, Roles in Tex and, under **What roles may
use**, give the tool to member, which is everyone. An agent uses only what
a role that has its project may use. Whoever has the tool may put it in
agents of their own, which then read these repositories too. To keep that
to fewer people, give it to another role that has the project General.

## 4. Point the agent at it

```hcl
github_tool = "github-reviews"
```

and `terraform apply`. The agent then reads that repository's pull
requests as the App.
