-- When is power cheap, and when is it expensive?
-- GROUP BY puts all blocks of the same hour together, then AVG averages them.
SELECT hour,
       ROUND(AVG(price_rs_kwh), 2)          AS avg_price,
       ROUND(AVG(CASE WHEN date >= '2026-01-01' THEN price_rs_kwh END), 2) AS avg_price_2026,
       ROUND(100.0 * AVG(at_ceiling), 1)    AS pct_at_ceiling,
       ROUND(100.0 * AVG(CASE WHEN date >= '2026-01-01' THEN at_ceiling END), 1)
                                            AS pct_at_ceiling_2026
FROM prices
GROUP BY hour
ORDER BY hour;
