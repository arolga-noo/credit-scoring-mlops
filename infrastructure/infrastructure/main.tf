terraform {
  required_providers {
    yandex = {
      source = "yandex-cloud/yandex"
    }
  }
  
  # Настройка remote state (для продакшена)
  backend "s3" {
    endpoint   = "storage.yandexcloud.net"
    bucket     = "credit-scoring-terraform-state"
    region     = "ru-central1"
    key        = "terraform.tfstate"
    access_key = "YOUR_ACCESS_KEY"
    secret_key = "YOUR_SECRET_KEY"
  }
}

provider "yandex" {
  cloud_id  = var.cloud_id
  folder_id = var.folder_id
  zone      = var.zone
}

# Подключаем модули
module "network" {
  source = "./modules/network"
  env    = var.environment
}

module "kubernetes" {
  source     = "./modules/kubernetes"
  env        = var.environment
  network_id = module.network.network_id
}

module "storage" {
  source = "./modules/storage"
  env    = var.environment
}

module "monitoring" {
  source = "./modules/monitoring"
  env    = var.environment
}