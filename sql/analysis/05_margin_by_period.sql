-- Маржа до накладних: до і після 2024-07-01 (від виручки за товари, без доставки)
SELECT CASE WHEN order_date < '2024-07-01' THEN 'before' ELSE 'after' END AS period,
       round(100 * sum(profit) FILTER (WHERE cost_known)
                 / sum(revenue) FILTER (WHERE cost_known), 1) AS margin_before_overhead_pct
FROM analytics.v_item_facts
GROUP BY 1 ORDER BY 1 DESC;

-- Ефективна ставка обробки платежу від суми замовлення (лише карткові замовлення)
SELECT round(100 * sum(fe.amount) / sum(o.total_amount), 1) AS processing_pct_of_order_total
FROM core.fees fe JOIN core.orders o USING (order_id)
WHERE fe.fee_type = 'processing' AND o.payment_method = 'cc';