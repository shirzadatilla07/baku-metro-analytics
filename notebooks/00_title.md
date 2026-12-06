# Bakı Metrosu: sərnişin axınının analizi, KPI monitorinqi və xətlərin ayrılmasının təsiri

**Mənbə:** [opendata.az – Bakı Metropoliteni, stansiyalar üzrə gündəlik gedişlər](https://opendata.az) (2025-01-01 → 2026-10-31, 17 986 sətir, 27 stansiya) + istehsalat təqvimi (bayram günləri).
**Sual:** 15 avqust 2026-da "28 May" – "Nizami" arası qatar hərəkəti dayandırıldıqdan (Qırmızı və Yaşıl xətlərin ayrılması) sonra sərnişin axını nə qədər, harada və hansı dinamika ilə dəyişdi?

## İcmal (executive summary)

| # | Tapıntı | Rəqəm |
|---|---|---|
| 1 | Data keyfiyyəti: 48 xam stansiya adı → 27 stansiya (golden record); 2025 ümumi gedişi rəsmi statistika ilə uzlaşır | 226 803 167 vs 226 803 100 (+67) |
| 2 | Səhifələr arası fərq: şənbə / bazar iş gününə nisbətən (HAC reqressiya) | −24% / −40% |
| 3 | Hadisədən sonra **müqayisə edilə bilən şəbəkə** (25 stansiya), mövsüm düzəlişi ilə (diff-in-diff, 364 gün) | **−26.6%** (95% CI: −29.0 … −23.9) |
| 4 | Yaşıl xətt / Qırmızı xətt / Bənövşəyi xətt | −46.7% / −15.5% / −23.7% |
| 5 | Ən çox itirən stansiyalar | 20 Yanvar −58%, İnşaatçılar −55%, Elmlər Akademiyası −54% |
| 6 | Gözləniləndən itirilmiş gediş (15.08 – 31.10) | **≈12.8 mln** (CI 11.4 – 14.1 mln), gözləniləninin 26.5%-i |
| 7 | Placebo testi: hadisədən əvvəl 81 saxta tarixdə effekt | −7% … +3.5%; real effekt −27.6% bu paylanmadan çox kənardadır |
| 8 | Anomaliyalar (robust z > 3.5): 66 gün | 50-si bayram təqvimi ilə izah olunur; 16-sı izahsızdır, onlardan 3-ü tanınmış hadisələrlə üst-üstə düşür (tədris ili 15.09.2025, insident 21.04.2026, WUF13 17.05.2026) |

> Qeyd: Avtovağzal və Xocəsən stansiyalarına giriş 23.09.2026-dan müvəqqəti **ödənişsizdir**; dataset kart/NFC doğrulamalarını saydığı üçün bu iki stansiya o tarixdən sonra qeydə düşmür. Bu data itkisi deyil, ölçmə artefaktıdır – ona görə müqayisə edilə bilən şəbəkədən çıxarılıb.

## Notebook-un quruluşu
0. Quraşdırma · 1. ETL və star-schema (SQLite) · 2. Data keyfiyyəti · 3. KPI-lar (SQL ↔ pandas yoxlaması) · 4. Gün tipləri: testlər və reqressiya · 5. Bayram effekti · 6. Xətlərin ayrılmasının təsiri (DiD, placebo, kontrfaktual) · 7. Anomaliya və kök səbəb · 8. Stansiya tipologiyası (KMeans) · 9. Ad-hoc sorğular · 10. Tableau üçün eksport · Nəticələr.
