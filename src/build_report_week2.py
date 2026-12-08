"""Собирает report/report_week2.pdf из output/week2/*.json и графиков. Запуск: python src/build_report_week2.py (после analysis.py и week2.py)."""
import json
from pathlib import Path
import pandas as pd
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak, KeepTogether

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"; W2 = OUT / "week2"; CH = W2 / "charts"
R = json.load(open(W2 / "key_numbers_week2.json", encoding="utf-8"))
N1 = json.load(open(OUT / "key_numbers.json", encoding="utf-8"))
wau = pd.read_csv(OUT / "wau.csv")
q1, q2, q3, q4, q5 = R["q1"], R["q2"], R["q3"], R["q4"], R["q5"]

def font(paths):
    for p in paths:
        if Path(p).exists(): return p
    raise FileNotFoundError("Нужен шрифт DejaVu Sans")
pdfmetrics.registerFont(TTFont("D", font(["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/DejaVuSans.ttf", "DejaVuSans.ttf"])))
pdfmetrics.registerFont(TTFont("DB", font(["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"])))
registerFontFamily("D", normal="D", bold="DB", italic="D", boldItalic="DB")
b = ParagraphStyle("b", fontName="D", fontSize=8.2, leading=10.8)
sm = ParagraphStyle("sm", parent=b, fontSize=7, leading=9, textColor=colors.HexColor("#555555"))
h1 = ParagraphStyle("h1", fontName="DB", fontSize=14.5, leading=17, spaceAfter=2)
h2 = ParagraphStyle("h2", fontName="DB", fontSize=10, leading=12.5, spaceBefore=5, spaceAfter=2, textColor=colors.HexColor("#2b6cb0"), keepWithNext=1)
P = lambda t, s=b: Paragraph(t, s)
n = lambda x: f"{x:,.0f}".replace(",", " ")
pc = lambda x, d=0: f"{x:.{d}f}%".replace(".", ",")
def img(name, w):
    iw, ih = PILImage.open(CH / name).size
    return Image(str(CH / name), width=w * mm, height=w * mm * ih / iw)
def tbl(rows, widths, head=True):
    t = Table([[P(str(c), ParagraphStyle("c", parent=sm, fontName="DB" if (i == 0 and head) else "D")) for c in r] for i, r in enumerate(rows)],
              colWidths=[w * mm for w in widths])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#bbbbbb")), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#edf2f7")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 1.3), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.3)]))
    return t

dept_gen = q1["dept"].replace("Управление ", "Управления ", 1)
a = N1["activity"]; ts = N1["timestamps"]
fw = wau[wau.is_full_week.astype(str) == "True"].reset_index(drop=True)
S = []
S += [P("Аналитика использования портала ИАС — неделя 2: ответы на вопросы руководителя", h1),
      P("Период 01.08–31.10.2026 · 240 сотрудников, 8 отделов · метрики посчитаны по очищенным данным недели 1 · код: src/analysis.py, src/week2.py", sm)]

S += [P("Краткий вывод", h2), tbl([
 ["Вопрос", "Ответ (с цифрой)"],
 ["1. Какие отделы плохо используют портал?", f"<b>{q1['dept']}</b>: активны {q1['active_period']} из {q1['registered']} ({pc(q1['share_period'])}), в октябре {q1['active_oct']} из {q1['registered_oct']} ({pc(q1['share_oct'])}); {q1['epr']:.0f} событий на сотрудника против {q1['others_epr_min']:.0f}–{q1['others_epr_max']:.0f} в других. Остальные отделы: 100% за период, в октябре {pc(q1['others_oct_min'])}–{pc(q1['others_oct_max'])}."],
 ["2. AI-отчёты: развитие и сбои", f"Запущены {q2['first_date']}; генераций в неделю {q2['w_first']['generations']} → {q2['w_last']['generations']}, пользователей {q2['w_first']['users']} → {q2['w_last']['users']}. <b>Сбой {q2['incident_date']}</b>: {q2['incident_errors']} ошибок из {q2['incident_generations']} генераций ({q2['incident_rate_pct']}%), {q2['incident_from'][:5]}–{q2['incident_to'][:5]}. Вне сбоя ошибок {pc(q2['rest_rate_pct'],1)}."],
 ["3. Где теряется больше всего в «Протоколе совещания»?", f"<b>Между «загрузил запись» и «сформировал протокол»</b>: −{q3['sessions_lost_pct'][2]:.0f}% сессий ({q3['sessions'][1]} → {q3['sessions'][2]}) и −{q3['users_lost_pct'][2]:.0f}% пользователей ({q3['users'][1]} → {q3['users'][2]})."],
 ["4. Сколько перестали заходить после первой недели?", f"<b>{q4['A_lost']} из {q4['A_cohort']}</b> пользователей первой недели ({pc(q4['A_pct'],1)}) больше не появились после 07.08. По другому определению — {q4['B_lost']} из {q4['B_eligible']} ({pc(q4['B_pct'])})."],
 ["5. Подозрительное для администраторов", f"<b>{n(q5['burst_events'])} неудачных входов</b> в аккаунт user {q5['burst_user']} за {q5['burst_minutes']} мин 23.09 (≈{q5['burst_per_min']:.0f}/мин) — возможный подбор пароля; сбой AI-отчётов 07.10; {q1['never_active']} неактивных записей в Строительстве."]],
 [48, 132]), Spacer(1, 3)]

S += [P("Качество данных и основные метрики", h2), P(
 f"<b>Очистка:</b> удалено {n(N1['deduplication']['exact_duplicate_extra_rows_removed'])} полных дублей; приведено к единому виду написание module (470 строк); 45 событий без user_id остаются только в счётчиках событий. "
 f"Из 30 событий с невозможными датами {ts['year_2027_rows_repaired_exactly']} восстановлены заменой года (дату подтверждает сессия), {ts['epoch_dates_recovered_from_session']} — только дата по сессии, {ts['epoch_rows_unrecoverable_and_excluded']} исключено. "
 f"Событий до регистрации нет. {n(q5['burst_events'])} строк всплеска входов сохранены с флагом и исключены из метрик активности (иначе они дают ложный ночной пик и ложный «рекорд среды»). "
 f"После очистки: {n(a['events_after_burst_exclusion'])} событий в метриках из {n(a['events_before_burst_exclusion'])}.", b),
 P(f"<b>Метрики:</b> активны {a['active_registered_employees']} из {a['registered_employees']} зарегистрированных ({pc(a['active_share_registered']*100)}); DAU в будни {a['avg_dau_weekdays_after']:.0f}, в выходные {a['avg_dau_weekends_after']:.0f}; "
   f"WAU на полных неделях вырос с {int(fw.loc[0,'wau_after_exclusion'])} до {int(fw.loc[len(fw)-1,'wau_after_exclusion'])}, но доля от зарегистрированных снизилась с {pc(fw.loc[0,'wau_share_registered_after']*100)} до {pc(fw.loc[len(fw)-1,'wau_share_registered_after']*100)} (база выросла с {int(fw.loc[0,'registered_base'])} до {int(fw.loc[len(fw)-1,'registered_base'])}). "
   "Подробности по неделе 1 — в report_week1.pdf.", b)]

S += [P("1. Отделы: кто плохо использует портал и насколько", h2), img("w2_01_departments.png", 165),
 P(f"<b>{q1['dept']}</b> — единственный отдел с проблемой: {q1['employees_share_pct']:.1f}% сотрудников портала дают {q1['events_share_of_portal_pct']}% всех событий. Доля активных там держится на уровне {pc(q1['share_aug'])} (август) → {pc(q1['share_sep'])} (сентябрь) → {pc(q1['share_oct'])} (октябрь), то есть проблема была с самого начала, а не появилась позже. "
   f"Даже активные сотрудники работают вдвое реже: {q1['epa']:.0f} событий на человека против медианы {q1['others_epr_median']:.0f} в других отделах. {q1['never_active']} из {q1['registered']} не сделали на портале ни одного действия. "
   f"<b>На что смотреть дальше:</b> у остальных отделов доля активных за месяц снизилась со 100% в августе до {pc(q1['others_oct_min'])}–{pc(q1['others_oct_max'])} в октябре (ниже всех — {q1['others_oct_min_name'].replace('Управление ','Управление ',1).lower()}); частично это эффект новых регистраций, но тренд стоит отслеживать.", b)]

S += [P("2. AI-отчёты: развитие и сбои", h2), img("w2_02_ai_reports.png", 165),
 P(f"<b>Развитие.</b> Модуль запущен {q2['first_date']}. На полных неделях генераций стало больше: {q2['full_first']['generations']} (неделя с {q2['full_first']['week'][8:]}.09) → {q2['full_last']['generations']} (неделя с {q2['full_last']['week'][8:]}.10); пользователей {q2['full_first']['users']} → {q2['full_last']['users']}. "
   f"Всего {q2['generations']} генераций от {q2['users']} пользователей ({pc(q2['users_share_pct'])} активных); {q2['users_repeat']} из {q2['users']} генерировали отчёт повторно (медиана {q2['gen_per_user_median']:.0f} на человека) — модулем пользуются регулярно.", b),
 P(f"<b>Сбои.</b> Всего {q2['errors']} ошибок на {q2['generations']} генераций ({pc(q2['error_rate_pct'],1)}); в других модулях ошибок нет. "
   f"<b>{q2['incident_date']} — серьёзный сбой:</b> {q2['incident_errors']} ошибок из {q2['incident_generations']} генераций за день ({q2['incident_rate_pct']}%), с {q2['incident_from'][:5]} до {q2['incident_to'][:5]} (почти весь рабочий день), затронуто {q2['incident_users']} пользователей. "
   f"Сбой частичный: внутри окна прошло {q2['incident_success_inside']} успешных генераций; {q2['incident_user_retry_ok']} из {q2['incident_users']} пострадавших позже в тот же день сгенерировали отчёт успешно. "
   f"Недельная доля ошибок в неделе сбоя — {pc(q2['week_incident_rate_pct'],1)}, в остальные недели {pc(q2['other_weeks_rate_min'],1)}–{pc(q2['other_weeks_rate_max'],1)}. "
   f"<b>Вне сбоя остаётся фоновый уровень ошибок {pc(q2['rest_rate_pct'],1)}</b> ({q2['rest_errors']} из {q2['rest_generations']}) — примерно каждая двадцатая генерация.", b)]

S += [P("3. «Протокол совещания»: где теряются пользователи", h2), img("w2_03_funnel.png", 165),
 P(f"Шаги (в данных «скачать протокол» = export_protocol; порядок проверяется внутри сессии). Наибольшая потеря — <b>после загрузки записи, до формирования протокола</b>: {q3['sessions_lost'][2]} сессий из {q3['sessions'][1]} (−{q3['sessions_lost_pct'][2]:.0f}%) заканчиваются без протокола. "
   f"По пользователям тот же шаг самый слабый: {q3['users'][1]} → {q3['users'][2]} (−{q3['users_lost_pct'][2]:.0f}%). Остальные шаги: открыл → загрузил −{q3['sessions_lost_pct'][1]:.0f}% сессий (−{q3['users_lost_pct'][1]:.0f}% польз.); сформировал → скачал −{q3['sessions_lost_pct'][3]:.0f}% сессий (−{q3['users_lost_pct'][3]:.0f}% польз.). "
   f"Сквозной путь проходит {pc(q3['end_to_end_sessions_pct'],1)} сессий. В модуле <b>нет ошибок</b> (status=error: {q3['errors_in_module']}), поэтому потеря — это брошенный сценарий, а не технический сбой в журнале. "
   f"В {q3['stuck_sessions']} сессиях запись загружена, но протокол не сформирован; {q3['stuck_users']} пользователей хотя бы раз попадали в такую сессию, из них {q3['stuck_users_never_generated']} ни разу не сформировали протокол за весь период. "
   f"Если протокол уже сформирован, его скачивают в {pc(q3['export_after_generate_pct'])} случаев — последний шаг проблем не создаёт.", b)]

S += [P("4. Кто перестал заходить после первой недели", h2), img("w2_04_churn.png", 165),
 P(f"<b>Основной ответ (определение A):</b> из {q4['A_cohort']} пользователей, заходивших 1–7 августа, после 7 августа не вернулись <b>{q4['A_lost']}</b> ({pc(q4['A_pct'],1)}). "
   f"Остальные {q4['A_cohort']-q4['A_lost']} продолжают приходить: в каждом следующем 7-дневном окне активна примерно одна и та же доля когорты ({pc(q4['cohort_share_min_after'],1)}–{pc(q4['cohort_share_max_after'],1)}) — отток случился один раз сразу после первой недели и дальше не нарастал. "
   f"Ушедшие пользовались порталом мало: медиана {q4['A_events_median']:.0f} событий и не больше {q4['A_days_max']} дней активности. Отдельного «источника оттока» среди отделов нет: из {q4['A_lost']} — образование 4, сельское хозяйство 4, экономика 3, здравоохранение 3, строительство 2, остальные по 1. "
   f"В первую неделю они вели себя почти как остальные (медиана событий {q4['A_first_week_events_lost_median']:.0f} против {q4['A_first_week_events_stay_median']:.0f}), поэтому по первой неделе их заранее не выделить. "
   f"<b>Другие определения:</b> B — нет событий позже 7-го дня после своего первого визита: {q4['B_lost']} из {q4['B_eligible']} ({pc(q4['B_pct'])}); C — нет событий в последние 30 дней: {q4['C_gone']} из {q4['ever_active']} ({pc(q4['C_pct'])}). Список {q4['A_lost']} пользователей — output/week2/q4_churned_week1_users.csv.", b)]

S += [P("5. Подозрительное для администраторов", h2), img("w2_05_errors_timeline.png", 150), tbl([
 ["Находка", "Доказательство в данных", "Приоритет"],
 [f"Всплеск неудачных входов, user {q5['burst_user']}", f"{n(q5['burst_events'])} login/error за {q5['burst_minutes']} мин (23.09 01:04–03:57), {q5['burst_sessions']} сессий по одному событию; в остальное время неудачных входов {q5['login_errors_other']} из {n(q5['login_total'])}. Сам аккаунт не работал {q5['u_gap_days']} дней вокруг всплеска (с {q5['u_last_before'][5:]} по {q5['u_first_after'][5:]}). Причину по данным установить нельзя.", "высокий"],
 ["Сбой AI-отчётов", f"{q2['incident_date']}: {q2['incident_errors']} ошибок из {q2['incident_generations']} генераций, {q2['incident_from'][:5]}–{q2['incident_to'][:5]}; фон {pc(q2['rest_rate_pct'],1)}", "высокий"],
 [f"Неактивные записи: {q1['dept']}", f"{q1['never_active']} из {q1['registered']} сотрудников без единого события", "средний"],
 ["Невозможные даты событий", "20 событий с годом 2027 и 10 с 1970-01-01 — сбой логирования/часов источника", "средний"],
 ["События без user_id; одинаковые события в одну секунду", f"{q5['null_user_events']} событий без user_id; {q5['same_second_events']} одинаковых send_message в разных сессиях", "низкий"]],
 [42, 120, 18])]

S += [P("Рекомендации команде портала", h2), P(
 f"<b>1. Включить мониторинг и защиту входа и сервисов.</b> Основание: подбор пароля ({n(q5['burst_events'])} входов за {q5['burst_minutes']} мин) и сбой AI-отчётов ({q2['incident_errors']} из {q2['incident_generations']} генераций, ~9 часов) обнаружены только постфактум по журналу. "
 f"Сделать: лимит и временную блокировку после серии неудачных входов, алерт «≥50 login/error на аккаунт за 10 минут» и алерт «доля ошибок AI-отчётов выше 15% за час» (фон сейчас {pc(q2['rest_rate_pct'],1)}); проверить журнал и IP для user {q5['burst_user']} и сбросить пароль; разобрать причины фоновых ошибок AI-отчётов.<br/>"
 f"<b>2. Провести онбординг Управления строительства.</b> Основание: {q1['active_period']} из {q1['registered']} активны, {q1['never_active']} без единого действия, доля не растёт с августа ({pc(q1['share_aug'])} → {pc(q1['share_oct'])}). "
 f"Сделать: выяснить у руководителя отдела, есть ли доступ и зачем портал нужен их работе; обучение и закрепление ответственного; проверить, не нужно ли деактивировать лишние учётные записи. Метрика успеха: доля активных за месяц с {pc(q1['share_oct'])} до уровня остальных отделов (не ниже {pc(q1['others_oct_min'])}).<br/>"
 f"<b>3. Исправить шаг «загрузил запись → сформировал протокол».</b> Основание: здесь теряется {pc(q3['sessions_lost_pct'][2])} сессий ({q3['sessions_lost'][2]} из {q3['sessions'][1]}) и {pc(q3['users_lost_pct'][2])} пользователей, при этом технических ошибок в модуле нет. "
 f"Сделать: после загрузки показывать явный следующий шаг (кнопку «Сформировать протокол» или автозапуск) и статус обработки; проверить время обработки записи. Метрика успеха: доля сессий «загрузил → сформировал» с {q3['sessions'][2]/q3['sessions'][1]*100:.0f}% (сейчас) вырастает, замер до и после изменения.", b),
 Spacer(1, 2),
 P("Ограничения: «активен» = любое событие; данные синтетические; причины неактивности, всплеска входов и сбоя по данным не определяются — это гипотезы для проверки; время 9 восстановленных событий неточное. Воспроизведение: python src/analysis.py; python src/week2.py; python src/build_report_week2.py.", sm)]

SimpleDocTemplate(str(ROOT / "report" / "report_week2.pdf"), pagesize=A4, leftMargin=14*mm, rightMargin=14*mm, topMargin=11*mm, bottomMargin=11*mm,
                  title="Аналитика портала ИАС — неделя 2").build(S)
print("PDF создан")
