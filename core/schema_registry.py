SCHEMA = {
    "patients": {
        "description": "Patient demographic and registration details.",
        "columns": {
            "patient_id": "Unique ID for each patient",
            "first_name": "Patient first name",
            "last_name": "Patient last name",
            "gender": "Gender, usually M or F",
            "date_of_birth": "Patient date of birth",
            "contact_number": "Patient phone number",
            "address": "Patient address",
            "registration_date": "Date of first registration at the hospital",
            "insurance_provider": "Insurance company name",
            "insurance_number": "Insurance policy number",
            "email": "Patient email address",
        },
    },
    "doctors": {
        "description": "Details about doctors working in the hospital.",
        "columns": {
            "doctor_id": "Unique ID for each doctor",
            "first_name": "Doctor first name",
            "last_name": "Doctor last name",
            "specialization": "Medical field of expertise",
            "phone_number": "Doctor contact number",
            "years_experience": "Total years of experience",
            "hospital_branch": "Branch of hospital where doctor is based",
            "email": "Doctor official email address",
        },
    },
    "appointments": {
        "description": "Scheduled and completed patient appointments.",
        "columns": {
            "appointment_id": "Unique appointment ID",
            "patient_id": "ID of the patient",
            "doctor_id": "ID of the attending doctor",
            "appointment_date": "Date of the appointment",
            "appointment_time": "Time of the appointment",
            "reason_for_visit": "Purpose of the visit",
            "status": "Appointment status",
        },
    },
    "treatments": {
        "description": "Treatment information given during appointments.",
        "columns": {
            "treatment_id": "Unique ID for each treatment",
            "appointment_id": "Associated appointment ID",
            "treatment_type": "Type of treatment",
            "description": "Treatment notes or procedure details",
            "cost": "Cost of treatment",
            "treatment_date": "Date when treatment was given",
        },
    },
    "billing": {
        "description": "Billing and payment details for treatments.",
        "columns": {
            "bill_id": "Unique billing ID",
            "patient_id": "ID of the billed patient",
            "treatment_id": "ID of the related treatment",
            "bill_date": "Date of billing",
            "amount": "Total amount billed",
            "payment_method": "Mode of payment",
            "payment_status": "Payment status",
        },
    },
}


RELATIONSHIPS = [
    ("patients", "patient_id", "appointments", "patient_id"),
    ("doctors", "doctor_id", "appointments", "doctor_id"),
    ("appointments", "appointment_id", "treatments", "appointment_id"),
    ("treatments", "treatment_id", "billing", "treatment_id"),
    ("patients", "patient_id", "billing", "patient_id"),
]


ALIASES = {
    "patients": "p",
    "doctors": "d",
    "appointments": "a",
    "treatments": "t",
    "billing": "b",
}


def get_table_names() -> list[str]:
    return list(SCHEMA.keys())


def get_columns(table_name: str) -> list[str]:
    return list(SCHEMA[table_name]["columns"].keys())


def table_exists(table_name: str) -> bool:
    return table_name in SCHEMA


def column_exists(table_name: str, column_name: str) -> bool:
    return table_exists(table_name) and column_name in SCHEMA[table_name]["columns"]


def is_valid_relationship(
    left_table: str,
    left_column: str,
    right_table: str,
    right_column: str,
) -> bool:
    relation = (left_table, left_column, right_table, right_column)
    reverse = (right_table, right_column, left_table, left_column)
    return relation in RELATIONSHIPS or reverse in RELATIONSHIPS

