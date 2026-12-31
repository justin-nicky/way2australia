locals {
  deploy = jsondecode(file("${path.module}/../deploy.json"))

  name_prefix = "w2a"

  anthropic_parameter = "/w2a/prod/anthropic-api-key"
  password_parameter  = "/w2a/prod/basic-auth-hash"

  github_oidc_sub = "repo:justin-nicky@41835541/way2australia@1415386359:environment:production"
  github_oidc_aud = "sts.amazonaws.com"

  alarm_names = [
    "w2a-api-down",
    "w2a-status-check",
    "w2a-http-500",
    "w2a-generation-stall",
  ]
}
