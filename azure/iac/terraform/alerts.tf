locals {
  server_error_threshold = 5
}

resource "azapi_resource" "action_group" {
  count = var.alert_email != "" ? 1 : 0

  type      = "Microsoft.Insights/actionGroups@2023-01-01"
  parent_id = azapi_resource.resource_group.id
  name      = "${local.base_name}-ag"
  location  = "global"
  tags      = local.tags
  body = {
    properties = {
      groupShortName = substr(replace(local.base_name, "-", ""), 0, 12)
      enabled        = true
      emailReceivers = [{ name = "operator", emailAddress = var.alert_email, useCommonAlertSchema = true }]
    }
  }
}

resource "azapi_resource" "server_error_alert" {
  count = var.alert_email != "" ? 1 : 0

  type      = "Microsoft.Insights/metricAlerts@2026-01-01"
  parent_id = azapi_resource.resource_group.id
  name      = "${local.base_name}-http-5xx"
  location  = "global"
  tags      = local.tags
  body = {
    properties = {
      description         = "Container App returned more than ${local.server_error_threshold} HTTP 5xx responses in 5 minutes."
      severity            = 2
      enabled             = true
      scopes              = [azapi_resource.container_app.id]
      evaluationFrequency = "PT1M"
      windowSize          = "PT5M"
      criteria = {
        "odata.type" = "Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria"
        allOf = [{
          criterionType   = "StaticThresholdCriterion"
          name            = "http-5xx"
          metricNamespace = "Microsoft.App/containerApps"
          metricName      = "Requests"
          dimensions      = [{ name = "statusCodeCategory", operator = "Include", values = ["5xx"] }]
          operator        = "GreaterThan"
          threshold       = local.server_error_threshold
          timeAggregation = "Total"
        }]
      }
      actions = [{ actionGroupId = azapi_resource.action_group[0].id }]
    }
  }
}
