variable "env" {}
variable "network_id" {}

resource "yandex_kubernetes_cluster" "credit_scoring" {
  name       = "credit-scoring-${var.env}"
  network_id = var.network_id

  master {
    version = "1.24"
    public_ip = true
  }
}

# Группа узлов CPU (для инференса)
resource "yandex_kubernetes_node_group" "cpu_nodes" {
  cluster_id = yandex_kubernetes_cluster.credit_scoring.id
  name       = "cpu-nodes-${var.env}"

  instance_template {
    platform_id = "standard-v2"
    resources {
      memory = 8
      cores  = 4
    }
  }

  scale_policy {
    auto_scale {
      min     = 2
      max     = 10
      initial = 2
    }
  }
}

# Группа узлов GPU (для обучения)
resource "yandex_kubernetes_node_group" "gpu_nodes" {
  cluster_id = yandex_kubernetes_cluster.credit_scoring.id
  name       = "gpu-nodes-${var.env}"

  instance_template {
    platform_id = "gpu-standard-v3"
    resources {
      memory = 32
      cores  = 8
      gpus   = 1
    }
  }

  scale_policy {
    fixed_scale {
      size = 1
    }
  }
}