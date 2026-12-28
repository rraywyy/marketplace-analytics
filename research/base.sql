-- Источники лежат в data/raw. Выполнять из корня проекта в DuckDB.
CREATE TEMP TABLE raw_sales AS
SELECT purchase_datetime::DATE AS day, client_id, product_id, quantity,
       price_per_item, discount_per_item, total_price::BIGINT AS paid,
       regexp_extract(filename, '(2023-[0-9]{2}-[0-9]{2})', 1)::DATE AS source_day
FROM read_json_auto('data/raw/2023-*.json.gz', filename=true, union_by_name=true);

CREATE TEMP TABLE paid_sales AS
SELECT day, client_id, product_id, quantity, paid,
       (quantity * price_per_item)::BIGINT AS full_value
FROM raw_sales
WHERE day = source_day AND client_id >= 0 AND product_id >= 0
  AND quantity > 0 AND price_per_item > 0 AND paid > 0
  AND discount_per_item BETWEEN 0 AND price_per_item
  AND paid = quantity * (price_per_item - discount_per_item);

CREATE TEMP TABLE quality AS
SELECT count(*) AS n_raw, count(DISTINCT source_day) AS days,
       count(*) FILTER(WHERE quantity=0) AS zero_qty,
       count(*) FILTER(WHERE day IS NULL OR day<>source_day) AS wrong_date,
       (SELECT count(*) FROM paid_sales) AS n_paid,
       (SELECT sum(paid) FROM paid_sales) AS revenue
FROM raw_sales;
