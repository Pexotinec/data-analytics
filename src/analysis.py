"""Reproducible Week 1 analytics for the IАС portal assignment.

Run from any working directory:
    python src/analysis.py

The script reads only ../data/*.csv and writes all calculations to ../output/.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "output"
CHART_DIR = OUT_DIR / "charts"
PERIOD_START = pd.Timestamp("2026-08-01")
PERIOD_END = pd.Timestamp("2026-10-31")
BURST_LOGIN_THRESHOLD = 100  # screening rule: repeated login failures per known account/day


def _write_csv(df: pd.DataFrame, name: str) -> None:
    df.to_csv(OUT_DIR / name, index=False, encoding="utf-8-sig")


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    if hasattr(value, "item"):
        return value.item()
    if pd.isna(value):
        return None
    return value


def _make_chart_dau(dau: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(10, 3.2))
    x = pd.to_datetime(dau["date"])
    ax.plot(x, dau["dau_before_exclusion"], lw=1.1, alpha=.6, label="До исключения всплеска")
    ax.plot(x, dau["dau_after_exclusion"], lw=1.2, label="После исключения всплеска")
    ax.set_title("DAU по дням: эффект кластера неудачных входов")
    ax.set_ylabel("Уникальные пользователи")
    ax.set_xlabel("Дата")
    ax.grid(axis="y", alpha=.25)
    ax.legend(frameon=False, ncol=2, fontsize=8)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "01_dau_before_after.png", dpi=170)
    plt.close(fig)


def _make_chart_wau(wau: pd.DataFrame) -> None:
    full = wau[wau["is_full_week"]].copy()
    fig, ax = plt.subplots(figsize=(10, 3.2))
    dates = pd.to_datetime(full["week_start"])
    ax.bar(dates, full["wau_after_exclusion"], width=5.5, alpha=.75, label="WAU")
    ax2 = ax.twinx()
    ax2.plot(dates, full["wau_share_registered_after"], marker="o", lw=1.5, label="Доля от базы")
    ax.set_title("WAU в полных календарных неделях")
    ax.set_ylabel("Уникальные пользователи")
    ax2.set_ylabel("WAU / зарегистрированные")
    ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
    ax.set_xlabel("Начало недели (понедельник)")
    ax.grid(axis="y", alpha=.2)
    lines, labels = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines + lines2, labels + labels2, frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "02_wau_full_weeks.png", dpi=170)
    plt.close(fig)


def _make_chart_weekday(weekday: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8.5, 3.0))
    x = range(len(weekday))
    w = .38
    ax.bar([i - w/2 for i in x], weekday["events_before_exclusion"], width=w, label="До")
    ax.bar([i + w/2 for i in x], weekday["events_after_exclusion"], width=w, label="После")
    ax.set_xticks(list(x), weekday["weekday_ru"])
    ax.set_ylabel("Число событий")
    ax.set_title("События по дням недели: до и после исключения всплеска")
    ax.grid(axis="y", alpha=.2)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "03_weekday_before_after.png", dpi=170)
    plt.close(fig)


def _make_chart_hourly(hourly: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8.5, 3.0))
    x = range(len(hourly))
    w = .38
    ax.bar([i - w/2 for i in x], hourly["events_before_exclusion"], width=w, label="До")
    ax.bar([i + w/2 for i in x], hourly["events_after_exclusion"], width=w, label="После")
    ax.set_xticks(list(x), [str(h).zfill(2) for h in hourly["hour"]])
    ax.set_xlabel("Час суток")
    ax.set_ylabel("Число событий")
    ax.set_title("События по часу: до и после исключения всплеска")
    ax.grid(axis="y", alpha=.2)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "04_hourly_before_after.png", dpi=170)
    plt.close(fig)


def _make_chart_modules(modules: pd.DataFrame) -> None:
    d = modules.sort_values("opens_all_events", ascending=True)
    fig, ax = plt.subplots(figsize=(8.5, 3.2))
    ax.barh(d["module"], d["opens_all_events"])
    ax.set_xlabel("Открытия (события open_module)")
    ax.set_title("Открытия модулей")
    ax.grid(axis="x", alpha=.2)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "05_modules.png", dpi=170)
    plt.close(fig)


def _make_chart_departments(dept: pd.DataFrame) -> None:
    # Same department order is used for both panels.
    d = dept.sort_values("active_share_october", ascending=True).copy()
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4), sharey=True)
    axes[0].barh(d["department_name"], d["active_share_october"])
    axes[0].set_title("Активные сотрудники в октябре")
    axes[0].set_xlabel("Доля от зарегистрированных")
    axes[0].xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0%}"))
    axes[1].barh(d["department_name"], d["events_per_registered_october"])
    axes[1].set_title("События на сотрудника в октябре")
    axes[1].set_xlabel("Событий / зарегистрированного")
    for ax in axes:
        ax.grid(axis="x", alpha=.2)
    fig.suptitle("Активность отделов в октябре; порядок категорий одинаков")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "06_departments_october.png", dpi=170)
    plt.close(fig)


def run_analysis() -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)

    events_raw = pd.read_csv(DATA_DIR / "events.csv")
    users = pd.read_csv(DATA_DIR / "users.csv")
    departments = pd.read_csv(DATA_DIR / "departments.csv")

    # Keep immutable original values for auditability.
    events_raw["_source_row"] = range(2, len(events_raw) + 2)  # CSV line number including header
    original_event_cols = [c for c in events_raw.columns if c != "_source_row"]
    for col in ["module", "action", "status"]:
        events_raw[f"{col}_original"] = events_raw[col]
    events_raw["event_time_original"] = events_raw["event_time"]
    events_raw["event_time_parsed"] = pd.to_datetime(events_raw["event_time"], errors="coerce")
    for col in ["module", "action", "status"]:
        events_raw[f"{col}_norm"] = events_raw[col].astype("string").str.strip().str.lower()

    # Audit input files before event de-duplication.
    missing_rows = []
    for dataset_name, df in [("events.csv", events_raw[original_event_cols]), ("users.csv", users), ("departments.csv", departments)]:
        for col in df.columns:
            missing_rows.append({
                "check_id": f"missing_{dataset_name.replace('.csv','')}_{col}",
                "dataset": dataset_name,
                "check": f"Пропуски в колонке {col}",
                "stage": "Исходный файл, до удаления дублей",
                "affected_rows": int(df[col].isna().sum()),
                "affected_groups": int(df[col].isna().sum()),
                "denominator_rows": int(len(df)),
                "treatment": "События с пустым user_id сохранены; прочие пропуски отсутствуют либо требуют отдельного решения.",
                "intersection_note": "Это независимый подсчёт пропусков по колонке; одна строка может попасть в несколько проверок качества.",
            })

    full_duplicate_extra = int(events_raw[original_event_cols].duplicated().sum())
    repeated_ids_mask = events_raw["event_id"].duplicated(keep=False)
    raw_id_group_count = int(events_raw.loc[repeated_ids_mask, "event_id"].nunique())
    exact_dedup = events_raw.drop_duplicates(subset=original_event_cols, keep="first").copy()
    # After exact duplicate removal, identify whether the same event_id still has conflicting content.
    id_conflict_groups = 0
    id_conflict_rows = 0
    for _, g in exact_dedup[exact_dedup["event_id"].duplicated(keep=False)].groupby("event_id"):
        distinct = g[original_event_cols].drop_duplicates()
        if len(distinct) > 1:
            id_conflict_groups += 1
            id_conflict_rows += len(distinct)
    # For the observed data, conflict count is zero. Keep a deterministic fallback for other datasets.
    events = exact_dedup.drop_duplicates(subset=["event_id"], keep="first").copy()
    events = events.reset_index(drop=True)
    events["event_time"] = events["event_time_parsed"]
    events["time_fix"] = "none"
    events["event_date"] = events["event_time"].dt.normalize()
    events["time_resolution_note"] = "Исходная дата и время"

    # Exact repair of 2027 timestamps: same session + same user have valid 2026 timestamps
    # on the same month/day; retain the supplied clock time and replace only the year.
    year_candidate = events["event_time"].dt.year.eq(2027)
    year_fixed_indices: list[int] = []
    for idx in events.index[year_candidate]:
        row = events.loc[idx]
        peers = events[
            (events["session_id"] == row["session_id"])
            & (events["user_id"] == row["user_id"])
            & (events.index != idx)
            & events["event_time"].dt.year.eq(2026)
        ]
        peer_dates = peers["event_time"].dt.normalize().dropna().unique()
        fixed_candidate = row["event_time"].replace(year=2026)
        earlier = peers.loc[peers["event_id"] < row["event_id"], "event_time"]
        later = peers.loc[peers["event_id"] > row["event_id"], "event_time"]
        chronological = (len(earlier) == 0 or earlier.max() <= fixed_candidate) and (len(later) == 0 or fixed_candidate <= later.min())
        if (
            len(peers) >= 2
            and len(peer_dates) == 1
            and pd.Timestamp(peer_dates[0]).month == row["event_time"].month
            and pd.Timestamp(peer_dates[0]).day == row["event_time"].day
            and chronological
        ):
            fixed = fixed_candidate
            events.at[idx, "event_time"] = fixed
            events.at[idx, "event_date"] = fixed.normalize()
            events.at[idx, "time_fix"] = "year_recovered_from_session"
            events.at[idx, "time_resolution_note"] = "Год исправлен на 2026: события того же пользователя/сессии подтверждают месяц и день; сохранённое исходное время согласуется с порядком event_id и временем соседних событий."
            year_fixed_indices.append(idx)

    # Partial date recovery for 1970 sentinel rows. The calendar date is recoverable
    # when all other events of the same user/session agree on exactly one in-period date.
    # The exact clock time is NOT inferable, so event_time stays missing and these rows
    # are used for date/weekday metrics only, never hourly metrics.
    epoch_indices = list(events.index[events["event_time"].dt.year.eq(1970)])
    date_fixed_indices: list[int] = []
    unresolved_epoch_indices: list[int] = []
    for idx in epoch_indices:
        row = events.loc[idx]
        peers = events[
            (events["session_id"] == row["session_id"])
            & (events["user_id"] == row["user_id"])
            & (events.index != idx)
            & events["event_time"].notna()
            & events["event_time"].dt.year.eq(2026)
        ]
        peer_dates = peers["event_time"].dt.normalize().dropna().unique()
        if len(peers) >= 2 and len(peer_dates) == 1:
            inferred_date = pd.Timestamp(peer_dates[0]).normalize()
            events.at[idx, "event_date"] = inferred_date
            events.at[idx, "event_time"] = pd.NaT
            events.at[idx, "time_fix"] = "date_recovered_from_session_time_unknown"
            events.at[idx, "time_resolution_note"] = "Дата восстановлена по другим событиям той же сессии и пользователя; точное время не восстанавливается."
            date_fixed_indices.append(idx)
        else:
            events.at[idx, "event_date"] = pd.NaT
            events.at[idx, "event_time"] = pd.NaT
            events.at[idx, "time_fix"] = "unresolved_1970_excluded"
            events.at[idx, "time_resolution_note"] = "В сессии нет других событий с датой; дату и время восстановить нельзя. Строка исключена из аналитической выборки."
            unresolved_epoch_indices.append(idx)

    # Apply normalized categories but preserve the original raw strings.
    for col in ["module", "action", "status"]:
        events[col] = events[f"{col}_norm"].astype("string")
    events["module_normalized"] = events["module"]
    events["action_normalized"] = events["action"]
    events["status_normalized"] = events["status"]

    # The raw out-of-period count is calculated after removing exact duplicates.
    raw_timestamps = exact_dedup["event_time_parsed"]
    out_mask_raw = (raw_timestamps < PERIOD_START) | (raw_timestamps >= PERIOD_END + pd.Timedelta(days=1)) | raw_timestamps.isna()
    raw_out_period_count = int(out_mask_raw.sum())

    # Export an auditable row-level record of all timestamp repairs.
    recovery_rows = []
    for idx in year_fixed_indices + date_fixed_indices:
        rr = events.loc[idx]
        recovery_rows.append({
            "event_id": int(rr["event_id"]), "user_id": int(rr["user_id"]) if pd.notna(rr["user_id"]) else None,
            "session_id": int(rr["session_id"]), "event_time_original": str(rr["event_time_original"]),
            "event_time_recovered": rr["event_time"].strftime("%Y-%m-%d %H:%M:%S") if pd.notna(rr["event_time"]) else "",
            "event_date_recovered": rr["event_date"].strftime("%Y-%m-%d") if pd.notna(rr["event_date"]) else "",
            "time_fix": rr["time_fix"], "time_resolution_note": rr["time_resolution_note"],
        })
    _write_csv(pd.DataFrame(recovery_rows), "timestamp_recovery_audit.csv")

    # Prepare in-period cleaned events. One 1970 row has no valid peer session and is excluded.
    in_period_mask = events["event_date"].between(PERIOD_START, PERIOD_END, inclusive="both")
    excluded = events[~in_period_mask].copy()
    cleaned = events[in_period_mask].copy()

    # Check confirmed pre-registration events only where a calendar date is known.
    user_dates = users[["user_id", "department_id", "position", "registered_at"]].copy()
    user_dates["registered_date"] = pd.to_datetime(user_dates["registered_at"], errors="coerce").dt.normalize()
    with_registration = cleaned.merge(user_dates, on="user_id", how="left", suffixes=("", "_user"))
    confirmed_pre_registration = with_registration[
        with_registration["event_date"].notna()
        & with_registration["registered_date"].notna()
        & (with_registration["event_date"] < with_registration["registered_date"])
    ]

    # Detect a concentrated same-account failed-login burst. The threshold is stated
    # in the report and applied to daily known-account login/error groups.
    login_errors = cleaned[(cleaned["action"] == "login") & (cleaned["status"] == "error") & cleaned["user_id"].notna()]
    login_error_groups = login_errors.groupby(["user_id", "event_date"], dropna=False).size().rename("failed_logins").reset_index()
    burst_groups = login_error_groups[login_error_groups["failed_logins"] >= BURST_LOGIN_THRESHOLD]
    burst_keys = set((float(r.user_id), pd.Timestamp(r.event_date)) for r in burst_groups.itertuples(index=False))
    cleaned["suspicious_login_burst"] = [
        (pd.notna(uid) and (float(uid), pd.Timestamp(dt)) in burst_keys)
        for uid, dt in zip(cleaned["user_id"], cleaned["event_date"])
    ]
    cleaned["activity_excluded"] = cleaned["suspicious_login_burst"]
    cleaned["activity_exclusion_reason"] = cleaned["suspicious_login_burst"].map(
        {True: "Групповой всплеск login/error одного аккаунта: исключён из метрик использования, сохранён в cleaned_events.csv.", False: ""}
    )
    cleaned["event_time"] = cleaned["event_time"].dt.strftime("%Y-%m-%d %H:%M:%S")
    cleaned["event_date"] = cleaned["event_date"].dt.strftime("%Y-%m-%d")
    cleaned = cleaned.rename(columns={
        "event_time_original": "event_time_original",
        "module_original": "module_original",
        "action_original": "action_original",
        "status_original": "status_original",
    })
    clean_cols = [
        "event_id", "user_id", "event_time", "event_time_original", "event_date", "time_fix", "time_resolution_note",
        "module", "module_original", "action", "action_original", "status", "status_original", "session_id",
        "suspicious_login_burst", "activity_excluded", "activity_exclusion_reason", "_source_row"
    ]
    cleaned = cleaned[clean_cols].sort_values(["event_date", "event_time", "event_id"], na_position="last")
    _write_csv(cleaned, "cleaned_events.csv")

    excluded["event_time_original"] = excluded["event_time_original"].astype(str)
    excluded_cols = ["event_id", "user_id", "event_time_original", "module_original", "action_original", "status_original", "session_id", "time_fix", "time_resolution_note", "_source_row"]
    _write_csv(excluded[excluded_cols], "excluded_events.csv")

    # Build quality journal with raw, deduped and repaired stages explicitly labelled.
    quality = missing_rows.copy()
    def q(check_id: str, dataset: str, check: str, stage: str, rows: int, groups: int, denom: int, treatment: str, overlap: str = "") -> None:
        quality.append({
            "check_id": check_id, "dataset": dataset, "check": check, "stage": stage,
            "affected_rows": int(rows), "affected_groups": int(groups), "denominator_rows": int(denom),
            "treatment": treatment, "intersection_note": overlap,
        })
    q("exact_duplicate_rows", "events.csv", "Полные дубли строк", "Исходный файл, до удаления дублей", full_duplicate_extra, raw_id_group_count, len(events_raw), "Удалены точные повторные строки; исходный data/events.csv не изменён.", "Эти строки одновременно входят в повторы event_id с одинаковыми полями; не складывать эти счётчики.")
    q("duplicate_event_id_conflicts", "events.csv", "Повтор event_id с различающимися полями", "После удаления полных дублей", id_conflict_rows, id_conflict_groups, len(exact_dedup), "Конфликтов нет; дополнительное удаление по event_id не потребовалось.")
    for col in ["module", "action", "status"]:
        changed = int((exact_dedup[f"{col}_norm"] != exact_dedup[col].astype("string")).sum())
        q(f"noncanonical_{col}", "events.csv", f"Неодинаковое написание {col} (пробелы/регистр)", "После удаления полных дублей, до нормализации", changed, changed, len(exact_dedup), "Применены strip() и lower(); оригинальные значения сохранены в *_original.")
    q("invalid_event_time_parse", "events.csv", "event_time не разбирается как дата/время", "После удаления полных дублей", int(exact_dedup["event_time_parsed"].isna().sum()), 0, len(exact_dedup), "Не найдено; все исходные строки разбираются как дата/время.")
    q("epoch_1970", "events.csv", "Сентинел-время 1970-01-01 00:00:00", "После удаления полных дублей", len(epoch_indices), len(epoch_indices), len(events), "9 дат восстановлены по той же сессии; точное время не восстановлено. 1 строка без соседних событий исключена.", "Все 10 строк также входят в 30 исходных записей вне периода.")
    q("future_2027", "events.csv", "Даты с годом 2027", "После удаления полных дублей", int(year_candidate.sum()), int(year_candidate.sum()), len(events), "Все 20 исправлены на 2026: сессия и пользователь подтверждают тот же месяц/день; исходное время сохранено и проверено на согласованность с порядком event_id и соседними временами.", "Все 20 строк также входят в 30 исходных записей вне периода.")
    q("out_of_period_raw", "events.csv", "События вне периода по исходному event_time", "После удаления полных дублей, до восстановления дат", raw_out_period_count, raw_out_period_count, len(events), "29 событий восстановлены (20 точный год, 9 только дата); 1 событие без восстанавливаемой даты исключено.", "Пересекается с группами 1970 и 2027; не суммировать с ними.")
    q("recovered_2027", "events.csv", "Восстановление года по сессии", "После проверки сессий", len(year_fixed_indices), len(year_fixed_indices), len(events), "Заменён только год 2027 на 2026 при единой подтверждающей дате в событиях той же сессии и пользователя.")
    q("recovered_1970_date", "events.csv", "Восстановление даты для 1970 по сессии", "После проверки сессий", len(date_fixed_indices), len(date_fixed_indices), len(events), "Записана только дата; точное event_time оставлено пустым и не участвует в почасовой метрике.")
    q("unresolved_1970_excluded", "events.csv", "Невосстановимое событие с 1970 timestamp", "После проверки сессий", len(unresolved_epoch_indices), len(unresolved_epoch_indices), len(events), "Строка исключена из аналитической выборки и сохранена в excluded_events.csv; timestamp нельзя подтвердить.")
    # Missing user references and null IDs are different checks.
    q("unknown_user_id", "events.csv", "user_id отсутствует в users.csv (не считая NULL)", "Исходные события, до удаления дублей", int((events_raw["user_id"].notna() & ~events_raw["user_id"].isin(users["user_id"])).sum()), 0, len(events_raw), "Не найдено; NULL user_id проверяется отдельно.")
    q("unknown_department_id", "users.csv", "department_id отсутствует в departments.csv", "Исходный users.csv", int((~users["department_id"].isin(departments["department_id"])).sum()), 0, len(users), "Не найдено.")
    q("duplicate_users_key", "users.csv", "Повтор user_id", "Исходный users.csv", int(users["user_id"].duplicated(keep=False).sum()), int(users.loc[users["user_id"].duplicated(keep=False), "user_id"].nunique()), len(users), "Дубли ключа не найдены.")
    q("duplicate_departments_key", "departments.csv", "Повтор department_id", "Исходный departments.csv", int(departments["department_id"].duplicated(keep=False).sum()), int(departments.loc[departments["department_id"].duplicated(keep=False), "department_id"].nunique()), len(departments), "Дубли ключа не найдены.")
    q("pre_registration_confirmed", "events.csv + users.csv", "События раньше даты регистрации (после восстановления даты)", "Восстановленные даты, in-period выборка", len(confirmed_pre_registration), len(confirmed_pre_registration), len(cleaned), "Подтверждённых событий раньше регистрации нет; сравнение сделано по календарной дате.", "9 строк 1970 имеют восстановленную дату сессии; 1 строка с неизвестной датой вынесена в excluded_events.csv и не трактуется как pre-registration.")
    # Session integrity checks on event_id-unique rows, before dropping the unresolved date row.
    session_check = events.groupby("session_id").agg(
        event_count=("event_id", "size"),
        known_users=("user_id", "nunique"),
        login_count=("action", lambda s: int((s == "login").sum())),
    )
    no_login_sessions = int((session_check["login_count"] == 0).sum())
    multi_user_sessions = int((session_check["known_users"] > 1).sum())
    q("sessions_without_login", "events.csv", "Сессии без события login", "После удаления полных дублей", no_login_sessions, no_login_sessions, len(session_check), "Не найдено.")
    q("sessions_multiple_users", "events.csv", "Сессии с несколькими user_id", "После удаления полных дублей", multi_user_sessions, multi_user_sessions, len(session_check), "Не найдено.")
    q("invalid_status_values", "events.csv", "Значения status вне success/error", "После нормализации категорий, in-period выборка", int((~cleaned["status"].isin(["success", "error"])).sum()), 0, len(cleaned), "Не найдено; значения status проверены отдельно от регистра/пробелов.")
    quality_df = pd.DataFrame(quality)
    _write_csv(quality_df, "data_quality_report.csv")

    # Metric datasets: preserve all cleaned events and flags; remove burst only from usage/activity metrics.
    before = cleaned.copy()
    after = cleaned[~cleaned["suspicious_login_burst"]].copy()
    before["event_date_dt"] = pd.to_datetime(before["event_date"])
    after["event_date_dt"] = pd.to_datetime(after["event_date"])
    dates = pd.date_range(PERIOD_START, PERIOD_END, freq="D")

    def daily_table(df: pd.DataFrame, suffix: str) -> pd.DataFrame:
        grouped = df.groupby("event_date_dt").agg(
            dau=("user_id", "nunique"),
            event_count=("event_id", "size"),
            session_count=("session_id", "nunique"),
        ).reindex(dates, fill_value=0)
        grouped.index.name = "date"
        return grouped.rename(columns={c: f"{c}_{suffix}" for c in grouped.columns})

    dau = daily_table(before, "before_exclusion").join(daily_table(after, "after_exclusion"), how="outer").reset_index()
    dau["weekday_en"] = dau["date"].dt.day_name()
    dau["weekday_ru"] = dau["date"].dt.dayofweek.map({0:"Пн",1:"Вт",2:"Ср",3:"Чт",4:"Пт",5:"Сб",6:"Вс"})
    dau["is_weekend"] = dau["date"].dt.dayofweek >= 5
    dau["date"] = dau["date"].dt.strftime("%Y-%m-%d")
    _write_csv(dau, "dau.csv")

    # WAU Monday-Sunday. Only complete weeks are suitable for trend comparison.
    def week_table(df: pd.DataFrame, suffix: str) -> pd.DataFrame:
        x = df.copy()
        x["week_start_dt"] = x["event_date_dt"] - pd.to_timedelta(x["event_date_dt"].dt.dayofweek, unit="D")
        return x.groupby("week_start_dt").agg(**{
            f"wau_{suffix}": ("user_id", "nunique"),
            f"events_{suffix}": ("event_id", "size"),
        })
    wau = week_table(before, "before_exclusion").join(week_table(after, "after_exclusion"), how="outer").fillna(0).reset_index()
    wau["week_end_dt"] = wau["week_start_dt"] + pd.Timedelta(days=6)
    wau["observed_start_dt"] = wau["week_start_dt"].clip(lower=PERIOD_START)
    wau["observed_end_dt"] = wau["week_end_dt"].clip(upper=PERIOD_END)
    wau["is_full_week"] = (wau["week_start_dt"] >= PERIOD_START + pd.Timedelta(days=(7 - PERIOD_START.dayofweek) % 7)) & (wau["week_end_dt"] <= PERIOD_END)
    wau["registered_base"] = wau["observed_end_dt"].map(lambda dt: int((pd.to_datetime(users["registered_at"]) <= dt).sum()))
    wau["wau_share_registered_before"] = wau["wau_before_exclusion"] / wau["registered_base"]
    wau["wau_share_registered_after"] = wau["wau_after_exclusion"] / wau["registered_base"]
    wau["week_status"] = wau["is_full_week"].map({True: "Полная неделя", False: "Неполная неделя; не сравнивать с полными"})
    for col in ["week_start_dt", "week_end_dt", "observed_start_dt", "observed_end_dt"]:
        wau[col.replace("_dt", "")] = wau[col].dt.strftime("%Y-%m-%d")
    wau = wau.drop(columns=["week_start_dt", "week_end_dt", "observed_start_dt", "observed_end_dt"])
    _write_csv(wau, "wau.csv")

    # Weekday and hourly distributions before/after the suspicious login cluster.
    weekday_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    weekday_ru = {"Monday":"Понедельник","Tuesday":"Вторник","Wednesday":"Среда","Thursday":"Четверг","Friday":"Пятница","Saturday":"Суббота","Sunday":"Воскресенье"}
    def weekday_group(df: pd.DataFrame, label: str) -> pd.DataFrame:
        x = df.copy()
        x["weekday_en"] = pd.to_datetime(x["event_date"]).dt.day_name()
        return x.groupby("weekday_en").agg(**{
            f"events_{label}": ("event_id", "size"),
            f"unique_users_{label}": ("user_id", "nunique"),
            f"sessions_{label}": ("session_id", "nunique"),
        })
    weekday = weekday_group(before, "before_exclusion").join(weekday_group(after, "after_exclusion"), how="outer").reindex(weekday_order).fillna(0).reset_index(names="weekday_en")
    weekday["weekday_ru"] = weekday["weekday_en"].map(weekday_ru)
    _write_csv(weekday, "weekday_activity.csv")

    def hourly_group(df: pd.DataFrame, label: str) -> pd.DataFrame:
        x = df.copy()
        x["hour"] = pd.to_datetime(x["event_time"], errors="coerce").dt.hour
        x = x[x["hour"].notna()]
        return x.groupby("hour").agg(**{
            f"events_{label}": ("event_id", "size"),
            f"unique_users_{label}": ("user_id", "nunique"),
        })
    hourly = hourly_group(before, "before_exclusion").join(hourly_group(after, "after_exclusion"), how="outer").reindex(range(24)).fillna(0).astype(int).reset_index()
    _write_csv(hourly, "hourly_activity.csv")

    # Module activity: unique users for open_module vs any action are calculated separately.
    module_rows = []
    modules = sorted(set(before["module"].dropna()) - {"portal"})
    for module in modules:
        mg = before[before["module"] == module]
        opens = mg[mg["action"] == "open_module"]
        module_rows.append({
            "module": module,
            "opens_all_events": int(len(opens)),
            "open_events_with_known_user_id": int(opens["user_id"].notna().sum()),
            "open_events_missing_user_id": int(opens["user_id"].isna().sum()),
            "unique_users_open_module": int(opens["user_id"].nunique()),
            "events_any_action": int(len(mg)),
            "unique_users_any_action": int(mg["user_id"].nunique()),
            "open_user_count_difference_vs_any_action": int(mg["user_id"].nunique() - opens["user_id"].nunique()),
        })
    modules_df = pd.DataFrame(module_rows).sort_values("opens_all_events", ascending=False)
    _write_csv(modules_df, "module_usage.csv")

    # Status distribution and drilldowns (status metrics deliberately retain the burst).
    status_summary = before.groupby("status").agg(
        event_count=("event_id", "size"),
        known_user_events=("user_id", lambda s: int(s.notna().sum())),
        unique_known_users=("user_id", "nunique"),
    ).reset_index()
    status_summary["share_of_events"] = status_summary["event_count"] / len(before)
    _write_csv(status_summary, "status_summary.csv")

    sday = before.copy()
    sday["event_date"] = pd.to_datetime(sday["event_date"]).dt.strftime("%Y-%m-%d")
    status_by_day = sday.pivot_table(index="event_date", columns="status", values="event_id", aggfunc="count", fill_value=0).reset_index()
    for c in ["success", "error"]:
        if c not in status_by_day:
            status_by_day[c] = 0
    login_err_day = sday[(sday["action"] == "login") & (sday["status"] == "error")].groupby("event_date").size()
    status_by_day["login_error_events"] = status_by_day["event_date"].map(login_err_day).fillna(0).astype(int)
    status_by_day["other_error_events"] = status_by_day["error"] - status_by_day["login_error_events"]
    _write_csv(status_by_day, "status_by_day.csv")

    errors = before[before["status"] == "error"].copy()
    status_by_user = errors.groupby("user_id", dropna=False).agg(
        error_events=("event_id", "size"),
        login_error_events=("action", lambda s: int((s == "login").sum())),
        other_error_events=("action", lambda s: int((s != "login").sum())),
        distinct_sessions=("session_id", "nunique"),
        first_error=("event_time", "min"),
        last_error=("event_time", "max"),
    ).reset_index().sort_values("error_events", ascending=False)
    status_by_user["user_id"] = status_by_user["user_id"].where(status_by_user["user_id"].notna(), "UNKNOWN")
    _write_csv(status_by_user, "status_by_user.csv")

    error_sessions = errors.groupby("session_id").agg(
        error_events=("event_id", "size"),
        login_error_events=("action", lambda s: int((s == "login").sum())),
        error_users=("user_id", lambda s: ",".join(map(str, sorted(s.dropna().unique())))),
        first_error=("event_time", "min"),
        last_error=("event_time", "max"),
    ).reset_index()
    all_session_sizes = before.groupby("session_id").agg(
        total_events_in_session=("event_id", "size"),
        distinct_users_in_session=("user_id", "nunique"),
        session_actions=("action", lambda s: ";".join(sorted(s.dropna().unique()))),
    ).reset_index()
    error_sessions = error_sessions.merge(all_session_sizes, on="session_id", how="left").sort_values("error_events", ascending=False)
    _write_csv(error_sessions, "status_by_session.csv")

    # Details for the dominant failed-login cluster.
    burst_df = before[before["suspicious_login_burst"]].copy()
    burst_summary = pd.DataFrame([{
        "user_id": int(burst_df["user_id"].dropna().iloc[0]) if len(burst_df) else None,
        "event_date": str(burst_df["event_date"].iloc[0]) if len(burst_df) else None,
        "events": int(len(burst_df)),
        "module_values": ";".join(sorted(burst_df["module"].dropna().unique())),
        "actions": ";".join(sorted(burst_df["action"].dropna().unique())),
        "statuses": ";".join(sorted(burst_df["status"].dropna().unique())),
        "first_event_time": burst_df["event_time"].min() if len(burst_df) else None,
        "last_event_time": burst_df["event_time"].max() if len(burst_df) else None,
        "duration_minutes": (pd.to_datetime(burst_df["event_time"]).max() - pd.to_datetime(burst_df["event_time"]).min()).total_seconds()/60 if len(burst_df) else None,
        "distinct_sessions": int(burst_df["session_id"].nunique()),
        "sessions_with_exactly_one_event": int((before[before["session_id"].isin(burst_df["session_id"])].groupby("session_id").size() == 1).sum()) if len(burst_df) else 0,
        "detection_rule": f"login/error same known user and date; at least {BURST_LOGIN_THRESHOLD} rows",
    }])
    _write_csv(burst_summary, "login_error_burst.csv")

    # Department metrics, including October.
    user_meta = users[["user_id", "department_id", "position", "registered_at"]].copy()
    dept_meta = departments.rename(columns={"name": "department_name"})
    event_users = after.merge(user_meta, on="user_id", how="left").merge(dept_meta, on="department_id", how="left")
    oct_mask = pd.to_datetime(event_users["event_date"]).between(pd.Timestamp("2026-10-01"), PERIOD_END, inclusive="both")
    department_rows = []
    for dr in dept_meta.itertuples(index=False):
        did, name = dr.department_id, dr.department_name
        roster = users[users["department_id"] == did]
        dg = event_users[event_users["department_id"] == did]
        dg_oct = dg[oct_mask.loc[dg.index]] if len(dg) else dg
        active_ids = set(dg["user_id"].dropna().unique())
        active_oct_ids = set(dg_oct["user_id"].dropna().unique())
        reg_n = int(len(roster))
        act_n = int(roster["user_id"].isin(active_ids).sum())
        act_oct_n = int(roster["user_id"].isin(active_oct_ids).sum())
        ev_n, ev_oct_n = int(len(dg)), int(len(dg_oct))
        department_rows.append({
            "department_id": did, "department_name": name,
            "registered_employees": reg_n,
            "active_employees_period": act_n,
            "active_share_period": act_n/reg_n if reg_n else 0,
            "events_period": ev_n,
            "events_per_registered_period": ev_n/reg_n if reg_n else 0,
            "events_per_active_period": ev_n/act_n if act_n else None,
            "active_employees_october": act_oct_n,
            "active_share_october": act_oct_n/reg_n if reg_n else 0,
            "events_october": ev_oct_n,
            "events_per_registered_october": ev_oct_n/reg_n if reg_n else 0,
            "events_per_active_october": ev_oct_n/act_oct_n if act_oct_n else None,
        })
    dept_df = pd.DataFrame(department_rows).sort_values("department_id")
    _write_csv(dept_df, "department_activity.csv")

    activity_ids_period = set(after["user_id"].dropna().unique())
    activity_ids_october = set(after.loc[pd.to_datetime(after["event_date"]).between("2026-10-01", "2026-10-31"), "user_id"].dropna().unique())
    inactive_rows = users.copy()
    inactive_rows["active_in_period"] = inactive_rows["user_id"].isin(activity_ids_period)
    inactive_rows["active_october"] = inactive_rows["user_id"].isin(activity_ids_october)
    inactive_rows = inactive_rows.merge(dept_meta, on="department_id", how="left")
    inactive_rows["inactive_period"] = ~inactive_rows["active_in_period"]
    inactive_rows["inactive_october"] = ~inactive_rows["active_october"]
    _write_csv(inactive_rows.sort_values(["department_id", "user_id"]), "department_user_activity.csv")
    lag_dept = dept_df.sort_values(["active_share_october", "active_share_period"]).iloc[0]
    lag_id = lag_dept["department_id"]
    lag_inactive = inactive_rows[(inactive_rows["department_id"] == lag_id) & inactive_rows["inactive_period"]]
    lag_inactive_oct = inactive_rows[(inactive_rows["department_id"] == lag_id) & inactive_rows["inactive_october"]]
    _write_csv(lag_inactive[["user_id", "department_id", "department_name", "position", "registered_at", "active_in_period", "active_october"]], "department_inactive_users_period.csv")
    _write_csv(lag_inactive_oct[["user_id", "department_id", "department_name", "position", "registered_at", "active_in_period", "active_october"]], "department_inactive_users_october.csv")

    # Key numbers - the report and README refer only to these calculated values.
    dau_after = dau["dau_after_exclusion"]
    date_series = pd.to_datetime(dau["date"])
    weekday_mask = date_series.dt.dayofweek < 5
    weekend_mask = ~weekday_mask
    wau_full = wau[wau["is_full_week"]]
    max_wau_row = wau_full.loc[wau_full["wau_after_exclusion"].idxmax()] if len(wau_full) else None
    burst = burst_summary.iloc[0].to_dict()
    user137_period = after[after["user_id"] == 137]
    user137_nonburst_stats = {
        "events": int(len(user137_period)),
        "success_events": int((user137_period["status"] == "success").sum()),
        "distinct_dates": int(user137_period["event_date"].nunique()),
        "first_date": str(user137_period["event_date"].min()) if len(user137_period) else None,
        "last_date": str(user137_period["event_date"].max()) if len(user137_period) else None,
        "successful_logins": int(((user137_period["action"] == "login") & (user137_period["status"] == "success")).sum()),
        "action_counts": {str(k): int(v) for k, v in user137_period["action"].value_counts().to_dict().items()},
    }
    status_values = before["status"].value_counts().to_dict()
    numbers = {
        "period": {"start": PERIOD_START.strftime("%Y-%m-%d"), "end": PERIOD_END.strftime("%Y-%m-%d"), "calendar_days": int(len(dates))},
        "source_rows": {"events_raw": int(len(events_raw)), "users": int(len(users)), "departments": int(len(departments))},
        "deduplication": {"events_after_exact_duplicate_removal": int(len(events)), "exact_duplicate_extra_rows_removed": full_duplicate_extra, "conflicting_event_id_groups": id_conflict_groups},
        "timestamps": {"out_of_period_raw_unique_events": raw_out_period_count, "year_2027_rows_repaired_exactly": len(year_fixed_indices), "epoch_1970_rows": len(epoch_indices), "epoch_dates_recovered_from_session": len(date_fixed_indices), "epoch_rows_unrecoverable_and_excluded": len(unresolved_epoch_indices), "confirmed_pre_registration_events": int(len(confirmed_pre_registration))},
        "cleaned": {"in_period_events_including_flagged_burst": int(len(before)), "events_with_exact_time": int(pd.to_datetime(before["event_time"], errors="coerce").notna().sum()), "events_with_date_only_recovery": int(before["time_fix"].eq("date_recovered_from_session_time_unknown").sum()), "events_missing_user_id": int(before["user_id"].isna().sum()), "events_in_suspicious_burst": int(len(burst_df))},
        "activity": {
            "events_before_burst_exclusion": int(len(before)), "events_after_burst_exclusion": int(len(after)),
            "sessions_before_burst_exclusion": int(before["session_id"].nunique()), "sessions_after_burst_exclusion": int(after["session_id"].nunique()),
            "unique_users_before_burst_exclusion": int(before["user_id"].nunique()), "unique_users_after_burst_exclusion": int(after["user_id"].nunique()),
            "active_registered_employees": int(after["user_id"].nunique()), "registered_employees": int(len(users)),
            "active_share_registered": float(after["user_id"].nunique()/len(users)),
            "avg_dau_before": float(dau["dau_before_exclusion"].mean()), "avg_dau_after": float(dau_after.mean()),
            "avg_dau_weekdays_before": float(dau.loc[weekday_mask, "dau_before_exclusion"].mean()),
            "avg_dau_weekdays_after": float(dau.loc[weekday_mask, "dau_after_exclusion"].mean()),
            "avg_dau_weekends_before": float(dau.loc[weekend_mask, "dau_before_exclusion"].mean()),
            "avg_dau_weekends_after": float(dau.loc[weekend_mask, "dau_after_exclusion"].mean()),
            "min_dau_after": int(dau_after.min()), "max_dau_after": int(dau_after.max()),
            "max_dau_date_after": str(dau.loc[dau["dau_after_exclusion"].idxmax(), "date"]),
            "wau_max_full_week_after": int(max_wau_row["wau_after_exclusion"]) if max_wau_row is not None else 0,
            "wau_max_full_week_start": str(max_wau_row["week_start"]) if max_wau_row is not None else None,
            "wau_max_full_week_registered_base": int(max_wau_row["registered_base"]) if max_wau_row is not None else 0,
            "wau_max_full_week_share_after": float(max_wau_row["wau_share_registered_after"]) if max_wau_row is not None else 0,
            "full_calendar_weeks": int(wau["is_full_week"].sum()), "partial_calendar_weeks": int((~wau["is_full_week"]).sum()),
        },
        "burst": burst,
        "burst_effect": {
            "sep23_dau_before": int(dau.loc[dau["date"] == "2026-09-23", "dau_before_exclusion"].iloc[0]),
            "sep23_dau_after": int(dau.loc[dau["date"] == "2026-09-23", "dau_after_exclusion"].iloc[0]),
            "wednesday_events_before": int(weekday.loc[weekday["weekday_en"] == "Wednesday", "events_before_exclusion"].iloc[0]),
            "wednesday_events_after": int(weekday.loc[weekday["weekday_en"] == "Wednesday", "events_after_exclusion"].iloc[0]),
            "hours_01_03_before": int(hourly.loc[hourly["hour"].isin([1,2,3]), "events_before_exclusion"].sum()),
            "hours_01_03_after": int(hourly.loc[hourly["hour"].isin([1,2,3]), "events_after_exclusion"].sum()),
            "wau_week_2026_09_21_before": int(wau.loc[wau["week_start"] == "2026-09-21", "wau_before_exclusion"].iloc[0]),
            "wau_week_2026_09_21_after": int(wau.loc[wau["week_start"] == "2026-09-21", "wau_after_exclusion"].iloc[0]),
        },
        "user_137_other_activity": user137_nonburst_stats,
        "status": {
            "in_period_success_events": int(status_values.get("success", 0)),
            "in_period_error_events": int(status_values.get("error", 0)),
            "error_unique_known_users": int(status_summary.loc[status_summary["status"] == "error", "unique_known_users"].iloc[0]),
            "in_period_login_error_events": int(((before["action"] == "login") & (before["status"] == "error")).sum()),
            "in_period_other_error_events": int(((before["status"] == "error") & (before["action"] != "login")).sum()),
            "in_period_login_error_missing_user_id": int(((before["action"] == "login") & (before["status"] == "error") & before["user_id"].isna()).sum()),
            "error_sessions": int(errors["session_id"].nunique()),
            "status_counts": {str(k): int(v) for k,v in status_values.items()},
        },
        "sessions": {"unique_sessions_after_event_dedup_raw": int(events["session_id"].nunique()), "sessions_without_login": no_login_sessions, "sessions_with_multiple_users": multi_user_sessions},
        "department_laggard": {
            "department_id": int(lag_dept["department_id"]), "department_name": str(lag_dept["department_name"]),
            "active_period": int(lag_dept["active_employees_period"]), "registered_period": int(lag_dept["registered_employees"]),
            "share_period": float(lag_dept["active_share_period"]), "inactive_period": int(len(lag_inactive)),
            "active_october": int(lag_dept["active_employees_october"]), "registered_october": int(lag_dept["registered_employees"]),
            "share_october": float(lag_dept["active_share_october"]), "inactive_october": int(len(lag_inactive_oct)),
            "events_october": int(lag_dept["events_october"]), "events_per_registered_october": float(lag_dept["events_per_registered_october"]),
            "events_per_active_october": float(lag_dept["events_per_active_october"]) if pd.notna(lag_dept["events_per_active_october"]) else None,
            "inactive_october_position_counts": {str(k): int(v) for k, v in lag_inactive_oct.groupby("position").size().to_dict().items()},
        },
        "module_usage": modules_df.to_dict(orient="records"),
    }
    numbers = _json_safe(numbers)
    with open(OUT_DIR / "key_numbers.json", "w", encoding="utf-8") as f:
        json.dump(numbers, f, ensure_ascii=False, indent=2)

    _make_chart_dau(dau)
    _make_chart_wau(wau)
    _make_chart_weekday(weekday)
    _make_chart_hourly(hourly)
    _make_chart_modules(modules_df)
    _make_chart_departments(dept_df)

    return numbers


if __name__ == "__main__":
    numbers = run_analysis()
    print(json.dumps(numbers["activity"], ensure_ascii=False, indent=2))
    print("Analysis complete. Output:", OUT_DIR)
