# Tableau dashboard planı

Mənbə fayl: `outputs/tableau_data.xlsx` (yenidən qurmaq: `python src/build_tableau_workbook.py`).
Məqsəd: Tableau Public-də 2 əsas və 2 əlavə dashboard hazırlamaq, linki README-yə və CV-yə əlavə etmək.

| # | Dashboard | Prioritet | Vakansiyadakı tələb |
|---|---|---|---|
| 1 | Şəbəkə icmalı (KPI) | **mütləq** | KPI monitorinqi, interaktiv dashboard |
| 2 | Xətlərin ayrılmasının təsiri | **mütləq** | Dəyişikliklərin təsirinin qiymətləndirilməsi |
| 3 | Stansiyalar | əlavə | Trend və asılılıqlar |
| 4 | Anomaliyalar və data keyfiyyəti | əlavə | Anomaliya, kök səbəb, data governance |

---

## 0. Hazırlıq

### 0.1 Qoşulma
1. Tableau Public Desktop → **Connect → Microsoft Excel** → `outputs/tableau_data.xlsx`.
2. `daily_station` vərəqini kətana sürüşdür. Bu, **1-ci data source** olacaq.
3. Qalan vərəqlərin hər biri üçün: **Data → New Data Source → Microsoft Excel → eyni fayl → vərəq**.
   Hər vərəq ayrıca data source olsun, onları bir-birinə join etmə. Sətir səviyyələri fərqlidir
   (gün × stansiya, gün × xətt, xətt), join etsən rəqəmlər təkrarlanar.
4. Data source-ları adlandır: `Daily`, `Counterfactual`, `Impact`, `Lost`, `StationImpact`, `WeeklyYoY`,
   `Anomalies`, `Typology`, `Events`, `DQ`.
5. `README` vərəqini istifadə etmə, o, yalnız insan üçündür.

### 0.2 Sahə tipləri (Data pane-də düzəlt)
| Sahə | Tip | Qeyd |
|---|---|---|
| `date`, `week_start`, `start_date` | Date | |
| `year`, `month`, `dow`, `cluster` | **Dimension, Discrete** | Tableau bunları ədəd kimi cəmləyə bilər |
| `post_line_split`, `is_comparable`, `is_anomaly`, `significant` | Dimension | 0/1 bayraqlardır |
| `trips`, `actual`, `expected`, `counterfactual`, `gap` | Measure | |
| `did_effect`, `ci_*`, `yoy`, `effect_*`, `pct_*`, `*_ratio` | Measure, **Format → Percentage, 1 rəqəm** | Dəyərlər kəsrdir: −0.266 = −26.6% |

`dow_name` sahəsində **Sort → Field → dow → Ascending** et ki, günlər Bazar ertəsindən başlasın.

### 0.3 Rənglər (bütün dashboardlarda eyni)
| `line` | Rəng | Ad (alias) |
|---|---|---|
| Red | `#D7263D` | Qırmızı |
| Green | `#2A9D4B` | Yaşıl |
| Purple | `#7B3FA0` | Bənövşəyi |
| Network | `#3A3A3A` | Şəbəkə |

- Kontrfaktual (gözlənilən) dəyərlər: `#9AA0A6`, qırıq xətt.
- Anomaliyalar: Bayram `#F4A261`, Bayram ətrafı `#E9C46A`, İzah olunmayıb `#D62828`.
- Şrift: Tableau Book. Başlıq 16, alt başlıq 11, KPI rəqəmi 28 bold.

`line` sahəsinə **Aliases** ver (Red → Qırmızı və s.), sonra rəngləri **Edit Colors** ilə təyin et.
Rənglər data source-lar arasında avtomatik ötürülmür, ona görə hər source-da bir dəfə təkrarla.

### 0.4 Parametr: xətt seçimi
**Create Parameter** → ad `p_line`, String, List:

| Value | Display As |
|---|---|
| Network | Şəbəkə (25 stansiya) |
| Red | Qırmızı xətt |
| Green | Yaşıl xətt |
| Purple | Bənövşəyi xətt |

Parametr bütün data source-larda işləyir. Blending lazım olmur, sadəcə hər source-da bir filtr sahəsi yaradılır (aşağıda).

### 0.5 Calculated field-lər

**`Daily` source:**
```
// Seçilmiş xətt (filtr; True saxla)
[p_line] = "Network" OR [line] = [p_line]

// Ortalama gündəlik gediş
SUM([trips]) / COUNTD([date])

// İş günü ortalaması
SUM(IF [day_type] = "workday" THEN [trips] END)
/ COUNTD(IF [day_type] = "workday" THEN [date] END)

// Həftəsonu ortalaması
SUM(IF [day_type] = "saturday" OR [day_type] = "sunday" THEN [trips] END)
/ COUNTD(IF [day_type] = "saturday" OR [day_type] = "sunday" THEN [date] END)

// Həftəsonu / iş günü
[Həftəsonu ortalaması] / [İş günü ortalaması]

// Gediş 2025 (yan–okt)
SUM(IF [year] = 2025 AND [month] <= 10 THEN [trips] END)

// Gediş 2026 (yan–okt)
SUM(IF [year] = 2026 THEN [trips] END)

// YoY
[Gediş 2026 (yan–okt)] / [Gediş 2025 (yan–okt)] - 1

// 7 günlük orta  (table calculation: Compute Using → date)
WINDOW_AVG([Ortalama gündəlik gediş], -6, 0)

// İş günü bazası (bayram təsiri üçün)
{ FIXED : SUM(IF [day_type] = "workday" AND [is_comparable] = 1 THEN [trips] END)
        / COUNTD(IF [day_type] = "workday" THEN [date] END) }

// İş gününə nisbət
[Ortalama gündəlik gediş] / MIN([İş günü bazası])
```

**`Counterfactual`, `Impact`, `Lost`, `WeeklyYoY` source-ları:**
```
// Seçilmiş xətt
[line] = [p_line]
```

**`StationImpact` source:**
```
// Seçilmiş xətt
[p_line] = "Network" OR [line] = [p_line]

// CI eni   (error bar üçün)
SUM([ci_a_high]) - SUM([ci_a_low])
```

**`Anomalies` source:**
```
// Anomaliya nöqtəsi
IF [is_anomaly] = 1 THEN [actual] END
```

### 0.6 Standart filtr
`Daily` source-da hər iş vərəqinə (worksheet) **`is_comparable` = 1** filtrini qoy.
Sağ klik → **Apply to Worksheets → All Using This Data Source**.
Səbəb: Avtovağzal və Xocəsən 23.09.2026-dan sonra datada yoxdur, giriş pulsuz olduğu üçün kart doğrulaması qeydə alınmır.

---

## Dashboard 1: Şəbəkə icmalı

**Başlıq:** "Bakı metrosu: 2025-də 226,8 mln gediş; 15 avqust 2026-dan sonra kəskin enmə"
**Ölçü:** Fixed, 1366 × 900.

```
┌──────────────────────────────────────────────────────────────────────┐
│ Başlıq + alt başlıq                         [Xətt ▼] [Tarix ▬▬▬▬]   │
├──────────┬──────────┬──────────┬──────────┬──────────────────────────┤
│ Cəmi     │ Ort.     │ İş günü  │ Həftəsonu│ YoY (yan–okt)            │
│ gediş    │ gündəlik │ ort.     │ / iş günü│                          │
├──────────┴──────────┴──────────┴──────────┴──────────────────────────┤
│ 1.2 Gündəlik trend + 7 günlük orta, 15.08.2026 xətti                 │
├───────────────────────────────────┬──────────────────────────────────┤
│ 1.3 Aylıq: 2025 və 2026 yan-yana  │ 1.4 Gün tipi profili             │
├───────────────────────────────────┼──────────────────────────────────┤
│ 1.5 Xətt payı (aylıq, %)          │ 1.6 Top 10 stansiya              │
└───────────────────────────────────┴──────────────────────────────────┘
```

| Sheet | Columns | Rows | Marks | Qeyd |
|---|---|---|---|---|
| **1.1 KPI** (5 ayrı sheet) | — | — | Text: müvafiq calc | Cəmi = `SUM(trips)` ("#,##0,,.0 mln" formatı); YoY yaşıl/qırmızı rəng: `[YoY] >= 0` |
| **1.2 Gündəlik trend** | `date` (exact date, continuous) | `Ortalama gündəlik gediş` + dual axis `7 günlük orta` | Line; günlük açıq boz, nazik; 7 günlük qalın `#3A3A3A` | Analytics → Reference Line → Constant `2026-08-15`, etiket "Xətlərin ayrılması" |
| **1.3 Aylıq YoY** | `MONTH(date)` discrete | `Ortalama gündəlik gediş` | Bar, Color = `YEAR(date)` (2025 boz, 2026 tünd) | Side-by-side bar; Tooltip-ə `YoY` əlavə et |
| **1.4 Gün tipi** | `İş gününə nisbət` | `day_type_az` | Bar | Bayram ~0,65, şənbə ~0,74 — Label göstər |
| **1.5 Xətt payı** | `MONTH(date)` continuous | `SUM(trips)` → Quick Table Calc **Percent of Total** (Compute Using: `line`) | Area, Color = `line` | Ayrılmadan sonra Yaşıl xəttin payının düşməsi görünür |
| **1.6 Top 10 stansiya** | `Ortalama gündəlik gediş` | `station` | Bar, Color = `line` | Filter `station` → Top 10 by `SUM(trips)` |

**Filtrlər:**
- `Seçilmiş xətt` = True bütün sheet-lərdə. Parametri **Show Parameter** ilə göstər.
- `date` Range filtri: Apply to all using this data source.

**Action:** Dashboard → Actions → Filter. Mənbə `1.6 Top 10` (Select), hədəf `1.2 Gündəlik trend`, sahə `station`. Stansiyaya klikləyəndə trend həmin stansiyanı göstərir.

---

## Dashboard 2: Xətlərin ayrılmasının təsiri

**Başlıq:** "Xətlərin ayrılması sərnişin axınını 26,6% azaltdı; ən çox Yaşıl xətt itirdi (−46,7%)"
**Alt başlıq:** "Mövsümə düzəliş edilmiş fərqlərin fərqi (DiD), eyni həftə günü ilə illik müqayisə; 95% bootstrap CI."
**Ölçü:** Fixed, 1366 × 900.

```
┌──────────────────────────────────────────────────────────────────────┐
│ Başlıq + metod qeydi                                     [Xətt ▼]    │
├───────────────────┬───────────────────┬──────────────────────────────┤
│ DiD effekti       │ İtirilmiş gediş   │ Gözləniləndən, %             │
│ −26,6% (CI …)     │ 12,8 mln (CI …)   │ −26,5%                       │
├───────────────────┴───────────────────┴──────────────────────────────┤
│ 2.2 Faktiki və kontrfaktual (15.08 – 31.10.2026)                     │
├───────────────────────────────────┬──────────────────────────────────┤
│ 2.3 Həftəlik YoY: 4 qrup,         │ 2.4 Stansiya effektləri          │
│     ayrılmadan əvvəl və sonra     │     (bar + 95% CI)               │
└───────────────────────────────────┴──────────────────────────────────┘
```

| Sheet | Source | Columns | Rows | Marks | Qeyd |
|---|---|---|---|---|---|
| **2.1a DiD kartı** | Impact | — | — | Text: `SUM(did_effect)`, `SUM(ci_low)`, `SUM(ci_high)` | Filtr `phase` = "Bütün dövr" + `Seçilmiş xətt`. Mətn: "<did_effect>  (95% CI <ci_low> … <ci_high>)" |
| **2.1b İtirilmiş gediş** | Lost | — | — | Text: `lost_trips_mln`, `ci_low_mln`, `ci_high_mln` | Format "0.0 mln" |
| **2.1c Gözləniləndən %** | Lost | — | — | Text: `-SUM(pct_of_expected)` | |
| **2.2 Kontrfaktual** | Counterfactual | `date` (exact date, continuous) | Measure Values: `actual`, `counterfactual` | Line, Color = Measure Names | Kontrfaktual: boz, qırıq xətt (Path → Line Pattern). Tooltip-ə `gap` əlavə et. Filtr: `Seçilmiş xətt` |
| **2.3 Həftəlik YoY** | WeeklyYoY | `week_start` (exact date, continuous) | `SUM(yoy)` | Line + Circle, Color = `line` | Reference line 0 və constant `2026-08-15`. Parametri istifadə etmə: 4 xəttin hamısı görünsün, seçilmiş xətti Highlight et |
| **2.4 Stansiya effektləri** | StationImpact | `SUM(effect_a)` + dual axis `SUM(ci_a_low)` | `station` (sort: `effect_a` ascending) | 1-ci ox Bar, Color = `line`; 2-ci ox **Gantt Bar**, Size = `CI eni`, tünd boz | Synchronize Axis; 2-ci oxun başlığını gizlət. Filtr `Seçilmiş xətt`. `significant` = 0 olanları açıq rənglə göstər (Color → `significant` əlavə et və ya Opacity) |

**Tooltip-lər (2.4):** "<station> (<line_az>): <effect_a> (95% CI <ci_a_low> … <ci_a_high>). Ayrılmadan əvvəl illik dəyişmə: <pre_yoy>."

**Metod qeydi** (dashboard-un altına mətn obyekti, 9 pt, boz):
> Effekt = orta log-YoY (sonra) − orta log-YoY (əvvəl); bayram və ona bitişik günlər xaric; CI həftə üzrə bootstrap ilə.
> Placebo testi (81 saxta tarix): −7% … +3,5%. Eyni vaxtda baş verən dəyişikliklər (15.09 tədris ili, 23.09 pulsuz giriş) ayrıla bilmir.
> Avtovağzal və Xocəsən analizdən xaricdir.

---

## Dashboard 3 (əlavə): Stansiyalar

| Sheet | Source | Qurma |
|---|---|---|
| **3.1 Stansiya × ay heatmap** | Daily | Columns: `MONTH(date)` discrete (ay-il); Rows: `line_az`, `station`; Color: `Ortalama gündəlik gediş` (Sequential, mavi); Mark: Square. Hər xətt ayrı blokda görünür, ayrılmadan sonra Yaşıl xəttin rəngi solur |
| **3.2 Tipologiya** | Typology | Columns: `weekend_ratio`; Rows: `summer_ratio`; Size: `avg_daily`; Color: `type`; Label: `station`. Başlıq: "3 stansiya tipi: magistral, tədris yönümlü, periferiya" |
| **3.3 Həftəsonu nisbəti** | Daily | Rows: `station`; Columns: `Həftəsonu / iş günü`; filtr `year` = 2025; sort descending; Color = `line` |

**Action:** 3.2-də stansiyanı seçəndə 3.1 həmin stansiyanı Highlight etsin (Highlight action, sahə `station`).

---

## Dashboard 4 (əlavə): Anomaliyalar və data keyfiyyəti

| Sheet | Source | Qurma |
|---|---|---|
| **4.1 Anomaliya qrafiki** | Anomalies | Columns: `date` (continuous); Rows: `actual` (Line, tünd) + Measure Values-da `expected` (boz qırıq xətt); dual axis: `Anomaliya nöqtəsi` (Circle, Color = `category`, Synchronize Axis). Tooltip: `explanation`, `pct_vs_expected`, `robust_z` |
| **4.2 Anomaliya xülasəsi** | Anomalies | Filtr `is_anomaly` = 1; Rows: `category`; Text: `CNT(date)` → 50 bayramla izah olunur, 16 izahsız |
| **4.3 Bayram təsiri** | Daily | Rows: `holiday_group` (Null-u çıxar); Columns: `İş gününə nisbət`; Bar, sort ascending |
| **4.4 Xarici hadisələr** | Events | Text table: `start_date`, `event`, `type`, `verification`. `source_url` sahəsinə **URL action** bağla (Dashboard → Actions → Go to URL) |
| **4.5 Data keyfiyyəti** | DQ | Text table: `check`, `result`, `status`, `decision`; Color = `status` (OK yaşıl, Diqqət narıncı, Uyğunsuzluq/Məhdudiyyət boz) |

4.1-ə əsas hadisələri əl ilə annotasiya et (sağ klik → Annotate → Point): 15.09.2025 (tədris ili), 15.08.2026 (xətlərin ayrılması), 23.09.2026 (pulsuz giriş).

---

## 5. Dərc

1. **File → Save to Tableau Public As…** → ad: "Baku Metro Ridership & Line Split Impact".
2. Tableau Public profilində: Description-a qısa xülasə (3 cümlə) və GitHub repo linki yaz. **Allow Download** aktiv olsun.
3. Hər dashboard-u ayrı **Tab** kimi göstər (Show Sheets as Tabs) və ya Story yarat.
4. Linki README-dəki "İnteraktiv dashboard" sətrinə və CV-dəki layihə təsvirinə əlavə et.

## 6. Yoxlama siyahısı (dərcdən əvvəl)

Tableau-dakı rəqəmlər bunlarla eyni olmalıdır:

| Göstərici | Gözlənilən dəyər | Harada |
|---|---|---|
| 2025 cəmi gediş (bütün stansiyalar, `is_comparable` filtrsiz) | 226 803 167 | 1.1 |
| Müqayisə edilə bilən stansiya sayı | 25 | `COUNTD(station_id)` |
| Şəbəkə DiD effekti, bütün dövr | −26,6% (CI −29,0 … −23,9) | 2.1a |
| Yaşıl / Qırmızı / Bənövşəyi | −46,7% / −15,5% / −23,7% | 2.1a, parametri dəyiş |
| İtirilmiş gediş, şəbəkə | 12,8 mln (CI 11,4 … 14,1) | 2.1b |
| Ən çox itirən stansiya (A fazası) | 20 Yanvar, −58,3% | 2.4 |
| Anomaliya günləri | 66 (50 bayram/ətrafı, 16 izahsız) | 4.2 |

Son yoxlamalar:
- [ ] Bütün faizlər % formatındadır (−0.266 deyil, −26,6%)
- [ ] Rənglər 4 dashboard-da eynidir
- [ ] Hər dashboard-un başlığı nəticəni deyir, yalnız mövzunu yox
- [ ] Mənbə qeydi: "Data: Bakı Metropoliteni, opendata.az. Analiz: <adın>"
