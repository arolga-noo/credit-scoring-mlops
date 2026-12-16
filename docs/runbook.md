# Runbook: Credit Scoring API

## Алерты

### HighErrorRate (5xx > 0.05/s, 2m)
**Симптом:** растёт доля 5xx ответов.
**Действия:**
1. Открыть Grafana → дашборд "Credit Scoring API" → панель "Predict Errors".
2. Посмотреть логи в Loki (панель "Logs (Loki)") - найти stack trace.
3. Проверить `/predict`: валидация входа, доступность модели.
4. Если ошибка в модели/препроцессоре — откатить деплой (`rollback.yml`).
5. Если ошибка в коде - hotfix + передеплой.

### HighLatency (p95 > 1s, 5m)
**Симптом:** запросы отвечают дольше 1 секунды.
**Действия:**
1. Проверить нагрузку (RPS) на панели "HTTP Requests Rate".
2. Проверить ресурсы пода (CPU/RAM) - `kubectl top pod`.
3. Если нехватка ресурсов - увеличить limits/requests или масштабировать (`replicas`).
4. Проверить, не деградировала ли модель (AUC/дрифт).

### ServiceDown (up == 0, 1m)
**Симптом:** Prometheus не может скрейпить API.
**Действия:**
1. Проверить статус пода: `kubectl get pods -l app=credit-scoring`.
2. Посмотреть логи: `kubectl logs deployment/credit-scoring-api`.
3. Проверить `livenessProbe`/`readinessProbe` — не в CrashLoop ли под.
4. Если под не стартует - проверить образ, `MODEL_PATH`, `preprocessor.pkl`.
5. При необходимости - откатить (`rollback.yml`).

## Логи (Loki)
- Дашборд Grafana → панель "Logs (Loki)".
- Фильтр: `{container="credit-scoring-mlops-api-1"}`.
- Поиск по ошибкам: `{container=~".*api.*"} |= "ERROR"`.

## Метрики (Prometheus)
- UI: http://localhost:9090
- Алерты: http://localhost:9090/alerts
- Метрики API: http://localhost:8000/metrics

## Grafana
- UI: http://localhost:3000 (admin/admin)
- Дашборд: "Credit Scoring API"

## Контакты
- ML-команда / on-call (указать при необходимости)

### Error in API logs (Grafana-managed)
**Симптом:** в логах API появились `ERROR`.
**Действия:**
1. Grafana → Alerting → Alert rules → "Error in API logs".
2. Explore → Loki → `{container="credit-scoring-mlops-api-1"} |= "ERROR"`.
3. Найти stack trace, проверить `/predict`, валидацию, модель.
4. При необходимости - откатить.