-- One row per incident: the last event carries the final state and counters.
CREATE TABLE incident AS
WITH ranked AS (
  SELECT *,
         row_number() OVER (PARTITION BY number
                            ORDER BY CAST(sys_mod_count AS INT) DESC,
                                     strptime(sys_updated_at, '%d/%m/%Y %H:%M') DESC) AS rn
  FROM log
)
SELECT number,
       strptime(opened_at,   '%d/%m/%Y %H:%M') AS opened,
       strptime(resolved_at, '%d/%m/%Y %H:%M') AS resolved,
       date_diff('minute', strptime(opened_at, '%d/%m/%Y %H:%M'),
                           strptime(resolved_at, '%d/%m/%Y %H:%M')) / 60.0 AS hours,
       lower(made_sla) = 'true'          AS made_sla,
       CAST(reassignment_count AS INT)   AS reassignments,
       CAST(reopen_count AS INT)         AS reopens,
       priority,
       assignment_group
FROM ranked
WHERE rn = 1
  AND strptime(opened_at, '%d/%m/%Y %H:%M') >= CAST($start AS TIMESTAMP)
  AND strptime(opened_at, '%d/%m/%Y %H:%M') <  CAST($end   AS TIMESTAMP);
