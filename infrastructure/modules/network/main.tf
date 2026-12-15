terraform {
  required_providers {
    yandex = {
      source = "yandex-cloud/yandex"
    }
  }
}

variable "env" {}

variable "allowed_api_cidrs" {
  description = "CIDRs allowed to access Kubernetes API (6443)"
  type        = list(string)
  default     = ["10.0.0.0/24"]
}

resource "yandex_vpc_network" "network" {
  name = "credit-scoring-network-${var.env}"
}

resource "yandex_vpc_subnet" "subnet" {
  name           = "credit-scoring-subnet-${var.env}"
  zone           = "ru-central1-a"
  network_id     = yandex_vpc_network.network.id
  v4_cidr_blocks = ["10.0.0.0/24"]
}

resource "yandex_vpc_security_group" "k8s_sg" {
  name       = "k8s-security-group-${var.env}"
  network_id = yandex_vpc_network.network.id

  ingress {
    protocol       = "TCP"
    description    = "Kubernetes API (restricted)"
    port           = 6443
    v4_cidr_blocks = var.allowed_api_cidrs
  }

  ingress {
    protocol       = "TCP"
    description    = "HTTP"
    port           = 80
    v4_cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    protocol       = "ANY"
    description    = "Allow all outgoing"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

output "network_id" {
  value = yandex_vpc_network.network.id
}

output "subnet_id" {
  value = yandex_vpc_subnet.subnet.id
}

output "security_group_id" {
  value = yandex_vpc_security_group.k8s_sg.id
}