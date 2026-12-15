terraform {
  required_providers {
    yandex = {
      source  = "yandex-cloud/yandex"
      version = "~> 0.130"
    }
  }

  backend "s3" {
    endpoint = "storage.yandexcloud.net"
    bucket   = "credit-scoring-terraform-state"
    region   = "ru-central1"
    key      = "production/terraform.tfstate"
  }
}

provider "yandex" {
  cloud_id  = var.cloud_id
  folder_id = var.folder_id
  zone      = var.zone
}

module "network" {
  source = "../../modules/network"
  env    = var.environment
}

module "kubernetes" {
  source     = "../../modules/kubernetes"
  env        = var.environment
  network_id = module.network.network_id
  subnet_id  = module.network.subnet_id
  folder_id  = var.folder_id
}

module "storage" {
  source    = "../../modules/storage"
  env       = var.environment
  folder_id = var.folder_id
}

module "monitoring" {
  source = "../../modules/monitoring"
  env    = var.environment
}