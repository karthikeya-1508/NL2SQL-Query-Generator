import re

from core.schema_registry import (
    ALIASES,
    column_exists,
    is_valid_relationship,
    table_exists,
)


FORBIDDEN_COMMANDS = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "TRUNCATE",
    "CREATE",
    "REPLACE",
    "MERGE",
    "GRANT",
    "REVOKE",
    "CALL",
    "EXECUTE",
}


READ_ONLY_COMMANDS = {"SELECT", "WITH", "SHOW", "DESCRIBE", "EXPLAIN"}


def strip_sql_comments(sql: str) -> str:
    sql = re.sub(r"--.*?$", "", sql, flags=re.MULTILINE)
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)
    return sql.strip()


def statement_count(sql: str) -> int:
    statements = [part.strip() for part in sql.split(";") if part.strip()]
    return len(statements)


def first_sql_word(sql: str) -> str:
    match = re.match(r"^\s*([a-zA-Z]+)", sql)
    return match.group(1).upper() if match else ""


def is_read_only_sql(sql: str) -> bool:
    cleaned = strip_sql_comments(sql)
    if statement_count(cleaned) > 1:
        return False
    first_word = first_sql_word(cleaned)
    if first_word not in READ_ONLY_COMMANDS:
        return False
    tokens = set(re.findall(r"\b[A-Z_]+\b", cleaned.upper()))
    return not bool(tokens & FORBIDDEN_COMMANDS)


def extract_table_aliases(sql: str) -> dict[str, str]:
    aliases: dict[str, str] = {}
    pattern = re.compile(
        r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*(?:AS\s+)?([a-zA-Z_][a-zA-Z0-9_]*)?",
        flags=re.IGNORECASE,
    )
    for table, alias in pattern.findall(sql):
        if alias and alias.upper() not in {"ON", "WHERE", "GROUP", "ORDER", "LIMIT"}:
            aliases[alias] = table
        aliases[table] = table
    return aliases


def validate_referenced_tables(sql: str) -> list[str]:
    errors = []
    for table in re.findall(r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)", sql, flags=re.IGNORECASE):
        if not table_exists(table):
            errors.append(f"Table '{table}' does not exist.")
    return errors


def validate_referenced_columns(sql: str) -> list[str]:
    errors = []
    aliases = extract_table_aliases(sql)
    for alias, column in re.findall(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\.([a-zA-Z_][a-zA-Z0-9_]*)\b", sql):
        table = aliases.get(alias)
        if not table:
            errors.append(f"Alias or table '{alias}' is not defined.")
            continue
        if not column_exists(table, column):
            errors.append(f"Column '{alias}.{column}' does not exist.")
    return errors


def validate_joins(sql: str) -> list[str]:
    errors = []
    aliases = extract_table_aliases(sql)
    join_pattern = re.compile(
        r"\bON\s+([a-zA-Z_][a-zA-Z0-9_]*)\.([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*"
        r"([a-zA-Z_][a-zA-Z0-9_]*)\.([a-zA-Z_][a-zA-Z0-9_]*)",
        flags=re.IGNORECASE,
    )
    for left_alias, left_col, right_alias, right_col in join_pattern.findall(sql):
        left_table = aliases.get(left_alias)
        right_table = aliases.get(right_alias)
        if not left_table or not right_table:
            continue
        if not is_valid_relationship(left_table, left_col, right_table, right_col):
            errors.append(
                f"Invalid join: {left_alias}.{left_col} = {right_alias}.{right_col}."
            )
    return errors


def validate_sql(sql: str | None) -> dict:
    if not sql:
        return {
            "validation_status": "failed",
            "is_safe": False,
            "is_schema_valid": False,
            "matches_question": False,
            "errors": ["No SQL was generated."],
            "warnings": [],
            "final_sql": None,
        }

    cleaned = strip_sql_comments(sql)
    errors = []
    warnings = []

    if statement_count(cleaned) != 1:
        errors.append("SQL must contain exactly one statement.")

    if not is_read_only_sql(cleaned):
        errors.append("SQL must be read-only and must not contain forbidden commands.")

    errors.extend(validate_referenced_tables(cleaned))
    errors.extend(validate_referenced_columns(cleaned))
    errors.extend(validate_joins(cleaned))

    if first_sql_word(cleaned) == "SELECT" and " LIMIT " not in cleaned.upper() and "COUNT(" not in cleaned.upper():
        warnings.append("Broad SELECT query has no LIMIT.")

    if errors:
        return {
            "validation_status": "failed",
            "is_safe": False,
            "is_schema_valid": False,
            "matches_question": False,
            "errors": errors,
            "warnings": warnings,
            "final_sql": None,
        }

    if not cleaned.endswith(";"):
        cleaned = f"{cleaned};"

    return {
        "validation_status": "passed",
        "is_safe": True,
        "is_schema_valid": True,
        "matches_question": True,
        "errors": [],
        "warnings": warnings,
        "final_sql": cleaned,
    }

