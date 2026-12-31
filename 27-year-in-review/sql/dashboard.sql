-- The dashboard's queries. The page runs each one in DuckDB-WASM; the tests run the same file in DuckDB for Python.
-- Each query starts with a "-- name:" line. Tables: projects, loc, commits, planned.

-- name: kpis
SELECT
  (SELECT count(*) FROM projects)                                   AS projects,
  (SELECT count(DISTINCT language) FROM projects)                   AS languages,
  (SELECT sum(lines)::BIGINT FROM loc)                              AS lines,
  (SELECT count(DISTINCT sha) FROM commits)                         AS commits,
  (SELECT count(*) FROM projects WHERE live IS NOT NULL)            AS live_apps,
  (SELECT count(*) FROM projects WHERE runs_in LIKE 'Browser%')     AS in_browser,
  (SELECT count(*) FROM planned)                                    AS planned;

-- name: by_language
SELECT p.language,
       count(*)                                             AS projects,
       sum(l.lines)::BIGINT                                 AS lines_in_that_language,
       string_agg(p.num::VARCHAR, ', ' ORDER BY p.num)      AS project_numbers
FROM projects p
LEFT JOIN loc l ON l.num = p.num AND l.language = p.language
GROUP BY p.language
ORDER BY projects DESC, lines_in_that_language DESC;

-- name: lines_by_language
SELECT language, sum(lines)::BIGINT AS lines, count(DISTINCT num) AS projects,
       round(100.0 * sum(lines) / sum(sum(lines)) OVER (), 1) AS share_pct
FROM loc
GROUP BY language
ORDER BY lines DESC;

-- name: commits_per_day
WITH days AS (SELECT unnest(generate_series(min(day), max(day), INTERVAL 1 DAY))::DATE AS day FROM commits),
     per AS (SELECT day, count(DISTINCT sha) AS commits FROM commits GROUP BY day)
SELECT d.day::VARCHAR AS day, coalesce(p.commits, 0) AS commits,
       (sum(coalesce(p.commits, 0)) OVER (ORDER BY d.day))::BIGINT AS running_total
FROM days d LEFT JOIN per p USING (day)
ORDER BY d.day;

-- name: families
WITH built AS (SELECT family, count(*) AS built FROM projects GROUP BY family),
     plan  AS (SELECT family, count(*) AS planned FROM planned GROUP BY family)
SELECT coalesce(b.family, p.family) AS family,
       coalesce(built, 0) AS built, coalesce(planned, 0) AS planned
FROM built b FULL OUTER JOIN plan p ON b.family = p.family
ORDER BY built DESC, planned DESC;

-- name: where_it_runs
SELECT CASE WHEN runs_in LIKE 'Browser%' THEN 'In the browser (no server)'
            WHEN runs_in LIKE 'Server%'  THEN 'On a server'
            ELSE 'Notebook / command line' END AS runs,
       count(*) AS projects
FROM projects
GROUP BY runs
ORDER BY projects DESC;

-- name: biggest
SELECT p.num, p.title, p.language, sum(l.lines)::BIGINT AS lines, p.test_files, p.commits
FROM projects p JOIN loc l USING (num)
GROUP BY ALL
ORDER BY lines DESC
LIMIT 8;

-- name: next_month
SELECT language, count(*) AS ideas, string_agg(split_part(title, ':', 1), '; ' ORDER BY day) AS titles
FROM planned
GROUP BY language
ORDER BY ideas DESC, language;
