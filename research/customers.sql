-- Повтором считаем другой календарный день с оплаченной позицией.
CREATE TEMP TABLE buyer_days AS
SELECT client_id, day, sum(paid) AS paid, sum(full_value) AS gross
FROM paid_sales GROUP BY 1,2;

CREATE TEMP TABLE buyers AS
WITH visits AS (
  SELECT *, min(day) OVER (PARTITION BY client_id) AS first_day
  FROM buyer_days
)
SELECT client_id, first_day, count(*) AS active_days, sum(paid) AS annual,
       min(day-first_day) FILTER(WHERE day>first_day) AS gap,
       sum(paid) FILTER(WHERE day-first_day<90) AS value90,
       sum(paid) FILTER(WHERE day=first_day) AS initial,
       100*(1-sum(paid) FILTER(WHERE day=first_day)/
              sum(gross) FILTER(WHERE day=first_day)) AS discount
FROM visits GROUP BY 1,2;

CREATE TEMP TABLE frequency AS
SELECT CASE WHEN active_days=1 THEN '1' WHEN active_days=2 THEN '2'
            WHEN active_days=3 THEN '3' ELSE '4+' END AS visits,
       count(*) AS n, 100*sum(annual)/sum(sum(annual)) OVER () AS share,
       avg(annual) AS average
FROM buyers GROUP BY 1 ORDER BY 1;

-- Полные окна 0…89 дней для когорт января–сентября.
CREATE TEMP TABLE mature AS
SELECT * FROM buyers WHERE first_day < DATE '2023-10-01';

CREATE TEMP TABLE cohorts AS
SELECT month(first_day) AS m, count(*) AS n,
       100*count(*) FILTER(WHERE gap<=30)/count(*) AS r30,
       100*count(*) FILTER(WHERE gap<90)/count(*) AS r90,
       avg(value90) AS value90
FROM mature GROUP BY 1 ORDER BY 1;

CREATE TEMP TABLE promo AS
SELECT CASE WHEN discount<25 THEN '0–25%' WHEN discount<50 THEN '25–50%'
            WHEN discount<75 THEN '50–75%' ELSE '75–100%' END AS bucket,
       count(*) AS n, 100*count(*) FILTER(WHERE gap<=30)/count(*) AS r30,
       avg(initial) AS initial, avg(value90-initial) AS later
FROM mature GROUP BY 1 ORDER BY 1;

CREATE TEMP TABLE retention AS
SELECT count(*) AS n, count(*) FILTER(WHERE gap<=30) AS returned30,
       count(*) FILTER(WHERE gap<90) AS returned90,
       count(*) FILTER(WHERE gap IS NULL OR gap>7) AS eligible,
       count(*) FILTER(WHERE gap BETWEEN 8 AND 30) AS late,
       avg(value90) AS average, median(value90) AS med,
       avg(initial) AS first_paid, avg(value90-initial) AS later
FROM mature;
