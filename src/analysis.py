"""
Bakı Metrosu layihəsi - analitik funksiyalar (statistika, təsir qiymətləndirməsi, anomaliya).

Hər şey numpy / pandas / scipy / scikit-learn ilə yazılıb (statsmodels tələb olunmur).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "metro.db"
SPLIT = pd.Timestamp("2026-08-15")  # "28 May" - "Nizami" arası qatar hərəkəti dayandı
RNG_SEED = 42


# --------------------------------------------------------------------------
# Yükləmə
# --------------------------------------------------------------------------
def load_data():
    """Qaytarır: wide (date x station_id), dim_date (index=date), dim_station (index=station_id)."""
    con = sqlite3.connect(DB)
    fact = pd.read_sql("SELECT date, station_id, trips FROM fact_trips", con, parse_dates=["date"])
    dd = pd.read_sql("SELECT * FROM dim_date", con, parse_dates=["date"]).set_index("date")
    ds = pd.read_sql("SELECT * FROM dim_station", con).set_index("station_id")
    con.close()
    wide = fact.pivot(index="date", columns="station_id", values="trips").sort_index()
    return wide, dd, ds


# --------------------------------------------------------------------------
# OLS + Newey-West (HAC) standart xətalar
# --------------------------------------------------------------------------
def ols(y: np.ndarray, X: pd.DataFrame, hac_lags: int = 7) -> pd.DataFrame:
    """Adi ən kiçik kvadratlar. Gündəlik zaman sırası avtokorrelyasiyalı olduğu üçün HAC (Newey-West) SE."""
    Xv = X.to_numpy(float)
    yv = np.asarray(y, float)
    n, k = Xv.shape
    XtX_inv = np.linalg.inv(Xv.T @ Xv)
    beta = XtX_inv @ Xv.T @ yv
    resid = yv - Xv @ beta
    Xe = Xv * resid[:, None]
    S = Xe.T @ Xe
    for lag in range(1, hac_lags + 1):
        w = 1 - lag / (hac_lags + 1)
        G = Xe[lag:].T @ Xe[:-lag]
        S += w * (G + G.T)
    cov = XtX_inv @ S @ XtX_inv * n / (n - k)
    se = np.sqrt(np.diag(cov))
    t = beta / se
    p = 2 * stats.t.sf(np.abs(t), n - k)
    r2 = 1 - (resid @ resid) / (((yv - yv.mean()) ** 2).sum())
    out = pd.DataFrame({"coef": beta, "se": se, "t": t, "p_value": p}, index=X.columns)
    out.attrs.update(r2=r2, n=n, k=k)
    return out


# --------------------------------------------------------------------------
# Əsas seriyalar
# --------------------------------------------------------------------------
def network_series(wide: pd.DataFrame, ds: pd.DataFrame, which: str = "comparable") -> pd.Series:
    ids = ds.index[ds.is_comparable == 1] if which == "comparable" else ds.index
    return wide[ids].sum(axis=1, min_count=len(ids))


def group_series(wide: pd.DataFrame, ds: pd.DataFrame) -> dict[str, pd.Series]:
    """Müqayisə edilə bilən şəbəkə, xətlər üzrə cəmlər."""
    comp = ds[ds.is_comparable == 1]
    out = {"Şəbəkə (25 stansiya)": wide[comp.index].sum(axis=1, min_count=len(comp))}
    for line, az in (("Red", "Qırmızı xətt"), ("Green", "Yaşıl xətt"), ("Purple", "Bənövşəyi xətt")):
        ids = comp.index[comp.line == line]
        out[az] = wide[ids].sum(axis=1, min_count=len(ids))
    return out


# --------------------------------------------------------------------------
# Həftəlik illik müqayisə (YoY), 364 gün geriyə (həftənin günü uyğun gəlir)
# --------------------------------------------------------------------------
def weekly_yoy(s: pd.Series, dd: pd.DataFrame, min_days: int = 5) -> pd.DataFrame:
    """
    s: gündəlik seriya (2025-01-01 .. 2026-10-31).
    Hər 2026 günü üçün 364 gün əvvəlki gün ilə cüt qurulur. Bayram və bayram qonşusu günlər
    (hər iki ildə) kənarlaşdırılır, çünki Ramazan/Qurban bayramları ildən-ilə sürüşür.
    Həftələr SPLIT (15 avqust, şənbə) günündən başlayır: week=0 ilk təsir həftəsidir.
    """
    cur = s[s.index >= "2026-01-01"].rename("cur")
    prev = s.reindex(cur.index - pd.Timedelta(days=364)).set_axis(cur.index).rename("prev")
    df = pd.concat([cur, prev], axis=1)
    hol = (dd.is_holiday | dd.near_holiday).astype(bool)
    bad = hol.reindex(df.index).values | hol.reindex(df.index - pd.Timedelta(days=364)).values
    df = df[~bad].dropna()
    df["week"] = np.floor((df.index - SPLIT).days / 7).astype(int)
    w = df.groupby("week").agg(cur=("cur", "sum"), prev=("prev", "sum"), n=("cur", "size"))
    w = w[w.n >= min_days]
    w["log_yoy"] = np.log(w.cur / w.prev)
    w["yoy_pct"] = (w.cur / w.prev - 1) * 100
    w["week_start"] = SPLIT + pd.to_timedelta(w.index * 7, unit="D")
    return w


def did_effect(w: pd.DataFrame, post_weeks: tuple[int, int] = (0, 10), n_boot: int = 10000, seed: int = RNG_SEED) -> dict:
    """Fərqlər-fərqi: (post orta log-YoY) - (pre orta log-YoY). Bootstrap CI həftələr üzrə."""
    pre = w.loc[w.index < 0, "log_yoy"].to_numpy()
    post = w.loc[(w.index >= post_weeks[0]) & (w.index <= post_weeks[1]), "log_yoy"].to_numpy()
    if len(post) == 0:
        return dict(effect_pct=np.nan, ci_lo=np.nan, ci_hi=np.nan, pre_yoy_pct=np.nan, post_yoy_pct=np.nan, n_pre=len(pre), n_post=0)
    rng = np.random.default_rng(seed)
    bs = np.array([rng.choice(post, len(post)).mean() - rng.choice(pre, len(pre)).mean() for _ in range(n_boot)])
    eff = post.mean() - pre.mean()
    return dict(
        effect_pct=(np.exp(eff) - 1) * 100,
        ci_lo=(np.exp(np.percentile(bs, 2.5)) - 1) * 100,
        ci_hi=(np.exp(np.percentile(bs, 97.5)) - 1) * 100,
        pre_yoy_pct=(np.exp(pre.mean()) - 1) * 100,
        post_yoy_pct=(np.exp(post.mean()) - 1) * 100,
        n_pre=len(pre), n_post=len(post),
    )


def daily_log_yoy(s: pd.Series, dd: pd.DataFrame) -> pd.Series:
    """Gündəlik log(2026 / 2025, 364 gün geriyə); bayram və bayram qonşusu günlər kənarlaşdırılıb."""
    cur = s[s.index >= "2026-01-01"]
    prev = s.reindex(cur.index - pd.Timedelta(days=364)).set_axis(cur.index)
    hol = (dd.is_holiday | dd.near_holiday).astype(bool)
    bad = hol.reindex(cur.index).values | hol.reindex(cur.index - pd.Timedelta(days=364)).values
    return np.log(cur / prev)[~bad].dropna()


def placebo_effects(s: pd.Series, dd: pd.DataFrame, window_days: int = 35, min_pre_days: int = 56) -> pd.DataFrame:
    """
    Plasebo testi: həqiqi hadisədən ƏVVƏLKİ dövrdə (2026-01-01 .. 2026-08-14) saxta "kəsilmə nöqtələri".
    Hər saxta tarix c üçün: orta log-YoY [c, c+35 gün) - orta log-YoY [əvvəlki bütün günlər].
    Real effekt (eyni 35 günlük pəncərə) plasebo paylanmasının kənarındadırsa, nəticə təsadüfi deyil.
    """
    ly = daily_log_yoy(s, dd)
    pre = ly[ly.index < SPLIT]
    rows = []
    for c in pre.index:
        before = pre[pre.index < c]
        win = pre[(pre.index >= c) & (pre.index < c + pd.Timedelta(days=window_days))]
        if len(before) >= min_pre_days and len(win) >= 15 and (c + pd.Timedelta(days=window_days)) <= SPLIT:
            rows.append((c, (np.exp(win.mean() - before.mean()) - 1) * 100))
    return pd.DataFrame(rows, columns=["fake_break_date", "placebo_effect_pct"])


def real_effect_same_window(s: pd.Series, dd: pd.DataFrame, window_days: int = 35) -> float:
    """Plaseboya müqayisə üçün: real hadisənin eyni uzunluqlu pəncərədə effekti (15 avqust + 35 gün)."""
    ly = daily_log_yoy(s, dd)
    pre = ly[ly.index < SPLIT]
    win = ly[(ly.index >= SPLIT) & (ly.index < SPLIT + pd.Timedelta(days=window_days))]
    return (np.exp(win.mean() - pre.mean()) - 1) * 100


def counterfactual_loss(s: pd.Series, w: pd.DataFrame, dd: pd.DataFrame, n_boot: int = 5000, seed: int = RNG_SEED):
    """
    Əks-faktual: hadisə olmasaydı, 2026 gündəlik göstərici = (pre-dövr orta YoY əmsalı) x (364 gün əvvəlki 2025 göstəricisi).
    İtirilmiş gediş = əks-faktual - faktiki, 15 avqust - 31 oktyabr.
    """
    pre = w.loc[w.index < 0, "log_yoy"].to_numpy()
    post_days = s[(s.index >= SPLIT)].dropna()
    prev = s.reindex(post_days.index - pd.Timedelta(days=364)).to_numpy()
    actual = post_days.to_numpy()
    k0 = np.exp(pre.mean())
    cf = k0 * prev
    daily = pd.DataFrame({"actual": actual, "counterfactual": cf}, index=post_days.index)
    rng = np.random.default_rng(seed)
    lost = np.array([(np.exp(rng.choice(pre, len(pre)).mean()) * prev - actual).sum() for _ in range(n_boot)])
    return daily, dict(lost=(cf - actual).sum(), ci_lo=np.percentile(lost, 2.5), ci_hi=np.percentile(lost, 97.5),
                       lost_pct=(cf - actual).sum() / cf.sum() * 100)


# --------------------------------------------------------------------------
# Anomaliya aşkarlanması
# --------------------------------------------------------------------------
def robust_anomalies(s: pd.Series, dd: pd.DataFrame, window_weeks: int = 3, z_thr: float = 3.5) -> pd.DataFrame:
    """
    Gözlənilən dəyər: eyni həftə günü, ±3 həftə, EYNİ REJİM daxilində (15 avqustdan əvvəl/sonra), özü xaric median.
    Qalıq: log(faktiki / gözlənilən). Robust z = (qalıq - median) / (1.4826 x MAD). |z| > 3.5 -> anomaliya.
    Sonra hər anomaliya təqvimlə izah olunur (bayram / bayram qonşusu) və ya 'izah olunmayıb' kimi qalır.
    """
    s = s.dropna()
    regime = (s.index >= SPLIT).astype(int)
    exp = pd.Series(index=s.index, dtype=float)
    for d in s.index:
        nb = [d + pd.Timedelta(days=7 * k) for k in range(-window_weeks, window_weeks + 1) if k != 0]
        nb = [x for x in nb if x in s.index and int(x >= SPLIT) == int(d >= SPLIT)]
        # bayram günlərini "normal" qonşu kimi götürməyək
        nb = [x for x in nb if not dd.loc[x, "is_holiday"]]
        exp[d] = s[nb].median() if len(nb) >= 3 else np.nan
    res = np.log(s / exp).dropna()
    mad = np.median(np.abs(res - res.median()))
    z = (res - res.median()) / (1.4826 * mad)
    out = pd.DataFrame({"actual": s.reindex(res.index), "expected": exp.reindex(res.index).round(0),
                        "pct_vs_expected": (np.exp(res) - 1) * 100, "robust_z": z})
    out["day_type"] = dd.loc[out.index, "day_type"]
    out["holiday"] = dd.loc[out.index, "holiday_group"]
    out["near_holiday"] = dd.loc[out.index, "near_holiday"]
    out["is_anomaly"] = out.robust_z.abs() > z_thr
    hol_dates = dd.index[dd.is_holiday == 1]
    out["days_to_holiday"] = [int(np.min(np.abs((hol_dates - d).days))) for d in out.index]

    def explain(r):
        if r.day_type == "holiday":
            return f"Bayram: {r.holiday}"
        if r.days_to_holiday <= 3:
            return "Bayram ətrafı (±3 gün)"
        return "İZAH OLUNMAYIB"

    out["explanation"] = out.apply(explain, axis=1)
    return out


def station_event_runs(wide: pd.DataFrame, ds: pd.DataFrame, dd: pd.DataFrame, z_thr: float = 6.0, min_len: int = 3) -> pd.DataFrame:
    """Stansiya səviyyəsində ardıcıl (>= min_len gün) anomaliya seriyaları: stansiya bağlanması / məhdudiyyət namizədləri."""
    rows = []
    for sid in wide.columns:
        s = wide[sid].dropna()
        # eyni həftə günü, ±3 həftə, eyni rejim median
        exp = []
        for d in s.index:
            nb = [d + pd.Timedelta(days=7 * k) for k in (-3, -2, -1, 1, 2, 3)]
            nb = [x for x in nb if x in s.index and int(x >= SPLIT) == int(d >= SPLIT) and not dd.loc[x, "is_holiday"]]
            exp.append(s[nb].median() if len(nb) >= 3 else np.nan)
        res = np.log(s / pd.Series(exp, index=s.index)).dropna()
        res = res[~dd.loc[res.index, "is_holiday"].astype(bool) & (dd.loc[res.index, "near_holiday"] == 0)]
        mad = np.median(np.abs(res - res.median()))
        z = (res - res.median()) / (1.4826 * mad)
        flag = z.abs() > z_thr
        # ardıcıl günlər
        grp = (flag != flag.shift()).cumsum()
        for _, g in flag.groupby(grp):
            if g.iloc[0] and len(g) >= min_len:
                seg = res.loc[g.index]
                rows.append((sid, ds.loc[sid, "name_display"], ds.loc[sid, "line"], g.index[0].date(), g.index[-1].date(), len(g),
                             (np.exp(seg.mean()) - 1) * 100))
    return pd.DataFrame(rows, columns=["station_id", "station", "line", "start", "end", "days", "avg_pct_vs_expected"])


# --------------------------------------------------------------------------
# Stansiya tipologiyası
# --------------------------------------------------------------------------
def station_features(wide: pd.DataFrame, ds: pd.DataFrame, dd: pd.DataFrame) -> pd.DataFrame:
    """2025 ili (hadisədən əvvəl, tam il) üzrə stansiya xüsusiyyətləri."""
    w25 = wide[wide.index.year == 2025]
    d25 = dd.loc[w25.index]
    wk = w25[d25.day_type == "workday"].mean()
    we = w25[d25.day_type.isin(["saturday", "sunday"])].mean()
    aug = w25[w25.index.month == 8].mean()
    spring = w25[w25.index.month.isin([4, 5])].mean()
    f = pd.DataFrame({
        "avg_daily": w25.mean(),
        "weekend_ratio": we / wk,
        "summer_ratio": aug / spring,
    })
    f["log_volume"] = np.log10(f.avg_daily)
    f["station"] = ds.loc[f.index, "name_display"]
    f["line"] = ds.loc[f.index, "line"]
    return f
