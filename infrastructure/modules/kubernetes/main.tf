terraform {
  required_providers {
    yandex = {
      source = "yandex-cloud/yandex"
    }
  }
}

variable "env" {}
variable "network_id" {}
variable "subnet_id" {}
variable "folder_id" {}

variable "zone" {
  type    = string
  default = "ru-central1-a"
}

# Сервисные аккаунты для кластера и узлов
resource "yandex_iam_service_account" "cluster" {
  name = "k8s-cluster-sa-${var.env}"
}

resource "yandex_iam_service_account" "nodes" {
  name = "k8s-nodes-sa-${var.env}"
}

resource "yandex_resourcemanager_folder_iam_member" "cluster_editor" {
  folder_id = var.folder_id
  role      = "k8s.clusters.agent"
  member    = "serviceAccount:${yandex_iam_service_account.cluster.id}"
}

resource "yandex_resourcemanager_folder_iam_member" "nodes_editor" {
  folder_id = var.folder_id
  role      = "container-registry.images.puller"
  member    = "serviceAccount:${yandex_iam_service_account.nodes.id}"
}

# KMS-ключ для шифрования секретов кластера
resource "yandex_kms_symmetric_key" "kms_key" {
  name              = "k8s-kms-${var.env}"
  default_algorithm = "AES_128"
}

resource "yandex_kubernetes_cluster" "credit_scoring" {
  name       = "credit-scoring-${var.env}"
  network_id = var.network_id

  master {
    version   = "1.24"
    public_ip = true

    master_location {
      zone      = var.zone
      subnet_id = var.subnet_id
    }
  }

  service_account_id      = yandex_iam_service_account.cluster.id
  node_service_account_id = yandex_iam_service_account.nodes.id

  kms_provider {
    key_id = yandex_kms_symmetric_key.kms_key.id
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

    boot_disk {
      type = "network-ssd"
      size = 64
    }

    network_interface {
      subnet_ids = [var.subnet_id]
    }

    scheduling_policy {
      preemptible = var.env != "production"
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

    boot_disk {
      type = "network-ssd"
      size = 64
    }

    network_interface {
      subnet_ids = [var.subnet_id]
    }
  }

  scale_policy {
    fixed_scale {
      size = 1
    }
  }
}