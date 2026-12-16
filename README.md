# Credit Scoring MLOps

Промышленное развертывание кредитной скоринговой системы с полным MLOps-циклом.

## Стек
- **Модель:** PyTorch NN (59 → 64 → 32 → 1), экспорт в ONNX, оптимизация (квантование).
- **API:** FastAPI + ONNX Runtime + Redis (кеш) + Prometheus-метрики.
- **Мониторинг:** Prometheus, Grafana, Loki, Promtail, Alertmanager, Pushgateway.
- **Дрифт:** Evidently AI (data drift), performance decay, A/B-тестирование.
- **Оркестрация:** Kubernetes (манифесты), HPA, Istio (canary).
- **IaC:** Terraform (Yandex Cloud, модули: network, kubernetes, storage, monitoring).
- **CI/CD:** GitHub Actions (build → test → deploy → monitor, GHCR, security scanning, canary, rollback).
- **Автоматизация:** Airflow (DAG переобучения), Redis-кеш.

## Архитектура
┌─────────────┐ ┌──────────────┐ ┌─────────────┐
│ Frontend │────▶│ FastAPI API │────▶│ ONNX model │
│ (Streamlit)│ │ /predict │ │ (nn_model) │
└─────────────┘ └──────┬───────┘ └─────────────┘
│
┌──────▼───────┐
│ Redis cache │
└──────────────┘

Мониторинг: API /metrics ──▶ Prometheus ──▶ Grafana
Логи: stdout ──▶ Promtail ──▶ Loki ──▶ Grafana
Алерты: Prometheus rules ──▶ Alertmanager
Дрифт: Evidently ──▶ Pushgateway ──▶ Prometheus ──▶ Grafana
Переобучение: Airflow DAG ──▶ train_nn.py ──▶ validate ──▶ (деплой)


## Этапы

### Этап 1. Подготовка модели
- **ONNX-конвертация (CPU):** PyTorch ~0.043 с → ONNX ~0.015 с / 1000 инференсов, ускорение **~2.7–3.2x**.
- **Корректность:** разница предсказаний PyTorch vs ONNX = **0.000000**.
- **AUC:** PyTorch = 0.6099, ONNX = 0.6099.
- **Квантование (QInt8):** 9.19 КБ → 14.64 КБ (+59.2%), AUC 0.6099 → 0.6090. Для маленькой модели не даёт выигрыша — в продакшене рекомендуется обычный ONNX.
- **Pruning:** не делали (оптимизация закрыта квантованием).
- **GPU:** не тестировали (модель маленькая, CPU достаточно).
- **HTTP-нагрузочный тест:** 200 запросов к `/predict` ≈ 9.32 с, RPS ≈ 21 (с оговоркой про HTTP-оверхед).

Подробности — в `docs/benchmark_report.md`.

### Этап 2. Cloud Infrastructure as Code (Terraform)
- **Backend:** S3-совместимый (Yandex Object Storage), ключи берутся из окружения (`AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`), не из кода.
- **Сеть:** VPC + подсеть `10.0.0.0/24`, security group (Kubernetes API 6443 ограничен `allowed_api_cidrs`, по умолчанию `10.0.0.0/24`).
- **Kubernetes:** Managed Kubernetes, service accounts, KMS, master_location, node groups CPU (auto_scale 2–10) и GPU (fixed 1).
- **Storage:** buckets для моделей и данных.
- **Monitoring:** dashboard (алерты настраиваются в Yandex Monitoring вручную/через API — Terraform-ресурса для алертов нет).

### Этап 3. Контейнеризация и оркестрация
- **Dockerfile:** multi-stage (builder → dvc → runtime), DVC pull, non-root `appuser`, системные зависимости.
- **Frontend:** `Dockerfile.frontend` (Streamlit), отдельный образ.
- **K8s:** `deployment.yaml` (rolling update, ConfigMap+Secret, securityContext, пробы), `service.yaml`, `ingress.yaml`, `secret.yaml`, `networkpolicy.yaml`, `pdb.yaml`.

### Этап 4. CI/CD (GitHub Actions)
- `build-and-test.yml`: lint (flake8/black), SAST (bandit), pip-audit, pytest, сборка и push в GHCR, Trivy.
- `deploy-staging.yml`: `kubectl apply`, rollout status, smoke-тест `/metrics`.
- `deploy-production.yml`: ручной запуск, environment gate.
- `rollback.yml`: откат на ревизию.
- `canary-release.yml`: Istio canary (10/50/100%), `k8s/istio/`.

### Этап 5. Мониторинг и observability
- **Prometheus:** метрики API (`fastapi`), инфраструктуры (`cadvisor`), правила алертов (`monitoring/alerts.yml`).
- **Grafana:** datasources (Prometheus + Loki), дашборд «Credit Scoring API» (RPS, latency p95, errors, logs, drift share).
- **Loki + Promtail:** централизованные логи API.
- **Alertmanager:** маршрутизация алертов.
- **Grafana-managed alert:** «Error in API logs» (Loki).
- **Runbook:** `docs/runbook.md`.

### Этап 6. Мониторинг дрифта и управление моделями
- **Evidently AI:** `src/monitoring/drift.py`, отчёт `monitoring/reports/drift_report.html`, метрика `data_drift_share` в Prometheus (Pushgateway).
- **Performance decay:** `src/monitoring/performance.py` (AUC ref vs current).
- **A/B-тестирование:** варианты A (обычный ONNX) / B (квантованный) по хешу `user_id`, `src/monitoring/ab_test.py` (AUC A vs B).
- **Seldon Core / shadow deployment:** не реализовано (опционально).

### Этап 7. Пайплайн переобучения и автоматизация
- **Airflow DAG:** `airflow/dags/retraining_dag.py` — `check_drift` → `retrain_model`/`skip_retrain` → `validate_model`.
- **Airflow в docker-compose:** postgres-airflow, airflow-init, webserver (8081), scheduler.
- **HPA:** `k8s/hpa.yaml` (2–10 реплик по CPU/memory).
- **Redis-кеш:** сервис + кеширование в `app.py` (`cached: true` на повторном запросе).
- **Гео-репликация:** не реализовано (опционально, без кластера — только документация).

## Запуск

### Локально (venv)
```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-train.txt
python -m src.models.train_nn
python -m src.models.validate_onnx
python -m src.models.benchmark
python -m src.models.quantize
python -m src.models.load_test
```

### Docker Compose (весь стек)
```bash
docker compose up -d
```
- API: http://localhost:8000
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (admin/admin)
- Loki: http://localhost:3100
- Pushgateway: http://localhost:9091
- Airflow: http://localhost:8081 (admin/admin)

### Kubernetes
```bash
kubectl apply -f k8s/
kubectl apply -f k8s/istio/  # canary (опционально)
```

### Terraform (проверка)
```bash
cd infrastructure/environments/staging
terraform init -backend=false
terraform validate
```

## Переменные окружения (API)
MODEL_PATH - путь к ONNX-модели (по умолчанию models/nn_model.onnx).

REDIS_HOST / REDIS_PORT - адрес Redis (по умолчанию redis / 6379).

CACHE_TTL - TTL кеша в секундах (по умолчанию 300).

## Структура репозитория

├── src/
│   ├── api/app.py          # FastAPI + Redis + A/B
│   ├── models/             # architecture, train, validate, benchmark, quantize, load_test
│   ├── monitoring/         # drift, performance, ab_test
│   ├── data/validation.py
│   ├── features/build_features.py
│   └── frontend/app.py     # Streamlit
├── k8s/                    # deployment, service, ingress, secret, configmap, networkpolicy, pdb, hpa, istio/
├── infrastructure/         # Terraform: environments/{staging,production}, modules/{network,kubernetes,storage,monitoring}
├── monitoring/             # prometheus, alerts, alertmanager, promtail, loki/, grafana/
├── airflow/dags/           # retraining_dag.py
├── docs/                   # benchmark_report.md, runbook.md
├── models/                 # nn_model.onnx, nn_model.pth, preprocessor.pkl, quantized
├── data/                   # train/test (DVC)
├── .github/workflows/      # build-and-test, deploy-staging, deploy-production, canary-release, rollback
├── Dockerfile, Dockerfile.frontend, docker-compose.yml
└── requirements.txt, requirements-train.txt

