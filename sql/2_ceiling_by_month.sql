-- In which months does the price hit the ceiling most?
SELECT strftime('%Y-%m', date)              AS month,
       COUNT(DISTINCT date)                 AS days,
       ROUND(AVG(price_rs_kwh), 2)          AS avg_price,
       ROUND(100.0 * AVG(at_ceiling), 1)    AS pct_at_ceiling
FROM prices
GROUP BY month
ORDER BY month;
