variable "env" {}

# Создаем группу алертов (в реальном облаке тут были бы настройки Prometheus/Grafana)
resource "yandex_monitoring_alarm" "cpu_usage" {
  name        = "cpu-usage-alert-${var.env}"
  description = "Alert if CPU usage is too high"
}