SELECT coalesce(assignment_group, 'not recorded') AS assignment_group, count(*) AS incidents,
       round(median(hours), 1) AS median_hours, round(avg(made_sla::INT), 4) AS sla_met,
       round(avg(reassignments), 2) AS mean_reassignments
FROM incident GROUP BY 1 HAVING count(*) >= 200 ORDER BY 2 DESC;
