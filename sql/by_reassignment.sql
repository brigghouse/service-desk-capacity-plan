SELECT CASE WHEN reassignments = 0 THEN '0'
            WHEN reassignments = 1 THEN '1'
            WHEN reassignments = 2 THEN '2'
            WHEN reassignments <= 4 THEN '3-4'
            ELSE '5+' END                AS reassignments,
       count(*)                          AS incidents,
       round(median(hours), 1)           AS median_hours,
       round(avg(made_sla::INT), 4)      AS sla_met
FROM incident GROUP BY 1 ORDER BY 1;
