-- Run in a generated experiment database, not in the small demonstration fixture.
-- name: interviews_exists
SELECT a.application_id
FROM Application AS a
WHERE EXISTS (
    SELECT 1 FROM Interview AS i
    WHERE i.application_id = a.application_id
      AND i.scheduled_at >= '2026-11-10' AND i.scheduled_at < '2026-11-12'
)
ORDER BY a.application_id;

-- name: interviews_join
SELECT DISTINCT a.application_id
FROM Application AS a
JOIN Interview AS i ON i.application_id = a.application_id
WHERE i.scheduled_at >= '2026-11-10' AND i.scheduled_at < '2026-11-12'
ORDER BY a.application_id;

-- name: workload_correlated
SELECT s.student_id,
       (SELECT COUNT(*) FROM Application AS a WHERE a.student_id = s.student_id) AS n
FROM Student AS s
ORDER BY s.student_id;

-- name: workload_grouped
SELECT s.student_id, COALESCE(c.n, 0) AS n
FROM Student AS s
LEFT JOIN (
    SELECT student_id, COUNT(*) AS n FROM Application GROUP BY student_id
) AS c ON c.student_id = s.student_id
ORDER BY s.student_id;

-- name: date_priority
SELECT application_id, date_applied, priority
FROM Application
WHERE date_applied >= '2026-10-10' AND date_applied < '2026-10-20'
  AND priority <= 2
ORDER BY date_applied, application_id
LIMIT 20;
