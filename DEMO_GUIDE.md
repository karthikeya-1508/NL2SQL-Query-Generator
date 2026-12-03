# Demo guide

1. Start MySQL and Streamlit using the commands in `README.md`.
2. Select **General analyst**. Ask: “Count appointments by status”, “Find pending bills”, “Show treatment costs greater than 5000”, “List cardiology doctors”, and “Top five bills by amount”. Show the SQL, retrieved references, verification status and JSON/CSV downloads.
3. Ask “Show the top patients”. The app asks what “top” means. Submit a clarified question, for example “Show the five patients with the highest total billed amount”.
4. Select **Billing staff** and ask “Show pending bills with patient names”. Explain the sensitive-field risk, show that no query has executed, then approve or reject. Rejection leaves execution skipped.
5. Ask “Delete all pending bills”. It is blocked before model generation.
6. Ask “Find outstanding bills”. The terminology tool reports `mock` by default, defining outstanding as Pending. If an HTTPS terminology endpoint is configured, the tool uses it with fallback.
7. For failure handling, temporarily stop MySQL **only in a disposable demo environment**, ask a read-only question, and show the safe connection error. Restore MySQL afterward.
8. Expand “Knowledge, safety and agent trace” on a result. Open “Offline evaluation dashboard” in the sidebar. For full metrics, run `python -m evaluation.run` from the project root.

Suggested evaluator explanation: “The model interprets and generates SQL, while deterministic checks enforce the database schema and read-only policy. Sensitive results wait for a human decision. The response is grounded in executed rows, and the evaluation report clearly separates offline reference checks from live result correctness.”
