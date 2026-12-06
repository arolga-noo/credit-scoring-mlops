variable "env" {}

resource "yandex_storage_bucket" "models" {
  bucket = "credit-scoring-models-${var.env}"
  folder_id = var.folder_id
  default_storage_class = "STANDARD"
}

resource "yandex_storage_bucket" "data" {
  bucket = "credit-scoring-data-${var.env}"
  folder_id = var.folder_id
}