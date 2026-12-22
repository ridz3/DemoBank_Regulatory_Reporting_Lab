-- SQLite learning queries: run against var/bank.db.
-- Group by source hash to prevent mixing revisions.
SELECT report_date, source_sha256,
       COUNT(*) AS account_count,
       SUM(CASE WHEN product IN ('SAVINGS','CURRENT','TERM_DEPOSIT')
                THEN balance_inr ELSE 0 END) AS deposits_inr,
       SUM(CASE WHEN product IN ('HOME_LOAN','PERSONAL_LOAN')
                THEN balance_inr ELSE 0 END) AS loans_inr,
       SUM(CASE WHEN product IN ('HOME_LOAN','PERSONAL_LOAN') AND days_past_due > 90
                THEN balance_inr ELSE 0 END) AS npa_proxy_inr
FROM accounts GROUP BY report_date, source_sha256 ORDER BY report_date;
SELECT report_id, report_date, status, acknowledgement FROM reports ORDER BY report_date;
SELECT report_id, action, actor, occurred_at FROM audit ORDER BY id;
