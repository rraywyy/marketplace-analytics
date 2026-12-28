CREATE TABLE IF NOT EXISTS loads (
    source_day date PRIMARY KEY,
    row_count integer NOT NULL CHECK (row_count > 0),
    loaded_at timestamp with time zone NOT NULL DEFAULT current_timestamp
);

CREATE TABLE IF NOT EXISTS sales (
    source_day date NOT NULL REFERENCES loads(source_day) ON DELETE CASCADE,
    line_no integer NOT NULL,
    client_id bigint,
    gender text,
    purchase_day date,
    seconds integer,
    product_id bigint,
    quantity integer,
    price_per_item numeric(16,2),
    discount_per_item numeric(16,2),
    total_price numeric(18,2),
    PRIMARY KEY (source_day, line_no)
);

CREATE OR REPLACE VIEW valid_sales AS
SELECT * FROM sales
WHERE purchase_day = source_day AND client_id >= 0 AND product_id >= 0
  AND quantity > 0 AND price_per_item > 0
  AND discount_per_item BETWEEN 0 AND price_per_item AND total_price > 0
  AND total_price = quantity * (price_per_item - discount_per_item);

CREATE TABLE IF NOT EXISTS daily_metrics (
    source_day date PRIMARY KEY REFERENCES loads(source_day) ON DELETE CASCADE,
    revenue numeric(22,2), units bigint, buyers bigint, products bigint,
    paid_lines bigint, list_value numeric(22,2)
);

CREATE OR REPLACE VIEW activity AS
SELECT d.*, l.row_count - d.paid_lines AS excluded_lines, l.loaded_at
FROM daily_metrics d JOIN loads l USING (source_day);
