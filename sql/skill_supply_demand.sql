-- Skill supply vs job demand: verified candidates and active jobs per skill.
-- LEFT JOINs keep skills with zero matches; filters live in ON so they stay;
-- COUNT(DISTINCT) avoids row multiplication from the two child tables.
SELECT
    s.name AS skill_name,
    COUNT(DISTINCT cs.candidate_id) AS verified_candidates,
    COUNT(DISTINCT js.job_id)       AS active_jobs
FROM skills s
LEFT JOIN candidate_skills cs ON cs.skill_id = s.id AND cs.verified = 1
LEFT JOIN job_skills js       ON js.skill_id = s.id AND js.is_active = 1
GROUP BY s.id, s.name
ORDER BY active_jobs DESC, skill_name ASC;
