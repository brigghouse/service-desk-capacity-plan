-- Incidents opened per hour. Hours with none are missing here and filled with 0 in Python.
SELECT date_trunc('hour', opened) AS hour, count(*) AS incidents
FROM incident GROUP BY 1 ORDER BY 1;
