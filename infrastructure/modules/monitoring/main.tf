terraform {
  required_providers {
    yandex = {
      source = "yandex-cloud/yandex"
    }
  }
}

variable "env" {}

resource "yandex_monitoring_dashboard" "credit_scoring" {
  name        = "credit-scoring-dashboard-${var.env}"
  description = "Dashboard for credit scoring service (${var.env})"
  title       = "Credit Scoring (${var.env})"
}

output "dashboard_id" {
  value = yandex_monitoring_dashboard.credit_scoring.id
}