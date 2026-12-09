terraform {
  required_version = ">= 1.11"
  required_providers {
    tex = {
      source  = "try-tex-ai/tex"
      version = "~> 0.5"
    }
  }
}

provider "tex" {
  url = "https://app.trytex.ai"
  # api_key comes from TEX_API_KEY: an admin's API token, from Settings.
}
