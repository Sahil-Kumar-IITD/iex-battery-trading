-- At the ceiling, how much of the power that buyers asked for did they get?
-- Note: some unfilled bids may have offered less than the ceiling price,
-- so this is a guide to shortage, not an exact measure of it.
SELECT strftime('%Y', date)                 AS year,
       CASE at_ceiling WHEN 1 THEN 'at ceiling' ELSE 'below ceiling' END AS price_was,
       COUNT(*)                             AS blocks,
       ROUND(100.0 * SUM(cleared_mw) / SUM(buy_bid_mw), 1) AS pct_of_bids_filled
FROM prices
WHERE volume_odd = 0
GROUP BY year, at_ceiling
ORDER BY year, at_ceiling;
