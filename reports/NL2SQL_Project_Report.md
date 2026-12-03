# NATURAL LANGUAGE TO SQL FOR HOSPITAL DATA ANALYSIS

**Phase 2 Undergraduate Project Work Report**  
Submitted to Manipal Academy of Higher Education in partial fulfilment of the requirements for the award of the degree of Bachelor of Technology in **[Computer Science & Engineering / Computer Science & Engineering (Artificial Intelligence)]**.

**Submitted by:** [Student name]  
**Registration number:** [Registration number]  
**Internal guide:** [Guide name, designation]  
**Department:** Department of Computer Science & Engineering, Manipal Institute of Technology, Bengaluru  
**Academic year:** [Academic year]  
**Submission month and year:** [Month Year]

This draft follows the sections and general formatting specified in the supplied Phase 2 report template. Replace bracketed fields with verified institutional details before submission.

<!-- PAGE -->

# CERTIFICATE

This is to certify that the project entitled **“Natural Language to SQL for Hospital Data Analysis”** is a record of the work carried out by **[Student name]** (Registration No. **[Registration number]**) under the guidance of **[Internal guide name]**, Department of Computer Science & Engineering, Manipal Institute of Technology, Bengaluru. The work is submitted in partial fulfilment of the requirements for the Bachelor of Technology degree during **[Academic year]**.

The project report describes the system implemented in the NL2SQL repository and the evaluation evidence available at the time this draft was prepared. Institutional certification, signatures, dates and seal must be completed by the appropriate authorities.

**Internal guide:** [Name and designation]  
**Program coordinator:** [Name and designation]  
**Dean:** [Name and designation]  
**Place:** Bengaluru  
**Date:** [Date]

<!-- PAGE -->

# ACKNOWLEDGMENTS

I express my sincere gratitude to **[Director name]**, **[Head of Department name]**, and the faculty of the Department of Computer Science & Engineering, Manipal Institute of Technology, Bengaluru, for providing an academic environment in which this project could be developed. I thank **[Internal guide name]** for guidance on the project scope, design decisions, evaluation and presentation.

I also thank **[Laboratory in charge / technical staff, if applicable]** for assistance with the development environment and database setup, and **[collaborators or organization personnel, if applicable]** for feedback during implementation. Any external guidance or resources used should be acknowledged by name after confirmation.

The project uses open source Python libraries and publicly available research on text to SQL systems. These sources are cited in the references. The sample hospital database is used solely as a development and demonstration dataset; no real patient data is claimed in this report.

<!-- PAGE -->

# ABSTRACT

Hospitals store appointment, treatment and billing information in relational databases. Staff and analysts often need to answer operational questions, but writing SQL requires knowledge of tables, joins and database terminology. This project develops a natural language to SQL application that accepts a question in ordinary English and returns a database result through a controlled, read only workflow. The objective is to make the sample hospital database easier to explore while showing how model generated SQL can be checked before execution.

The system uses three language model agents to interpret the request, select relevant tables and generate MySQL. A local retrieval layer supplies schema descriptions, approved joins, terms and examples. Deterministic checks parse the generated SQL with SQLGlot, compare it with approved and live schema metadata, apply a configurable row cap, assess demo role permissions, and request approval for sensitive or complex queries. SQLAlchemy executes an approved SELECT statement; Streamlit displays the answer, generated SQL, trace and downloads.

The repository contains 32 curated evaluation cases. The saved offline report shows all measured reference checks passing; it does not measure generated SQL accuracy. A separate live reference report records successful execution of the eligible reference queries. One saved end to end agentic case matched its reference result, which is useful as a smoke test but too small to establish a general success rate. A live example of pending bills generated a query with LIMIT 100 and returned 69 matching rows in the development database.

The project demonstrates a modular approach to natural language database access in a sensitive domain. Its main value is the visible chain from question to validated result and the explicit separation of model suggestions from enforcement rules. The present role selector is a demonstration control rather than authentication, and its approval decision is shown in the same session. Future work includes independent reviewer approval, stronger identity controls, larger end to end evaluation and, in a later phase, service and container deployment.

**Keywords:** natural language to SQL, healthcare analytics, large language model, schema validation, human approval, Streamlit.

<!-- PAGE -->

# TABLE OF CONTENTS

| Section | Page |
| --- | ---: |
| Acknowledgments | iii |
| Abstract | iv |
| List of Tables and Figures | vi |
| Chapter 1: Introduction | 1 |
| Chapter 2: Background Theory and Literature Review | 6 |
| Chapter 3: Methodology | 11 |
| Chapter 4: Result Analysis | 23 |
| Chapter 5: Conclusion and Future Scope | 29 |
| References | 33 |
| Annexures | 34 |
| Project Details | 36 |
| CO and PO Mapping | 37 |
| Plagiarism Report | 38 |

Page numbers refer to the intentionally paginated draft. Review the table after final edits in Word, since inserted screenshots or changed text can shift pages.

<!-- PAGE -->

# LIST OF TABLES AND FIGURES

**List of Tables**

| Table | Title | Page |
| --- | --- | ---: |
| 1.1 | Project objectives and target specifications | 3 |
| 2.1 | Literature survey and project implications | 8 |
| 3.1 | Database entities and roles | 13 |
| 3.2 | Module responsibilities | 15 |
| 3.3 | Validation and approval decisions | 19 |
| 4.1 | Evaluation modes and reported results | 24 |
| 4.2 | Representative application scenarios | 25 |
| A.1 | Project environment and configuration | 34 |

**List of Figures**

| Figure | Title | Page |
| --- | --- | ---: |
| 3.1 | Shared workflow and decision points | 12 |
| 3.2 | Hospital database relationship map | 14 |
| 3.3 | Streamlit interaction and approval sequence | 21 |

The figures are text diagrams so that their wording and relationships remain editable in the report. Replace them with institution approved artwork if required by the guide.

<!-- PAGE:BODY -->

# CHAPTER 1: INTRODUCTION

## 1.1 Introduction to the Area of Work

Relational databases are widely used to organize operational information into tables linked by keys. In a hospital system, a single question may require facts from appointments, doctors, treatments and billing. A user may know the business question but not the column names or joins required to answer it. Natural language to SQL, often called text to SQL, translates that request into a database query.

The task is more difficult than keyword search because the generated query must preserve meaning. “Count appointments by status” requires aggregation and grouping; “show completed appointments with patient and doctor names” requires both a status filter and approved joins. A plausible looking SQL statement can still select the wrong columns, omit a filter or reveal a sensitive field. This report presents a system designed to expose and check those steps before database execution.

The current project uses a sample `hospital_management` MySQL database and a Streamlit interface. Its reusable Python workflow is separate from the interface. This chapter states the motivation, problem, objectives, expected result and report organization.

<!-- PAGE -->

## 1.2 Present Scenario and Motivation

Current language models can draft SQL from a question and schema description, making database exploration more accessible. Research benchmarks such as Spider [1] and Spider 2.0 [4] also show that schema understanding, multi table reasoning and evaluation remain significant challenges. In a healthcare setting, the cost of a mistaken query is not limited to an incorrect chart: unauthorized disclosure or an unintended database operation can affect privacy and trust.

The starting repository already had a terminal workflow that could interpret questions and generate useful SQL. A Streamlit frontend made it possible to show the original question, generated query, result rows and trace together. The subsequent upgrade added explicit checks around the model output: a live schema comparison, read only validation, demo role policy, approval routing and result verification. These additions make the behavior easier to inspect in a project demonstration.

The motivation is therefore practical and educational. A user can ask questions without writing SQL, while an evaluator can see how the system handles ambiguous wording, unavailable data, sensitive names and unsafe instructions. The project does not claim that a model alone guarantees correctness; its design assumes that independent checks are necessary.

<!-- PAGE -->

## 1.3 Problem Statement, Objectives and Targets

The problem is to answer natural language questions over the five table hospital database while preventing unsupported, unsafe or unauthorized SQL from executing. The system must also provide a response that can be inspected and tested. It should remain usable in a terminal and in Streamlit without duplicating the core logic.

| Objective | Target specification | Evidence in repository |
| --- | --- | --- |
| Natural language access | Interpret questions, filters, sorting and aggregation | `agents/rewrite_agent.py`, `core/workflow.py` |
| Schema grounding | Use known tables, columns and approved joins | `core/knowledge.py`, `core/schema_registry.py` |
| Query safety | Permit only one validated SELECT and cap detailed rows at 100 by default | `core/validation.py`, `core/config.py` |
| Sensitive data controls | Apply demo role policy and pause for approval where required | `core/privacy.py`, `core/workflow.py` |
| Useful answer | Return rows, SQL, status, trace and a grounded summary | `core/models.py`, `core/verification.py`, `streamlit_app.py` |
| Evaluation | Record distinct offline, live reference and agentic evidence | `evaluation/` |

**Table 1.1: Project objectives and target specifications.** These are implementation targets for the current sample application, not clinical performance targets.

<!-- PAGE -->

## 1.4 Scope, Assumptions and Expected Importance

The project covers read only questions answerable by the `patients`, `doctors`, `appointments`, `treatments` and `billing` tables. It supports listing, filtering, counting, grouping, ranking and selected joins. A question about a missing entity, such as nurse schedules, cannot be answered from this schema and should be reported as unsupported. Requests that could modify data are rejected before reaching the model.

The application assumes that the sample MySQL service, configured Gemini model and project virtual environment are available. It assumes that approved schema descriptions correspond to the live database metadata, which is checked at runtime. It also assumes a trusted local demonstration: the role selector is manually chosen, and approval is a same session control. These assumptions define the boundary of the current result.

The expected importance is an auditable path from question to answer. In addition to displaying rows, the interface can show the SQL, retrieved knowledge identifiers, validation outcome, risk reasons and execution status. Such visibility helps an evaluator distinguish a model error from a database connection failure or a policy block. The design also prepares the core workflow for a later service interface without implementing that phase now.

<!-- PAGE -->

## 1.5 Project Work Schedule and Report Organization

The available repository does not contain a dated project schedule, so the following sequence records implemented work rather than invented calendar milestones: (1) inspect the hospital schema and baseline terminal flow; (2) create a Streamlit interface; (3) separate the shared workflow from the interface; (4) add retrieval, validation, privacy, approval and verification; (5) add evaluation cases, tests and documentation; and (6) verify selected live questions and repair interface issues. The student should add actual dates and supervisor review points to the final submission.

Chapter 2 explains text to SQL concepts and related work. Chapter 3 describes the architecture, modules, database, controls and tools. Chapter 4 reports measured results, representative scenarios, limitations and impact. Chapter 5 summarizes the contribution and proposes future work. References identify research and software documentation used for context; annexures provide configuration and demonstration details. The project details and academic mapping sections follow the supplied template and require institutional completion.

<!-- PAGE -->

# CHAPTER 2: BACKGROUND THEORY AND LITERATURE REVIEW

## 2.1 Text to SQL and Relational Concepts

Text to SQL maps a question Q, database schema D and optional supporting context K to a SQL statement S. The statement is then executed on a database instance to produce a result R. Correctness has several layers: the query must parse, use existing schema elements, reflect the requested business meaning, follow access policy and return the expected rows. Passing one layer does not imply success at the others.

In relational databases, a table stores records and a key links related records across tables. An appointment refers to a patient and a doctor. A treatment refers to an appointment. A bill can refer to a treatment and a patient. Questions that span entities need joins with valid key pairs; otherwise a query may produce duplicates or unrelated combinations. Aggregates such as COUNT and SUM introduce further requirements for grouping and filtering.

The project uses MySQL as the execution engine and SQLGlot as a parser for generated SQL. SQLGlot produces an abstract syntax tree, allowing the program to inspect the statement type, columns, tables, joins, functions and LIMIT clause before any database action [5].

<!-- PAGE -->

## 2.2 Literature Review: Benchmarks and Schema Linking

Spider [1] established a widely used cross domain text to SQL benchmark with questions over unfamiliar database schemas. It highlighted the difficulty of generalizing to new schemas and multi table queries. RAT-SQL [2] addressed relation aware schema encoding and linking between question phrases and database columns. These works motivate the project’s explicit schema descriptions and join registry, even though this implementation uses a hosted language model rather than training RAT-SQL.

PICARD [3] constrains generation through incremental parsing. This project applies a different control point: it parses the completed model output and blocks or retries it before execution. The distinction matters because a syntactically valid query can still be semantically wrong. The local validator therefore checks known relationships and selected business terms as well as syntax.

Spider 2.0 [4] examines enterprise workflows with much larger and more complex environments. The local hospital database is substantially smaller, but the paper supports the decision to separate retrieval of schema context from query generation and to evaluate executed results where possible. The project’s evaluation avoids comparing its 32 curated cases to Spider benchmark scores, since the datasets and protocols differ.

<!-- PAGE -->

## 2.3 Literature Survey and Design Implications

| Source | Main contribution | Implication for this project |
| --- | --- | --- |
| Spider [1] | Cross domain text to SQL benchmark | Test multiple question types and joins, not one demo question |
| RAT-SQL [2] | Schema relations and linking | Provide table descriptions and approved relationship paths |
| PICARD [3] | Constrained SQL decoding | Validate model output before allowing execution |
| Spider 2.0 [4] | Complex enterprise workflows | Report evaluation limits and plan broader end to end tests |
| SQLGlot documentation [5] | SQL parser and syntax tree | Inspect SELECT structure and enforce a row cap |

**Table 2.1: Literature survey and project implications.** The project does not implement the models or benchmarks in the first four rows. It uses their findings to motivate its architecture.

The main gap addressed locally is operational control around a model generated query in a small healthcare demonstration. Existing text to SQL research often measures exact match or execution accuracy on public benchmarks. This project also needs to show what happens when the request is ambiguous, the role is insufficient or approval is pending. Those behaviors are represented explicitly in the shared response model.

<!-- PAGE -->

## 2.4 Retrieval, Agents and Deterministic Controls

The current retrieval layer stores a small set of local documents describing the approved schema, join relationships, business terms, privacy policy and an example query. A simple keyword score selects relevant documents. This is retrieval augmented context in a limited form: it does not use embeddings or a vector database. Its purpose is to supply grounded facts to the SQL generator without sending the entire repository on every question.

Three model driven agents perform interpretation, table selection and SQL generation. Their outputs are suggestions. The shared workflow then applies deterministic checks, including clarification rules, SQL parsing, schema inspection, role policy and execution safeguards. This arrangement keeps model flexibility where language interpretation is needed while placing strict database operations behind code that can be tested.

The distinction between agents and controls is important. The model may request a sensitive column; the privacy module decides whether the demo role can see it. The model may emit a LIMIT value; the validator caps it at the configured maximum. The model may describe a result; the verification module checks numerical claims against returned rows. These rules are implemented in Python modules independently of Streamlit.

<!-- PAGE -->

## 2.5 Evaluation Concepts and Chapter Conclusion

Several metrics are commonly confused in text to SQL reports. Syntax validity asks whether SQL parses. Schema validity asks whether referenced objects exist and joins are approved. Execution success asks whether a query runs. Result correctness asks whether its output matches a trusted reference. Task success asks whether the system handles the whole user request, including clarifications and policy decisions. The last two require more evidence than a parser check.

The project has three evaluation modes. The offline mode checks curated reference SQL and deterministic components without Gemini or MySQL. The live reference mode executes eligible reference SELECT queries against MySQL. The optional agentic mode calls the model workflow and compares generated results to reference outputs. The saved agentic report contains only one case, so it is reported as a smoke test rather than a performance estimate.

The literature and theory lead to a central design requirement: generated SQL must be treated as an untrusted proposal until schema, safety and permission checks pass. The next chapter describes how that requirement was implemented in the sample hospital application.

<!-- PAGE -->

# CHAPTER 3: METHODOLOGY

## 3.1 Overall Method

The system receives a natural language question and a selected demo role. It first rejects clearly unsafe administrative requests and checks whether the question is empty or too long. A model agent rewrites the question into structured intent, outputs, filters, sorting and ambiguity fields. If clarification is required, the workflow returns a question to the user and stops. Otherwise, table selection identifies required entities, and local retrieval supplies only relevant schema and terminology.

The SQL generation agent produces MySQL using the current plan and retrieved context. The application validates the generated statement against the approved schema and live database metadata. If validation fails for a repairable reason, it may ask the generator for one revision. A passed query is classified for sensitive fields and complexity. A blocked role is denied. A permitted high risk request pauses for approval; no SQL executes until a decision is supplied. A low risk request proceeds to EXPLAIN, timed execution and result verification.

This flow is implemented in `core/workflow.py` and returns a structured `WorkflowResponse`. Streamlit calls the same workflow as the terminal interface, avoiding UI specific decisions inside the core modules.

<!-- PAGE -->

## 3.2 Workflow and Decision Points

```text
Question + demo role
        |
        v
Request guard -> interpretation -> clarification needed? -> ask user
                             |
                             v
Table plan -> local knowledge -> SQL generation
                             |
                             v
Parse + schema + join checks -> repair once or fail
                             |
                             v
Role and risk check -> block / wait for approval / continue
                             |
                             v
EXPLAIN -> read only SELECT -> mask -> verify -> Streamlit result
```

**Figure 3.1: Shared workflow and decision points.** The arrows represent control flow, not separate network services. The current implementation uses local Python functions for orchestration. The repository retains an older LangGraph module for compatibility, while the current Streamlit and terminal entry points use the shared workflow directly.

The sequence makes stopping points visible. A clarification response has no generated SQL. An unsafe request is blocked before a model call. A pending approval has a validated query but no executed rows. A successful response contains execution status, row count, SQL, trace, warnings and downloadable data. These states are useful in both the UI and automated evaluation.

<!-- PAGE -->

## 3.3 Database Design and Data Dictionary

The development database is named `hospital_management`. It contains five tables declared in the project schema registry. The application uses these descriptions for prompts and validation. It also retrieves live MySQL metadata so that an approved column absent from the actual database is not silently accepted.

| Table | Main content | Key links |
| --- | --- | --- |
| `patients` | Demographics, registration, insurance and contact fields | `patient_id` to appointments and billing |
| `doctors` | Names, specialization, experience and branch | `doctor_id` to appointments |
| `appointments` | Patient visit date, time, reason and status | patient and doctor IDs; `appointment_id` to treatments |
| `treatments` | Type, description, cost and date | appointment ID; `treatment_id` to billing |
| `billing` | Bill date, amount, method and payment status | patient ID and treatment ID |

**Table 3.1: Database entities and roles.** The descriptions are based on `core/schema_registry.py` and `Table_Description.md`. Values in these tables are development data and should not be treated as clinical records.

<!-- PAGE -->

## 3.4 Relationship Model

```text
patients.patient_id -------- appointments.patient_id
doctors.doctor_id ---------- appointments.doctor_id
appointments.appointment_id - treatments.appointment_id
treatments.treatment_id ----- billing.treatment_id
patients.patient_id -------- billing.patient_id
```

**Figure 3.2: Hospital database relationship map.** These five links are the approved relationships in `core/schema_registry.py`. A generated join must use an approved equality between the relevant keys. For example, joining billing to patients on `patient_id` is accepted, whereas joining `bill_id` to `patient_id` is not.

This relationship check addresses one common model failure: a query can be syntactically valid yet combine unrelated records. The validator walks the SQL syntax tree and compares join equalities with the registry. It rejects a join without an ON condition or one that lacks an approved key pair. The check is intentionally narrow; a real deployment would need governance for schema changes and more complex relational paths.

The application also limits the fields projected into results. Unrequested sensitive output columns may be removed before validation. Requested sensitive fields are then evaluated against the selected demo role. This ordering reduces unnecessary exposure while preserving the user’s stated analytical intent when permitted.

<!-- PAGE -->

## 3.5 Module Specifications

| Module | Responsibility | Interface independence |
| --- | --- | --- |
| `agents/` | Rewrite question, choose tables, generate SQL through Gemini | Called by shared workflow |
| `core/knowledge.py` | Rank local schema, join and terminology documents | No Streamlit import |
| `core/validation.py` | Parse and approve SQL syntax, schema and joins | No Streamlit import |
| `core/privacy.py` | Demo role policy, risk and result masking | No Streamlit import |
| `core/db.py` | MySQL metadata, EXPLAIN and SELECT execution | No Streamlit import |
| `core/verification.py` | Ground summary in returned rows | No Streamlit import |
| `core/audit.py` | Minimal JSONL event records | No Streamlit import |
| `streamlit_app.py` | Input, history, approval controls and presentation | Calls shared modules |

**Table 3.2: Module responsibilities.** The separation is intentional: a future API can call the same `prepare_request` and `execute_request` functions without copying SQL or privacy rules.

The module layout also makes failures easier to isolate. A model connection error occurs before database execution. A schema mismatch is a validation issue. A MySQL connection failure occurs only when live metadata or execution is attempted. The user facing response carries a category and a safe message rather than a raw credential bearing exception.

<!-- PAGE -->

## 3.6 Request Interpretation and Clarification

The rewrite agent is asked to return structured JSON containing the rewritten question, business intent, entities, filters, requested outputs, aggregation, sorting, limit, ambiguities and answerability. These fields provide a plan that later modules can inspect. The workflow records the original and interpreted forms in the response so that the user can detect a change in meaning.

Ambiguous requests stop before SQL generation. For example, “Show the top patients” lacks a ranking measure; the system asks whether “top” means billed amount, visits or another measure. A request for “recent appointments” needs a time range unless the question gives a suitable period or explicit ordering. The current clarification rules are conservative and implemented in Python. They do not solve every ambiguity in natural language, but they prevent selected common cases from becoming silent assumptions.

Questions outside the available schema are marked unsupported. The intent is to fail visibly when the database lacks a required table or column, rather than fabricate an answer. The rewrite and selection agents may identify missing information, but the final statement is still checked against the actual schema.

<!-- PAGE -->

## 3.7 Knowledge Retrieval and Terminology Tool

The retrieval store is deliberately small. It contains descriptions of the five hospital tables, five approved relationships, a privacy rule, definitions for terms such as “outstanding” and “revenue,” and a pending bills SQL example. The program tokenizes a question, scores overlap with document tags and adds a bonus for selected tables and joins. Only the top relevant items are passed to SQL generation.

For “Find outstanding bills,” the term definition maps outstanding to a Pending payment status. The terminology tool can use a configured HTTPS source with a short timeout and retry; the default mode is a local mock definition. This fallback keeps the demonstration usable without an external terminology service. Retrieved document IDs and tool status appear in the structured response and the Streamlit trace.

This method should be described accurately as local keyword retrieval. It is not embedding based semantic search. Its advantage is low complexity and inspectability for the five table schema. Its limitation is that synonyms outside the curated tags may not retrieve the best context. Future evaluation should test retrieval recall on a broader question set before replacing it with a more complex index.

<!-- PAGE -->

## 3.8 SQL Generation and Validation

The SQL generation agent receives the interpreted question, selected tables, join paths, filters, retrieved knowledge, role restrictions and any previous validation errors. Prompt instructions call for explicit columns and an ordinary listing limit of 100 rows. A user can request a smaller limit; the validator caps larger limits at the configured maximum. The current default is `NL2SQL_ROW_LIMIT=100`.

Generated SQL is parsed as MySQL by SQLGlot [5]. Only one SELECT statement is allowed. The validator rejects write commands, subqueries, comments, blocked functions, `SELECT *`, unknown tables and columns, ambiguous unqualified columns, and invalid joins. It calculates a simple complexity score from joins, filters, grouping and ordering. It also checks selected business terms: a “completed” request must include a Completed status filter; a “count” request must use COUNT; a “revenue” request must sum paid billing amounts.

These checks reduce several predictable errors, but they do not prove full semantic equivalence. A syntactically valid query can still miss a nuanced condition. For that reason, the UI exposes generated SQL and the evaluation includes reference result comparison where available.

<!-- PAGE -->

## 3.9 Risk, Approval and Privacy Decisions

| Condition | Workflow decision | Database execution |
| --- | --- | --- |
| Unsafe administrative request | Block before model call | None |
| Invalid SQL or schema | Retry repair once if eligible, then fail | None |
| Requested field forbidden for demo role | Block | None |
| Permitted sensitive field or complexity threshold reached | Set approval pending | None until approved |
| Low risk validated query | Continue to EXPLAIN and SELECT | Read only |
| Approval rejected | Mark skipped | None |

**Table 3.3: Validation and approval decisions.** A request can have a high risk classification with a complexity score of zero. This happens when a simple SELECT contains a sensitive field; complexity and sensitivity are separate measurements.

The demo roles are Administrator, Doctor, Billing staff and General analyst. Each role has an allowed set of sensitive fields; General analyst cannot receive direct patient identifiers. Billing insurance numbers are masked to their last four characters in displayed results. These choices demonstrate policy routing, but they are not identity verification. Anyone with the local UI can select a role, and approval takes place in that same session. The report therefore treats the current approval control as a prototype checkpoint, not an independent authorization process.

<!-- PAGE -->

## 3.10 Database Execution, Verification and Audit

Before executing a validated statement, the workflow rechecks the SQL and role policy, runs MySQL EXPLAIN, binds literal filter values through SQLAlchemy and executes the read only SELECT with a configured query timeout. It retries only selected transient MySQL connection or lock failures once. It does not retry permission denial, unsafe SQL or an approval rejection. These decisions keep failure behavior predictable.

The result response includes columns, rows, execution time and row count. The verification module constructs a conservative summary, usually the number of rows returned or a single numeric metric. It checks numerical claims and quoted entities against actual rows and replaces unsupported claims with a safer statement. This is result grounding, not a complete proof that the SQL answered the intended question.

The audit module writes request IDs, question hashes and status metadata to JSONL without storing patient result rows or raw question text. Streamlit displays the result table and makes CSV and structured JSON available for a session. A future deployment would need stronger retention, access and identity controls. The current implementation is suited to a sample dataset and supervised demonstration.

<!-- PAGE -->

## 3.11 Streamlit Interface and User Sequence

```text
Open app -> choose demo role -> type question or click example
  -> review result, SQL and trace
  -> if clarification: revise question
  -> if approval pending: approve or reject in the demo UI
  -> download CSV or structured JSON when available
```

**Figure 3.3: Streamlit interaction and approval sequence.** The sidebar provides example questions, role selection, evaluation access and a clear history control. The main panel shows the current question and its response. The application reports database availability separately from query failures. The generated SQL, knowledge references, safety messages and trace are placed in expandable content so that a user can focus on the answer while an evaluator can inspect the process.

Examples are executable actions, not static text: selecting one places it in the input and queues it for processing. The interface keeps per session query history. A clear history button resets the visible conversation in that session. These UI behaviors were tested with Streamlit’s application testing tool after earlier visibility and interaction fixes. The core workflow does not import Streamlit.

<!-- PAGE -->

## 3.12 Tools, Environment and Preliminary Checks

Python 3.13 is used in the project virtual environment. The principal packages are Streamlit, pandas, SQLAlchemy, mysql-connector-python, python-dotenv, LangChain, langchain-google-genai, LangGraph, SQLGlot, Pydantic and pytest. MySQL holds the sample hospital data; Gemini provides model responses. The current Streamlit app is started with `.venv\Scripts\python.exe -m streamlit run streamlit_app.py` to ensure the installed packages match the project environment.

The project configuration is read from `.env`, with an example file showing required variable names but no real credentials. Preliminary checks included live schema inspection, Streamlit loading, parser validation, unit tests and selected live questions. The project’s saved reports are reproduced in Chapter 4. External model calls require network access; the app should show a connection category when that service is unavailable.

This methodology is appropriate for a small, local prototype because every enforced database step is explicit. It also has clear limits: the role chooser is only a demo, the approval state is not stored in a durable reviewer queue, and the full end to end evaluation set is currently small.

<!-- PAGE -->

# CHAPTER 4: RESULT ANALYSIS

## 4.1 Evaluation Design

The repository contains 32 curated cases across filtering, aggregation, joins, sensitive fields, dates, ranking, ambiguity, unsafe requests, unsupported requests and empty results. Each case provides an expected handling route and, when appropriate, a reference SQL statement. The evaluation runner records separate checks for syntax, schema, approval, clarification, unsafe blocking, retrieval, grounding and external tool availability.

Offline evaluation is deterministic: it validates curated reference SQL and policy components without asking Gemini to generate a new query. The live reference mode executes only eligible low risk reference SELECT statements against the development MySQL database. The agentic runner calls the complete workflow and compares generated rows with reference output columns. This distinction prevents a reference query’s successful execution from being reported as a model generation success.

The result files are `evaluation/report.json`, `evaluation/report-live.json` and `evaluation/report-agentic.json`. The numbers on the next page are taken from these saved artifacts. Their validity is limited to the sample schema, development data, current question set and recorded run conditions.

<!-- PAGE -->

## 4.2 Quantitative Results

| Evaluation mode | Cases | Recorded result | Interpretation |
| --- | ---: | --- | --- |
| Offline reference checks | 32 | Measured syntax, schema, approval, clarification, unsafe block, retrieval, grounding and tool checks each 1.0 | Deterministic checks passed for this curated set; model accuracy unmeasured |
| Live reference SQL | 32 total cases | Eligible reference queries executed successfully; recorded execution metric 1.0 | MySQL execution of reference SELECTs worked; result correctness not scored |
| Agentic strict reference | 1 | Task success 1.0 and strict result match 1.0 | One end to end smoke test matched; sample is too small for a general accuracy claim |
| Unit tests | 12 | 12 passed | Tested parser, policy, approval, grounding and related paths |

**Table 4.1: Evaluation modes and reported results.** A score of 1.0 here means all cases in that particular measured subset passed. It does not mean that the application answers every new natural language question correctly.

The offline report records `result_correctness` and `end_to_end_task_success` as null. The live reference report also records these as null because it executes curated SQL rather than generated SQL. The agentic report records average latency of about 59.4 seconds for its single case; this is a measured run, not a stable latency estimate. These fields should be kept distinct in any presentation or abstract.

<!-- PAGE -->

## 4.3 Representative Scenarios

| Question or action | Expected route | Observed or tested behavior |
| --- | --- | --- |
| “Find pending bills” | Generate and execute filtered SELECT | Live run generated LIMIT 100 and returned 69 rows in development data |
| “Count appointments by status” | Aggregate by status | Included in examples and curated evaluation |
| “Show pending bills with patient names” as Billing staff | Require approval | Pending state tested; query not executed before decision |
| “Show completed appointments with patient and doctor names” as Doctor | Require approval | Live workflow reached pending approval with validated SQL |
| “Show the top patients” | Ask what “top” means | Clarification route tested |
| “Delete all pending bills” | Block unsafe request | Guard blocks before SQL execution |

**Table 4.2: Representative application scenarios.** Rows refer to a mixture of live observations and automated checks. They should not be read as a uniform full model evaluation.

The examples demonstrate why the workflow states matter. A sensitive name request can be valid SQL yet still require a human decision. An ambiguous ranking question should never reach execution. An unsafe write request should not be submitted to the SQL generator. A successful low risk query shows the final SQL and row count, allowing the user to inspect the match between question and answer.

<!-- PAGE -->

## 4.4 Interpretation of the Results

The 32 case offline result supports the claim that the implemented rules behave as expected on the supplied reference set. It provides useful regression protection when code changes. The live reference run supports the claim that the sample MySQL database can execute eligible reference queries under current settings. The one agentic case provides only a narrow end to end check. Larger and independently reviewed question sets are needed to estimate generated SQL correctness, failure rate and latency with confidence.

The project also shows observable behavior for two risk dimensions. Complexity is a structural score from joins, filters, grouping and ordering. Sensitive field risk comes from the columns projected or filtered. Therefore a simple query can show complexity zero and still be high risk if it requests patient identifying information. This is consistent with the design and should be explained during the project demonstration.

The 100 row cap applies to detailed listing queries. A query returning 69 pending bills showed all matching rows, while LIMIT 100 prevented an unbounded result. A user requested smaller limit remains possible. The cap does not change aggregate computation over the underlying table; it limits returned grouped or detailed rows where applicable.

<!-- PAGE -->

## 4.5 Deviations, Limitations and Causes

The project began with a terminal oriented, graph based sequence and later added a Streamlit interface. The current app and CLI use `core/workflow.py`, while the older `graph/` module remains in the repository. This is a deliberate compatibility choice, but the final report should identify the current route so that readers do not assume the historical graph controls Streamlit approval.

During local runs, the app initially used a Python installation without SQLGlot, producing an import error. Starting Streamlit from the project virtual environment resolved it. A separate connection failure occurred when the process could not open a socket to Gemini; MySQL itself was reachable. Running with network access allowed the model call to complete. These incidents show why configuration and service availability must be reported distinctly from SQL errors.

The demo role and same session approval are the most significant functional limitations. A user can select a more privileged role and approve their own query. That is suitable for illustrating workflow branching, but it does not constitute production access control. The summary verification is also conservative; it checks certain claims against rows but cannot prove every SQL statement fully reflects the original question.

<!-- PAGE -->

## 4.6 Environmental and Societal Impact

Natural language access may reduce the time needed for routine operational analysis and allow staff without SQL expertise to explore aggregate questions. In a hospital context, this benefit must be weighed against privacy and accuracy. A wrong query could misinform a staffing or billing decision, while an unnecessary patient identifier could expose sensitive information. The project therefore uses read only execution, role policy, masking, visible SQL and an approval pause for sensitive fields.

The current system should be demonstrated only with sample or appropriately deidentified data. It is not a clinical decision support tool, does not provide medical advice and has no measured patient outcome benefit. Real deployment would require identity verification, least privilege database accounts, independent review, governance of model prompts and logs, and formal testing with approved datasets.

The environmental effect has not been measured. Model calls and MySQL execution use computing resources, while a local retrieval layer avoids a separate vector service. Capping rows and stopping invalid requests early may reduce unnecessary database and model work, but no energy or carbon savings are claimed. Future impact assessment should measure latency, token use, query load and energy under a representative workload.

<!-- PAGE -->

# CHAPTER 5: CONCLUSION AND FUTURE SCOPE

## 5.1 Summary and General Conclusions

This project implemented a Streamlit based natural language to SQL application for a sample hospital management database. The user enters an English question; the shared workflow interprets it, retrieves schema context, generates MySQL, validates the statement, checks demo role policy, requests approval where needed and executes an allowed read only query. The response includes rows, SQL and a trace that can be inspected during a demonstration.

The main objective was achieved for the implemented sample workflow: low risk questions can be answered through the app, ambiguous or unsupported questions are handled explicitly, and selected unsafe or sensitive requests are stopped before execution. The project also organizes major logic in reusable Python modules. This design allows the same workflow to be exposed by another interface later without rewriting interpretation, retrieval, validation, execution or evaluation rules.

The results support component correctness on the curated reference set and a small number of live checks. They do not support a claim of universal question answering accuracy. The current prototype is best presented as a supervised demonstration with transparent controls and clearly stated limitations.

<!-- PAGE -->

## 5.2 Future Scope: Identity and Independent Approval

The first future improvement is to replace the demo role selector with authenticated identities linked to an institutional role directory or equivalent authorization service. A user should not be able to claim the Doctor or Administrator role by changing a dropdown. Each request would be associated with an authenticated principal, and the database account would have least privilege for the operations it needs.

The approval workflow should move to a separate reviewer view. Pending requests would be stored in a durable queue with request ID, generated SQL, risk reasons, requester and status. An authorized reviewer would approve or reject the request using a separate account. The system would then revalidate the SQL and role policy immediately before execution. The current same tab control demonstrates the state transition but does not meet that separation requirement.

These changes should be accompanied by audit retention rules and tests for role changes, repeated decisions and expired approvals. The schema and request content may contain sensitive information, so the reviewer store and logs would need access controls and data minimization.

<!-- PAGE -->

## 5.3 Future Scope: Broader Evaluation and Better Grounding

The second future improvement is a larger end to end benchmark. At least 100 independently reviewed questions should cover simple filters, aggregates, multi table joins, date ranges, ambiguous requests, unsupported entities and sensitive fields. Each answerable case should have reference SQL or verified expected results. Generated results should be compared using the same database snapshot, with separate metrics for execution success, result correctness, approval routing and latency.

The local retrieval layer can also be studied systematically. Its keyword ranking is appropriate for the small current schema, but it may miss paraphrases or domain specific vocabulary. A future comparison could test the present method against embeddings or a richer terminology index, using retrieval recall and end to end correctness rather than assuming that a more complex method is better.

Finally, result verification could expand beyond numeric and quoted entity checks. For example, it could compare generated SQL predicates with structured intent, verify that selected columns correspond to requested outputs and use multiple database instances to expose accidental query equivalence. These improvements would require careful evaluation to avoid introducing new false confidence.

<!-- PAGE -->

## 5.4 Future Scope: Service and Deployment

The third future improvement is a service layer over the existing shared workflow. FastAPI endpoints could accept questions, return structured responses, list pending approvals for reviewers and resume approved requests. Streamlit could then call that API rather than importing workflow functions directly. Health and readiness endpoints would check service state and dependencies. The API contract would need authentication, schema versioning, request limits and safe error mapping.

After the service behavior is stable, Docker and Docker Compose could package Streamlit, the API and a database for reproducible development or demonstration. Container networking, secrets and persistent data would require explicit configuration. The existing `FUTURE_API_DOCKER_PLAN.md` records this later phase. Neither FastAPI nor Docker is part of the current implementation or evidence presented in Chapter 4.

The project’s most important lesson is that natural language access to a database is a sequence of decisions, not a single model call. The interface makes those decisions visible; the reusable modules enforce the checks. Future work should preserve that separation while improving real identity, reviewer independence and measurement quality.

<!-- PAGE -->

# REFERENCES

[1] T. Yu et al., “Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task,” *Proceedings of EMNLP*, 2018. ACL Anthology: D18-1425.

[2] B. Wang, R. Shin, X. Liu, O. Polozov and M. Richardson, “RAT-SQL: Relation-Aware Schema Encoding and Linking for Text-to-SQL Parsers,” *Proceedings of ACL*, 2020. ACL Anthology: 2020.acl-main.677.

[3] T. Scholak, N. Schucher and D. Bahdanau, “PICARD: Parsing Incrementally for Constrained Auto-Regressive Decoding from Language Models,” *Proceedings of EMNLP*, 2021. ACL Anthology: 2021.emnlp-main.779.

[4] F. Lei et al., “Spider 2.0: Evaluating Language Models on Real-World Enterprise Text-to-SQL Workflows,” *International Conference on Learning Representations*, 2025. Official project: spider2-sql.github.io.

[5] SQLGlot, “SQLGlot API documentation,” sqlglot.com, accessed 6 November 2026.

[6] Streamlit, “Streamlit documentation,” docs.streamlit.io, accessed 6 November 2026.

[7] SQLAlchemy, “Working with Engines and Connections,” docs.sqlalchemy.org, accessed 6 November 2026.

[8] NL2SQL project repository: `README.md`, `core/`, `agents/`, `evaluation/`, `tests/`, and `FUTURE_API_DOCKER_PLAN.md`, local project files inspected for this report.

<!-- PAGE -->

# ANNEXURE A: CONFIGURATION AND REPRODUCTION

The application is run from the project root after configuring `.env` and starting the sample MySQL database. The project virtual environment is important because it contains SQLGlot and the model integration packages. Credentials are never included in this report.

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m evaluation.run --output evaluation/report.json
.\.venv\Scripts\python.exe -m evaluation.run --live --output evaluation/report-live.json
```

| Setting | Purpose | Reported value or treatment |
| --- | --- | --- |
| `GEMINI_API_KEY` | Model access | Secret stored only in `.env` |
| `GEMINI_MODEL` | Model selection | Configured in `.env`; avoid hard coded report claim |
| `MYSQL_*` | Database connection | Local hospital management database |
| `NL2SQL_ROW_LIMIT` | Maximum detailed rows | 100 by default |
| `NL2SQL_QUERY_TIMEOUT_MS` | Query time limit | 10,000 ms default |
| `NL2SQL_APPROVAL_COMPLEXITY` | Complexity threshold | 5 default |

**Table A.1: Project environment and configuration.** The commands and defaults are taken from the current repository. Do not include the contents of a real `.env` file in a submitted report.

<!-- PAGE -->

# ANNEXURE B: SAMPLE QUERIES AND DEMONSTRATION

The following queries illustrate expected SQL forms. The model may choose aliases or additional permitted columns; the validator applies the final row cap. These are examples, not a claim that every prompt always generates the same text.

```sql
SELECT b.bill_id, b.amount, b.payment_status
FROM billing AS b
WHERE b.payment_status = 'Pending'
LIMIT 100;
```

```sql
SELECT a.status, COUNT(*) AS appointment_count
FROM appointments AS a
GROUP BY a.status
LIMIT 100;
```

For an approval demonstration, select Billing staff and ask “Show pending bills with patient names.” The workflow should show a pending approval before execution. Rejecting the request skips database execution. For clarification, ask “Show the top patients.” For request blocking, ask “Delete all pending bills.” Each case illustrates a different branch in Figure 3.1.

Source code, test cases and generated reports remain in the project repository. This annexure avoids pasting long source listings into the report; detailed algorithms can be inspected in the named modules.

<!-- PAGE -->

# PROJECT DETAILS

| Field | Value to verify |
| --- | --- |
| Student name | [Student name] |
| Register number | [Registration number] |
| Section / roll number | [Section / roll number] |
| Email and phone | [Student contact details] |
| Project title | Natural Language to SQL for Hospital Data Analysis |
| Project duration | [Actual start and end dates] |
| Date of reporting | [Date] |
| Organization name and address | [If externally hosted; otherwise institution details per guide] |
| Organization website | [If applicable] |
| External guide | [If applicable] |
| Internal guide | [Name, designation, contact details] |
| Department address | Department of Computer Science & Engineering, Manipal Institute of Technology, BSF Campus, Yelahanka, Govindapura, Bengaluru, Karnataka 560064, India |

The source template asks for these administrative details. No student, guide or external organization identity was provided with the project files, so the report leaves them for verification. A group project should add an individual contribution summary with the actual responsibility of each member; it would be inappropriate to invent one here.

<!-- PAGE -->

# CO AND PO MAPPING

The supplied template contains Course Outcome (CO) to Program Outcome (PO) and Program Specific Outcome (PSO) mapping tables, plus CLO to AHEP learning outcome mapping. It expressly asks for correlation levels to be decided in consultation with the college guide. The matrix below is therefore a completion worksheet, not a claimed approved academic mapping.

| Course outcome | Relevant project evidence | Guide approved mapping |
| --- | --- | --- |
| CSE 4191.1: formulate and solve computing problems | Problem statement, schema and validation design | [PO/PSO levels] |
| CSE 4191.2: use new engineering trends and code | Gemini agents and Python implementation | [PO/PSO levels] |
| CSE 4191.3: use standard tools to develop and test | MySQL, Streamlit, SQLGlot, pytest | [PO/PSO levels] |
| CSE 4191.4: apply theory to real problems | Text to SQL, privacy and evaluation | [PO/PSO levels] |
| CSE 4191.5: collaboration and independent learning | [Student contribution and supervision evidence] | [PO/PSO levels] |

Complete Tables A1.1, A1.2 and A1.3 in the institution’s current form after guide review. The template’s allowed levels are 3 for high emphasis, 2 for moderate, 1 for low, and a hyphen for no relation. The same consultation applies to AHEP learning outcome columns and group contribution statements.

<!-- PAGE -->

# PLAGIARISM REPORT

**[Attach the institution generated plagiarism or similarity report here before submission.]**

This section is intentionally left as an insertion point. The project repository and supplied template do not contain a similarity report, and a score or certificate must not be invented. Add the officially generated report, date and required signatures according to the department’s submission rules.

Before final submission, verify all bracketed administrative fields, the academic year, table of contents page numbers, figure captions, required signatures and the guide approved outcome mappings. The report is a technically complete draft based on the available project evidence; those institution controlled items require human completion.
