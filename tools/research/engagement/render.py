"""Render only validated, fixed-vocabulary aggregates."""
from collections import Counter
import datetime as dt

from checks import assess
from metrics import STEP
from sources import ACTIONS, HOUR, PAGES, SOURCES, WEEK

MSK = dt.timezone(dt.timedelta(hours=3))
TITLES = {"web": "Загрузки страниц", "metrics": "Действия JOIN-5",
          "polls": "Опросы и события игры", "journal": "Отключения"}
LABELS = ("Без источника", "Своя площадка", "Google", "Яндекс", "Другие поисковики",
          "CS-Trackers", "HSZN", "FragFPS", "SOURHOST", "MonWave", "Другие каталоги",
          "Социальные сети", "Другой или некорректный источник")
BUTTONS = ("Переход к инструкции", "Нажатие Steam", "Копирование команды",
           "Копирование приглашения", "Раскрытие справки")


def stamp(t):
    return dt.datetime.fromtimestamp(t, MSK).strftime("%d.%m.%Y %H:%M")


def number(x):
    return "н/д" if x is None else f"{x:,.2f}".rstrip("0").rstrip(".").replace(",", " ").replace(".", ",")


def web_block(data, start, hours, restored):
    covered = [r for r in data["hours"] if r.get("covered")]
    total = sum((Counter(r) for r in data["hours"]), Counter())
    visible = sum(total[p] for p in PAGES)
    if not total["access"]:
        return ["В доступном фрагменте нет записей доступа. Число загрузок неизвестно."]
    lines = [
        f"Журнал охватывает {len(covered)} из {hours} ч по проверке границ и наличия записей. "
        f"Из промежуточного отчета взято {restored} ч.",
        "",
        f"Из {total['get']} запросов GET к трем страницам ответ 200 получили "
        f"{total['get'] - total['non200']}. Среди успешных запросов с признаками автоматизации "
        f"- {total['automated']}, без достаточных признаков для классификации - {total['other']}.",
        "",
        f"Перенаправлений {total['redirect']} (в том числе HTTP 308 - {total['http308']}). "
        f"Ответов 4xx - {total['client_error']}, 5xx - {total['server_error']}. "
        f"Прочих ответов без 200 - {total['other_status']}.",
        "",
        "| Запросы с признаками браузера и ответом 200 | Количество |",
        "| --- | ---: |",
        f"| Главная | {total['home']} |",
        f"| Инструкция /play | {total['guide']} |",
        f"| Рейтинг | {total['leaders']} |",
        f"| Всего | {visible} |",
        "",
    ]
    if total["guide"]:
        lines += [f"Язык адреса /play. Русский или по умолчанию - {total['default_ru']}, "
                  f"английский - {total['english']}, другой или неизвестный - {total['unknown_lang']}.", ""]
    search = sum(total["src_" + key] for key in ("google", "yandex", "other_search"))
    directories = sum(total["src_" + key] for key in (
        "cs_trackers", "hszn", "fragfps", "sourhost", "monwave", "other_catalog"))
    lines += [f"По Referer удалось отнести к поиску {search} запросов, к каталогам - {directories}.",
              "", "| Источник по Referer | Все страницы | Из них /play |", "| --- | ---: | ---: |"]
    for key, label in zip(SOURCES, LABELS):
        if total["src_" + key]:
            lines.append(f"| {label} | {total['src_' + key]} | {total['to_' + key]} |")
    if not visible:
        lines.append("| Нет классифицированных запросов | 0 | 0 |")
    lines += ["", "По запросу без Referer нельзя определить источник. Каталог может сразу открыть Steam. "
              "Клиенты могут имитировать браузер. Повторные запросы учитываются."]
    if len(covered) != hours:
        first = next(i for i, row in enumerate(data["hours"]) if not row.get("covered"))
        lines += ["", f"Часов без подтвержденного покрытия - {hours - len(covered)}. "
                  f"Первый начинается {stamp(start + first * HOUR)} МСК."]
    if total["unparsed"]:
        lines += ["", f"Не удалось разобрать {total['unparsed']} строк. Итоги неполны."]
    if covered:
        volume = sum(r["bytes"] for r in covered) / 1048576
        projection = volume * (WEEK // HOUR) / len(covered)
        lines += ["", f"За {len(covered)} ч объем строк всего прокси без временных префиксов Docker "
                  f"составил {number(volume)} МиБ. При том же темпе неделя даст {number(projection)} МиБ."]
        if data["standardLimits"]:
            lines.append("Ротация настроена на пять файлов по 10 МиБ. "
                         "Для планирования учитываем четыре полных файла и текущий файл.")
        else:
            lines.append("Стандартные параметры ротации не подтверждены.")
        lines.append("Объем строк не учитывает формат хранения и сжатие. "
                     "Смена контейнера или рост нагрузки могут сократить доступную историю.")
    return lines


def action_block(data, seconds, ok):
    lines = [
        f"Опросов Prometheus {number(data['polls'])} из {seconds // STEP}. "
        f"Минимум up равен {number(data['low'])}. "
        + ("Текущий Web запущен до начала окна." if data["webContinuous"]
           else "Web запускался после начала окна."),
        "",
        "| Действие | Отсчеты | Ряды | Сбросы | Оценка прироста |", "| --- | ---: | ---: | ---: | ---: |",
    ]
    for key, title in zip(ACTIONS, BUTTONS):
        r = data["series"][key]
        value = number(r["increase"]) if ok else "н/д"
        lines.append(f"| {title} | {number(r['samples'])} | {number(r['streams'])} | "
                     f"{number(r['resets'])} | {value} |")
    if not ok:
        lines += ["", "Оценки скрыты до проверки пропусков, перезапусков и состава рядов."]
    lines += ["", "Prometheus экстраполирует прирост к границам окна. Дробные значения возможны. "
              "Доставка отдельного события из браузера и непрерывность экспорта Web не гарантированы. "
              "Повторные клики учитываются. Нажатие Steam не подтверждает вход в игру."]
    return lines


def polls_block(p, minutes):
    lines = [f"Охвачено {p['minutes']} из {minutes} минут. Пропущено {minutes - p['minutes']}. "
             f"Сверх одного опроса в минуту получено {p['polls'] - p['minutes']}.",
             "", f"Успешных опросов {p['good']} из {p['polls']}. "
             f"Неудачных {p['polls'] - p['good']}. В {p['uncertain']} успешных опросах состав неизвестен."]
    if p["good"] > p["uncertain"]:
        lines += ["", "| Занятые места по данным сервера | Опросы |", "| --- | ---: |",
                  f"| Хотя бы одно место за вычетом ботов | {p['active']} |",
                  f"| Два и более мест за вычетом ботов | {p['shared']} |",
                  f"| Хотя бы один бот | {p['with_bots']} |",
                  "", f"Максимум занятых мест за вычетом ботов - {p['peak']}."]
    else:
        lines += ["", "Для оценки занятых мест нет достоверных опросов."]
    if p["rounds"]:
        lines += ["", f"Событий завершения раунда - {p['rounds']}. С занятыми местами - {p['rounds_occupied']}, "
                  f"с участниками за вычетом ботов - {p['rounds_nonbot']}, с неясным составом - {p['rounds_unknown']}."]
    else:
        lines += ["", "Событий завершения раунда в выборке нет."]
    lines += ["", "Минутные опросы могут пропустить короткую игру. Учитываются только поступившие события."]
    return lines


def journal_block(data, hours):
    marks = "подтверждены" if data["before"] and data["after"] else "не подтверждены"
    lines = [f"Записи службы есть в {data['hours']} из {hours} ч. Обе границы {marks}."]
    if data["hours"]:
        lines += ["", f"В журнале найдено {data['observed']} сообщений об отключении. "
                  "По ним нельзя определить причину ухода или число разных людей."]
    return lines


def markdown(report):
    ok = assess(report)
    start, end = report["start"], report["end"]
    seconds = end - start
    hours = seconds // HOUR
    title = "Неделя" if seconds == WEEK else "Промежуточный срез"
    lines = [f"# GoldSrcOps. {title}", "", f"{stamp(start)} - {stamp(end)} МСК, {hours} ч.",
             "", "Для страниц и игры начало включено, конец исключен. "
             "Для счетчиков Prometheus начало исключено, конец включен.",
             "", "Это независимые наблюдения. По ним нельзя посчитать уникальных посетителей, "
             "конверсию в игру или результат отдельного каталога в игре."]
    for name in TITLES:
        data = report["sources"][name]
        status = "проверка покрытия пройдена" if ok[name] else "покрытие неполное или неизвестно"
        lines += ["", f"## {TITLES[name]}", ""]
        if "error" in data:
            lines.append(f"Нет данных (`{data['error']}`). Причину нужно проверить отдельно.")
            continue
        lines += [status.capitalize() + ".", ""]
        if not ok[name]:
            lines += ["Приведены только доступные наблюдения. Пропуски не считаются нулями.", ""]
        if name == "web":
            lines += web_block(data, start, hours, len(report["restoredHours"]))
        elif name == "metrics":
            lines += action_block(data, seconds, ok[name])
        elif name == "polls":
            lines += polls_block(data, seconds // 60)
        else:
            lines += journal_block(data, hours)
    return "\n".join(lines) + "\n"
