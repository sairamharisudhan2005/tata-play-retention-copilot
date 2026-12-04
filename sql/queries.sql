-- Q1: Revenue by plan
SELECT p.plan_name, SUM(r.amount_inr) AS revenue, ROUND(AVG(r.amount_inr),2) AS average,
 COUNT(DISTINCT s.subscriber_id) AS subscribers
FROM recharges r INNER JOIN subscribers s USING(subscriber_id)
INNER JOIN plans p USING(plan_id) WHERE r.status='success'
GROUP BY p.plan_name ORDER BY revenue DESC;
-- Q2: No successful recharge
SELECT s.subscriber_id, s.tenure_months FROM subscribers s LEFT JOIN recharges r
 ON s.subscriber_id=r.subscriber_id AND r.status='success' WHERE r.recharge_id IS NULL;
-- Q3: Ranking within city
WITH totals AS (SELECT s.city, s.subscriber_id, SUM(r.amount_inr) AS total
 FROM subscribers s JOIN recharges r USING(subscriber_id) WHERE r.status='success'
 GROUP BY s.city,s.subscriber_id)
SELECT *, RANK() OVER(PARTITION BY city ORDER BY total DESC) AS rank,
 DENSE_RANK() OVER(PARTITION BY city ORDER BY total DESC) AS dense_rank,
 ROW_NUMBER() OVER(PARTITION BY city ORDER BY total DESC,subscriber_id) AS row_number
FROM totals ORDER BY city,row_number;
-- Q4: Running total
SELECT recharge_id,recharge_date,amount_inr,SUM(amount_inr) OVER(ORDER BY recharge_date,recharge_id) AS running_total
FROM recharges WHERE subscriber_id='TP00010' AND status='success' ORDER BY recharge_date,recharge_id;
