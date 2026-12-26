-- How big is the gap inside one day? Compare the 8 cheapest blocks (2 hours)
-- with the 8 dearest blocks, because we plan to study a 2-hour battery.
-- ROW_NUMBER ranks the 96 blocks of each day from cheapest to dearest.
-- This looks at prices after the event, so it is NOT a trading result.
WITH ranked AS (
    SELECT date, price_rs_kwh,
           ROW_NUMBER() OVER (PARTITION BY date ORDER BY price_rs_kwh) AS cheap_rank
    FROM prices
),
daily AS (
    SELECT date,
           AVG(CASE WHEN cheap_rank <= 8  THEN price_rs_kwh END) AS cheapest,
           AVG(CASE WHEN cheap_rank >= 89 THEN price_rs_kwh END) AS dearest
    FROM ranked
    GROUP BY date
)
SELECT strftime('%Y', date)                 AS year,
       COUNT(*)                             AS days,
       ROUND(AVG(cheapest), 2)              AS cheapest_2h,
       ROUND(AVG(dearest), 2)               AS dearest_2h,
       ROUND(AVG(dearest - cheapest), 2)    AS avg_gap,
       SUM(dearest - cheapest < 3)          AS days_gap_under_3,
       SUM(dearest - cheapest >= 6)         AS days_gap_6_or_more
FROM daily
GROUP BY year
ORDER BY year;
