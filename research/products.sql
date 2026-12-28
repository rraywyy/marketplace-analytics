-- Порядок при равной выручке фиксирован по ID.
CREATE TEMP TABLE sku AS
WITH monthly AS (
  SELECT product_id, month(day) AS m, sum(quantity) AS units,
         sum(paid) AS revenue, sum(full_value) AS gross
  FROM paid_sales GROUP BY 1,2
), annual AS (
  SELECT product_id, sum(units) AS units, sum(revenue) AS revenue,
         sum(gross) AS gross, 100*(1-sum(revenue)/sum(gross)) AS discount,
         count(*) AS months,
         sqrt(greatest(0,12*sum(units*units)/pow(sum(units),2)-1)) AS cv
  FROM monthly GROUP BY product_id
), ranked AS (
  SELECT *, (sum(revenue) OVER (ORDER BY revenue DESC, product_id)-revenue)
              /sum(revenue) OVER () AS prior_share FROM annual
)
SELECT *, CASE WHEN prior_share<0.80 THEN 'A'
               WHEN prior_share<0.95 THEN 'B' ELSE 'C' END AS abc
FROM ranked;

CREATE TEMP TABLE groups_abc AS
SELECT abc, count(*) AS n, sum(units) AS units,
       100*sum(revenue)/sum(sum(revenue)) OVER () AS share,
       100*(1-sum(revenue)/sum(gross)) AS discount, median(cv) AS cv
FROM sku GROUP BY 1 ORDER BY 1;

-- Отдельно оценим, подтверждается ли отбор по I полугодию во II.
CREATE TEMP TABLE halves AS
WITH sales AS (
  SELECT product_id, sum(paid) FILTER (WHERE month(day)<=6) AS h1,
         coalesce(sum(paid) FILTER (WHERE month(day)>6),0) AS h2
  FROM paid_sales GROUP BY 1
), ranks AS (
  SELECT *, row_number() OVER (ORDER BY h1 DESC NULLS LAST,product_id) AS first_rank,
            row_number() OVER (ORDER BY h2 DESC,product_id) AS second_rank
  FROM sales
)
SELECT count(*) AS selected, count(*) FILTER(WHERE second_rank<=1000) AS kept,
       100*sum(h2)/(SELECT sum(h2) FROM sales) AS later_share
FROM ranks WHERE first_rank<=1000;

CREATE TEMP TABLE core AS
SELECT * FROM sku WHERE abc='A' AND months=12
ORDER BY revenue DESC, product_id LIMIT 5;
CREATE TEMP TABLE pilot AS
WITH selected AS (
  SELECT * FROM sku WHERE abc='A' AND discount>=55 AND months>=10
  ORDER BY gross DESC, product_id LIMIT 10
), simulated AS (
  SELECT product_id, sum(least(full_value-paid,full_value*0.05))::DOUBLE AS upside
  FROM paid_sales JOIN selected USING(product_id) GROUP BY product_id
)
SELECT * FROM selected JOIN simulated USING(product_id);
CREATE TEMP TABLE tail AS
SELECT * FROM sku WHERE abc='C' AND months>=10
ORDER BY revenue, product_id LIMIT 5;
