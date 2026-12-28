"""Общие элементы двух автономных HTML-документов. Внешние ресурсы не нужны."""
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
MONTHS = "Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек".split()


def n(x, digits=0):
    return f"{x:,.{digits}f}".replace(",", " ").replace(".", ",")


def pct(x):
    return n(x, 2) + "%"


def rows(db, query):
    data = db.execute(query)
    return [dict(zip([c[0] for c in data.description], row)) for row in data.fetchall()]


def table(columns, data):
    def tr(items, tag):
        return "<tr>" + "".join(f"<{tag}>{escape(str(v))}</{tag}>" for v in items) + "</tr>"
    return ('<div class="scroll"><table><thead>' + tr(columns, "th") + "</thead><tbody>"
            + "".join(tr(item, "td") for item in data) + "</tbody></table></div>")


def chart(title, data, unit="", digits=1):
    top = max(x for _, x in data) or 1
    bars = "".join(f'<div class="bar"><span>{label}</span><div><i style="width:{100*x/top:.3f}%"></i></div>'
                   f'<b>{n(x,digits)}{unit}</b></div>' for label, x in data)
    return f"<figure><figcaption>{title}</figcaption>{bars}</figure>"


def metrics(values):
    return '<div class="stats">' + "".join(
        f'<div><strong>{v}</strong><span>{label}</span></div>' for label, v in values
    ) + "</div>"


def document(topic, title, lead, content, quality, appendix, partial):
    files = ("base.sql", topic + ".sql", topic + ".py", "formatting.py", "../build_reports.py")
    code = "".join(f"<h3>{f}</h3><pre>{escape((HERE/f).read_text(encoding='utf-8'))}</pre>"
                   for f in files)
    badge = "01　/　АССОРТИМЕНТ" if topic=="products" else "02　/　ПОКУПАТЕЛИ"
    warning = ""
    if partial:
        warning = (f'<aside>Промежуточный расчёт. В выборке {quality["days"]} из 365 дней. '
                   'Пропуски занижают частоту покупок и активность товаров. '
                   'Пересчитайте после полной загрузки.</aside>')
    css = (HERE / "style.css").read_text(encoding="utf-8")
    return f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title>
<style>{css}</style></head><body><main class="{topic}">
<header><b>МАРКЕТПЛЕЙС　 /　 2023</b><span>{badge}</span></header>
{warning}<h1>{title}</h1><p class="lead">{lead}</p>{content}
<section><h2>Как проверены данные</h2>
<p>Источником служат дневные выгрузки <a href="http://final-project.simulative.ru/data">API Simulative</a>.
В архиве {quality['days']} дат и {n(quality['n_raw'])} строк. В анализ вошло {n(quality['n_paid'])} строк.
Исключено {n(quality['n_raw']-quality['n_paid'])}, из них {n(quality['zero_qty'])} с нулевым количеством.
Проверены дата, идентификаторы, положительные количество и сумма, границы скидки и равенство
суммы произведению количества на цену после скидки. Суммы приведены в денежных единицах API,
валюта и масштаб не указаны. В данных нет номера заказа, себестоимости, возвратов и показов.</p>
<p>{appendix}</p></section>
<details><summary>Код расчётов и построения графиков</summary>
<p>В корне проекта выполните <code>python build_reports.py</code> в окружении с зависимостями
из requirements.txt. Для SQL достаточно выполнить base.sql, затем {topic}.sql в одной сессии DuckDB.
Каждый отчёт использует свой модуль расчётов и общий модуль оформления.</p>{code}</details>
<footer>Аналитика продаж　 /　 01.01–31.12.2023</footer></main></body></html>"""
