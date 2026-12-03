"""Fail-closed MySQL AST and schema validation before any database execution."""

from sqlglot import exp, parse
from sqlglot.errors import ParseError

from core.config import get_settings
from core.models import ValidationReport
from core.schema_registry import RELATIONSHIPS, SCHEMA


def check_question_alignment(question: str, sql: str) -> list[str]:
    """Conservative checks for business terms with unambiguous SQL meaning."""
    lower = question.lower()
    normalized = sql.lower()
    errors = []
    if any(term in lower for term in ("pending", "outstanding")) and "'pending'" not in normalized:
        errors.append("Pending/outstanding request must filter payment status Pending")
    if "completed" in lower and "'completed'" not in normalized:
        errors.append("Completed request must filter status Completed")
    if any(term in lower for term in ("how many", "count ")) and "count(" not in normalized:
        errors.append("Count request must use COUNT")
    if "revenue" in lower and ("sum(" not in normalized or "'paid'" not in normalized):
        errors.append("Revenue must sum paid billing amounts")
    return errors


def validate_query(sql: str | None, schema: dict[str, set[str]] | None = None) -> ValidationReport:
    if not sql or not sql.strip():
        return ValidationReport(safety_messages=["No SQL was generated"])
    if "--" in sql or "/*" in sql or "#" in sql:
        return ValidationReport(safety_messages=["SQL comments are not permitted"])
    try:
        statements = parse(sql, read="mysql", error_level="RAISE")
    except (ParseError, ValueError) as exc:
        return ValidationReport(safety_messages=[f"SQL parse failed: {str(exc)[:150]}"])
    if len(statements) != 1 or statements[0] is None:
        return ValidationReport(safety_messages=["Exactly one SQL statement is required"])
    root = statements[0]
    if not isinstance(root, exp.Select) or any(isinstance(n, (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Command, exp.Union, exp.Subquery, exp.CTE, exp.Into)) for n in root.walk()):
        return ValidationReport(safety_messages=["Only a single read-only SELECT without subqueries is permitted"])
    blocked_functions = {"SLEEP", "BENCHMARK", "LOAD_FILE", "GET_LOCK", "RELEASE_LOCK"}
    if any(getattr(node, "name", "").upper() in blocked_functions for node in root.find_all(exp.Anonymous)):
        return ValidationReport(safety_messages=["Unsafe SQL function is not permitted"])
    if any(isinstance(n, exp.Star) for n in root.find_all(exp.Star)) and not all(isinstance(n.parent, exp.Count) for n in root.find_all(exp.Star)):
        return ValidationReport(safety_messages=["SELECT * is not permitted; request explicit columns"])
    approved = {table: set(item["columns"]) for table, item in SCHEMA.items()}
    schema = {table: approved[table] & set(columns) for table, columns in (schema or approved).items() if table in approved}
    aliases = {}
    invalid_tables = []
    for table in root.find_all(exp.Table):
        if table.name not in schema:
            invalid_tables.append(table.name)
        aliases[table.alias_or_name] = table.name
        aliases[table.name] = table.name
    if not aliases:
        return ValidationReport(safety_messages=["Query must select from an approved table"])
    invalid_columns, sensitive = [], set()
    projection_aliases = {item.alias for item in root.expressions if item.alias}
    for column in root.find_all(exp.Column):
        if column.table:
            table = aliases.get(column.table)
            if not table or column.name not in schema.get(table, set()):
                invalid_columns.append(column.sql())
            elif column.name in __import__("core.privacy", fromlist=["SENSITIVE"]).SENSITIVE.get(table, set()):
                # Classify only values projected or filtered; join keys by themselves do not disclose values.
                parent = column.parent
                aggregated = False
                while parent and not isinstance(parent, (exp.Select, exp.Where, exp.Join, exp.Group, exp.Order)):
                    aggregated = aggregated or isinstance(parent, exp.AggFunc)
                    parent = parent.parent
                if isinstance(parent, (exp.Select, exp.Where)) and not aggregated:
                    sensitive.add(f"{table}.{column.name}")
        elif column.name not in projection_aliases:
            matches = [table for table in set(aliases.values()) if column.name in schema.get(table, set())]
            if len(matches) != 1:
                invalid_columns.append(column.name)
            elif column.name in __import__("core.privacy", fromlist=["SENSITIVE"]).SENSITIVE.get(matches[0], set()):
                parent = column.parent
                aggregated = False
                while parent and not isinstance(parent, (exp.Select, exp.Where, exp.Join, exp.Group, exp.Order)):
                    aggregated = aggregated or isinstance(parent, exp.AggFunc)
                    parent = parent.parent
                if not aggregated and isinstance(parent, (exp.Select, exp.Where)):
                    sensitive.add(f"{matches[0]}.{column.name}")
    invalid_relationships = []
    for join in root.find_all(exp.Join):
        conditions = join.args.get("on")
        if not conditions:
            invalid_relationships.append("Join is missing an ON condition")
            continue
        approved_equalities = 0
        for equal in conditions.find_all(exp.EQ):
            left, right = equal.left, equal.right
            if not isinstance(left, exp.Column) or not isinstance(right, exp.Column):
                invalid_relationships.append("Join must compare known columns")
                continue
            relationship = (aliases.get(left.table), left.name, aliases.get(right.table), right.name)
            reverse = (relationship[2], relationship[3], relationship[0], relationship[1])
            if relationship not in RELATIONSHIPS and reverse not in RELATIONSHIPS:
                invalid_relationships.append(equal.sql())
            else:
                approved_equalities += 1
        if not approved_equalities:
            invalid_relationships.append("Join does not use an approved relationship")
    complexity = len(list(root.find_all(exp.Join))) * 2 + len(list(root.find_all(exp.Where))) + len(list(root.find_all(exp.Group))) + len(list(root.find_all(exp.Order)))
    messages = []
    if invalid_tables:
        messages.append("Unknown table(s)")
    if invalid_columns:
        messages.append("Unknown or ambiguous column(s)")
    if invalid_relationships:
        messages.append("Invalid join relationship(s)")
    if messages:
        return ValidationReport(invalid_tables=sorted(set(invalid_tables)), invalid_columns=sorted(set(invalid_columns)), invalid_relationships=invalid_relationships, safety_messages=messages, sensitive_fields=sorted(sensitive), complexity=complexity)
    if not root.args.get("limit") and (root.args.get("group") or not any(isinstance(n, exp.AggFunc) for n in root.find_all(exp.AggFunc))):
        root = root.limit(get_settings().row_limit)
        messages.append("Detailed query capped at configured row limit")
    elif root.args.get("limit"):
        try:
            existing = int(root.args["limit"].expression.name)
            if existing > get_settings().row_limit:
                root = root.limit(get_settings().row_limit)
                messages.append("Requested limit capped at configured row limit")
        except (ValueError, AttributeError):
            return ValidationReport(safety_messages=["LIMIT must be a fixed integer"])
    return ValidationReport(status="passed", safety_messages=messages, sensitive_fields=sorted(sensitive), complexity=complexity, sql=root.sql(dialect="mysql") + ";")
