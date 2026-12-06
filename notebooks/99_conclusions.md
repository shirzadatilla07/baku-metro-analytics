## Nəticələr və tövsiyələr

### Əsas nəticə
Xətlərin ayrılmasından sonra müqayisə edilə bilən şəbəkədə gündəlik gedişlər, eyni həftə gününə görə düzəldilmiş illik müqayisədə, **təxminən 26–28% azalıb**. Azalma qeyri-bərabərdir: Yaşıl xətt ≈ −47%, Qırmızı ≈ −16%. İlk 5 həftədə (A) təsir −28.0%, sonrakı 6 həftədə (B) −25.4% olub: **qismən uyğunlaşma var, lakin axın bərpa olunmayıb.** Bənövşəyi xətdə (yalnız 2 müqayisə edilə bilən stansiya) azalma −32%-dən −16%-ə düşüb, amma etibarlılıq intervalı genişdir.

### Tövsiyələr
1. **KPI monitorinqi:** şəbəkə və xətt səviyyəsində həftəlik YoY (eyni həftə günü) göstəricisi; −10%-dən aşağı düşəndə avtomatik xəbərdarlıq. `sql/02_kpis.sql` və `outputs/tableau_ready.csv` bunun əsasıdır.
2. **Əvəzedici nəqliyyat planı:** 20 Yanvar, İnşaatçılar, Elmlər Akademiyası və Memar Əcəmi stansiyalarında itki ən böyükdür (−54…−58%); avtobus/marşrutka axınının ölçülməsi itirilmiş ≈12.8 mln gedişin hara yönəldiyini göstərə bilər.
3. **Data governance (data sahibinə):** sabit sxem; `station_id` və `line` sütunu; vahid tarix formatı (2025/2026 faylları fərqlidir, başlıq "gün.ay.il" deyir, dəyərlər ISO-dur); data lüğəti; ödənişsiz giriş stansiyaları üçün ayrıca sayğac (hazırkı KPI orada az hesablayır).

### Məhdudiyyətlər (dürüst qeydlər)
- DiD fərziyyəsi: hadisə olmasaydı, əvvəlki dövrün illik nisbəti davam edəcəkdi. Eyni vaxtda baş verən dəyişikliklər (15.09 tədris ili və qrafik, 23.09 ödənişsiz giriş, əlavə avtobus marşrutları) **ayrıla bilmir**.
- Xətt təyinatı analitik tərəfindən edilib (13/10/4 sayı Vikipediya ilə uyğundur) və data sahibi ilə təsdiqlənməlidir.
- "Gediş" = giriş doğrulaması, unikal sərnişin deyil. İstehsalat təqvimində iş şənbələri yoxdur. Data 2026-10-31-də bitir.
- 2025 mayında intervalın qısaldılmasının təsiri 2024 datası olmadan ayırd edilə bilmir; yalnız qeyd olunur.
- Anomaliyaların səbəb-nəticəsi sübut olunmayıb: xarici hadisə ilə tarix uyğunluğu hipotezdir.

### Növbəti addımlar
2024 datası (interval dəyişikliyi) · hava və tədbir datası (izahsız 13 anomaliya) · saatlıq data (pik/qeyri-pik təsiri) · avtobus datası (yerdəyişmə).
