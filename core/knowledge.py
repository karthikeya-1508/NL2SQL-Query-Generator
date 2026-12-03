"""Small local keyword retrieval over approved hospital knowledge."""

from dataclasses import dataclass

from core.schema_registry import RELATIONSHIPS, SCHEMA


@dataclass(frozen=True)
class Document:
    id: str
    text: str
    tags: tuple[str, ...]


RULES = (
    Document("policy:privacy", "Patient contact details, address, insurance number and identifying names require role access and approval. Use read-only queries.", ("patient", "name", "contact", "insurance", "privacy")),
    Document("term:outstanding", "Outstanding bills mean billing.payment_status = 'Pending'. Unpaid bills mean Pending or Failed.", ("outstanding", "unpaid", "pending", "bill", "payment")),
    Document("metric:revenue", "Revenue is SUM(billing.amount) for paid billing records; billed amount is SUM(billing.amount) regardless of payment status.", ("revenue", "income", "amount", "billing")),
    Document("term:full_name", "A full patient or doctor name is CONCAT(first_name, ' ', last_name) from the matching table.", ("name", "patient", "doctor")),
    Document("term:recent", "Recent or latest requires a stated period or explicit sorting rule. Ask for clarification if the time period affects the answer.", ("recent", "latest", "admission")),
    Document("example:pending_bills", "SELECT b.bill_id, b.amount, b.payment_status FROM billing b WHERE b.payment_status = 'Pending' LIMIT 100", ("bill", "pending", "payment")),
)


def retrieve(question: str, tables: list[str], limit: int = 8) -> list[Document]:
    tokens = set(__import__("re").findall(r"[a-z]+", question.lower()))
    documents = list(RULES)
    for table, item in SCHEMA.items():
        columns = ", ".join(f"{name}: {description}" for name, description in item["columns"].items())
        documents.append(Document(f"schema:{table}", f"{table}: {item['description']} Columns: {columns}", (table, table.rstrip('s'))))
    for left, lc, right, rc in RELATIONSHIPS:
        documents.append(Document(f"join:{left}:{right}", f"Approved join: {left}.{lc} = {right}.{rc}", (left, right)))
    scored = []
    for doc in documents:
        score = len(tokens.intersection(doc.tags)) + (3 if doc.id.startswith("schema:") and doc.id.split(":")[1] in tables else 0)
        if doc.id.startswith("join:") and all(table in tables for table in doc.tags):
            score += 3
        if score:
            scored.append((score, doc))
    return [doc for _, doc in sorted(scored, key=lambda pair: (-pair[0], pair[1].id))[:limit]]
