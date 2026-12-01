-- Скільки замовлень і яких комісій у відсотках виручки до і після 2024-07-01
SELECT CASE WHEN created_at < '2024-07-01' THEN 'before' ELSE 'after' END AS period,
       payment_method, count(*) AS orders
FROM core.orders GROUP BY 1, 2 ORDER BY 1, 2;

WITH rev AS (
  SELECT CASE WHEN order_date < '2024-07-01' THEN 'before' ELSE 'after' END AS period,
         sum(revenue) AS revenue
  FROM analytics.v_item_facts GROUP BY 1
), f AS (
  SELECT CASE WHEN created_at < '2024-07-01' THEN 'before' ELSE 'after' END AS period,
         fee_type, sum(amount) AS amount
  FROM core.fees WHERE order_id IS NOT NULL GROUP BY 1, 2
)
SELECT f.fee_type,
       round(100 * max(CASE WHEN f.period = 'before' THEN f.amount / r.revenue END), 1) AS before_pct,
       round(100 * max(CASE WHEN f.period = 'after'  THEN f.amount / r.revenue END), 1) AS after_pct
FROM f JOIN rev r USING (period)
GROUP BY f.fee_type ORDER BY after_pct DESC NULLS LAST;