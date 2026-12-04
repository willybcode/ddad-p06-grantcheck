-- Q1
SELECT
    c.ClaimID,
    p.ParticipantAlias,
    cat.CategoryName,
    c.ExpenseDate,
    c.SubmittedDate,
    c.DaysToSubmit
FROM claims AS c
JOIN participants AS p ON p.ParticipantID = c.ParticipantID
JOIN categories AS cat ON cat.CategoryCode = c.CategoryCode
WHERE c.DaysToSubmit > 30
ORDER BY c.DaysToSubmit DESC, c.ClaimID;

-- Q2
SELECT
    cat.CategoryName,
    COUNT(*) AS ClaimCount,
    SUM(c.AmountHUF) AS TotalHUF,
    MAX(c.AmountHUF) AS MaxClaimHUF
FROM claims AS c
JOIN categories AS cat ON cat.CategoryCode = c.CategoryCode
GROUP BY cat.CategoryCode, cat.CategoryName
ORDER BY TotalHUF DESC;

-- Q3
SELECT
    p.ParticipantAlias,
    p.Role,
    COUNT(c.ClaimID) AS ClaimCount,
    SUM(c.AmountHUF) AS TotalHUF,
    p.MobilityBudgetHUF
FROM participants AS p
JOIN claims AS c ON c.ParticipantID = p.ParticipantID
GROUP BY p.ParticipantID, p.ParticipantAlias, p.Role, p.MobilityBudgetHUF
HAVING SUM(c.AmountHUF) > p.MobilityBudgetHUF
ORDER BY p.ParticipantAlias;

-- Q4
SELECT
    p.Department,
    COUNT(DISTINCT c.ClaimID) AS ClaimCount,
    COUNT(DISTINCT ca.CaseID) AS CaseCount,
    COUNT(DISTINCT CASE WHEN ca.Severity = 'High' THEN ca.CaseID END) AS HighCaseCount
FROM claims AS c
JOIN participants AS p ON p.ParticipantID = c.ParticipantID
LEFT JOIN cases AS ca ON ca.CaseID = c.ClaimID
GROUP BY p.Department
ORDER BY p.Department;

-- Q5
WITH stats AS (
    SELECT
        p.ParticipantAlias,
        COUNT(c.ClaimID) AS ClaimCount,
        AVG(c.DaysToSubmit * 1.0) AS AvgDaysRaw
    FROM participants AS p
    JOIN claims AS c ON c.ParticipantID = p.ParticipantID
    GROUP BY p.ParticipantID, p.ParticipantAlias
)
SELECT
    ParticipantAlias,
    ClaimCount,
    ROUND(AvgDaysRaw, 1) AS AvgDaysToSubmit,
    RANK() OVER (ORDER BY AvgDaysRaw DESC) AS SlowRank
FROM stats
ORDER BY SlowRank, ParticipantAlias;

-- PRECISION
SELECT
    f.RuleID,
    f.ReasonCode,
    COUNT(*) AS Flags,
    SUM(
        CASE WHEN r.ReviewDecision IN ('Confirmed', 'FalsePositive')
                  AND rc.ReasonCode IS NOT NULL THEN 1 ELSE 0 END
    ) AS Confirmed,
    SUM(
        CASE WHEN r.ReviewDecision IN ('Confirmed', 'FalsePositive')
                  AND rc.ReasonCode IS NULL THEN 1 ELSE 0 END
    ) AS NotConfirmed,
    SUM(
        CASE WHEN r.ReviewDecision IS NULL OR r.ReviewDecision = 'NeedsMoreInfo'
             THEN 1 ELSE 0 END
    ) AS Excluded,
    CASE
        WHEN SUM(CASE WHEN r.ReviewDecision IN ('Confirmed', 'FalsePositive')
                      THEN 1 ELSE 0 END) = 0
        THEN NULL
        ELSE ROUND(
            1.0 * SUM(
                CASE WHEN r.ReviewDecision IN ('Confirmed', 'FalsePositive')
                          AND rc.ReasonCode IS NOT NULL THEN 1 ELSE 0 END
            ) / SUM(
                CASE WHEN r.ReviewDecision IN ('Confirmed', 'FalsePositive')
                          THEN 1 ELSE 0 END
            ),
            2
        )
    END AS Precision
FROM flags AS f
LEFT JOIN reviews AS r ON r.CaseID = f.ClaimID
LEFT JOIN review_codes AS rc
    ON rc.CaseID = f.ClaimID AND rc.ReasonCode = f.ReasonCode
GROUP BY f.RuleID, f.ReasonCode
ORDER BY f.RuleID;
