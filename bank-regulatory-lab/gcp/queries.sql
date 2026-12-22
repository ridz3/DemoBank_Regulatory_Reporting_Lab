-- Substitute your actual project ID and dedicated dataset if different.
SELECT report_date, account_count, deposits_inr, loans_inr,
       gnpa_pct, credit_deposit_pct
FROM `YOUR_PROJECT.bank_lab.monthly_returns`
ORDER BY report_date;

SELECT report_date, branch_city, ROUND(loans_inr / 10000000, 2) AS loans_crore,
       gnpa_pct
FROM `YOUR_PROJECT.bank_lab.branch_returns`
ORDER BY report_date DESC, loans_inr DESC;

-- SQL validation/reconciliation against the raw account snapshot:
SELECT report_date,
       SUM(IF(product IN ('HOME_LOAN','PERSONAL_LOAN'),balance_inr,0)) AS loans_inr,
       SUM(IF(product IN ('HOME_LOAN','PERSONAL_LOAN') AND days_past_due>90,balance_inr,0)) AS proxy_npa_inr
FROM `YOUR_PROJECT.bank_lab.account_snapshots`
GROUP BY report_date ORDER BY report_date;
