locals {
  skills = ["review-format", "github-pr"]

  skill_files = {
    for s in local.skills : s => {
      for f in fileset("${path.module}/skills/${s}", "**") :
      f => file("${path.module}/skills/${s}/${f}")
    }
  }

  executable = {
    "github-pr" = ["fetch.sh", "diff.py"]
  }
}

resource "tex_knowledge_base" "engineering" {
  name        = "${var.name_prefix}${var.knowledge_base}"
  description = "How this team reviews code: what to flag and what to leave, and what each repository's reviews have taught."
  guidance    = file("${path.module}/knowledge-base-guidance.md")

  curator {
    model          = var.curator_model
    tokens_per_day = 2500000
  }

  # Starting pages. Once the curator or a person changes one, it is
  # theirs: a later apply leaves it as it is.
  seed = merge(
    {
      "conventions.md"  = file("${path.module}/knowledge/conventions.md")
      "repos/README.md" = file("${path.module}/knowledge/repos/README.md")
      "index.md" = templatefile("${path.module}/knowledge/index.md.tftpl", {
        repos = var.repos
      })
    },
    {
      for r in var.repos :
      "repos/${lower(r)}.md" => templatefile("${path.module}/knowledge/repos/repo.md.tftpl", { repo = r })
    },
  )
}

# An agent reads only what its project has. General is the project of an
# agent that names none.
resource "tex_project_knowledge_base" "engineering" {
  project        = "general"
  knowledge_base = tex_knowledge_base.engineering.name

  lifecycle {
    create_before_destroy = true
  }
}

# A role that has General must have GitHub's events first (README.md).
resource "tex_project_source" "github" {
  count   = var.review_pull_requests ? 1 : 0
  project = "general"
  source  = "github"

  lifecycle {
    create_before_destroy = true
  }
}

# A role that has General must have the channel first (README.md).
resource "tex_project_slack_channel" "listens" {
  count   = var.slack_channel == null ? 0 : 1
  project = "general"
  channel = var.slack_channel

  lifecycle {
    create_before_destroy = true
  }
}

resource "tex_agent" "pr_reviewer" {
  name           = "${var.name_prefix}pr-reviewer"
  model          = var.model
  knowledge_base = tex_project_knowledge_base.engineering.knowledge_base
  instructions = templatefile("${path.module}/agents/pr-reviewer.md", {
    repos       = var.repos
    github      = var.github_tool != null
    webhook     = var.review_pull_requests
    review_from = var.review_from
  })

  dynamic "trigger" {
    for_each = tex_project_source.github
    content {
      webhook = "${trigger.value.source}:pull_request"
    }
  }

  dynamic "trigger" {
    for_each = tex_project_slack_channel.listens
    content {
      slack = trigger.value.channel
    }
  }

  dynamic "tools" {
    for_each = var.github_tool == null ? [] : [var.github_tool]
    content {
      mcp = [{ server = tools.value }]
    }
  }

  # GitHub's API, git and the public diffs. With github_tool set, Tex's
  # proxy adds the App's read-only token to the requests the tool names;
  # without it, these requests go with no token, as anyone's would.
  sandbox {
    egress = [
      "api.github.com",
      "github.com",
      "codeload.github.com",
      "patch-diff.githubusercontent.com",
    ]
  }

  budget {
    sessions_per_day   = 30
    tokens_per_session = 2000000
    max_turns          = 80
  }

  dynamic "notify" {
    for_each = length(var.notify_email) > 0 ? [var.notify_email] : []
    content {
      email {
        to = notify.value
        on = ["finished", "failed", "needs_you"]
      }
    }
  }

  dynamic "skill" {
    for_each = local.skills
    content {
      name       = skill.value
      files      = local.skill_files[skill.value]
      executable = lookup(local.executable, skill.value, null)
    }
  }
}

output "agent" {
  description = "The agent to message, or to mention in the Slack channel."
  value       = tex_agent.pr_reviewer.name
}
