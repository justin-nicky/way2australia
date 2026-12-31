resource "aws_ssm_document" "deploy" {
  name            = "w2a-deploy"
  document_type   = "Command"
  document_format = "JSON"

  content = jsonencode({
    schemaVersion = "2.2"
    description   = "Deploy one Way2Australia API image by commit SHA"
    parameters = {
      Sha = {
        type           = "String"
        description    = "40-character commit SHA"
        allowedPattern = "^[0-9a-f]{40}$"
      }
      RestoreStopped = {
        type          = "String"
        description   = "Whether the instance was stopped before this deployment"
        allowedValues = ["true", "false"]
      }
    }
    mainSteps = [
      {
        action = "aws:runShellScript"
        name   = "deploy"
        inputs = {
          timeoutSeconds = "3600"
          runCommand = [
            "/opt/w2a/w2a deploy --sha {{ Sha }} --restore-stopped {{ RestoreStopped }}"
          ]
        }
      }
    ]
  })
}
