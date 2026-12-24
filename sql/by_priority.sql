SELECT priority, count(*) AS incidents, round(median(hours), 1) AS median_hours,
       round(avg(made_sla::INT), 4) AS sla_met
FROM incident GROUP BY 1 ORDER BY 1;
