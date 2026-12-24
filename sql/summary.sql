SELECT count(*) AS incidents, sum(made_sla::INT) AS sla_met_n,
       round(avg(made_sla::INT), 4) AS sla_met, round(median(hours), 1) AS median_hours,
       sum((hours IS NULL)::INT) AS no_resolution_time,
       round(avg((reassignments >= 1)::INT), 4) AS share_reassigned,
       round(avg((reopens >= 1)::INT), 4) AS share_reopened
FROM incident;
