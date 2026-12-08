"""Build the Week 1 PDF report from output files produced by analysis.py."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak,
    KeepTogether, HRFlowable,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
REPORT = ROOT / "report" / "report_week1.pdf"


def load_json(name="key_numbers.json"):
    with open(OUT / name, encoding="utf-8") as f:
        return json.load(f)


def load_csv(name):
    return pd.read_csv(OUT / name, encoding="utf-8-sig")


def fmt_int(v):
    return f"{int(v):,}".replace(",", " ")


def fmt_pct(v, digits=1):
    return f"{float(v) * 100:.{digits}f}%".replace(".", ",")


def fmt_num(v, digits=1):
    return f"{float(v):,.{digits}f}".replace(",", " ").replace(".", ",")


def p(text, style):
    return Paragraph(str(text), style)


def build():
    n = load_json()
    quality = load_csv("data_quality_report.csv")
    modules = load_csv("module_usage.csv")
    departments = load_csv("department_activity.csv")
    dau = load_csv("dau.csv")
    wau = load_csv("wau.csv")
    status_day = load_csv("status_by_day.csv")
    inactive_oct = load_csv("department_inactive_users_october.csv")
    inactive_period = load_csv("department_inactive_users_period.csv")
    weekday = load_csv("weekday_activity.csv")
    hourly = load_csv("hourly_activity.csv")

    # Use a widely available Unicode font for Russian and Kazakh text.
    font_candidates = [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"),
    ]
    bold_candidates = [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"),
    ]
    regular = next(x for x in font_candidates if x.exists())
    bold = next(x for x in bold_candidates if x.exists())
    pdfmetrics.registerFont(TTFont("ReportFont", str(regular)))
    pdfmetrics.registerFont(TTFont("ReportFont-Bold", str(bold)))

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TitleR", parent=styles["Title"], fontName="ReportFont-Bold", fontSize=17, leading=20, textColor=colors.HexColor("#172B4D"), spaceAfter=3))
    styles.add(ParagraphStyle(name="SubR", parent=styles["Normal"], fontName="ReportFont", fontSize=8, leading=10, textColor=colors.HexColor("#526078"), spaceAfter=7))
    styles.add(ParagraphStyle(name="H1R", parent=styles["Heading1"], fontName="ReportFont-Bold", fontSize=11, leading=13, textColor=colors.HexColor("#17365D"), spaceBefore=5, spaceAfter=4))
    styles.add(ParagraphStyle(name="H2R", parent=styles["Heading2"], fontName="ReportFont-Bold", fontSize=8.8, leading=10.5, textColor=colors.HexColor("#17365D"), spaceBefore=4, spaceAfter=3))
    styles.add(ParagraphStyle(name="BodyR", parent=styles["BodyText"], fontName="ReportFont", fontSize=7.6, leading=10, spaceAfter=4))
    styles.add(ParagraphStyle(name="SmallR", parent=styles["BodyText"], fontName="ReportFont", fontSize=6.3, leading=7.8, spaceAfter=1))
    styles.add(ParagraphStyle(name="TinyR", parent=styles["BodyText"], fontName="ReportFont", fontSize=5.3, leading=6.4, spaceAfter=0))
    styles.add(ParagraphStyle(name="TinyBoldR", parent=styles["BodyText"], fontName="ReportFont-Bold", fontSize=5.5, leading=6.6, spaceAfter=0))
    styles.add(ParagraphStyle(name="KpiR", parent=styles["BodyText"], fontName="ReportFont-Bold", fontSize=9.5, leading=12, alignment=TA_CENTER, textColor=colors.HexColor("#17365D")))
    styles.add(ParagraphStyle(name="KpiLabelR", parent=styles["BodyText"], fontName="ReportFont", fontSize=6.2, leading=7.4, alignment=TA_CENTER, textColor=colors.HexColor("#526078")))

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(REPORT), pagesize=A4,
        rightMargin=13*mm, leftMargin=13*mm, topMargin=11*mm, bottomMargin=12*mm,
        title="Аналитика использования портала ИАС — неделя 1",
        author="Аналитика данных",
    )
    story = []

    # PAGE 1: Executive summary + complete quality journal.
    story.append(p("Аналитика использования портала ИАС", styles["TitleR"]))
    story.append(p(
        f"Контрольная точка: неделя 1 — качество данных и базовые метрики. "
        f"Период: {n['period']['start']} — {n['period']['end']}. Инструменты: Python, pandas, matplotlib.",
        styles["SubR"]
    ))
    story.append(p("Краткий вывод", styles["H1R"]))
    lag0 = n["department_laggard"]
    story.append(p(
        f"За период зафиксирована активность <b>{fmt_int(n['activity']['unique_users_after_burst_exclusion'])}</b> из "
        f"<b>{fmt_int(n['activity']['registered_employees'])}</b> зарегистрированных сотрудников "
        f"({fmt_pct(n['activity']['active_share_registered'])}). Средний DAU после исключения аномального всплеска "
        f"составил <b>{fmt_num(n['activity']['avg_dau_weekdays_after'])}</b> в будни и "
        f"<b>{fmt_num(n['activity']['avg_dau_weekends_after'])}</b> в выходные. "
        f"<b>Отстаёт {lag0['department_name']}:</b> активны {lag0['active_period']} из {lag0['registered_period']} "
        f"({fmt_pct(lag0['share_period'])}), в октябре — {lag0['active_october']} из {lag0['registered_october']} "
        f"({fmt_pct(lag0['share_october'])}); остальные отделы — 100% за период.",
        styles["BodyR"]
    ))
    story.append(p(
        f"<b>Качество данных:</b> удалено {fmt_int(n['deduplication']['exact_duplicate_extra_rows_removed'])} полных дублей; "
        f"нормализовано написание module в 470 строках; 45 событий без user_id; из 30 событий с невозможными датами "
        f"{n['timestamps']['year_2027_rows_repaired_exactly']} восстановлены заменой года, "
        f"{n['timestamps']['epoch_dates_recovered_from_session']} — только дата по сессии, "
        f"{n['timestamps']['epoch_rows_unrecoverable_and_excluded']} исключено; событий до регистрации нет. "
        f"<b>Подозрительное:</b> <b>{fmt_int(n['burst']['events'])} неудачных входов</b> аккаунта user_id={n['burst']['user_id']} "
        f"за 2 ч 53 мин 23 сентября — возможный подбор пароля, требует проверки администраторами; из метрик активности исключены.",
        styles["BodyR"]
    ))

    kpi_data = [
        [p(fmt_int(n["source_rows"]["events_raw"]), styles["KpiR"]),
         p(fmt_int(n["cleaned"]["in_period_events_including_flagged_burst"]), styles["KpiR"]),
         p(f"{fmt_int(n['activity']['active_registered_employees'])}/{fmt_int(n['activity']['registered_employees'])}", styles["KpiR"]),
         p(fmt_pct(n["activity"]["active_share_registered"]), styles["KpiR"])],
        [p("Исходные события", styles["KpiLabelR"]), p("События в cleaned_events.csv", styles["KpiLabelR"]),
         p("Активные / зарегистрированные", styles["KpiLabelR"]), p("Доля активных", styles["KpiLabelR"])],
    ]
    kt = Table(kpi_data, colWidths=[(A4[0]-26*mm)/4]*4, rowHeights=[17, 16])
    kt.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#F2F5F9")),
        ("BOX", (0,0), (-1,-1), .4, colors.HexColor("#D5DDE8")),
        ("INNERGRID", (0,0), (-1,-1), .3, colors.HexColor("#D5DDE8")),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("LEFTPADDING", (0,0), (-1,-1), 3), ("RIGHTPADDING", (0,0), (-1,-1), 3),
        ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ]))
    story.append(kt)
    story.append(Spacer(1, 5))
    story.append(p("Журнал качества данных", styles["H1R"]))
    story.append(p(
        "Этап подсчёта указан отдельно: исходный файл до дедупликации, после удаления полных дублей либо после восстановления дат. "
        "В строке «строки / группы» первое число — количество затронутых строк, второе — число групп/ключей.",
        styles["SmallR"]
    ))

    # Human-readable concise text is derived from the detailed CSV rows.
    def compact_treatment(r):
        cid = r["check_id"]
        if cid.startswith("missing_"):
            if int(r["affected_rows"]) == 0:
                return "Пропусков в этой колонке не найдено."
            if cid == "missing_events_user_id":
                return "45 событий без user_id сохранены; они учитываются в числе событий, но не в уникальных пользователях и метриках отделов."
            return "Строки с пропусками сохранены/обработаны согласно типу поля; см. исходный CSV и README."
        if cid == "exact_duplicate_rows": return "Удалены полностью совпадающие строки; пересечение с повтором event_id — те же строки."
        if cid == "duplicate_event_id_conflicts": return "Конфликтующих копий нет."
        if cid == "noncanonical_module": return "module нормализован strip()+lower(); исходное значение сохранено."
        if cid in ("noncanonical_action", "noncanonical_status"): return "Вариантов написания не найдено."
        if cid == "invalid_event_time_parse": return "Строк с неразбираемой датой нет; sentinel и будущие годы проверены отдельно."
        if cid == "epoch_1970": return "9 дат восстановлены по сессии; точное время неизвестно. 1 строка исключена."
        if cid == "future_2027": return "Месяц/день подтверждены сессией; исходное время сохранено и согласуется с порядком event_id."
        if cid == "out_of_period_raw": return "29 восстановлены; 1 исключено. Пересекается с группами 1970 и 2027."
        if cid == "recovered_2027": return "Исправлен только год; месяц/день подтверждены сессией, исходное время проверено по порядку event_id."
        if cid == "recovered_1970_date": return "Восстановлена дата, время оставлено пустым; исключено из почасовой метрики."
        if cid == "unresolved_1970_excluded": return "Нет соседних событий в сессии; исключено, сохранено в excluded_events.csv."
        if cid == "unknown_user_id": return "Неизвестных непустых user_id нет; NULL проверяется отдельно."
        if cid == "unknown_department_id": return "Все department_id из users.csv найдены в departments.csv."
        if cid in ("duplicate_users_key", "duplicate_departments_key"): return "Повторяющихся ключей нет."
        if cid == "pre_registration_confirmed": return "Подтверждённых нет; 1 неизвестная дата не интерпретируется как событие до регистрации."
        if cid == "sessions_without_login": return "Все сессии имеют login."
        if cid == "sessions_multiple_users": return "В каждой сессии не более одного известного user_id."
        if cid == "invalid_status_values": return "Все значения — success или error."
        if cid == "missing_user_id_events": return "События сохранены; без user_id не участвуют в уникальных пользователях/отделах."
        return str(r["treatment"])

    quality_data = [[p("Проверка", styles["TinyBoldR"]), p("Этап", styles["TinyBoldR"]), p("Строки / группы", styles["TinyBoldR"]), p("Результат / обработка", styles["TinyBoldR"])]]
    zero_missing = quality[quality["check_id"].str.startswith("missing_") & (quality["affected_rows"].astype(int) == 0)]
    quality = quality.drop(zero_missing.index)
    quality_data.append([
        p("<b>events, users, departments:</b> пропуски в остальных %d колонках (полный список — data_quality_report.csv)" % len(zero_missing), styles["TinyR"]),
        p("Исходный файл", styles["TinyR"]), p("0 / 0", styles["TinyR"]),
        p("Пропусков не найдено.", styles["TinyR"]),
    ])
    for _, r in quality.iterrows():
        stage = str(r["stage"]).replace("Исходный файл, до удаления дублей", "Исходный файл")\
            .replace("Исходные события, до удаления дублей", "Исходные события")\
            .replace("После удаления полных дублей, до нормализации", "После дедупликации")\
            .replace("После удаления полных дублей", "После дедупликации")\
            .replace("После проверки сессий", "Проверка сессий")\
            .replace("Восстановленные даты, in-period выборка", "После восстановления")\
            .replace("Исходный users.csv", "Исходный users.csv")\
            .replace("Исходный departments.csv", "Исходный departments.csv")\
            .replace("После нормализации категорий, in-period выборка", "После нормализации")
        count = f"{fmt_int(r['affected_rows'])} / {fmt_int(r['affected_groups'])}"
        quality_data.append([
            p(f'<b>{str(r["dataset"]).replace(".csv","")}:</b> ' + str(r["check"]), styles["TinyR"]),
            p(stage, styles["TinyR"]),
            p(count, styles["TinyR"]),
            p(compact_treatment(r), styles["TinyR"]),
        ])
    qt = Table(quality_data, colWidths=[190, 105, 55, 170], repeatRows=1, hAlign="LEFT")
    qt.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#DFE7F1")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.HexColor("#17365D")),
        ("GRID", (0,0), (-1,-1), .25, colors.HexColor("#CBD3DE")),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING", (0,0), (-1,-1), 2.5), ("RIGHTPADDING", (0,0), (-1,-1), 2.5),
        ("TOPPADDING", (0,0), (-1,-1), 1.5), ("BOTTOMPADDING", (0,0), (-1,-1), 1.5),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]))
    story.append(qt)

    # PAGE 2: DAU / WAU / weekday / hour / module usage.
    story.append(PageBreak())
    story.append(p("Базовые метрики использования", styles["TitleR"]))
    story.append(p(
        "Активный пользователь — известный user_id хотя бы с одним событием в периоде после исключения отмеченного всплеска. "
        "Статус события сам по себе не исключает его из активности; исключён только выявленный кластер login/error. "
        "События без user_id остаются в количестве событий, но не входят в DAU/WAU и метрики отделов.",
        styles["BodyR"]
    ))
    dau_text = (
        f"Средний DAU: до исключения {fmt_num(n['activity']['avg_dau_before'])}, после — "
        f"{fmt_num(n['activity']['avg_dau_after'])}. В будни после исключения — "
        f"{fmt_num(n['activity']['avg_dau_weekdays_after'])}; в выходные — "
        f"{fmt_num(n['activity']['avg_dau_weekends_after'])}. Поэтому общее среднее не следует называть типичным рабочим днём."
    )
    story.append(p(dau_text, styles["BodyR"]))
    wau_text = (
        f"WAU сравнивается только на полных неделях (понедельник–воскресенье). Таких недель: {n['activity']['full_calendar_weeks']}; "
        f"первая и последняя календарные недели неполные и не сравниваются с полными. Максимальный WAU на полной неделе — "
        f"{n['activity']['wau_max_full_week_after']} при базе {n['activity']['wau_max_full_week_registered_base']} "
        f"зарегистрированных ({fmt_pct(n['activity']['wau_max_full_week_share_after'])}), неделя с "
        f"{n['activity']['wau_max_full_week_start']}. Доля рассчитана относительно базы, зарегистрированной к концу наблюдаемой недели."
    )
    story.append(p(wau_text, styles["BodyR"]))
    fw = wau[wau["is_full_week"].astype(str) == "True"].reset_index(drop=True)
    wau_trend = (
        f"Тренд: WAU вырос с {fmt_int(fw.loc[0,'wau_after_exclusion'])} до {fmt_int(fw.loc[len(fw)-1,'wau_after_exclusion'])}, "
        f"но база зарегистрированных выросла быстрее ({fmt_int(fw.loc[0,'registered_base'])} → {fmt_int(fw.loc[len(fw)-1,'registered_base'])}), "
        f"поэтому доля недельно активных снизилась с {fmt_pct(fw.loc[0,'wau_share_registered_after'])} на первой полной неделе "
        f"до {fmt_pct(fw.loc[len(fw)-1,'wau_share_registered_after'])} и с 3-й недели держится в диапазоне "
        f"{fmt_pct(fw.loc[2:,'wau_share_registered_after'].min())}–{fmt_pct(fw.loc[2:,'wau_share_registered_after'].max())}. "
        f"Рост WAU в абсолютных числах — следствие роста базы, а не роста вовлечённости."
    )
    story.append(p(wau_trend, styles["BodyR"]))
    wk_tot = weekday["events_after_exclusion"].sum()
    wk_end = weekday[weekday["weekday_en"].isin(["Saturday", "Sunday"])]["events_after_exclusion"].sum()
    top_h = hourly.sort_values("events_after_exclusion", ascending=False).head(3)["hour"].astype(int).sort_values().tolist()
    wk_max = weekday.sort_values("events_after_exclusion", ascending=False).iloc[0]
    pattern_text = (
        f"Дни недели и часы (без всплеска): на выходные приходится {fmt_pct(wk_end / wk_tot)} событий; "
        f"в будни нагрузка ровная (максимум — {str(wk_max['weekday_ru']).lower()}, {fmt_int(wk_max['events_after_exclusion'])} событий). "
        f"Самые активные часы: {', '.join(str(h) + ':00' for h in top_h)}. Без исключения всплеска появляются ложный «пик» "
        f"в среду и ложная ночная активность в 01:00–03:59."
    )
    story.append(p(pattern_text, styles["BodyR"]))

    imgw = 252
    imghs = [82, 80, 78, 78]
    chart_paths = [
        OUT / "charts" / "01_dau_before_after.png",
        OUT / "charts" / "02_wau_full_weeks.png",
        OUT / "charts" / "03_weekday_before_after.png",
        OUT / "charts" / "04_hourly_before_after.png",
    ]
    chart_images = [Image(str(path), width=imgw, height=h) for path, h in zip(chart_paths, imghs)]
    chart_grid = Table([[chart_images[0], chart_images[1]], [chart_images[2], chart_images[3]]], colWidths=[260,260], rowHeights=[88,84])
    chart_grid.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("LEFTPADDING", (0,0), (-1,-1), 0), ("RIGHTPADDING", (0,0), (-1,-1), 0),
        ("TOPPADDING", (0,0), (-1,-1), 1), ("BOTTOMPADDING", (0,0), (-1,-1), 1),
    ]))
    story.append(chart_grid)
    story.append(Spacer(1, 3))

    story.append(p("Популярность модулей", styles["H1R"]))
    story.append(p(
        "Число открытий — все строки с action=open_module, в том числе события без user_id. "
        "Число уникальных пользователей — только известные user_id с action=open_module. "
        "Дополнительно проверено количество пользователей с любым действием в модуле; в этой выборке оно совпало с числом пользователей по open_module для каждого модуля.",
        styles["SmallR"]
    ))
    mdata = [["Модуль", "Открытия", "Пользователи: open_module", "Пользователи: любое действие"]]
    for _, r in modules.iterrows():
        mdata.append([str(r["module"]), fmt_int(r["opens_all_events"]), fmt_int(r["unique_users_open_module"]), fmt_int(r["unique_users_any_action"])])
    mt = Table(mdata, colWidths=[150, 70, 145, 145], repeatRows=1)
    mt.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#DFE7F1")),
        ("FONTNAME", (0,0), (-1,0), "ReportFont-Bold"), ("FONTNAME", (0,1), (-1,-1), "ReportFont"),
        ("FONTSIZE", (0,0), (-1,-1), 6.4), ("LEADING", (0,0), (-1,-1), 7.3),
        ("GRID", (0,0), (-1,-1), .25, colors.HexColor("#CBD3DE")),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]))
    story.append(mt)
    from PIL import Image as PILImage
    _dep = OUT / "charts" / "06_departments_october.png"
    _w, _h = PILImage.open(_dep).size
    story.append(Spacer(1, 6))
    story.append(p("Активность отделов в октябре (график)", styles["H2R"]))
    story.append(Image(str(_dep), width=400, height=400 * _h / _w))

    # PAGE 3: status anomaly, before-after impact, departments and inactive roster.
    story.append(PageBreak())
    story.append(p("Ошибки статуса и аномальные события", styles["TitleR"]))
    story.append(p(
        f"В периоде {fmt_int(n['status']['in_period_error_events'])} событий со status=error и "
        f"{fmt_int(n['status']['in_period_success_events'])} со status=success. Внутри ошибок выделяется кластер: "
        f"{fmt_int(n['burst']['events'])} записей user_id={n['burst']['user_id']} с module=portal, action=login, status=error "
        f"за {n['burst']['event_date']} с {n['burst']['first_event_time']} до {n['burst']['last_event_time']} "
        f"(2 ч 53 мин 12 с). Всего login/error в этот день было {fmt_int(n['status']['in_period_login_error_events'])}; "
        f"ещё {fmt_int(n['status']['in_period_login_error_missing_user_id'])} записи не имеют user_id. "
        f"Ошибки статуса затронули {fmt_int(n['status']['error_unique_known_users'])} известных аккаунтов и "
        f"{fmt_int(n['status']['error_sessions'])} сессии. Это подозрительный всплеск неудачных входов, возможен подбор пароля; его следует проверить администраторам.",
        styles["BodyR"]
    ))
    story.append(p(
        f"Все {fmt_int(n['burst']['events'])} событий пришлись на {fmt_int(n['burst']['distinct_sessions'])} отдельных session_id; "
        f"в каждой сессии было ровно одно событие. В остальные известные даты аккаунт имел "
        f"{fmt_int(n['user_137_other_activity']['events'])} успешных событий за "
        f"{fmt_int(n['user_137_other_activity']['distinct_dates'])} дат ({n['user_137_other_activity']['first_date']} — "
        f"{n['user_137_other_activity']['last_date']}), в том числе {fmt_int(n['user_137_other_activity']['successful_logins'])} успешных входов. "
        f"Отдельная строка login/error этого аккаунта имеет невосстановимую дату 1970 и исключена из периода.",
        styles["SmallR"]
    ))

    effect = n["burst_effect"]
    effect_data = [
        ["Метрика", "До флага / исключения", "После исключения"],
        ["DAU за 23.09.2026", fmt_int(effect["sep23_dau_before"]), fmt_int(effect["sep23_dau_after"])],
        ["События по средам за период", fmt_int(effect["wednesday_events_before"]), fmt_int(effect["wednesday_events_after"])],
        ["События в 01:00–03:59", fmt_int(effect["hours_01_03_before"]), fmt_int(effect["hours_01_03_after"])],
        ["Сессии в периоде", fmt_int(n["activity"]["sessions_before_burst_exclusion"]), fmt_int(n["activity"]["sessions_after_burst_exclusion"])],
        ["WAU недели с 21.09.2026", fmt_int(effect["wau_week_2026_09_21_before"]), fmt_int(effect["wau_week_2026_09_21_after"])],
        ["Средний DAU за все календарные дни", fmt_num(n["activity"]["avg_dau_before"], 3), fmt_num(n["activity"]["avg_dau_after"], 3)],
    ]
    et = Table(effect_data, colWidths=[245, 130, 130], repeatRows=1)
    et.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#DFE7F1")),
        ("FONTNAME", (0,0), (-1,0), "ReportFont-Bold"), ("FONTNAME", (0,1), (-1,-1), "ReportFont"),
        ("FONTSIZE", (0,0), (-1,-1), 6.4), ("GRID", (0,0), (-1,-1), .25, colors.HexColor("#CBD3DE")),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ]))
    story.append(et)
    story.append(Spacer(1, 4))

    top_errors = status_day.sort_values("error", ascending=False).head(4)
    edata = [["Дата", "Ошибки", "login/error", "Прочие ошибки"]]
    for _, r in top_errors.iterrows():
        edata.append([str(r["event_date"]), fmt_int(r["error"]), fmt_int(r["login_error_events"]), fmt_int(r["other_error_events"])])
    e_table = Table(edata, colWidths=[170, 90, 110, 135], repeatRows=1)
    e_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#F7E9E7")),
        ("FONTNAME", (0,0), (-1,0), "ReportFont-Bold"), ("FONTNAME", (0,1), (-1,-1), "ReportFont"),
        ("FONTSIZE", (0,0), (-1,-1), 6.2), ("GRID", (0,0), (-1,-1), .25, colors.HexColor("#D7C8C5")),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"), ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
    ]))
    story.append(p("Дни с наибольшим числом ошибок", styles["H2R"]))
    story.append(e_table)

    story.append(p("Активность отделов", styles["H1R"]))
    story.append(p(
        "Активность отдела — доля зарегистрированных сотрудников с хотя бы одним событием в указанном интервале. "
        "События без user_id не относятся к отделам. В таблице отдельно показаны весь период и октябрь.",
        styles["SmallR"]
    ))
    ddata = [["Отдел", "Зарег.", "Активные окт.", "Доля окт.", "События окт.", "На зарег.", "На активного"]]
    for _, r in departments.iterrows():
        ddata.append([
            str(r["department_name"]), fmt_int(r["registered_employees"]), fmt_int(r["active_employees_october"]),
            fmt_pct(r["active_share_october"]), fmt_int(r["events_october"]), fmt_num(r["events_per_registered_october"]), fmt_num(r["events_per_active_october"]),
        ])
    dt = Table(ddata, colWidths=[152, 42, 58, 48, 54, 58, 58], repeatRows=1)
    dt.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#DFE7F1")),
        ("FONTNAME", (0,0), (-1,0), "ReportFont-Bold"), ("FONTNAME", (0,1), (-1,-1), "ReportFont"),
        ("FONTSIZE", (0,0), (-1,-1), 5.8), ("GRID", (0,0), (-1,-1), .25, colors.HexColor("#CBD3DE")),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"), ("LEFTPADDING", (0,0), (-1,-1), 2), ("RIGHTPADDING", (0,0), (-1,-1), 2),
        ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
    ]))
    story.append(dt)
    lag = n["department_laggard"]
    story.append(p(
        f"Наименьшая активность за весь период и в октябре — у {str(lag['department_name']).replace('Управление ', 'Управления ', 1)}: "
        f"{lag['active_period']} из {lag['registered_period']} ({fmt_pct(lag['share_period'])}) за весь период; "
        f"в октябре {lag['active_october']} из {lag['registered_october']} ({fmt_pct(lag['share_october'])}). "
        f"За октябрь зарегистрировано {lag['events_october']} событий, {fmt_num(lag['events_per_registered_october'])} на зарегистрированного "
        f"и {fmt_num(lag['events_per_active_october'])} на активного сотрудника. Причина низкой активности в данных не указана.",
        styles["SmallR"]
    ))

    story.append(p("Сотрудники Управления строительства без единого события за весь период", styles["H2R"]))
    sorted_inactive = inactive_period.sort_values("user_id").reset_index(drop=True)
    half = (len(sorted_inactive) + 1) // 2
    left_people, right_people = sorted_inactive.iloc[:half], sorted_inactive.iloc[half:]
    def inactive_table(frame):
        rows = [["user_id", "Должность", "Регистрация"]]
        for _, r in frame.iterrows():
            rows.append([fmt_int(r["user_id"]), str(r["position"]), str(r["registered_at"])])
        t = Table(rows, colWidths=[31, 103, 73], repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#DFE7F1")),
            ("FONTNAME", (0,0), (-1,0), "ReportFont-Bold"), ("FONTNAME", (0,1), (-1,-1), "ReportFont"),
            ("FONTSIZE", (0,0), (-1,-1), 5.0), ("GRID", (0,0), (-1,-1), .2, colors.HexColor("#CBD3DE")),
            ("VALIGN", (0,0), (-1,-1), "MIDDLE"), ("LEFTPADDING", (0,0), (-1,-1), 2), ("RIGHTPADDING", (0,0), (-1,-1), 2),
            ("TOPPADDING", (0,0), (-1,-1), 1), ("BOTTOMPADDING", (0,0), (-1,-1), 1),
        ]))
        return t
    it = Table([[inactive_table(left_people), inactive_table(right_people)]], colWidths=[221, 221])
    it.setStyle(TableStyle([("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 0), ("RIGHTPADDING", (0,0), (-1,-1), 2), ("TOPPADDING", (0,0), (-1,-1), 0), ("BOTTOMPADDING", (0,0), (-1,-1), 0)]))
    story.append(it)
    extra_oct = len(inactive_oct) - len(inactive_period)
    late_reg = int((pd.to_datetime(inactive_oct["registered_at"]) >= "2026-10-01").sum())
    story.append(p(
        f"Показаны {len(inactive_period)} сотрудников, у которых нет ни одного события за период. В списке «без событий в октябре» их {len(inactive_oct)}: "
        f"ещё {extra_oct} были активны раньше, а {late_reg} из {len(inactive_oct)} зарегистрированы в октябре и могли не успеть начать работу — "
        f"поэтому долю за октябрь нужно читать с этой оговоркой. Причины неактивности по данным не определяются.",
        styles["SmallR"]
    ))
    story.append(Spacer(1, 3))
    story.append(p(
        "Ограничения и допущения: 9 восстановленных событий имеют известную дату, но неизвестное время — они участвуют в DAU/WAU и днях недели, но не в почасовой метрике. "
        "1 строка с timestamp 1970 без событий той же сессии исключена и сохранена в excluded_events.csv. "
        "Всплеск login/error сохранён во всех данных и статусных сводках, но исключён из метрик активности. "
        "Пересечения проблем качества не складываются как независимые потери.",
        styles["TinyR"]
    ))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("ReportFont", 6)
        canvas.setFillColor(colors.HexColor("#6B778C"))
        canvas.drawString(13*mm, 7*mm, "ИАС · неделя 1 · качество данных и базовые метрики")
        canvas.drawRightString(A4[0]-13*mm, 7*mm, f"Стр. {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"PDF создан: {REPORT}")


if __name__ == "__main__":
    build()
