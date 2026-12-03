# SQL Generation Playbook

Use this playbook when generating MySQL queries for the hospital NL2SQL system.
The playbook contains concrete SQL patterns, join recipes, filtering rules, and
common query templates. Follow it before inventing a new query shape.

## Core Generation Checklist

Before returning SQL, check these points:

1. The query answers the rewritten question.
2. The query is read-only.
3. The query uses MySQL syntax.
4. The query uses only known tables.
5. The query uses only known columns.
6. The query uses valid join paths only.
7. The query uses explicit selected columns instead of `SELECT *`.
8. Broad list queries include `LIMIT 100` unless the user requested another limit.
9. Aggregate queries include correct `GROUP BY` columns.
10. The SQL is exactly one statement.

## Canonical Table Aliases

Always use these aliases:

```text
patients -> p
doctors -> d
appointments -> a
treatments -> t
billing -> b
```

Never use conflicting aliases.

## SELECT Clause Patterns

### Patient Name

```sql
CONCAT(p.first_name, ' ', p.last_name) AS patient_name
```

### Doctor Name

```sql
CONCAT(d.first_name, ' ', d.last_name) AS doctor_name
```

### Appointment Details

```sql
a.appointment_id,
a.appointment_date,
a.appointment_time,
a.reason_for_visit,
a.status
```

### Treatment Details

```sql
t.treatment_id,
t.treatment_type,
t.description,
t.cost,
t.treatment_date
```

### Billing Details

```sql
b.bill_id,
b.bill_date,
b.amount,
b.payment_method,
b.payment_status
```

## Join Recipes

Use these join recipes exactly unless the selected table order requires the
same relationship in reverse.

### Patient To Appointments

```sql
FROM appointments a
JOIN patients p ON a.patient_id = p.patient_id
```

Use for questions like:

```text
Show patient appointments.
List patient names with appointment dates.
```

### Doctor To Appointments

```sql
FROM appointments a
JOIN doctors d ON a.doctor_id = d.doctor_id
```

Use for questions like:

```text
Show appointments handled by each doctor.
List completed appointments with doctor names.
```

### Patient, Doctor, And Appointments

```sql
FROM appointments a
JOIN patients p ON a.patient_id = p.patient_id
JOIN doctors d ON a.doctor_id = d.doctor_id
```

Use for questions like:

```text
Show completed appointments with patient and doctor names.
Which doctor attended each patient?
```

### Appointment To Treatment

```sql
FROM treatments t
JOIN appointments a ON t.appointment_id = a.appointment_id
```

Use for questions like:

```text
Show treatments for appointments.
List treatments done on a given date.
```

### Patient To Treatment

```sql
FROM treatments t
JOIN appointments a ON t.appointment_id = a.appointment_id
JOIN patients p ON a.patient_id = p.patient_id
```

Do not join `patients` directly to `treatments`.

### Doctor To Treatment

```sql
FROM treatments t
JOIN appointments a ON t.appointment_id = a.appointment_id
JOIN doctors d ON a.doctor_id = d.doctor_id
```

Do not join `doctors` directly to `treatments`.

### Patient To Billing

```sql
FROM billing b
JOIN patients p ON b.patient_id = p.patient_id
```

Use for questions like:

```text
Show bills with patient names.
Find pending payments for patients.
```

### Treatment To Billing

```sql
FROM billing b
JOIN treatments t ON b.treatment_id = t.treatment_id
```

Use for questions like:

```text
Show treatment type with bill amount.
List payments for each treatment.
```

### Full Patient Treatment Billing Path

```sql
FROM billing b
JOIN patients p ON b.patient_id = p.patient_id
JOIN treatments t ON b.treatment_id = t.treatment_id
```

Use this when the question asks for patient names, billing details, and
treatment details.

### Full Hospital Visit Path

```sql
FROM appointments a
JOIN patients p ON a.patient_id = p.patient_id
JOIN doctors d ON a.doctor_id = d.doctor_id
JOIN treatments t ON a.appointment_id = t.appointment_id
JOIN billing b ON t.treatment_id = b.treatment_id
```

Use only when the question truly needs patient, doctor, appointment, treatment,
and billing information together.

## Filter Patterns

### Appointment Status

```sql
WHERE a.status = 'Scheduled'
WHERE a.status = 'Completed'
WHERE a.status = 'Cancelled'
```

### Payment Status

```sql
WHERE b.payment_status = 'Paid'
WHERE b.payment_status = 'Pending'
WHERE b.payment_status = 'Failed'
```

For "unpaid bills", use:

```sql
WHERE b.payment_status IN ('Pending', 'Failed')
```

### Gender

```sql
WHERE p.gender = 'M'
WHERE p.gender = 'F'
```

### Specialization

Use exact match only when the user gives an exact stored value. Otherwise use
`LIKE`.

```sql
WHERE d.specialization LIKE '%Cardiology%'
```

### Branch

```sql
WHERE d.hospital_branch LIKE '%branch name%'
```

### Treatment Type

```sql
WHERE t.treatment_type LIKE '%MRI%'
WHERE t.treatment_type LIKE '%X-ray%'
```

### Cost Or Amount Comparison

Treatment cost:

```sql
WHERE t.cost > 5000
WHERE t.cost BETWEEN 1000 AND 5000
```

Billing amount:

```sql
WHERE b.amount > 5000
WHERE b.amount BETWEEN 1000 AND 5000
```

## Date Patterns

### Exact Date

```sql
WHERE a.appointment_date = '2026-07-01'
WHERE t.treatment_date = '2026-07-01'
WHERE b.bill_date = '2026-07-01'
```

### Year

```sql
WHERE YEAR(a.appointment_date) = 2026
WHERE YEAR(t.treatment_date) = 2026
WHERE YEAR(b.bill_date) = 2026
```

### Month

```sql
WHERE YEAR(a.appointment_date) = 2026
  AND MONTH(a.appointment_date) = 7
```

### Date Range

```sql
WHERE a.appointment_date BETWEEN '2026-01-01' AND '2026-12-31'
```

## Aggregation Patterns

### Count Rows

```sql
SELECT COUNT(*) AS total_count
FROM patients p;
```

### Count By Group

```sql
SELECT d.specialization, COUNT(*) AS doctor_count
FROM doctors d
GROUP BY d.specialization;
```

### Count Appointments By Doctor

```sql
SELECT
    CONCAT(d.first_name, ' ', d.last_name) AS doctor_name,
    COUNT(*) AS appointment_count
FROM appointments a
JOIN doctors d ON a.doctor_id = d.doctor_id
GROUP BY d.doctor_id, d.first_name, d.last_name;
```

### Total Billing By Patient

```sql
SELECT
    CONCAT(p.first_name, ' ', p.last_name) AS patient_name,
    SUM(b.amount) AS total_billed_amount
FROM billing b
JOIN patients p ON b.patient_id = p.patient_id
GROUP BY p.patient_id, p.first_name, p.last_name;
```

### Average Treatment Cost By Treatment Type

```sql
SELECT
    t.treatment_type,
    AVG(t.cost) AS average_treatment_cost
FROM treatments t
GROUP BY t.treatment_type;
```

## Sorting Patterns

### Highest Or Largest

```sql
ORDER BY b.amount DESC
ORDER BY t.cost DESC
```

### Lowest Or Smallest

```sql
ORDER BY b.amount ASC
ORDER BY t.cost ASC
```

### Latest Or Most Recent

```sql
ORDER BY a.appointment_date DESC
ORDER BY t.treatment_date DESC
ORDER BY b.bill_date DESC
```

### Earliest Or Oldest

```sql
ORDER BY a.appointment_date ASC
ORDER BY t.treatment_date ASC
ORDER BY b.bill_date ASC
```

### Top N

Use `ORDER BY` plus `LIMIT`.

```sql
ORDER BY b.amount DESC
LIMIT 5
```

## Common Query Templates

### Show All Patients

```sql
SELECT
    p.patient_id,
    CONCAT(p.first_name, ' ', p.last_name) AS patient_name,
    p.gender,
    p.date_of_birth,
    p.contact_number,
    p.email
FROM patients p
LIMIT 100;
```

### Pending Bills With Patient Names

```sql
SELECT
    CONCAT(p.first_name, ' ', p.last_name) AS patient_name,
    b.bill_id,
    b.amount,
    b.payment_method,
    b.payment_status,
    b.bill_date
FROM billing b
JOIN patients p ON b.patient_id = p.patient_id
WHERE b.payment_status = 'Pending'
LIMIT 100;
```

### Unpaid Bills With Patient Names

```sql
SELECT
    CONCAT(p.first_name, ' ', p.last_name) AS patient_name,
    b.bill_id,
    b.amount,
    b.payment_status,
    b.bill_date
FROM billing b
JOIN patients p ON b.patient_id = p.patient_id
WHERE b.payment_status IN ('Pending', 'Failed')
LIMIT 100;
```

### Completed Appointments With Patient And Doctor Names

```sql
SELECT
    a.appointment_id,
    CONCAT(p.first_name, ' ', p.last_name) AS patient_name,
    CONCAT(d.first_name, ' ', d.last_name) AS doctor_name,
    a.appointment_date,
    a.appointment_time,
    a.reason_for_visit,
    a.status
FROM appointments a
JOIN patients p ON a.patient_id = p.patient_id
JOIN doctors d ON a.doctor_id = d.doctor_id
WHERE a.status = 'Completed'
LIMIT 100;
```

### Doctors By Specialization

```sql
SELECT
    d.doctor_id,
    CONCAT(d.first_name, ' ', d.last_name) AS doctor_name,
    d.specialization,
    d.years_experience,
    d.hospital_branch,
    d.email
FROM doctors d
WHERE d.specialization LIKE '%Cardiology%'
LIMIT 100;
```

### Treatment Details With Patient Names

```sql
SELECT
    CONCAT(p.first_name, ' ', p.last_name) AS patient_name,
    t.treatment_id,
    t.treatment_type,
    t.description,
    t.cost,
    t.treatment_date
FROM treatments t
JOIN appointments a ON t.appointment_id = a.appointment_id
JOIN patients p ON a.patient_id = p.patient_id
LIMIT 100;
```

### Billing With Treatment Details

```sql
SELECT
    b.bill_id,
    b.amount,
    b.payment_method,
    b.payment_status,
    b.bill_date,
    t.treatment_type,
    t.cost AS treatment_cost
FROM billing b
JOIN treatments t ON b.treatment_id = t.treatment_id
LIMIT 100;
```

## Common Mistakes To Avoid

Do not use these nonexistent columns:

```text
patient_name
doctor_name
age
department
medicine
room_number
nurse_id
diagnosis
```

Use `CONCAT(first_name, ' ', last_name)` for names.
Do not join `patients` directly to `treatments`.
Do not join `doctors` directly to `billing`.
Do not use `payment_status = 'Unpaid'` because the schema describes Paid,
Pending, and Failed.
Do not use `appointment_status`; use `appointments.status`.
Do not use `treatment_amount`; use `treatments.cost`.
Do not use `billing.cost`; use `billing.amount`.

## Final SQL Output Rules

Return one SQL query in the JSON `sql` field.
Do not include Markdown fences.
Do not include explanatory comments inside the SQL.
End the SQL with a semicolon.

