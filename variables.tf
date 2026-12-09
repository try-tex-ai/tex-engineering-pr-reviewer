variable "repos" {
  description = "The GitHub repositories the agent reviews, as owner/name. Each gets a page in the knowledge base that the curator fills in from reviews: what the code is, how it is tested, where it breaks. Empty, it reviews any pull request someone sends it."
  type        = list(string)
  default     = []
  validation {
    condition     = alltrue([for r in var.repos : can(regex("^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", r))])
    error_message = "A repository is owner/name, such as sinatra/sinatra."
  }
  validation {
    condition     = length(distinct([for r in var.repos : lower(r)])) == length(var.repos)
    error_message = "Each repository once: GitHub's names ignore case."
  }
}

variable "github_tool" {
  description = "The name of your Tex org's GitHub tool, made in Tex with your GitHub App as in docs/github-app.md. Set, the agent reads private repositories the App is installed on and posts each review on the pull request as the App. Unset, it reads public repositories only and answers in Tex."
  type        = string
  default     = null
}

variable "review_pull_requests" {
  description = "Review each pull request when it is opened or marked ready for review, from GitHub's pull_request webhook. It needs your org's GitHub webhook in Tex's Settings and on the repositories (README.md). Off, the agent reviews only what someone sends it."
  type        = bool
  default     = false
}

variable "review_from" {
  description = "With review_pull_requests: whose pull requests are reviewed, by GitHub's author_association. A teammate whose membership of your GitHub organization is private shows as CONTRIBUTOR once they have commits in the repository, and as FIRST_TIME_CONTRIBUTOR or NONE before. On a private repository, where only people with access can open one, add those three; on a public one they include strangers."
  type        = list(string)
  default     = ["OWNER", "MEMBER", "COLLABORATOR"]
  validation {
    condition     = length(var.review_from) > 0 && alltrue([for a in var.review_from : contains(["OWNER", "MEMBER", "COLLABORATOR", "CONTRIBUTOR", "FIRST_TIME_CONTRIBUTOR", "FIRST_TIMER", "NONE"], a)])
    error_message = "Each is one of GitHub's author associations: OWNER, MEMBER, COLLABORATOR, CONTRIBUTOR, FIRST_TIME_CONTRIBUTOR, FIRST_TIMER or NONE."
  }
}

variable "slack_channel" {
  description = "A Slack channel's id, such as C0123ABCD. A message there that mentions Tex with a pull request's link starts a review, answered in its thread. Unset, you message the agent in Tex."
  type        = string
  default     = null
}

variable "notify_email" {
  description = "Members of your Tex org, by sign-in address, emailed when a review finishes. Empty, Tex emails no one."
  type        = list(string)
  default     = []
}

variable "knowledge_base" {
  description = "The knowledge base's name, after name_prefix."
  type        = string
  default     = "engineering"
}

variable "name_prefix" {
  description = "Put before the names of the knowledge base and the agent, such as \"test-\", to apply this beside another copy."
  type        = string
  default     = ""
}

variable "model" {
  description = "The agent's model."
  type        = string
  default     = "claude-opus-5-5"
}

variable "curator_model" {
  description = "The curator's model, which turns people's corrections into the team's conventions."
  type        = string
  default     = "claude-sonnet-5-5"
}
