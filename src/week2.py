# %% [markdown]
# # Неделя 2: ответы на вопросы руководителя
# Расчёт идёт по **очищенным данным** недели 1 (`output/cleaned_events.csv`).
# Метрики активности исключают 2 597 строк подозрительного всплеска входов (флаг `activity_excluded`).
# Запуск: `python src/week2.py` (после `python src/analysis.py`).

# %%
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    ROOT = Path(__file__).resolve().parent.parent
except NameError:
    ROOT = Path.cwd().parent if Path.cwd().name in ("notebooks", "src") else Path.cwd()
OUT = ROOT / "output"; W2 = OUT / "week2"; CH = W2 / "charts"
CH.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.grid": True, "grid.alpha": .25,
                     "axes.spines.top": False, "axes.spines.right": False})
B, RED, GR, OR = "#2b6cb0", "#c53030", "#a0aec0", "#dd8a2b"
START, END = pd.Timestamp("2026-08-01"), pd.Timestamp("2026-11-01")
R = {}

ev = pd.read_csv(OUT / "cleaned_events.csv", low_memory=False, parse_dates=["event_time"])
users = pd.read_csv(ROOT / "data" / "users.csv", parse_dates=["registered_at"])
dep = pd.read_csv(ROOT / "data" / "departments.csv")
ev["date"] = pd.to_datetime(ev.event_date)      # для 9 событий с неизвестным временем известна только дата
ev["week_start"] = ev.date - pd.to_timedelta(ev.date.dt.dayofweek, unit="D")
act = ev[~ev.activity_excluded & ev.user_id.notna()].copy()     # активность пользователей
body = ev[~ev.activity_excluded].copy()                        # все события без всплеска
act["user_id"] = act.user_id.astype(int)
R["events_clean"] = len(ev); R["events_burst"] = int(ev.activity_excluded.sum())
R["active_users"] = int(act.user_id.nunique()); R["registered"] = len(users)
u = users.merge(dep, on="department_id")

# %% [markdown]
# ## 1. Какие отделы плохо используют портал и насколько
# Доля = активные в месяце / зарегистрированные к концу месяца (новые сотрудники не занижают долю раньше времени).

# %%
months = [("aug", "2026-08-01", "2026-09-01"), ("sep", "2026-09-01", "2026-10-01"), ("oct", "2026-10-01", "2026-11-01")]
rows = []
for (did, dname), g in u.groupby(["department_id", "name"]):
    r = {"department_id": did, "department": dname}
    for m, lo, hi in months:
        reg = int((g.registered_at < hi).sum())
        actm = int(act[(act.date >= lo) & (act.date < hi) & act.user_id.isin(g.user_id)].user_id.nunique())
        r[f"registered_{m}"], r[f"active_{m}"] = reg, actm
        r[f"share_{m}_pct"] = round(actm / reg * 100, 1)
    evs = body[body.user_id.isin(g.user_id)]
    r["registered_total"] = len(g)
    r["active_period"] = int(act[act.user_id.isin(g.user_id)].user_id.nunique())
    r["share_period_pct"] = round(r["active_period"] / len(g) * 100, 1)
    r["events"] = len(evs); r["events_per_registered"] = round(len(evs) / len(g), 1)
    r["events_per_active"] = round(len(evs) / max(r["active_period"], 1), 1)
    rows.append(r)
D = pd.DataFrame(rows).sort_values("share_oct_pct").reset_index(drop=True)
D.to_csv(W2 / "q1_department_monthly.csv", index=False, encoding="utf-8-sig")
low = D.iloc[0]; others = D.iloc[1:]
R["q1"] = {"dept": low.department, "registered": int(low.registered_total), "active_period": int(low.active_period),
           "share_period": float(low.share_period_pct), "active_oct": int(low.active_oct), "registered_oct": int(low.registered_oct),
           "share_oct": float(low.share_oct_pct), "share_aug": float(low.share_aug_pct), "share_sep": float(low.share_sep_pct),
           "epr": float(low.events_per_registered), "epa": float(low.events_per_active),
           "others_epr_min": float(others.events_per_registered.min()), "others_epr_max": float(others.events_per_registered.max()),
           "others_epr_median": float(others.events_per_registered.median()),
           "others_oct_min": float(others.share_oct_pct.min()), "others_oct_max": float(others.share_oct_pct.max()),
           "others_oct_min_name": others.iloc[0].department, "others_period_min": float(others.share_period_pct.min()),
           "never_active": int(low.registered_total - low.active_period),
           "events_share_of_portal_pct": round(float(low.events) / len(body) * 100, 1),
           "employees_share_pct": round(float(low.registered_total) / len(users) * 100, 1)}
print(D[["department", "registered_total", "active_period", "share_period_pct", "share_aug_pct", "share_sep_pct", "share_oct_pct", "events_per_registered", "events_per_active"]].to_string())

fig, ax = plt.subplots(1, 2, figsize=(11, 3.9), gridspec_kw={"width_ratios": [1.25, 1]})
Dp = D.sort_values("events_per_registered", ascending=True).reset_index(drop=True)
y = np.arange(len(Dp)); h = .26
for i, (m, c, ml) in enumerate(zip(["aug", "sep", "oct"], [GR, "#6a9fd3", B], ["август", "сентябрь", "октябрь"])):
    ax[0].barh(y + (i - 1) * h, Dp[f"share_{m}_pct"], height=h, color=c, label=ml)
ax[0].set_yticks(y); ax[0].set_yticklabels(Dp.department, fontsize=8); ax[0].set_xlim(0, 108)
ax[0].set_title("Доля активных сотрудников по месяцам, %", fontsize=10); ax[0].legend(fontsize=7, loc="lower right")
ax[1].barh(y, Dp.events_per_registered, color=[RED if d == low.department else B for d in Dp.department])
ax[1].set_yticks(y); ax[1].set_yticklabels([]); ax[1].set_title("Событий на зарегистрированного за период", fontsize=10)
for i, v in enumerate(Dp.events_per_registered): ax[1].text(v, i, f" {v:.0f}", va="center", fontsize=8)
ax[1].set_xlim(0, Dp.events_per_registered.max() * 1.15)
plt.tight_layout(); plt.savefig(CH / "w2_01_departments.png", dpi=150); plt.close()

# %% [markdown]
# ## 2. Модуль AI-отчётов: развитие и сбои

# %%
ar = body[body.module == "ai_reports"].copy()
gen = ar[ar.action == "generate_report"]; err = gen[gen.status == "error"]
span = pd.date_range(ar.date.min(), ar.date.max())
wk = ar.groupby("week_start").agg(opens=("action", lambda a: (a == "open_module").sum()),
        generations=("action", lambda a: (a == "generate_report").sum()),
        errors=("status", lambda s: (s == "error").sum()), users=("user_id", "nunique")).reset_index()
wk["error_rate_pct"] = (wk.errors / wk.generations * 100).round(1)
wk["days_in_period"] = wk.week_start.apply(lambda w: int(((span >= w) & (span < w + pd.Timedelta(days=7))).sum()))
wk.to_csv(W2 / "q2_ai_reports_weekly.csv", index=False, encoding="utf-8-sig")
byday = gen.groupby("date").agg(generations=("event_id", "count"), errors=("status", lambda s: (s == "error").sum())).reset_index()
byday.to_csv(W2 / "q2_ai_reports_daily.csv", index=False, encoding="utf-8-sig")
worst = byday.loc[byday.errors.idxmax()]; wd = pd.Timestamp(worst.date)
inc = err[err.date == wd]; succ_day = gen[(gen.date == wd) & (gen.status == "success")]
win_lo, win_hi = inc.event_time.min(), inc.event_time.max()
succ_in_win = succ_day[(succ_day.event_time >= win_lo) & (succ_day.event_time <= win_hi)]
rest = gen[gen.date != wd]; rest_err = rest[rest.status == "error"]
retry_ok = sum(bool(((succ_day.user_id == uid) & (succ_day.event_time > g.event_time.min())).any()) for uid, g in inc.groupby("user_id"))
rep = gen.groupby("user_id").size(); users_ai = ar.user_id.dropna().nunique()
fullw = wk[wk.days_in_period == 7]
R["q2"] = {"first_date": str(ar.date.min().date()), "opens": int((ar.action == "open_module").sum()), "generations": len(gen), "errors": len(err),
           "error_rate_pct": round(len(err) / len(gen) * 100, 1), "users": int(users_ai), "users_share_pct": round(users_ai / R["active_users"] * 100, 1),
           "users_repeat": int((rep >= 2).sum()), "gen_per_user_median": float(rep.median()),
           "incident_date": str(wd.date()), "incident_errors": int(worst.errors), "incident_generations": int(worst.generations),
           "incident_rate_pct": round(worst.errors / worst.generations * 100), "incident_from": str(win_lo.time()), "incident_to": str(win_hi.time()),
           "incident_users": int(inc.user_id.nunique()), "incident_success_inside": len(succ_in_win), "incident_user_retry_ok": int(retry_ok),
           "rest_errors": len(rest_err), "rest_generations": len(rest), "rest_rate_pct": round(len(rest_err) / len(rest) * 100, 1),
           "other_modules_errors": int(body[(body.module != "ai_reports") & (body.status == "error") & (body.action != "login")].shape[0]),
           "w_first": {k: int(wk.iloc[0][k]) for k in ["generations", "users"]}, "w_last": {k: int(wk.iloc[-1][k]) for k in ["generations", "users"]},
           "full_first": {"week": str(fullw.iloc[0].week_start.date()), "generations": int(fullw.iloc[0].generations), "users": int(fullw.iloc[0].users)},
           "full_last": {"week": str(fullw.iloc[-1].week_start.date()), "generations": int(fullw.iloc[-1].generations), "users": int(fullw.iloc[-1].users)},
           "week_incident_rate_pct": float(wk[wk.week_start == wd - pd.Timedelta(days=wd.dayofweek)].error_rate_pct.iloc[0]),
           "other_weeks_rate_min": float(wk[wk.week_start != wd - pd.Timedelta(days=wd.dayofweek)].error_rate_pct.min()),
           "other_weeks_rate_max": float(wk[wk.week_start != wd - pd.Timedelta(days=wd.dayofweek)].error_rate_pct.max())}
print(wk.to_string()); print(json.dumps(R["q2"], ensure_ascii=False))

fig, ax = plt.subplots(1, 2, figsize=(11, 3.6), gridspec_kw={"width_ratios": [1, 1.25]})
lbl = wk.week_start.dt.strftime("%d.%m")
ax[0].bar(lbl, wk.generations - wk.errors, color=B, label="успешные"); ax[0].bar(lbl, wk.errors, bottom=wk.generations - wk.errors, color=RED, label="ошибки")
ax[0].set_title("AI-отчёты: генерации по неделям", fontsize=10); ax[0].tick_params(axis="x", rotation=40, labelsize=8); ax[0].legend(fontsize=7, loc="upper left")
ax2 = ax[0].twinx(); ax2.plot(lbl, wk.users, color=OR, marker="o"); ax2.set_ylabel("пользователей (оранжевая линия)", fontsize=8); ax2.grid(False)
bd = byday.set_index("date").reindex(pd.date_range(byday.date.min(), byday.date.max())).fillna(0)
ax[1].bar(bd.index, bd.errors, color=[RED if d == wd else "#e8a0a0" for d in bd.index]); ax[1].set_title("AI-отчёты: ошибки генерации по дням", fontsize=10)
ax[1].annotate(f"{wd:%d.%m}: {int(worst.errors)} ошибок\nиз {int(worst.generations)} генераций", (wd, worst.errors), xytext=(-120, -4),
               textcoords="offset points", fontsize=8, arrowprops=dict(arrowstyle="->", color="#555"))
ax[1].tick_params(axis="x", rotation=30, labelsize=8)
plt.tight_layout(); plt.savefig(CH / "w2_02_ai_reports.png", dpi=150); plt.close()

# %% [markdown]
# ## 3. Сценарий «Протокол совещания»: где теряются пользователи
# Шаги по порядку внутри сессии: open_module → upload_audio → generate_protocol → export_protocol
# («скачать протокол» в данных = `export_protocol`). Шаг засчитывается, если до него в той же сессии выполнены предыдущие.

# %%
STEPS = ["open_module", "upload_audio", "generate_protocol", "export_protocol"]
NAMES = ["Открыл модуль", "Загрузил запись", "Сформировал протокол", "Скачал протокол"]
mp = act[act.module == "meeting_protocol"].sort_values(["session_id", "event_time", "event_id"], na_position="last")
def depth(actions):
    i = 0
    for a_ in actions:
        if i < 4 and a_ == STEPS[i]: i += 1
    return i
sd = mp.groupby("session_id").action.apply(lambda l: depth(list(l)))
sess_reach = [int((sd >= k).sum()) for k in range(1, 5)]
ud = mp.groupby("session_id").agg(user=("user_id", "first")).join(sd.rename("d")).groupby("user").d.max()
user_reach = [int((ud >= k).sum()) for k in range(1, 5)]
F = pd.DataFrame({"step": STEPS, "step_ru": NAMES, "sessions": sess_reach, "users": user_reach})
for c in ["sessions", "users"]:
    F[f"{c}_lost_vs_prev"] = (F[c].shift(1) - F[c]).astype("Int64")
    F[f"{c}_lost_pct_vs_prev"] = ((1 - F[c] / F[c].shift(1)) * 100).round(1)
    F[f"{c}_pct_of_first"] = (F[c] / F[c].iloc[0] * 100).round(1)
F.to_csv(W2 / "q3_protocol_funnel.csv", index=False, encoding="utf-8-sig")
mpe = body[body.module == "meeting_protocol"]
stuck = sd[sd == 2].index; stuck_u = set(mp[mp.session_id.isin(stuck)].user_id)
gen_u = set(mp[mp.action == "generate_protocol"].user_id)
R["q3"] = {"sessions": sess_reach, "users": user_reach,
           "sessions_lost_pct": [None] + [float(x) for x in F.sessions_lost_pct_vs_prev.iloc[1:]],
           "users_lost_pct": [None] + [float(x) for x in F.users_lost_pct_vs_prev.iloc[1:]],
           "sessions_lost": [None] + [int(x) for x in F.sessions_lost_vs_prev.iloc[1:]],
           "worst_step": NAMES[int(F.sessions_lost_pct_vs_prev.iloc[1:].astype(float).idxmax())],
           "errors_in_module": int((mpe.status == "error").sum()),
           "end_to_end_sessions_pct": round(sess_reach[3] / sess_reach[0] * 100, 1),
           "export_after_generate_pct": round(sess_reach[3] / sess_reach[2] * 100, 1),
           "stuck_sessions": int(len(stuck)), "stuck_users": len(stuck_u), "stuck_users_never_generated": len(stuck_u - gen_u)}
print(F.to_string()); print(R["q3"])

fig, ax = plt.subplots(1, 2, figsize=(11, 3.4))
for a_, col, ttl in [(ax[0], "sessions", "сессии"), (ax[1], "users", "пользователи")]:
    vals = F[col].tolist(); a_.barh(NAMES[::-1], vals[::-1], color=B)
    for i, v in enumerate(vals[::-1]): a_.text(v, i, f" {v}", va="center", fontsize=9)
    for k in range(1, 4):
        a_.text(max(vals) * 1.02, 3 - k + .5, f"−{F[f'{col}_lost_pct_vs_prev'].iloc[k]:.0f}%", color=RED, fontsize=9, ha="left", va="center", fontweight="bold")
    a_.set_xlim(0, max(vals) * 1.28); a_.set_title(f"Воронка «Протокол совещания»: {ttl}", fontsize=10)
plt.tight_layout(); plt.savefig(CH / "w2_03_funnel.png", dpi=150); plt.close()

# %% [markdown]
# ## 4. Сколько пользователей перестали заходить после первой недели
# A (основное) — активны 1–7 августа и ни разу после 7 августа.
# B — нет событий позже 7-го дня после первого события пользователя (первое событие не позже 24.10, чтобы у всех было ≥7 дней наблюдения).
# C — нет событий в последние 30 дней (с 02.10).

# %%
fa = act.groupby("user_id").date.agg(first="min", last="max")
wk1 = fa[fa["first"] < "2026-08-08"].index
later = set(act[act.date >= "2026-08-08"].user_id)
A_lost = sorted(set(wk1) - later)
elig = fa[fa["first"] <= "2026-10-24"]
B_lost = elig[(elig["last"] - elig["first"]).dt.days <= 6]
C_gone = fa[fa["last"] < "2026-10-02"]
R["q4"] = {"A_cohort": len(wk1), "A_lost": len(A_lost), "A_pct": round(len(A_lost) / len(wk1) * 100, 1),
           "B_eligible": len(elig), "B_lost": len(B_lost), "B_pct": round(len(B_lost) / len(elig) * 100, 1),
           "C_gone": len(C_gone), "C_pct": round(len(C_gone) / len(fa) * 100, 1), "ever_active": len(fa)}
L = u[u.user_id.isin(A_lost)][["user_id", "name", "position", "registered_at"]].copy()
cnt = act[act.user_id.isin(A_lost)].groupby("user_id").agg(events=("event_id", "count"), active_days=("date", "nunique"), last_date=("date", "max"))
L = L.merge(cnt, left_on="user_id", right_index=True).rename(columns={"name": "department"}).sort_values("user_id")
L.to_csv(W2 / "q4_churned_week1_users.csv", index=False, encoding="utf-8-sig")
fwe = act[act.date < "2026-08-08"].groupby("user_id").size()
R["q4"].update({"A_events_median": float(L.events.median()), "A_days_max": int(L.active_days.max()),
                "A_by_dept": {k: int(v) for k, v in L.department.value_counts().items()},
                "A_first_week_events_lost_median": float(fwe.loc[A_lost].median()), "A_first_week_events_stay_median": float(fwe.drop(A_lost).median())})
coh = act[act.user_id.isin(wk1)].copy(); coh["win"] = (coh.date - START).dt.days // 7
Rt = pd.DataFrame([{"window": k + 1, "from": (START + pd.Timedelta(days=7 * k)).date(), "to": (START + pd.Timedelta(days=7 * k + 6)).date(),
                    "active": int(coh[coh.win == k].user_id.nunique())} for k in range(13)])
Rt["share_of_cohort_pct"] = (Rt.active / len(wk1) * 100).round(1)
Rt.to_csv(W2 / "q4_week1_cohort_retention.csv", index=False, encoding="utf-8-sig")
R["q4"]["cohort_share_min_after"] = float(Rt.share_of_cohort_pct.iloc[1:].min()); R["q4"]["cohort_share_max_after"] = float(Rt.share_of_cohort_pct.iloc[1:].max())
pd.DataFrame([
    {"definition": "A: активны 1–7.08 и не появлялись после 7.08", "base": len(wk1), "users_lost": len(A_lost), "share_pct": R["q4"]["A_pct"]},
    {"definition": "B: нет событий позже 7-го дня после первого события", "base": len(elig), "users_lost": len(B_lost), "share_pct": R["q4"]["B_pct"]},
    {"definition": "C: нет событий с 02.10 (среди всех активных)", "base": len(fa), "users_lost": len(C_gone), "share_pct": R["q4"]["C_pct"]},
]).to_csv(W2 / "q4_churn_definitions.csv", index=False, encoding="utf-8-sig")
print(R["q4"]); print(Rt.to_string())

fig, ax = plt.subplots(1, 2, figsize=(11, 3.4), gridspec_kw={"width_ratios": [1.5, 1]})
ax[0].plot(Rt.window, Rt.share_of_cohort_pct, marker="o", color=B); ax[0].set_ylim(0, 112); ax[0].set_xticks(Rt.window)
ax[0].set_xlabel("7-дневное окно от 01.08 (1 = 1–7.08)", fontsize=8)
ax[0].set_title(f"Когорта 1-й недели ({len(wk1)} польз.): доля активных в окне, %", fontsize=10)
for x_, y_ in zip(Rt.window, Rt.share_of_cohort_pct): ax[0].text(x_, y_ + 4, f"{y_:.0f}", ha="center", fontsize=7)
defs = ["A: не вернулись\nпосле 1–7.08", "B: не вернулись\nпосле 7 дней\nс 1-го визита", "C: нет событий\nс 02.10"]
vals = [R["q4"]["A_lost"], R["q4"]["B_lost"], R["q4"]["C_gone"]]; pct = [R["q4"]["A_pct"], R["q4"]["B_pct"], R["q4"]["C_pct"]]
ax[1].bar(defs, vals, color=[B, "#6a9fd3", GR])
for i, (v, p_) in enumerate(zip(vals, pct)): ax[1].text(i, v, f"{v}\n({p_:.0f}%)", ha="center", va="bottom", fontsize=9)
ax[1].set_ylim(0, max(vals) * 1.3); ax[1].tick_params(axis="x", labelsize=7); ax[1].set_title("Пользователи, перестали заходить", fontsize=10)
plt.tight_layout(); plt.savefig(CH / "w2_04_churn.png", dpi=150); plt.close()

# %% [markdown]
# ## 5. Подозрительное для администраторов

# %%
burst = ev[ev.suspicious_login_burst]
bu = int(burst.user_id.iloc[0]); bd0, bd1 = burst.event_time.min(), burst.event_time.max()
days137 = sorted(act[act.user_id == bu].date.dt.date.unique())
before = [d for d in days137 if d < bd0.date()]; after = [d for d in days137 if d > bd0.date()]
dd = act[act.duplicated(["user_id", "event_time", "module", "action"], keep=False) & act.event_time.notna()]
R["q5"] = {"burst_user": bu, "burst_events": len(burst), "burst_from": str(bd0), "burst_to": str(bd1),
           "burst_minutes": round((bd1 - bd0).total_seconds() / 60), "burst_per_min": round(len(burst) / ((bd1 - bd0).total_seconds() / 60), 1),
           "burst_sessions": int(burst.session_id.nunique()), "login_total": int((ev.action == "login").sum()),
           "login_errors_other": int(((ev.action == "login") & (ev.status == "error") & ~ev.suspicious_login_burst).sum()),
           "u_last_before": str(before[-1]), "u_first_after": str(after[0]),
           "u_gap_days": (pd.Timestamp(after[0]) - pd.Timestamp(before[-1])).days, "u_days_active": len(days137),
           "null_user_events": int(ev.user_id.isna().sum()), "same_second_events": int(len(dd))}
daily_err = ev[ev.status == "error"].assign(kind=lambda d: np.where(d.suspicious_login_burst, "login_burst", np.where(d.module == "ai_reports", "ai_reports", "other"))) \
    .groupby(["date", "kind"]).size().unstack(fill_value=0).reindex(pd.date_range(START, END - pd.Timedelta(days=1)), fill_value=0)
daily_err.rename_axis("date").to_csv(W2 / "q5_errors_by_day.csv", encoding="utf-8-sig")
q = R["q2"]; q5 = R["q5"]
A5 = pd.DataFrame([
    {"anomaly": f"Всплеск неудачных входов user {bu}", "evidence": f"{len(burst)} login/error за {q5['burst_minutes']} мин ({bd0:%d.%m %H:%M}–{bd1:%H:%M}), ≈{q5['burst_per_min']}/мин, {q5['burst_sessions']} сессий по одному событию; в остальное время неудачных входов {q5['login_errors_other']} из {q5['login_total']}",
     "priority": "высокий", "action": "проверить журнал/IP, сбросить пароль, включить блокировку и алерт"},
    {"anomaly": "Сбой AI-отчётов", "evidence": f"{q['incident_date']}: {q['incident_errors']} ошибок из {q['incident_generations']} генераций ({q['incident_from'][:5]}–{q['incident_to'][:5]}), {q['incident_users']} пользователей",
     "priority": "высокий", "action": "разбор причин, алерт на долю ошибок"},
    {"anomaly": "Фоновые ошибки AI-отчётов", "evidence": f"{q['rest_errors']} ошибок из {q['rest_generations']} генераций ({q['rest_rate_pct']}%) вне инцидента; в остальных модулях ошибок нет",
     "priority": "средний", "action": "найти типовые причины"},
    {"anomaly": f"Неактивные учётные записи: {R['q1']['dept']}", "evidence": f"{R['q1']['never_active']} из {R['q1']['registered']} сотрудников без единого события",
     "priority": "средний", "action": "проверить доступы и обучение"},
    {"anomaly": "Невозможные даты событий", "evidence": "20 событий с годом 2027 и 10 с 1970-01-01", "priority": "средний", "action": "проверить источник логов и часы сервера"},
    {"anomaly": "События без user_id", "evidence": f"{q5['null_user_events']} событий", "priority": "низкий", "action": "проверить логирование"},
    {"anomaly": "Одинаковые события в одну секунду в разных сессиях", "evidence": f"{q5['same_second_events']} события (send_message)", "priority": "низкий", "action": "проверить дублирование на клиенте"},
])
A5.to_csv(W2 / "q5_anomalies.csv", index=False, encoding="utf-8-sig")
print(A5.to_string())

fig, ax = plt.subplots(figsize=(11, 3.2)); bottom = np.zeros(len(daily_err))
for k, c, nm in [("login_burst", RED, "неудачные входы (всплеск)"), ("ai_reports", OR, "ошибки AI-отчётов"), ("other", GR, "прочие")]:
    if k in daily_err:
        ax.bar(daily_err.index, daily_err[k], bottom=bottom, color=c, width=.9, label=nm); bottom += daily_err[k].values
ax.set_yscale("symlog", linthresh=10); ax.set_title("Ошибки (status=error) по дням, шкала сжата (symlog)", fontsize=10); ax.legend(fontsize=8)
plt.tight_layout(); plt.savefig(CH / "w2_05_errors_timeline.png", dpi=150); plt.close()

with open(W2 / "key_numbers_week2.json", "w", encoding="utf-8") as f:
    json.dump(R, f, ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print("OK")
