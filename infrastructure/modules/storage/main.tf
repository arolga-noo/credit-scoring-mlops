terraform {
  required_providers {
    yandex = {
      source = "yandex-cloud/yandex"
    }
  }
}

variable "env" {}

variable "folder_id" {
  description = "Yandex Cloud folder ID"
  type        = string
}

resource "yandex_storage_bucket" "models" {
  bucket                = "credit-scoring-models-${var.env}"
  folder_id             = var.folder_id
  default_storage_class = "STANDARD"
}

resource "yandex_storage_bucket" "data" {
  bucket    = "credit-scoring-data-${var.env}"
  folder_id = var.folder_id
}

output "models_bucket" {
  value = yandex_storage_bucket.models.bucket
}

output "data_bucket" {
  value = yandex_storage_bucket.data.bucket
}