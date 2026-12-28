"""Создать или обновить вопросы и раскладку отдельной панели в Metabase."""
from market.metabase import Metabase

TITLE = "Маркетплейс · ежедневный обзор"
# Окно привязано к последней загрузке. Дата и полнота указаны под графиками.
PERIOD = "source_day BETWEEN (SELECT max(source_day)-29 FROM activity) AND (SELECT max(source_day) FROM activity)"
CARDS = [
    ("Выручка за 30 дней", "scalar", "SELECT round(sum(revenue)/1e9,2) FROM activity WHERE {period}", 0, 0, 6, 3),
    ("Уникальные покупатели", "scalar", "SELECT count(DISTINCT client_id) FROM valid_sales WHERE {period}", 6, 0, 6, 3),
    ("Продано единиц", "scalar", "SELECT sum(units) FROM activity WHERE {period}", 12, 0, 6, 3),
    ("Товаров с продажами", "scalar", "SELECT count(DISTINCT product_id) FROM valid_sales WHERE {period}", 18, 0, 6, 3),
    ("Выручка по дням", "line", """
        SELECT source_day AS "Дата", round(revenue/1e9,3) AS "Млрд д. е." FROM activity
        WHERE {period} ORDER BY 1""", 0, 3, 14, 6),
    ("Покупатели по дням", "bar", """
        SELECT source_day AS "Дата", buyers AS "Покупатели" FROM activity
        WHERE {period} ORDER BY 1""", 14, 3, 10, 6),
    ("Топ-10 товаров по выручке", "row", """
        SELECT '№ ' || product_id AS "Товар", round(sum(total_price)/1e6,2) AS "Млн д. е."
        FROM valid_sales WHERE {period} GROUP BY 1 ORDER BY 2 DESC LIMIT 10""", 0, 9, 12, 7),
    ("Частота покупок за 30 дней", "bar", """
        WITH clients AS (SELECT client_id, count(DISTINCT source_day) AS n
        FROM valid_sales WHERE {period} GROUP BY client_id)
        SELECT CASE WHEN n=1 THEN '1 день' WHEN n=2 THEN '2 дня' WHEN n=3 THEN '3 дня'
        ELSE '4+ дней' END AS "Дней с покупками", count(*) AS "Клиенты"
        FROM clients GROUP BY 1 ORDER BY 1""", 12, 9, 12, 7),
    ("Скидка от полной стоимости, %", "line", """
        SELECT source_day AS "Дата", round(100*(1-revenue/nullif(list_value,0)),2) AS "Скидка, %"
        FROM activity WHERE {period} ORDER BY 1""", 0, 16, 10, 6),
    ("Проверка загрузки за последние 7 дат", "table", """
        SELECT source_day AS "Дата", paid_lines AS "Строк продаж", excluded_lines AS "Исключено",
        products AS "Товаров", buyers AS "Клиентов"
        FROM activity ORDER BY source_day DESC LIMIT 7""", 10, 16, 14, 6),
    ("Период данных", "table", """
        SELECT min(source_day) AS "С", max(source_day) AS "По", count(*) AS "Дней из 30",
        current_date-1-max(source_day) AS "Отставание, дней" FROM activity WHERE {period}""", 0, 22, 24, 3),
]


def main():
    mb = Metabase()
    mb.login()
    database = mb.connect_store()
    dashboards = mb.request("GET", "dashboard")
    dashboard = next((d for d in dashboards if d["name"] == TITLE), None)
    if not dashboard:
        dashboard = mb.request("POST", "dashboard", {
            "name": TITLE,
            "description": "30 календарных дней до последней загрузки включительно. Учитываются оплаченные позиции."
        })
    key = dashboard["id"]
    existing = mb.request("GET", f"dashboard/{key}")["dashcards"]
    by_name = {d["card"]["name"]: d for d in existing if d.get("card")}
    cards = []
    for index, (name, display, query, col, row, w, h) in enumerate(CARDS, 1):
        previous = by_name.get(name)
        settings = {"scalar.suffix": " млрд"} if index == 1 else {}
        payload = {"name": name, "display": display, "visualization_settings": settings,
                   "dataset_query": {"database": database, "type": "native",
                                     "native": {"query": query.format(period=PERIOD)}}}
        if previous:
            card = mb.request("PUT", f"card/{previous['card_id']}", payload)
        else:
            card = mb.request("POST", "card", payload)
        cards.append({"id": previous["id"] if previous else -index, "card_id": card["id"],
                      "row": row, "col": col, "size_x": w, "size_y": h,
                      "parameter_mappings": [], "visualization_settings": {}})
    mb.request("PUT", f"dashboard/{key}", {"dashcards": cards})
    saved = mb.request("GET", f"dashboard/{key}")["dashcards"]
    if len(saved) != len(CARDS):
        raise RuntimeError("Проверьте раскладку панели")
    print(f"{mb.base}/dashboard/{key}")
    for tile in saved:
        result = mb.request("POST", f"card/{tile['card_id']}/query", {"parameters": []})
        if result.get("status") != "completed":
            raise RuntimeError(tile["card"]["name"])
        print(tile["card"]["name"], len(result["data"]["rows"]))


if __name__ == "__main__":
    main()
