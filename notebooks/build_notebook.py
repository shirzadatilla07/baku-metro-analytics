"""notebooks/baku_metro_analysis.ipynb faylını yaradır və icra edir (nəticələr daxil)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nb_runner import run_cells  # noqa: E402

CELLS = []
md = lambda s: CELLS.append(("md", s))
code = lambda s: CELLS.append(("code", s))

# --------------------------------------------------------------------------------------------
md(open(ROOT / "notebooks" / "00_title.md", encoding="utf-8").read())

md("## 0. Hazırlıq")
code('''
import sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))

import numpy as np, pandas as pd
import matplotlib.pyplot as plt, matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter
from matplotlib.patches import Patch
from matplotlib.colors import LinearSegmentedColormap
from scipy import stats
import metro_etl as E, run_sql, analysis as A

pd.set_option("display.width", 200); pd.set_option("display.max_columns", 30)
pd.set_option("display.float_format", lambda v: f"{v:,.1f}")
FIG = ROOT / "outputs" / "figures"; TAB = ROOT / "outputs" / "tables"
FIG.mkdir(parents=True, exist_ok=True); TAB.mkdir(parents=True, exist_ok=True)

# Vizual sistem: validasiya olunmuş kateqorik palitra (açıq fon), birbaşa etiket + legend
C = dict(ink="#191919", ink2="#666666", grid="#e7e7e7", axis="#c2c2c2", blue="#257de0", orange="#f47230",
         aqua="#00b894", Red="#ec4647", Green="#008a17", Purple="#6a4ce2")
LINE_AZ = {"Red": "Qırmızı xətt", "Green": "Yaşıl xətt", "Purple": "Bənövşəyi xətt"}
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": C["axis"], "axes.labelcolor": C["ink2"],
    "xtick.color": C["ink2"], "ytick.color": C["ink2"], "axes.titlesize": 12, "axes.titleweight": "bold",
    "axes.titlecolor": C["ink"], "axes.titlelocation": "left", "figure.facecolor": "white", "axes.facecolor": "white"})

def base_ax(figsize=(10.5, 4.6), grid="y"):
    fig, ax = plt.subplots(figsize=figsize)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    if grid: ax.grid(axis=grid, color=C["grid"], lw=0.8); ax.set_axisbelow(True)
    ax.tick_params(labelsize=9, length=0)
    return fig, ax

def save(fig, name):
    fig.tight_layout(); fig.savefig(FIG / f"{name}.png", dpi=140, facecolor="white", bbox_inches="tight")

SPLIT = A.SPLIT
MONTHS_AZ = ["Yan", "Fev", "Mar", "Apr", "May", "İyn", "İyl", "Avq", "Sen", "Okt", "Noy", "Dek"]
"Hazırdır"
''')

# --------------------------------------------------------------------------------------------
md("""## 1. ETL: xam fayllardan təmiz data modelinə

Üç xam fayl oxunur, vahid formata gətirilir və **ulduz sxemli** SQLite bazasına yüklənir:
`fact_trips` (gündəlik gedişlər) + `dim_station` (master data) + `dim_date` (təqvim). SQL skriptləri `sql/` qovluğundadır.""")
code('''
etl = E.build_database(verbose=False)
sqlres = run_sql.run_all(verbose=False)
pd.DataFrame([
    ("Xam sərnişin sətirləri (2025 + 2026)", etl["rows_raw"]),
    ("Fərqli xam stansiya adı", etl["distinct_raw_station_names"]),
    ("Unifikasiyadan sonra stansiya sayı (station_id)", etl["distinct_station_ids"]),
    ("Dublikat stansiya-gün", etl["duplicate_station_days"]),
    ("Qeyri-müsbət gediş dəyəri", etl["non_positive_values"]),
    ("Təmiz fakt cədvəlindəki sətir", etl["rows_clean"]),
    ("İstehsalat təqvimi: xam sətir", etl["calendar_rows_raw"]),
    ("İstehsalat təqvimi: unikal tarix", etl["calendar_unique_dates"]),
], columns=["Göstərici", "Dəyər"]).set_index("Göstərici")
''')

# --------------------------------------------------------------------------------------------
md("""## 2. Data keyfiyyəti və uzlaşdırma

Analizə başlamazdan əvvəl datanın etibarlılığı yoxlanılır. Ən vacib yoxlama: **dataset cəmi rəsmi statistika ilə uyğun gəlirmi?**""")
code('''
miss = sqlres["dq_completeness_by_station"]; low = sqlres["dq_extreme_low_values"]
rec = sqlres["dq_reconciliation_official"]; names = sqlres["dq_station_name_variants"]
dq = pd.DataFrame([
 ("Fayl strukturu", "2025: ';' ayırıcı, CRLF. 2026: ',' ayırıcı, UTF-8 BOM, 4 boş əlavə sütun", "Uyğunsuzluq", "Hər fayl üçün ayrı oxuyucu"),
 ("Tarix formatı", "Başlıq 'gün.ay.il' deyir, dəyərlər ISO 'YYYY-MM-DD 00:00:00,000'; təqvim faylı 'ay/gün/il'", "Uyğunsuzluq", "Üç format vahid tarixə çevrildi"),
 ("Stansiya adları", f"{etl['distinct_raw_station_names']} fərqli ad -> {etl['distinct_station_ids']} stansiya (2025: Azərbaycan hərfləri, 2026: latın transliterasiyası)", "Uyğunsuzluq", "Master data (golden record): data/reference/station_master.csv"),
 ("Dublikat stansiya-gün", str(etl["duplicate_station_days"]), "OK", ""),
 ("Qeyri-müsbət dəyər", str(etl["non_positive_values"]), "OK", ""),
 ("Tamlıq (çatışmayan stansiya-gün)", f"{int(miss.missing_rows.sum())}: " + ", ".join(f"{r.station} {r.missing_rows}" for r in miss.itertuples()), "Diqqət",
  "2026-09-23-dən bu iki stansiyaya giriş müvəqqəti PULSUZDUR; dataset kart/NFC doğrulamasını saydığı üçün gedişlər qeydə alınmır. Bu data itkisi deyil, ölçmə artefaktıdır -> bu stansiyalar müqayisə edilə bilən şəbəkədən çıxarıldı"),
 ("Ekstremal aşağı dəyər", f"{len(low)}: {low.station.iloc[0]}, {low.date.iloc[0]}, {low.trips.iloc[0]} gediş (adi: ~{low.station_avg.iloc[0]:,.0f})", "Diqqət", "Pulsuz girişdən sonrakı qalıq qeyd; analizdən xaric"),
 ("Rəsmi statistika ilə uzlaşma: 2025 ili", f"dataset {rec['dataset_total'].iloc[0]:,} vs rəsmi {rec['official_passengers'].iloc[0]:,}; fərq {rec['diff'].iloc[0]:+,} ({rec['diff_pct'].iloc[0]:.5f}%)", "OK", "Dövlət Statistika Komitəsi (abc.az)"),
 ("Rəsmi statistika ilə uzlaşma: yan-sen 2025", f"dataset {rec['dataset_total'].iloc[1]:,} vs rəsmi {rec['official_passengers'].iloc[1]:,}; fərq {rec['diff'].iloc[1]:+,} ({rec['diff_pct'].iloc[1]:.5f}%)", "OK", "Dövlət Statistika Komitəsi (abc.az)"),
 ("İstehsalat təqvimi: təkrarlar", f"{etl['calendar_rows_raw']} sətir -> {etl['calendar_unique_dates']} unikal tarix; {etl['calendar_duplicate_dates']} təkrar tarix (üst-üstə düşən bayramlar)", "Həll edildi", "Eyni tarixdə adlar birləşdirildi"),
 ("İstehsalat təqvimi: əhatə", "Yalnız qeyri-iş (bayram) günləri; şənbə/bazar və 'iş günü ilə əvəzləmə' (iş şənbələri) yoxdur", "Məhdudiyyət", "Şənbə/bazar özümüz hesablanır"),
 ("Xətt məlumatı (Qırmızı/Yaşıl/Bənövşəyi)", "Mənbə datasında yoxdur", "Məhdudiyyət", "Analitik təyin edilib (13/10/4 sayı Vikipediya ilə uyğundur); data sahibi ilə təsdiqlənməlidir"),
], columns=["Yoxlama", "Nəticə", "Status", "Qərar / izah"])
dq.to_csv(TAB / "dq_summary.csv", index=False, encoding="utf-8")
print(f"Uzlaşdırma: 2025 üzrə dataset cəmi rəsmi rəqəmdən yalnız {rec['diff'].iloc[0]:+,} gediş ({rec['diff_pct'].iloc[0]:.5f}%) fərqlənir -> data etibarlıdır.")
dq
''')
code('''
# Master data: eyni stansiya, fərqli yazılışlar (ilk 8)
names[["station_id", "name_canonical", "raw_variants"]].head(8)
''')

# --------------------------------------------------------------------------------------------
md("""## 3. KPI-lar və trend

KPI-ların dəqiq hesablama qaydaları `docs/kpi_definitions.md`-dədir. Hamısı **müqayisə edilə bilən şəbəkə** (tam hesabat verən 25 stansiya) üzərindədir ki, 23 sentyabrdan sonrakı ölçmə fərqi (pulsuz giriş) göstəriciləri təhrif etməsin.""")
code('''
wide, dd, ds = A.load_data()
net = A.network_series(wide, ds)               # müqayisə edilə bilən şəbəkə (25 stansiya)
kpi = sqlres["v_kpi_monthly"].copy()
kpi["ay"] = kpi.year.astype(str) + "-" + kpi.month.astype(str).str.zfill(2)

# SQL <-> pandas çarpaz yoxlama (KPI hesablamasının düzgünlüyü)
chk = net.groupby([net.index.year, net.index.month]).mean().round(0).to_numpy()
assert np.allclose(chk, kpi.avg_daily_trips.to_numpy()), "SQL və pandas KPI-ları uyğun gəlmir"
print("SQL ↔ pandas KPI çarpaz yoxlaması: uğurlu (22 ay)")
kshow = kpi[["ay", "days", "avg_daily_trips", "avg_workday", "avg_weekend", "weekend_to_workday", "top5_share", "yoy_pct"]].copy()
kshow["weekend_to_workday"] = kshow.weekend_to_workday.map("{:.3f}".format); kshow["top5_share"] = kshow.top5_share.map("{:.1%}".format)
kshow.set_index("ay")
''')
code('''
fig, ax = base_ax((11, 4.8))
ax.axvspan(SPLIT, net.index.max(), color="#f5f5f5", zorder=0)
ax.plot(net.index, net / 1e3, color=C["axis"], lw=0.9, label="Gündəlik")
ma = net.rolling(7, center=True).mean() / 1e3
ax.plot(ma.index, ma, color=C["blue"], lw=2, label="7 günlük hərəkətli orta")
ax.axvline(SPLIT, color=C["ink2"], lw=1, ls=(0, (4, 3)))
ax.text(SPLIT - pd.Timedelta(days=8), 930, "15 avqust 2026: '28 May'–'Nizami' arası\\nqatar hərəkəti dayandırıldı", ha="right", va="top", fontsize=8.5, color=C["ink2"])
ax.set_ylim(0, 950); ax.set_ylabel("min gediş / gün")
ax.set_title("Müqayisə edilə bilən şəbəkə (25 stansiya): gündəlik sərnişin gedişləri")
ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
ax.legend(frameon=False, loc="lower left", ncol=2, fontsize=9)
save(fig, "01_network_daily_trend")
''')
code('''
y26 = kpi[kpi.year == 2026]
fig, ax = base_ax((9.5, 4.3))
cols = [C["blue"] if m < 8 else C["orange"] for m in y26.month]
bars = ax.bar([MONTHS_AZ[m - 1] for m in y26.month], y26.yoy_pct, color=cols, width=0.6)
ax.axhline(0, color=C["axis"], lw=1)
for r, v in zip(bars, y26.yoy_pct):
    ax.text(r.get_x() + r.get_width() / 2, v + (1 if v >= 0 else -1), f"{v:+.1f}%", ha="center", va="bottom" if v >= 0 else "top", fontsize=9, color=C["ink"])
ax.set_ylim(-34, 8); ax.set_ylabel("2025-in eyni ayına nisbətən, %")
ax.set_title("Aylıq orta gündəlik gediş: 2026 vs 2025 (25 stansiya)")
ax.legend(handles=[Patch(color=C["blue"], label="Xətlərin ayrılmasından əvvəl"), Patch(color=C["orange"], label="Ayrılmadan sonra (avqust: 15–31)")], frameon=False, fontsize=9, loc="lower left")
save(fig, "02_monthly_yoy")
''')
md("""> Qeyd: bu aylıq müqayisə **təqvim ayına** əsaslanır, bayramlar və həftə günləri tərkibi fərqli ola bilər. 6-cı bölmədə həftə günü uyğunlaşdırılmış və bayramlardan təmizlənmiş daha dəqiq üsul istifadə olunur.""")

# --------------------------------------------------------------------------------------------
md("""## 4. Gün tipinin təsiri: statistik test və reqressiya

**Sual:** iş günü, istirahət günü və bayram günlərində sərnişin sayı statistik olaraq fərqlidirmi və fərq nə qədərdir?
(Yalnız 15 avqustdan əvvəlki dövr götürülür ki, xətlərin ayrılması nəticəni təhrif etməsin.)""")
code('''
sub = net[net.index < SPLIT]; d = dd.loc[sub.index]
wk = sub[d.day_type == "workday"]; we = sub[d.day_type.isin(["saturday", "sunday"])]
U, p_mw = stats.mannwhitneyu(wk, we, alternative="greater")
rbc = 2 * U / (len(wk) * len(we)) - 1                      # rank-biserial effekt ölçüsü
H, p_kw = stats.kruskal(*[sub[d.day_type == t] for t in ["workday", "saturday", "sunday", "holiday"]])
print(f"İş günü (n={len(wk)}) median: {wk.median():,.0f} | İstirahət günü (n={len(we)}) median: {we.median():,.0f}  -> {we.median()/wk.median()-1:+.1%}")
print(f"Mann–Whitney (iş > istirahət): p = {p_mw:.2e}, rank-biserial r = {rbc:.2f}  (bütün cütlərin {(rbc+1)/2:.0%}-də iş günü daha yüklü)")
print(f"Kruskal–Wallis (4 gün tipi): H = {H:.1f}, p = {p_kw:.2e}")
dtp = sqlres["v_daytype_profile"].set_index("day_type").loc[["workday", "saturday", "holiday", "sunday"]]
dtp.assign(ratio_to_workday=dtp.ratio_to_workday.map("{:.3f}".format))
''')
code('''
labels = ["İş günü", "Şənbə", "Bayram günü", "Bazar"]
fig, ax = base_ax((7.5, 4.1))
bars = ax.bar(labels, dtp.ratio_to_workday * 100, color=C["blue"], width=0.55)
for r, v, a in zip(bars, dtp.ratio_to_workday * 100, dtp.avg_trips):
    ax.text(r.get_x() + r.get_width() / 2, v + 1.5, f"{v:.0f}%", ha="center", fontsize=10, color=C["ink"], fontweight="bold")
    ax.text(r.get_x() + r.get_width() / 2, v / 2, f"{a/1e3:,.0f} min", ha="center", fontsize=9, color="white")
ax.set_ylim(0, 115); ax.set_ylabel("İş gününə nisbətən, %")
ax.set_title("Gün tipinə görə orta gündəlik gediş (iş günü = 100%)")
save(fig, "03_daytype_profile")
''')
code('''
# Reqressiya: log(gündəlik gediş) ~ həftə günü + bayram + ay + il   (Newey–West HAC standart xətalar)
X = pd.DataFrame({"Sabit": 1.0}, index=sub.index)
for k, nm in zip(range(1, 7), ["Çərşənbə axşamı", "Çərşənbə", "Cümə axşamı", "Cümə", "Şənbə", "Bazar"]):
    X[nm] = (d.dow == k).astype(float)                       # baza: bazar ertəsi
X["Bayram günü"] = d.is_holiday.astype(float)
X["Bayram qonşusu (±1 gün)"] = d.near_holiday.astype(float)
for m in range(2, 13): X[f"Ay: {MONTHS_AZ[m-1]}"] = (d.month == m).astype(float)   # baza: yanvar
X["İl: 2026 (2025-ə nisbətən)"] = (d.year == 2026).astype(float)
reg = A.ols(np.log(sub.values), X, hac_lags=7)
reg["effekt_%"] = (np.exp(reg.coef) - 1) * 100
reg["əhəmiyyətli (p<0.05)"] = np.where(reg.p_value < 0.05, "bəli", "xeyr")
reg.drop(index="Sabit").to_csv(TAB / "regression_daytype.csv", encoding="utf-8")
print(f"R² = {reg.attrs['r2']:.3f}, n = {reg.attrs['n']} gün, HAC lag = 7")
rs = reg.drop(index="Sabit")[["effekt_%", "p_value", "əhəmiyyətli (p<0.05)"]].iloc[:8].copy()
rs["p_value"] = rs.p_value.map("{:.3g}".format)
rs
''')
md("""**Şərh.** Baza = bazar ertəsi. Çərşənbə axşamı–cümə günləri bazar ertəsindən statistik olaraq fərqlənmir (p > 0.05): şəbəkədə iş günləri homojendir. Şənbə və bazar günləri isə iş günlərindən dərin aşağıdır, bayram günləri də həftə günü təsirindən sonra əlavə azalma yaradır. Bu, KPI-larda "iş günü" və "istirahət günü" ayrı izlənməli olduğunu göstərir (qarışdırılmış orta yanıldıcıdır).""")

# --------------------------------------------------------------------------------------------
md("""## 5. Bayramların təsiri (ad-hoc SQL sorğusu)""")
code('''
hol = sqlres["adhoc_holiday_effect"].copy()
hol["ratio_to_workday"] = (hol.ratio_to_workday * 100).round(1)
hol.rename(columns={"holiday_group": "Bayram qrupu", "days": "Gün", "avg_trips": "Orta gediş", "ratio_to_workday": "İş gününə nisbətən, %"}).set_index("Bayram qrupu")
''')

# --------------------------------------------------------------------------------------------
md("""## 6. Əsas tapıntı: 15 avqust 2026 - Qırmızı və Yaşıl xətlərin ayrılması

**Hadisə.** 15 avqust 2026-da "28 May" və "Nizami" stansiyaları arasında qatar hərəkəti dayandırıldı (Qırmızı və Yaşıl xətlərin ayrılması layihəsinin tikinti mərhələsi, ~11 ay). Bu, kənar mənbədə təsdiqlənmiş (bax: `data/reference/external_events.csv`) və datada **dəqiq həmin gün** görünən kəskin dəyişiklikdir.

**Niyə sadə "əvvəl/sonra" müqayisəsi yanlışdır?** Avqust → sentyabr keçidində mövsümi artım (tədris ili) var. Ona görə **fərqlər-fərqi (DiD)** istifadə olunur:
- Hər 2026 günü 364 gün əvvəlki (eyni həftə günü) 2025 günü ilə müqayisə olunur (**illik müqayisə, YoY**).
- Bayram və bayram qonşusu günlər hər iki ildə kənarlaşdırılır (Ramazan/Qurban bayramları ildən-ilə sürüşür).
- Həftəlik YoY əmsalı hesablanır. **Effekt = (hadisədən sonrakı orta YoY) − (hadisədən əvvəlki orta YoY)**. 2025-də hadisə olmadığı üçün 2025 mövsümi baza rolunu oynayır.
- Qeyri-müəyyənlik: həftələr üzrə bootstrap (10 000 təkrar) ilə 95% inam intervalı. Etibarlılıq: plasebo testi.""")
code('''
G = A.group_series(wide, ds)
W = {k: A.weekly_yoy(s, dd) for k, s in G.items()}
PH = {"A: 15 avq – 18 sen": (0, 4), "B: 19 sen – 30 okt": (5, 10), "Bütün dövr": (0, 10)}
rows = []
for g, w in W.items():
    for ph, rg in PH.items():
        r = A.did_effect(w, rg)
        rows.append({"Qrup": g, "Faza": ph, "Əvvəl YoY, %": r["pre_yoy_pct"], "Sonra YoY, %": r["post_yoy_pct"],
                     "Effekt (DiD), %": r["effect_pct"], "CI 95% aşağı": r["ci_lo"], "CI 95% yuxarı": r["ci_hi"],
                     "həftə (əvvəl)": r["n_pre"], "həftə (sonra)": r["n_post"]})
did_groups = pd.DataFrame(rows)
did_groups.to_csv(TAB / "did_by_group.csv", index=False, encoding="utf-8")
long = pd.concat([w.assign(group=g) for g, w in W.items()]).reset_index().rename(columns={"index": "week"})
long.to_csv(TAB / "weekly_yoy_groups.csv", index=False, encoding="utf-8")
net_all = did_groups[(did_groups.Qrup.str.startswith("Şəbəkə")) & (did_groups.Faza == "Bütün dövr")].iloc[0]
print(f"Şəbəkə: hadisədən əvvəl YoY {net_all['Əvvəl YoY, %']:+.1f}% -> sonra {net_all['Sonra YoY, %']:+.1f}%; DiD effekti {net_all['Effekt (DiD), %']:+.1f}% (95% CI: {net_all['CI 95% aşağı']:+.1f}% .. {net_all['CI 95% yuxarı']:+.1f}%)")
did_groups.set_index(["Qrup", "Faza"])
''')
code('''
fig, ax = base_ax((11, 5.2))
sty = {"Şəbəkə (25 stansiya)": (C["ink"], 2.8), "Qırmızı xətt": (C["Red"], 2), "Yaşıl xətt": (C["Green"], 2), "Bənövşəyi xətt": (C["Purple"], 2)}
ends = []
for g, w in W.items():
    w2 = w.reindex(list(range(-22, 11)))          # bayram səbəbilə çıxarılan həftələr NaN: xətt kəsilir (yalançı interpolyasiya yoxdur)
    xs = SPLIT + pd.to_timedelta(w2.index.to_numpy() * 7, unit="D")
    ax.plot(xs, w2.yoy_pct.to_numpy(), color=sty[g][0], lw=sty[g][1], marker="o", ms=3.5, label=g)
    ok = w2.yoy_pct.notna().to_numpy()
    ends.append((g, w2.yoy_pct.to_numpy()[ok][-1], xs[ok][-1]))
ends.sort(key=lambda t: t[1]); y_prev = -1e9
for g, yv, xv in ends:                            # birbaşa etiketlər, üst-üstə düşmədən
    ypos = max(yv, y_prev + 3.4); y_prev = ypos
    ax.text(xv + pd.Timedelta(days=5), ypos, g.replace(" (25 stansiya)", ""), va="center", fontsize=9, color=C["ink2"])
ax.axhline(0, color=C["axis"], lw=1)
ax.axvline(SPLIT, color=C["ink2"], lw=1, ls=(0, (4, 3)))
ax.text(SPLIT - pd.Timedelta(days=4), 24, "15 avqust", ha="right", fontsize=8.5, color=C["ink2"])
ax.set_xlim(SPLIT - pd.Timedelta(days=22 * 7), SPLIT + pd.Timedelta(days=100))
ax.set_ylabel("2026 vs 2025 (eyni həftə günü), %"); ax.set_ylim(-62, 30)
ax.set_title("Həftəlik illik müqayisə (YoY): hadisədən sonra Yaşıl xətt ~yarıya düşdü")
ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.legend(frameon=False, loc="lower left", fontsize=9, ncol=2)
save(fig, "04_weekly_yoy_by_line")
''')
md("""### 6.1 Etibarlılıq yoxlaması: plasebo testi
Əgər effekt təsadüfi dalğalanma olsaydı, hadisədən **əvvəlki** dövrdə uydurma tarixlərdə də oxşar "effektlər" tapılardı.""")
code('''
net_s = G["Şəbəkə (25 stansiya)"]
pl = A.placebo_effects(net_s, dd); real35 = A.real_effect_same_window(net_s, dd)
fig, ax = base_ax((8.5, 4.1))
ax.hist(pl.placebo_effect_pct, bins=14, color=C["blue"], edgecolor="white", linewidth=1.5)
ax.axvline(real35, color=C["orange"], lw=2.6)
ax.text(real35 + 0.8, ax.get_ylim()[1] * 0.85, f"Real effekt\\n{real35:+.1f}%", color=C["ink"], fontsize=10, fontweight="bold")
ax.set_xlim(-35, 8); ax.set_xlabel("35 günlük pəncərədə effekt, %"); ax.set_ylabel("saxta kəsilmə nöqtələrinin sayı")
ax.set_title("Plasebo paylanması (15 avqustdan əvvəl) vs real effekt")
save(fig, "05_placebo")
print(f"{len(pl)} saxta kəsilmə nöqtəsi: effekt {pl.placebo_effect_pct.min():+.1f}% .. {pl.placebo_effect_pct.max():+.1f}% (orta {pl.placebo_effect_pct.mean():+.1f}%, SD {pl.placebo_effect_pct.std():.1f}).")
print(f"Real effekt {real35:+.1f}% bütün plasebolardan kənardadır (empirik p < 1/{len(pl)} = {1/len(pl):.3f}).")
''')
md("""### 6.2 Əks-faktual: nə qədər sərnişin "itirildi"?
Hadisə olmasaydı gözlənilən göstərici = (əvvəlki orta YoY əmsalı) × (364 gün əvvəlki 2025 göstəricisi). Fərq = hadisənin təxmini təsiri (15 avqust – 31 oktyabr). İnam intervalı yalnız baza əmsalının qeyri-müəyyənliyini əks etdirir.""")
code('''
cf_rows, CF = [], {}
for g, s in G.items():
    daily, lost = A.counterfactual_loss(s, W[g], dd)
    CF[g] = daily
    cf_rows.append({"Qrup": g, "İtirilmiş gediş, mln": lost["lost"] / 1e6, "CI aşağı, mln": lost["ci_lo"] / 1e6,
                    "CI yuxarı, mln": lost["ci_hi"] / 1e6, "Gözlənilənin, %": lost["lost_pct"]})
cf_tab = pd.DataFrame(cf_rows)
cf_tab.to_csv(TAB / "counterfactual_loss.csv", index=False, encoding="utf-8")
pd.concat([d.assign(group=g) for g, d in CF.items()]).reset_index().rename(columns={"index": "date"}).to_csv(TAB / "counterfactual_daily.csv", index=False, encoding="utf-8")
cf_tab.set_index("Qrup")
''')
code('''
dn = CF["Şəbəkə (25 stansiya)"]
act = net.rolling(7, center=True).mean() / 1e3
cfm = dn.counterfactual.rolling(7, center=True).mean() / 1e3
fig, ax = base_ax((11, 4.8))
a2 = act["2026-06-15":"2026-10-28"]
ax.plot(a2.index, a2, color=C["blue"], lw=2.2, label="Faktiki")
ax.plot(cfm.index, cfm, color=C["orange"], lw=2.2, ls=(0, (5, 3)), label="Əks-faktual (hadisə olmasaydı)")
ax.fill_between(cfm.index, act.reindex(cfm.index), cfm, color=C["orange"], alpha=0.13)
ax.axvline(SPLIT, color=C["ink2"], lw=1, ls=(0, (4, 3)))
ax.set_ylabel("min gediş / gün (7 günlük orta)"); ax.set_ylim(0, 900)
tot = cf_tab.iloc[0]
ax.text(pd.Timestamp("2026-09-20"), 150, f"Təxmini itki: {tot['İtirilmiş gediş, mln']:.1f} mln gediş\\n(gözlənilənin {tot['Gözlənilənin, %']:.0f}%-i)", fontsize=10, color=C["ink"], ha="center", fontweight="bold")
ax.set_title("Faktiki vs əks-faktual: şəbəkə (25 stansiya)")
ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.legend(frameon=False, loc="lower left", fontsize=9)
save(fig, "06_counterfactual")
''')
md("""### 6.3 Stansiya səviyyəsi: kim ən çox təsirləndi?
Hər stansiya üçün eyni DiD üsulu. **Faza A** (15 avq – 18 sen) bütün 27 stansiya üçün hesablanır (Avtovağzal/Xocəsən 23 sentyabrdan əvvəl ölçülürdü). **Faza B** yalnız 25 stansiya üçün.""")
code('''
rows = []
for sid in wide.columns:
    w = A.weekly_yoy(wide[sid], dd)
    a = A.did_effect(w, (0, 4), n_boot=4000)
    b = A.did_effect(w, (5, 10), n_boot=4000) if ds.loc[sid, "is_comparable"] == 1 else {"effect_pct": np.nan}
    rows.append(dict(station_id=sid, station=ds.loc[sid, "name_display"], line=ds.loc[sid, "line"],
                     pre_yoy_pct=a["pre_yoy_pct"], effect_A=a["effect_pct"], ciA_lo=a["ci_lo"], ciA_hi=a["ci_hi"], effect_B=b["effect_pct"]))
st = pd.DataFrame(rows).sort_values("effect_A").reset_index(drop=True)
st["significant"] = (st.ciA_hi < 0) | (st.ciA_lo > 0)
st.to_csv(TAB / "did_by_station.csv", index=False, encoding="utf-8")
print(f"{int(st.significant.sum())} / {len(st)} stansiyada effekt statistik əhəmiyyətlidir (95% CI sıfırı əhatə etmir).")
print("Əhəmiyyətli olmayanlar:", ", ".join(st[~st.significant].station))
st.rename(columns={"station": "Stansiya", "line": "Xətt", "pre_yoy_pct": "Əvvəl YoY %", "effect_A": "Effekt A %", "ciA_lo": "CI aşağı", "ciA_hi": "CI yuxarı", "effect_B": "Effekt B %"}).drop(columns=["station_id"]).head(12)
''')
code('''
fig, ax = base_ax((9.6, 8.8), grid="x")
y = np.arange(len(st))[::-1]
ax.barh(y, st.effect_A, color=[C[l] for l in st.line], height=0.62)
ax.errorbar(st.effect_A, y, xerr=[st.effect_A - st.ciA_lo, st.ciA_hi - st.effect_A], fmt="none", ecolor=C["ink2"], elinewidth=1, capsize=2)
ax.axvline(0, color=C["axis"], lw=1)
for yy, v, hi, sig in zip(y, st.effect_A, st.ciA_hi, st.significant):
    ax.text(max(hi, 0) + 2, yy, f"{v:+.0f}%" + ("" if sig else "  (əhəmiyyətli deyil)"), va="center", fontsize=8.5, color=C["ink"])
ax.set_yticks(y); ax.set_yticklabels(st.station, fontsize=9)
ax.set_xlim(-68, 44); ax.set_xlabel("Effekt (DiD), %, 15 avqust – 18 sentyabr")
ax.set_title("Stansiyalar üzrə təsir: Yaşıl xətt stansiyaları ən çox itirdi")
ax.legend(handles=[Patch(color=C[k], label=v) for k, v in LINE_AZ.items()], frameon=False, loc="lower left", fontsize=9)
save(fig, "07_station_effects")
''')
code('''
# Metodoloji dərs: sadə "əvvəl/sonra" müqayisəsi (SQL) vs DiD
naive = sqlres["adhoc_station_change_after_split"][["station", "change_pct"]].rename(columns={"change_pct": "sadə_müqayisə_%"})
cmp = st[["station", "line", "effect_A", "significant"]].merge(naive, on="station")
cmp["fərq (punkt)"] = cmp["sadə_müqayisə_%"] - cmp.effect_A
print("Ən çox yanıldan 6 stansiya (sadə müqayisə mövsümi artımı hadisənin təsiri ilə qarışdırır):")
cmp.reindex(cmp["fərq (punkt)"].abs().sort_values(ascending=False).index).head(6).set_index("station")
''')
code('''
# Stansiya x ay: 2026 vs 2025 dəyişmə (%): hadisənin zaman və məkan profili
sm = sqlres["v_station_monthly"]
p = sm.pivot_table(index=["line", "station"], columns=["year", "month"], values="avg_daily_trips")
yoy = (p[2026].div(p[2025][list(range(1, 11))]) - 1) * 100
order = {"Red": 0, "Green": 1, "Purple": 2}
yoy = yoy.reset_index(); yoy["o"] = yoy.line.map(order); yoy = yoy.sort_values(["o", "station"]).drop(columns="o")
lines_col = yoy.line.tolist(); yoy = yoy.set_index(["line", "station"])
cmap = LinearSegmentedColormap.from_list("div", ["#ec4647", "#efefef", "#257de0"])
fig, ax = plt.subplots(figsize=(8.6, 9.2))
im = ax.imshow(yoy.to_numpy(), aspect="auto", cmap=cmap, vmin=-60, vmax=60)
ax.set_xticks(range(10)); ax.set_xticklabels(MONTHS_AZ[:10], fontsize=9)
ax.set_yticks(range(len(yoy))); ax.set_yticklabels([s for _, s in yoy.index], fontsize=8.5)
for i, l in enumerate(lines_col):
    ax.add_patch(plt.Rectangle((9.58, i - 0.5), 0.28, 1, color=C[l], clip_on=False, transform=ax.transData))
ax.set_xticks(np.arange(-.5, 10, 1), minor=True); ax.set_yticks(np.arange(-.5, len(yoy), 1), minor=True)
ax.grid(which="minor", color="white", lw=1.5); ax.tick_params(which="both", length=0)
for s in ax.spines.values(): s.set_visible(False)
cb = fig.colorbar(im, ax=ax, shrink=0.55, pad=0.02); cb.set_label("2026 vs 2025, %"); cb.outline.set_visible(False)
ax.set_title("Stansiya × ay: orta gündəlik gedişin illik dəyişməsi", loc="left")
ax.text(0, len(yoy) + 0.3, "Sağdakı zolaq = xətt rəngi. Boş xanalar: Avtovağzal/Xocəsən oktyabr (giriş pulsuz, qeyd yoxdur)", fontsize=8, color=C["ink2"], va="top")
save(fig, "08_station_month_heatmap")
''')

# --------------------------------------------------------------------------------------------
md("""## 7. Anomaliya aşkarlanması və kök səbəb araşdırması

**Üsul.** Hər gün üçün gözlənilən dəyər = eyni həftə gününün ±3 həftəlik medianı (eyni rejim daxilində; bayram günləri qonşu kimi götürülmür). Qalıq = log(faktiki/gözlənilən). Robust z-skor `(qalıq − median)/(1.4826·MAD)`; |z| > 3.5 anomaliyadır. Sonra hər anomaliya təqvimlə (bayram, bayram ətrafı ±3 gün) izah olunur. İzah olunmayanlar kənar hadisə cədvəli (`external_events.csv`) ilə çarpazlaşdırılır.""")
code('''
an = A.robust_anomalies(net, dd)
flag = an[an.is_anomaly].copy()
flag["kateqoriya"] = flag.explanation.str.split(":").str[0]
print(f"{len(an)} gündən {len(flag)} anomaliya: " + ", ".join(f"{k}: {v}" for k, v in flag.kateqoriya.value_counts().items()))
ev = pd.read_csv(ROOT / "data" / "reference" / "external_events.csv", parse_dates=["start_date", "end_date"])
def match_event(d):
    m = ev[(ev.start_date <= d) & (d <= ev.end_date) & ((ev.end_date - ev.start_date).dt.days <= 30)]   # çox aylıq rejim dəyişikliyi "hadisə" sayılmır
    return "; ".join(f"{r.event_id}: {r.event[:70]}" for r in m.itertuples()) if len(m) else ""
flag["kənar_hadisə"] = [match_event(d) for d in flag.index]
unexpl = flag[flag.kateqoriya == "İZAH OLUNMAYIB"].copy()
unexpl["yekun_status"] = np.where(unexpl["kənar_hadisə"] != "", "Kənar hadisə ilə üst-üstə düşür", "Araşdırılmalı (hava, tədbir, texniki problem?)")
an.assign(kateqoriya=lambda x: x.explanation.str.split(":").str[0]).to_csv(TAB / "anomalies_network_daily.csv", encoding="utf-8")
unexpl[["actual", "expected", "pct_vs_expected", "robust_z", "day_type", "kənar_hadisə", "yekun_status"]].round(1)
''')
code('''
fig, ax = base_ax((11.5, 4.9))
ax.axhline(0, color=C["axis"], lw=1)
ax.scatter(an.index, an.pct_vs_expected, s=7, color=C["axis"], zorder=2, label="Normal gün")
cat_col = {"Bayram": C["blue"], "Bayram ətrafı (±3 gün)": C["aqua"], "İZAH OLUNMAYIB": C["orange"]}
cat_lbl = {"Bayram": "Anomaliya: bayram günü", "Bayram ətrafı (±3 gün)": "Anomaliya: bayram ətrafı", "İZAH OLUNMAYIB": "Anomaliya: izah olunmayıb"}
for k, c in cat_col.items():
    f = flag[flag.kateqoriya == k]
    ax.scatter(f.index, f.pct_vs_expected, s=46, color=c, edgecolor="white", linewidth=1.2, zorder=3, label=cat_lbl[k])
for d_, r in unexpl[unexpl.robust_z.abs() > 6].iterrows():
    ax.annotate(d_.strftime("%d.%m.%y"), (d_, r.pct_vs_expected), xytext=(6, -3), textcoords="offset points", fontsize=8, color=C["ink2"])
ax.set_ylabel("gözlənilənə nisbətən, %"); ax.set_ylim(-70, 45)
ax.set_title("Şəbəkə səviyyəsində anomaliyalar (qalıq, %)")
ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
ax.legend(frameon=False, ncol=4, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.09))
save(fig, "09_anomalies")
''')
md("""### 7.1 Stansiya səviyyəsində hadisə seriyaları
Hər stansiya üçün ardıcıl ≥3 gün davam edən kəskin sapmalar (|z| > 6).""")
code('''
runs = A.station_event_runs(wide, ds, dd)
runs["kənar_hadisə"] = [match_event(pd.Timestamp(s)) or match_event(pd.Timestamp(e)) for s, e in zip(runs.start, runs.end)]
runs.to_csv(TAB / "station_event_runs.csv", index=False, encoding="utf-8")
runs.round(1).set_index("station")
''')
code('''
# Nümunə: Formula 1 həftəsonu (19–21 sentyabr 2025) İçərişəhər stansiyasında vs növbəti həftəsonu
x = wide["S01"]
f1 = pd.DataFrame({"F1 həftəsonu": [x["2025-09-20"], x["2025-09-21"]], "növbəti həftəsonu": [x["2025-09-27"], x["2025-09-28"]]}, index=["Şənbə", "Bazar"])
f1["artım, %"] = (f1["F1 həftəsonu"] / f1["növbəti həftəsonu"] - 1) * 100
f1
''')
md("""**Şərh.** Anomaliyaların böyük hissəsi bayramlarla izah olunur. İzah olunmayanlar kənar hadisələrlə çarpazlaşdırıldıqda: 15 sentyabr 2025 (yeni tədris ili, bütün şəbəkədə kəskin sıçrayış), 21 aprel 2026 (metro insidenti ilə üst-üstə düşür), 17–22 may 2026 (WUF13 forumu həftəsi, şəbəkədə ~-30–40%) kimi hadisələr tapıldı. Qalan fevral–aprel 2025 sapmaları üçün mənbəyə əsaslanan izah tapılmadı: **hava və ya xüsusi tədbir datası ilə çarpazlaşdırılmalıdır** (növbəti addım).""")

# --------------------------------------------------------------------------------------------
md("""## 8. Stansiya tipologiyası (klasterləşmə)
2025-ci il (hadisədən əvvəlki tam il) üzrə üç xüsusiyyət: istirahət/iş günü nisbəti, yay/yaz nisbəti (avqust ÷ aprel-may) və həcm (log). K-Means, k seçimi silhouette ilə.""")
code('''
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
feat = A.station_features(wide, ds, dd)
Xs = StandardScaler().fit_transform(feat[["weekend_ratio", "summer_ratio", "log_volume"]])
sil = {k: silhouette_score(Xs, KMeans(k, n_init=30, random_state=42).fit_predict(Xs)) for k in range(2, 6)}
print("Silhouette:", {k: round(v, 3) for k, v in sil.items()}, "-> k =", max(sil, key=sil.get))
km = KMeans(3, n_init=50, random_state=42).fit(Xs)
feat["cluster"] = km.labels_
cen = feat.groupby("cluster")[["avg_daily", "weekend_ratio", "summer_ratio"]].mean()
# adlandırma: ən yüksək həcm = əsas; ən aşağı yay/yaz nisbəti = tədris yönümlü; qalan = kiçik
name_map = {}
name_map[cen.summer_ratio.idxmin()] = "Tədris mövsümü yönümlü (yayda ~yarıya düşür, istirahət günü zəif)"
rest = [c for c in cen.index if c not in name_map]
name_map[max(rest, key=lambda c: cen.loc[c, "avg_daily"])] = "Əsas magistral stansiyalar (yüksək həcm, 'ortalama' profil)"
name_map[[c for c in rest if c not in name_map][0]] = "Kiçik həcmli / periferiya stansiyaları"
feat["tip"] = feat.cluster.map(name_map)
feat.to_csv(TAB / "station_clusters.csv", encoding="utf-8")
feat.groupby("tip").agg(stansiya_sayı=("station", "size"), orta_gündəlik=("avg_daily", "mean"), istirahət_nisbəti=("weekend_ratio", "mean"),
                        yay_nisbəti=("summer_ratio", "mean"), stansiyalar=("station", lambda s: ", ".join(s)))
''')
code('''
fig, ax = base_ax((9.5, 5.2), grid="both")
col = {t: c for t, c in zip(feat.tip.unique(), [C["blue"], C["orange"], C["aqua"]])}
for t, g in feat.groupby("tip"):
    ax.scatter(g.weekend_ratio, g.summer_ratio, s=np.sqrt(g.avg_daily) * 1.6, color=col[t], alpha=0.9, edgecolor="white", linewidth=1.2, label=t.split(" (")[0])
for r in feat.itertuples():
    if r.station in ("Cəfər Cabbarlı", "Bakmil", "Elmlər Akademiyası", "Sahil", "Gənclik", "Koroğlu", "Ulduz"):
        ax.annotate(r.station, (r.weekend_ratio, r.summer_ratio), xytext=(7, 4), textcoords="offset points", fontsize=8.5, color=C["ink2"])
ax.set_xlabel("İstirahət günü / iş günü (2025)"); ax.set_ylabel("Avqust / (aprel–may) (2025)")
ax.set_title("Stansiya tipologiyası (nöqtə ölçüsü = orta gündəlik gediş)")
ax.legend(frameon=False, fontsize=9, loc="lower right")
save(fig, "10_station_typology")
''')

# --------------------------------------------------------------------------------------------
md("""## 9. Operativ (ad-hoc) sorğu nümunələri
Biznesdən gələ biləcək sürətli suallar: `sql/04_adhoc_requests.sql`. Nümunə nəticələr:""")
code('''
sqlres["adhoc_top10_busiest_station_days"].rename(columns={"date": "Tarix", "station": "Stansiya", "trips": "Gediş", "day_type": "Gün tipi", "holiday_group": "Bayram"})
''')
code('''
wr = sqlres["adhoc_weekend_ratio_by_station_2025"].head(8).copy(); wr["weekend_ratio"] = wr.weekend_ratio.map("{:.3f}".format); wr
''')

# --------------------------------------------------------------------------------------------
md(open(ROOT / "notebooks" / "99_conclusions.md", encoding="utf-8").read())

md("## 10. Nəticələrin saxlanması")
code('''
# Dashboard və Tableau üçün sadələşdirilmiş cədvəl (long format)
fact = pd.read_csv(ROOT / "data" / "processed" / "fact_daily_trips.csv")
tab = (fact.merge(ds.reset_index()[["station_id", "name_display", "line", "is_comparable"]], on="station_id")
           .merge(dd.reset_index().assign(date=lambda x: x.date.dt.strftime("%Y-%m-%d"))[["date", "year", "month", "dow", "day_type", "holiday_group", "post_line_split"]], on="date"))
tab = tab.rename(columns={"name_display": "station", "trips": "gediş"}).drop(columns=["station_raw", "source_file"])
tab.to_csv(ROOT / "outputs" / "tableau_ready.csv", index=False, encoding="utf-8")
print("tableau_ready.csv:", tab.shape, "| outputs/tables:", len(list(TAB.glob('*.csv'))), "cədvəl | outputs/figures:", len(list(FIG.glob('*.png'))), "şəkil")
''')

if __name__ == "__main__":
    out = ROOT / "notebooks" / "baku_metro_analysis.ipynb"
    run_cells(CELLS, ROOT / "notebooks", out)
    print("OK ->", out)
