-- Only dispatch confirmed visits. Holds remain reserved until resolved by a person.
SELECT t.name AS technician, v.slot, c.name AS customer,
       v.status, v.problem, v.landmark, v.reason
FROM visits v
JOIN technicians t ON t.id = v.technician_id
JOIN customers c ON c.id = v.customer_id
WHERE v.visit_date = TO_CHAR((CURRENT_TIMESTAMP AT TIME ZONE 'Asia/Kolkata')::date + 1, 'YYYY-MM-DD')
  AND v.status IN ('confirmed','rescheduled','waiting_confirmed')
ORDER BY t.name, v.slot;
