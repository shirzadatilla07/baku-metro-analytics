# KPI təriflər

| KPI | Tərif | Səviyyə | Harada |
|---|---|---|---|
| Ümumi gediş | `SUM(trips)` | gün / ay / stansiya | `v_network_daily` |
| Orta gündəlik gediş | ayın gedişi / gün sayı | şəbəkə | `v_kpi_monthly` |
| İş günü / həftə sonu ortası | bayram olmayan iş günləri vs şənbə+bazar | şəbəkə, stansiya | `v_kpi_monthly` |
| Həftə sonu / iş günü nisbəti | həftə sonu orta / iş günü orta | stansiya tipologiyası | `v_station_monthly` |
| Top-5 pay | ən böyük 5 stansiyanın payı | şəbəkə | `v_kpi_monthly` |
| YoY, % | (cari ay / ötən ilin eyni ayı − 1) | şəbəkə | `v_kpi_monthly` |
| Həftəlik YoY (eyni həftə günü) | cari gün ↔ 364 gün əvvəl; bayram və ona bitişik günlər xaric; həftədə ≥5 gün | xətt, stansiya | `src/analysis.py: weekly_yoy` |
| Hadisə təsiri (DiD) | orta log-YoY(sonra) − orta log-YoY(əvvəl), % kimi; CI = həftə üzrə bootstrap | xətt, stansiya | `did_effect` |
| İtirilmiş gediş | kontrfaktual (ötən il × əvvəlki YoY) − faktiki | şəbəkə, xətt | `counterfactual_loss` |
| Anomaliya | qalıq robust z-skoru, |z| > 3.5; gözlənilən = eyni həftə gününün ±3 həftəlik medianı (eyni rejimdə, bayramsız) | şəbəkə | `robust_anomalies` |

**Müqayisə edilə bilən şəbəkə:** 25 stansiya (Avtovağzal və Xocəsən xaric – 23.09.2026-dan ödənişsiz giriş səbəbindən qeyd yoxdur).
**Qərar qaydası (təklif):** həftəlik YoY < −10% → sarı; < −25% → qırmızı xəbərdarlıq; əvvəlcə təqvim və tədbirlər yoxlanır.
