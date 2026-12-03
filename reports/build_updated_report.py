"""Report-only revision and Word generation; application files are read only."""
from pathlib import Path
import csv
import hashlib
import json
import re
import sys
from importlib.metadata import version

from docx import Document
from docx.enum.section import WD_SECTION_START, WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from core.schema_registry import SCHEMA

SOURCE = HERE / 'NL2SQL_Project_Report_Updated.md'
OUTPUT = HERE / 'NL2SQL_Project_Report_Updated.docx'


def table(headers, rows):
    return '\n'.join(['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join(['---'] * len(headers)) + ' |'] + ['| ' + ' | '.join(str(x) for x in row) + ' |' for row in rows])


def revise():
    original = (HERE / 'NL2SQL_Project_Report.md').read_text(encoding='utf-8')
    original = re.sub(r'<!-- PAGE(?::BODY)? -->', '', original)
    chapter_text = original[original.index('# CHAPTER 1:'):original.index('# REFERENCES')]

    def change(old, new):
        nonlocal chapter_text
        assert old in chapter_text, old[:90]
        chapter_text = chapter_text.replace(old, new)

    change('Research benchmarks such as Spider [1] and Spider 2.0 [4] also show that schema understanding, multi table reasoning and evaluation remain significant challenges.', 'The studies reviewed in Chapter 2 identify schema understanding, multi table reasoning and evaluation as significant challenges.')
    change('Requests that could modify data are rejected before reaching the model.', 'A keyword guard rejects recognized administrative and write requests before a model call. Its limited vocabulary is not a complete natural language safety classifier; generated SQL is checked separately.')
    change('Permit only one validated SELECT and cap detailed rows at 100 by default', 'Validate a single SELECT; apply a default 100-row cap to ordinary listings, with the window-expression exception discussed in Chapter 4')
    change('before any database action [5]', 'before execution of the generated data query [5]; live metadata inspection occurs earlier')
    change('Only the top relevant items are passed to SQL generation.', 'Up to eight positively scored documents are added to SQL generation. The shared system prompt already includes the complete five-table schema; retrieval supplements this prompt rather than replacing it with a minimal schema subset.')
    change('local retrieval supplies only relevant schema and terminology.', 'local retrieval adds ranked schema and terminology documents to the shared prompt.')
    change('The model may describe a result; the verification module checks numerical claims against returned rows.', 'The current workflow constructs a deterministic row-count or single-metric summary and passes it to the verification module. It does not call the legacy final-response agent for an LLM-written answer.')
    change('The application also limits the fields projected into results. Unrequested sensitive output columns may be removed before validation. Requested sensitive fields are then evaluated against the selected demo role. This ordering reduces unnecessary exposure while preserving the user’s stated analytical intent when permitted.', 'The application heuristically removes some unrequested sensitive projections before validation. This minimizer uses column qualification and question keywords; it is bypassed for Administrator and is not a formal test of user intent. Detected sensitive fields are evaluated against the selected demo role. Aggregate and alias limitations are documented in Section 4.5.')
    change('General analyst cannot receive direct patient identifiers. Billing insurance numbers are masked to their last four characters in displayed results.', 'The intended General analyst policy forbids direct patient identifiers. Current aggregate handling can fail to identify a sensitive output, so this is not a complete enforcement guarantee. Billing staff masking retains the last four characters only when the returned column key contains insurance_number; a different alias can bypass masking.')
    change('Each role has an allowed set of sensitive fields;', 'Doctor and Billing staff have explicit sensitive-field allowlists; Administrator is unrestricted by that allowlist and General analyst has an empty allowlist;')
    change('A user can request a smaller limit; the validator caps larger limits at the configured maximum.', 'A user can request a smaller limit; recognized larger LIMIT values are capped at the configured maximum. A no-GROUP-BY query containing an aggregate expression is exempt from automatic LIMIT insertion, including some window queries that still produce many rows.')
    change('Before executing a validated statement, the workflow rechecks the SQL and role policy, runs MySQL EXPLAIN, binds literal filter values through SQLAlchemy and executes the read only SELECT with a configured query timeout. It retries only selected transient MySQL connection or lock failures once.', 'Before executing a validated statement, the workflow rechecks the SQL and role policy, runs MySQL EXPLAIN, binds literals in WHERE and HAVING through SQLAlchemy [7], and executes the SELECT with a configured MySQL statement timeout. EXPLAIN receives SQL before this parameterization step. A retry loop around run_select_query handles selected OperationalError codes once; live schema inspection and EXPLAIN are outside that retry loop.')
    change('The audit module writes request IDs, question hashes and status metadata to JSONL without storing patient result rows or raw question text.', 'The audit module writes request IDs, question hashes, status metadata and generated SQL to JSONL. Result rows and the original question text are omitted. SQL is redacted only when response.risk.sensitive_fields is populated; failure before risk classification can leave SQL literals in the audit. The log must therefore be treated as potentially sensitive.')
    change('The verification module constructs a conservative summary, usually the number of rows returned or a single numeric metric. It checks numerical claims and quoted entities against actual rows and replaces unsupported claims with a safer statement.', 'The workflow constructs a conservative summary, usually the number of rows returned or a single numeric metric. The verification module checks numerical claims and quoted entities against actual rows and replaces unsupported claims with a safer statement.')
    change('The sidebar provides example questions, role selection, evaluation access and a clear history control.', 'The Streamlit interface [6] provides example questions, role selection, evaluation access and a clear history control in its sidebar.')
    change('These UI behaviors were tested with Streamlit’s application testing tool after earlier visibility and interaction fixes.', 'Ad hoc Streamlit AppTest checks during development confirmed that the app loaded without exceptions and that sidebar button labels existed. The committed test suite does not contain Streamlit click, history-clear or approval-interaction tests, so full UI interaction coverage is not claimed.')
    change('Python 3.13 is used in the project virtual environment.', 'The inspected project virtual environment uses Python 3.13.3. The implementation and saved evidence are identified in the local repository [8].')
    change('A request for “recent appointments” needs a time range unless the question gives a suitable period or explicit ordering.', 'A request for “recent appointments” triggers a date-range question unless recognized words, a year or a top-number phrase satisfy the current heuristic. The code does not verify every possible date expression or ordering rule.')
    change('In addition to displaying rows, the interface can show the SQL, retrieved knowledge identifiers, validation outcome, risk reasons and execution status.', 'The interface exposes the SQL, retrieved knowledge identifiers, validation outcome, risk reasons and execution status. Its displayed confidence is a fixed heuristic: 0.85 when no ambiguity is returned and 0.55 otherwise. These values are not calibrated correctness probabilities.')

    start = chapter_text.index('The available repository does not contain a dated project schedule')
    end = chapter_text.index('Chapter 2 explains', start)
    chapter_text = chapter_text[:start] + '''The work is organized into the phases below. Completed activities are supported by repository modules and previous checks. Calendar dates were not recorded in the supplied evidence and remain editable fields.

**Table 1.2: Project work schedule.**

''' + table(['Phase', 'Start', 'Finish', 'Deliverable / status'], [
        ['Schema and terminal baseline', '[Date]', '[Date]', 'Five-table registry and agent functions; implemented'],
        ['Streamlit interface', '[Date]', '[Date]', 'Question input, result table and session history; implemented'],
        ['Shared workflow and controls', '[Date]', '[Date]', 'Validation, risk, approval, execution and audit; implemented'],
        ['Tests and evaluation', '[Date]', '[Date]', '12 tests and three saved evaluation modes; available'],
        ['Report and guide review', '[Date]', '[Date]', 'Technical report; guide review pending'],
    ]) + '\n\n' + chapter_text[end:]

    # Replace the result chapter with narrower, artifact-supported claims.
    start = chapter_text.index('# CHAPTER 4:')
    end = chapter_text.index('# CHAPTER 5:')
    results = '''# CHAPTER 4: RESULT ANALYSIS

## 4.1 Evaluation Design and Evidence

This chapter separates evidence from saved reference evaluations, a recorded model run, unit tests and manual development observations. The evaluation collection contains 32 curated questions covering filters, aggregations, joins, dates, ranking, sensitive fields, clarification, unsafe requests, unsupported entities and empty results. Annexure C lists each case and the checks actually recorded.

Offline evaluation validates supplied reference SQL and selected deterministic functions. It does not call Gemini or execute the database queries. Live reference evaluation executes only parsed, low-risk reference SELECT statements. The optional agentic runner calls the shared workflow and compares successful results against the corresponding reference query. These modes answer different questions, and their scores must not be combined into one system accuracy figure.

The saved files are evaluation/report.json, evaluation/report-live.json and evaluation/report-agentic.json. They contain no run timestamp, model identifier, software lockfile or database snapshot hash. Their results are historical observations under incompletely recorded conditions. The current environment and CSV inventory in Annexure A are a separate inspection, not a reconstruction of the historical runs.

## 4.2 Quantitative Results and Metric Definitions

**Table 4.1: Recorded evaluation results with measured denominators.**

| Evidence | Measured result | What it establishes |
| --- | --- | --- |
| Offline reference syntax | 24/24 passed | The 24 supplied SQL statements passed the validator's combined checks |
| Offline reference schema | 24/24 passed | No invalid table or column was reported for those references |
| Live reference execution | 21/21 eligible queries succeeded | These low-risk reference queries executed; 11 other cases were not executed |
| Agentic comparison | 1/1 matched | One generated pending-bills result matched reference columns and values |
| Unit-test verification | 12/12 passed in the preceding development check | Selected component and mocked workflow cases passed; no UI coverage figure |

The offline report stores approval, clarification, unsafe blocking, retrieval, grounding and tool rates as 32/32. These denominators need qualification. Cases without SQL are counted as successful for approval even though no risk decision is tested. Retrieval succeeds whenever at least one document is returned for a SQL case; other cases count as successful by default. It does not measure whether the best or necessary document was retrieved. The grounding check repeats the same synthetic one-row summary for every case. The tool check repeats a revenue lookup, accepting mock, success or fallback status; it does not establish availability of an external service. The runner does not exercise model-based unsupported-question routing for its out-of-domain cases.

The saved reference reports leave result_correctness and end_to_end_task_success null. The reported schema_hallucination_rate of zero concerns curated reference SQL, not model hallucination frequency. The live report's execution success requires only that the query complete with a nonnegative row count. It does not independently validate the values returned.

## 4.3 Agentic Comparison and Latency

The sole saved agentic case is Find pending bills. Its execution status is success, approval is not_required and result_matches_reference is true. The recorded success fraction is 1/1; a single case is insufficient to estimate how well the system generalizes to new questions or schemas.

The comparator checks reference-named columns and serializes their row values before sorting the serialized rows. Extra generated columns are ignored. Sorting removes sensitivity to row order, so a successful comparison does not verify the order required by a ranking question. Missing reference columns fail the check for returned rows. There is no independent semantic proof that every generated predicate matches the original question.

The recorded latency is 59,415.93 ms, approximately 59.4 seconds. Timing starts before prepare_request and includes the subsequent reference query and comparison. It is therefore an agentic-evaluation duration, not a pure model latency or a precisely isolated user-interface response time. The reference reports' mean timings, 3.26 ms offline and 24.48 ms in live-reference mode, measure different work and are not comparable model-speed benchmarks.

## 4.4 Representative Scenarios and Observation Status

**Table 4.2: Scenarios, evidence type and limits.**

| Scenario | Evidence | Interpretation |
| --- | --- | --- |
| Find pending bills | Saved agentic report | One generated result matched the reference comparison |
| Pending bills with patient names, Billing staff | Unit tests with mocked model and DB | Approval pauses execution; rejection skips execution in the tested path |
| Completed appointments with patient and doctor names, Doctor | Manual development observation, 2 November 2026 | Validated SQL reached pending approval; no durable run snapshot is bundled |
| Show the top patients | Unit test with mocked interpretation | Clarification rule asks for a ranking measure |
| Delete all pending bills | Request-guard test | Recognized unsafe request blocked before a model call |
| Sidebar examples and history control | Ad hoc AppTest and source inspection | Loading and labels checked; interaction coverage not established |

A separate manual run on 2 November 2026 generated LIMIT 100 for pending bills and returned 69 rows. That count was recorded in the development conversation, not in a preserved database snapshot or the saved agentic report. It is retained only as a historical observation and is not a reproducible benchmark. Future runs may differ if the database changes. The current CSV inventory cannot by itself establish the contents of MySQL at that time.

## 4.5 Deviations and Verified Implementation Limits

The application was initially launched with a Python installation missing SQLGlot and later experienced a Gemini socket-access error while MySQL remained reachable. These were development-environment failures, not generated-SQL accuracy failures. The current startup procedure explicitly uses the project virtual environment. The historic graph remains in the repository; current Streamlit and CLI requests use the shared workflow.

The following local checks exercised pure validation and masking functions with query strings or synthetic values. No database queries were executed for these checks. They demonstrate concrete gaps in enforcement and define limits on the claims in Chapter 3.

**Table 4.3: Verified limitations of current controls.**

| Check | Observed behavior | Consequence |
| --- | --- | --- |
| MAX(p.first_name) from patients | Passed with no sensitive fields and low risk for General analyst | An aggregate can disclose an identifying value without the intended sensitive-field decision |
| bill_id plus COUNT(*) OVER () from billing | Passed with no inserted LIMIT | Some window queries can bypass the ordinary listing cap |
| Synthetic insurance number returned as policy | Billing staff masking left it unchanged | Masking relies on result-key naming rather than source-column lineage |
| SQL on a request failing before risk classification | Audit code retains SQL when risk.sensitive_fields is empty | SQL literals may remain in the audit, even though raw questions and result rows are omitted |

The complexity formula is 2 times the number of JOIN nodes, plus the number of WHERE, GROUP and ORDER nodes. The default approval threshold is met at a score of at least 5. Sensitive-field detection is a separate criterion, so a simple query can have complexity zero while requiring approval. Neither score proves semantic correctness. A manually selected role and approval in the same session also fail to establish independent authorization.

The tests do not cover every SQL construct, every possible alias, all UI interactions or all permission paths. String-based business-term alignment and summary grounding are useful checks, but do not prove that an arbitrary query answers the user's request. These limitations remain part of the current application; this report revision does not change the implementation.

## 4.6 Environmental and Societal Impact

Natural language access may help users explore operational questions without SQL expertise. This potential benefit must be weighed against wrong answers and disclosure of identifying information. The current system provides visible SQL, intended role restrictions, masking and an approval pause, but the limitations in Section 4.5 mean that it should be presented as a supervised sample-data prototype. No clinical decision-support performance, medical benefit or patient outcome improvement has been measured.

The repository contains hospital-themed CSV files but no verified provenance statement establishing that the records are synthetic or appropriately anonymized. This report does not certify their origin. Public demonstrations and later deployment require documented permission and appropriate deidentification. Display and download controls need consideration in addition to database access, because results can persist beyond a query session.

Energy, carbon impact and staff time savings have not been measured. The local keyword retriever avoids a separate vector service, and stopping recognized invalid requests can avoid some downstream work. These are design characteristics rather than quantified environmental savings. A future impact study should measure model calls, token use, database load, latency and user task completion under a representative workload.

## 4.7 Chapter Conclusion

The strongest recorded evidence is successful validation of 24 reference statements, execution of 21 eligible reference queries, a single matching agentic case and 12 passing component tests. Several perfect reported rates reflect narrow or repeated checks. The findings justify a functional prototype claim and identify specific limits to privacy enforcement, row limiting, audit minimization and comparison coverage. Broader end-to-end evidence and stronger controls are needed before deployment claims can be made.

'''
    chapter_text = chapter_text[:start] + results + chapter_text[end:]
    change('The project also organizes major logic in reusable Python modules.', 'The project organizes major logic in reusable Python modules, with the concrete enforcement gaps recorded in Section 4.5.')
    change('The main objective was achieved for the implemented sample workflow: low risk questions can be answered through the app, ambiguous or unsupported questions are handled explicitly, and selected unsafe or sensitive requests are stopped before execution.', 'The sample workflow supports low-risk questions and explicit clarification, unsupported-request and policy states. The available evidence demonstrates selected paths; it does not establish complete enforcement for all SQL expressions or all sensitive-field requests.')
    # Chapter-specific conclusion and concise implementation interfaces.
    chapter_text = chapter_text.replace('# CHAPTER 4:', '''## 3.13 Module Interfaces and Chapter Conclusion

prepare_request(question, role) returns a WorkflowResponse containing interpretation, validation, risk, approval, execution, results and trace fields. execute_request(response, role, decision, reason) resumes a pending decision. The CLI invokes preparation but does not provide a durable cross-process approval handoff to Streamlit. A future API must supply identity and persistence rather than assume those properties exist in the current function signatures.

The methodology combines model-generated plans with deterministic checks and exposes intermediate outcomes. It separates UI presentation from shared workflow logic. Its controls are intentionally described as implemented checks with known coverage limits; Chapter 4 evaluates both the evidence and those limits.

# CHAPTER 4:''')

    # IEEE first-appearance order: SQLGlot, Spider, RAT-SQL, PICARD, Spider 2.0,
    # SQLAlchemy, Streamlit, repository.
    mapping = {5: 1, 1: 2, 2: 3, 3: 4, 4: 5, 7: 6, 6: 7, 8: 8}
    chapter_text = re.sub(r'\[([1-8])\]', lambda m: '[' + str(mapping[int(m.group(1))]) + ']', chapter_text)
    chapter_text = re.sub(r'\n{3,}', '\n\n', chapter_text).strip()
    chapter_text = re.sub(r'\n(# CHAPTER [2-5]:)', r'\n<!-- PAGE -->\n\n\1', chapter_text)

    cover = '''# NATURAL LANGUAGE TO SQL FOR HOSPITAL DATA ANALYSIS

A Practice School Report submitted to

**Manipal Academy of Higher Education**

in partial fulfilment of the requirements for the award of the degree of

**BACHELOR OF TECHNOLOGY**

in **[Computer Science & Engineering / Computer Science & Engineering (Artificial Intelligence)]**

**Submitted by**  
[Student name]  
[Registration number]

**Under the guidance of**  
[Internal guide name]  
[Designation]  
Department of Computer Science & Engineering

**MANIPAL INSTITUTE OF TECHNOLOGY, BENGALURU**  
**DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING**  
[Submission month and year]
'''
    certificate = '''# CERTIFICATE

This is to certify that the project titled **Natural Language to SQL for Hospital Data Analysis** is a record of the bonafide work done by **[Student name]**, Registration Number **[Registration number]**, submitted in partial fulfilment of the requirements for the award of the Degree of Bachelor of Technology in **[Degree specialization]** of Manipal Institute of Technology, Bengaluru, Karnataka, a constituent institute of Manipal Academy of Higher Education, during the academic year **[Academic year]**.

**[Internal guide name]**  
[Designation]  
Department of Computer Science & Engineering, MIT Bengaluru  
[Signature]

**[Program coordinator name]**  
Program Coordinator, SOCE, MIT Bengaluru  
[Signature]

**[Dean name]**  
Dean, SOCE, MIT Bengaluru  
[Signature]

**Place:** Bengaluru  
**Date:** [Date]
'''
    acknowledgment = '''# ACKNOWLEDGMENTS

I express my gratitude to **[Director name]**, **[Head of Department name]**, and the faculty of the Department of Computer Science & Engineering, Manipal Institute of Technology, Bengaluru, for their support during this project. I thank **[Internal guide name]** for guidance on the project scope, design, evaluation and presentation.

I thank **[Laboratory in charge / technical staff, if applicable]** for support with the development environment, and **[External guide / organization personnel, if applicable]** for their assistance. I also acknowledge **[Other contributors, if applicable]** for feedback and encouragement.

The project uses open source Python libraries and published text-to-SQL research. These resources are identified in the references. The work provided an opportunity to study natural language interfaces, relational databases, application design and the limits of automated SQL validation.
'''
    abstract = '''# ABSTRACT

Hospital information systems store operational data in relational databases, while many users express their information needs in ordinary language. Translating these questions into SQL requires identifying the relevant tables, joins and filters. This project develops a natural language to SQL prototype for a five-table hospital database, with the objective of making sample data accessible through an inspectable workflow.

Three language model agents interpret the question, select tables and generate MySQL. Local keyword retrieval supplements the complete schema supplied in the shared prompt. Deterministic modules check SQL structure, approved schema references, selected business terms and demo role policy. Requests may be clarified, rejected, paused for approval or executed. Streamlit displays results and intermediate status; the workflow remains reusable outside the interface.

The saved evaluation contains 32 curated cases: 24 reference SQL statements passed syntax/schema checks and 21 eligible low-risk reference statements executed successfully. One saved agentic case matched its reference outputs under a comparator that ignores extra columns and row order. Twelve component tests passed in a recorded development check. These results support selected prototype behaviors, while fixed-input checks and the small model-run sample prevent a general accuracy claim.

The project demonstrates an explicit progression from question to inspected SQL and result. Identified limitations include aggregate-sensitive-field detection, alias-dependent masking, window-query row limits, same-session approval and incomplete historical run metadata. Future work should strengthen these controls and expand evaluation before adding the planned service and container deployment. Software used: Python, Streamlit, Gemini, MySQL, SQLAlchemy, SQLGlot, Pydantic and pytest.
'''
    preliminary = '\n<!-- PAGE -->\n\n'.join([cover, cover, certificate,
        '# PROJECT / INTERNSHIP OFFER LETTER\n\n[Offer letter, if applicable; otherwise institution-approved not-applicable entry.]\n',
        '# PROJECT COMPLETION LETTER\n\n[Completion letter, if applicable; otherwise institution-approved not-applicable entry.]\n',
        acknowledgment, abstract,
        '# TABLE OF CONTENTS\n\n[[TOC]]\n',
        '# LIST OF TABLES\n\n[[TABLES]]\n',
        '# LIST OF FIGURES\n\n[[FIGURES]]\n'])

    references = '''# REFERENCES

[1] SQLGlot, “SQLGlot API documentation.” [Online]. Available: https://sqlglot.com/. Accessed: Nov. 6, 2026.

[2] T. Yu et al., “Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task,” in *Proceedings of the 2018 Conference on Empirical Methods in Natural Language Processing*, Brussels, Belgium, 2018, pp. 3911–3921, doi: 10.18653/v1/D18-1425.

[3] B. Wang, R. Shin, X. Liu, O. Polozov, and M. Richardson, “RAT-SQL: Relation-Aware Schema Encoding and Linking for Text-to-SQL Parsers,” in *Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics*, 2020, pp. 7567–7578, doi: 10.18653/v1/2020.acl-main.677.

[4] T. Scholak, N. Schucher, and D. Bahdanau, “PICARD: Parsing Incrementally for Constrained Auto-Regressive Decoding from Language Models,” in *Proceedings of the 2021 Conference on Empirical Methods in Natural Language Processing*, 2021, pp. 9895–9901, doi: 10.18653/v1/2021.emnlp-main.779.

[5] F. Lei et al., “Spider 2.0: Evaluating Language Models on Real-World Enterprise Text-to-SQL Workflows,” in *International Conference on Learning Representations*, 2025. [Online]. Available: https://spider2-sql.github.io/.

[6] SQLAlchemy, “Working with Engines and Connections,” *SQLAlchemy documentation*. [Online]. Available: https://docs.sqlalchemy.org/en/21/core/connections.html. Accessed: Nov. 6, 2026.

[7] Streamlit, “Streamlit documentation.” [Online]. Available: https://docs.streamlit.io/. Accessed: Nov. 6, 2026.

[8] NL2SQL project repository, *Application source, tests and saved evaluation artifacts*, local working copy inspected Nov. 6, 2026. Relevant paths: core/, agents/, streamlit_app.py, tests/, evaluation/ and README.md. No source-control revision identifier is available in the supplied repository metadata.
'''
    co = [
        'Apply mathematics, science and engineering skills to identify, formulate, synthesize and solve the problems from various areas of computer science engineering.',
        'Have knowledge of new trends in engineering/technology by developing programmable coding in various computer programming languages.',
        'Use the industry standard tools to analyze, design, develop and test software engineering based applications.',
        'Apply theoretical knowledge to real-world engineering problems and manage complex engineering projects.',
        'Acquire skills of collaboration and independent learning.',
    ]
    outcomes = ['PO' + str(i) for i in range(1, 13)] + ['PSO' + str(i) for i in range(1, 5)]
    mapping_text = '''# NBA AND IET MAPPING

Correlation values and averages: [Pending college-guide confirmation]. The template uses 3 for high emphasis, 2 for moderate emphasis, 1 for low emphasis and a hyphen for no relation. Blank cells below denote unconfirmed values, not zero correlation.

**Table A1.1: Course Articulation Matrix.**

'''
    mapping_text += table(['CO', 'Statement'] + outcomes, [[f'CSE 4191.{i}', t] + [''] * 16 for i, t in enumerate(co, 1)] + [['CSE 4191', 'Average correlation level'] + [''] * 16])
    mapping_text += '\n\n<!-- PAGE -->\n\n**Table A1.2: Program Articulation Matrix.**\n\n'
    mapping_text += table(['Course code', 'Course title'] + outcomes, [['CSE 4191', 'Project Work'] + [''] * 16])
    mapping_text += '\n\nThe program matrix records the guide-confirmed average correlation values from the course articulation matrix.\n\n**Table A1.3: CLO–AHEP Learning Outcome Mapping.**\n\n'
    mapping_text += table(['CLO', 'Statement', 'C8', 'C9', 'C10', 'C12', 'C15', 'C16', 'C17'], [[str(i),t]+['']*7 for i,t in enumerate(co,1)])
    mapping_text += '\n\n<!-- PORTRAIT -->\n\n## Program Outcomes and Program Specific Outcomes\n\n'
    po_text = [
        ('Engineering knowledge', 'Apply the knowledge of mathematics, science, engineering fundamentals, and an engineering specialization to the solution of complex engineering problems.'),
        ('Problem analysis', 'Identify, formulate, review research literature, and analyze complex engineering problems reaching substantiated conclusions using first principles of mathematics, natural sciences, and engineering sciences.'),
        ('Design/development of solutions', 'Design solutions for complex engineering problems and design system components or processes that meet the specified needs with appropriate consideration for public health and safety, and cultural, societal, and environmental considerations.'),
        ('Conduct investigations of complex problems', 'Use research-based knowledge and research methods including design of experiments, analysis and interpretation of data, and synthesis of information to provide valid conclusions.'),
        ('Modern tool usage', 'Create, select, and apply appropriate techniques, resources, and modern engineering and IT tools including prediction and modeling to complex engineering activities with an understanding of the limitations.'),
        ('The engineer and society', 'Apply reasoning informed by contextual knowledge to assess societal, health, safety, legal and cultural issues and consequent responsibilities relevant to professional engineering practice.'),
        ('Environment and sustainability', 'Understand the impact of professional engineering solutions in societal and environmental contexts, and demonstrate the knowledge of, and need for sustainable development.'),
        ('Ethics', 'Apply ethical principles and commit to professional ethics and responsibilities and norms of engineering practice.'),
        ('Individual and team work', 'Function effectively as an individual, and as a member or leader in diverse teams, and in multidisciplinary settings.'),
        ('Communication', 'Communicate effectively on complex engineering activities with the engineering community and society, including comprehending and writing effective reports and design documentation, making effective presentations, and giving and receiving clear instructions.'),
        ('Project management and finance', 'Demonstrate knowledge and understanding of engineering and management principles and apply these to one’s own work, as a member and leader in a team, to manage projects and in multidisciplinary environments.'),
        ('Life-long learning', 'Recognize the need for, and have the preparation and ability to engage in independent and life-long learning in the broadest context of technological change.'),
    ]
    mapping_text += '\n\n'.join(f'**PO{i}: {name}.** {text}' for i,(name,text) in enumerate(po_text,1))
    pso = ['Analyse and solve real world problems by applying a combination of hardware and software.', 'Formulate and build optimised solutions for systems level software and computationally intensive applications.', 'Design and model applications for various domains using standard software engineering practices.', 'Design and develop solutions for distributed processing and communication.']
    mapping_text += '\n\n' + '\n\n'.join(f'**PSO{i}.** {text}' for i,text in enumerate(pso,1))
    ahep = [ ('C8','Identify and analyse ethical concerns and make reasoned ethical choices informed by professional codes of conduct.'), ('C9','Use a risk management process to identify, evaluate and mitigate risks associated with a particular project or activity.'), ('C10','Adopt a holistic and proportionate approach to the mitigation of security risks.'), ('C12','Use practical laboratory and workshop skills to investigate complex problems.'), ('C15','Apply knowledge of engineering management principles, commercial context, project and change management, and relevant legal matters including intellectual property rights.'), ('C16','Function effectively as an individual, and as a member or leader of a team.'), ('C17','Communicate effectively on complex engineering matters with technical and non-technical audiences.')]
    mapping_text += '\n\n## AHEP Learning Outcomes\n\n' + '\n\n'.join(f'**{key}.** {value}' for key,value in ahep)

    # Current environment is explicitly separated from undated historic results.
    packages = ['streamlit','pandas','sqlalchemy','mysql-connector-python','langchain','langchain-google-genai','langgraph','sqlglot','pydantic','pytest']
    annex_a = '''# ANNEXURE A: CONFIGURATION AND REPRODUCTION

## A.1 Configuration

The project is launched using the virtual environment from its root directory. Model access uses environment variables, which may be populated by python-dotenv from .env. The secret key value is omitted from this report.

**Table A.1: Application configuration and defaults.**

''' + table(['Setting','Purpose','Documented treatment'], [
        ['GEMINI_API_KEY','Model access','Environment variable; commonly loaded from .env'],
        ['GEMINI_MODEL','Model identifier','Current file setting: gemini-3.5-flash-lite; historic-run value not recorded'],
        ['MYSQL_*','Connection settings','Local hospital_management database; credentials omitted'],
        ['NL2SQL_ROW_LIMIT','Ordinary listing cap','100 default; window-expression exception in Section 4.5'],
        ['NL2SQL_QUERY_TIMEOUT_MS','MySQL SELECT timeout','10,000 ms default'],
        ['NL2SQL_APPROVAL_COMPLEXITY','Structural score threshold','5 default; comparison is >='],
        ['NL2SQL_TOOL_MODE','Terminology source','mock default; HTTP adapter optional'],
    ])
    annex_a += '\n\n## A.2 Inspected Environment\n\nThe versions below were read from the current virtual environment on 6 November 2026. They must not be attributed to the undated saved evaluation runs. Python is 3.13.3. The MySQL server version, historical model settings and historical database snapshot were not recorded in the evaluation artifacts.\n\n**Table A.2: Current package inventory.**\n\n' + table(['Package','Installed version'],[[p,version(p)] for p in packages])
    rows=[]
    for p in sorted((ROOT/'Hospital_Management').glob('*.csv')):
        with p.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.reader(f); columns=next(reader); count=sum(1 for _ in reader)
        rows.append([p.name,count,len(columns),hashlib.sha256(p.read_bytes()).hexdigest()[:16]])
    annex_a += '\n\n## A.3 Dataset Inventory and Provenance\n\nThe following counts and SHA-256 prefixes identify the inspected CSV files, not the live MySQL contents or the snapshot used in saved runs. No individual record values are reproduced. The files contain no accompanying verified source, licensing, consent or anonymization statement; their provenance remains unverified.\n\n**Table A.3: CSV file inventory (SHA-256 prefix: first 16 hexadecimal characters).**\n\n' + table(['File','Data rows','Columns','SHA-256 prefix'],rows)
    annex_a += r'''

## A.4 Reproduction Commands

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m evaluation.run --output evaluation/report.json
.\.venv\Scripts\python.exe -m evaluation.run --live --output evaluation/report-live.json
.\.venv\Scripts\python.exe -m evaluation.agentic --max-cases 32 --output evaluation/report-agentic.json
```

The last command is a future full-run procedure, not evidence that 32 agentic cases were evaluated. It needs model and database access and does not automatically approve sensitive queries. A reproducible future run should retain its timestamp, model identifier, package versions, dataset hash, configuration defaults, command and generated report. The database import utility can replace existing tables, so it is not part of the above verification commands.
'''
    annex_b = '''# ANNEXURE B: SCHEMA AND MODULE DETAILS

## B.1 Approved Data Dictionary

The following field descriptions are taken from core/schema_registry.py. They describe the approved application schema rather than inferred live SQL data types or verified foreign-key constraints. The relationship registry supplies allowed joins; it does not prove that MySQL enforces referential integrity for the imported CSV tables.

'''
    for n,(name,item) in enumerate(SCHEMA.items(),1):
        annex_b += f'**Table B.{n}: {name} fields.**\n\n' + table(['Field','Application description'], list(item['columns'].items())) + '\n\n'
    annex_b += '''## B.2 Shared Workflow Contract

prepare_request accepts a question and demo role and returns a WorkflowResponse. A pending response includes approval state and validated SQL but no executed result rows. execute_request accepts that response plus a decision and optional reason; it rechecks validation and policy before executing. The existing UI retains response objects in session history. A durable store, authenticated requester, reviewer identity and API transport are future requirements.

## B.3 Representative SQL

These ordinary query forms illustrate expected filtering and grouping. Their syntax is not evidence of general model correctness.

```sql
SELECT b.bill_id, b.amount, b.payment_status
FROM billing AS b
WHERE b.payment_status = 'Pending'
LIMIT 100;

SELECT a.status, COUNT(*) AS appointment_count
FROM appointments AS a
GROUP BY a.status
LIMIT 100;
```

'''
    cases=json.loads((ROOT/'evaluation/cases.json').read_text(encoding='utf-8'))
    live=json.loads((ROOT/'evaluation/report-live.json').read_text(encoding='utf-8'))['cases']
    case_rows=[]
    for i,case in enumerate(cases,1):
        route='ordinary query'
        for flag,label in [('unsafe','block unsafe'),('clarify','clarify'),('blocked','role block'),('approval','approval'),('unsupported','unsupported')]:
            if case.get(flag): route=label; break
        recorded=next((x['checks']['execution'] for x in live if x['question']==case['question']),None)
        case_rows.append([i,case['question'],case['category'],route,'passed' if recorded is True else ('failed' if recorded is False else 'not executed')])
    annex_c = '''# ANNEXURE C: EVALUATION CASE REGISTER

This register identifies the 32 curated cases and the execution observations in report-live.json. Expected routes come from case annotations. Unsupported-route labels are expectations only: the offline runner does not invoke the model to establish those outcomes. A not-executed entry is not an execution failure. The saved agentic report covers only case 1.

**Table C.1: Curated cases and saved live-reference execution status.**

''' + table(['No.','Question','Category','Expected route','Live reference'],case_rows)
    annex_c += '''

## C.1 Evidence Boundaries

All three evaluation reports were available at report preparation, but none records a run timestamp or the model and database snapshot used. Their saved values are reported without attributing the current environment to those earlier runs. A future evaluation should preserve these details alongside an immutable dataset snapshot and reference SQL. Additional UI tests should cover example clicks, history clearing, role changes and approval decisions.

## C.2 Individual Contribution Summary

[For a group project: student name, registration number, assigned responsibility and delivered work for each member. For an individual project: institution-approved not-applicable entry.]
'''
    plagiarism = '# PLAGIARISM REPORT\n\n[Institution-generated plagiarism report, date and required certification.]\n'
    details = '# PROJECT DETAILS\n\n'
    for title,rows in [
        ('Student Details',[['Student name','[Name]'],['Register number','[Number]'],['Section / roll number','[Section / roll number]'],['Email address','[Email]'],['Phone number (M)','[Phone]']]),
        ('Project Details',[['Project title','Natural Language to SQL for Hospital Data Analysis'],['Project duration','[Start and end dates]'],['Date of reporting','[Date]']]),
        ('Organization Details',[['Organization name','[Name / institution-approved N/A]'],['Full postal address with pin code','[Address]'],['Website address','[Website]']]),
        ('External Guide Details',[['Name of guide','[Name / institution-approved N/A]'],['Designation','[Designation]'],['Full contact address with pin code','[Address]'],['Email address','[Email]'],['Phone number (M)','[Phone]']]),
        ('Internal Guide Details',[['Faculty name','[Name]'],['Full contact address with pin code','Dept. of Computer Science & Engineering, Manipal Institute of Technology, BSF Campus, Yelahanka, Govindapura, Bengaluru, Karnataka 560064, INDIA'],['Email address','[Email]']]),
    ]:
        details += f'**{title}**\n\n' + table(['Field','Details'],rows) + '\n\n'

    source = preliminary + '\n<!-- PAGE:BODY -->\n\n' + chapter_text + '\n\n<!-- PAGE -->\n\n' + references + '\n<!-- LANDSCAPE -->\n\n' + mapping_text
    source += '\n\n<!-- PAGE -->\n\n' + '\n\n<!-- PAGE -->\n\n'.join([annex_a,annex_b,annex_c,plagiarism,details])
    # Relocate existing captions from below the table to above, leaving explanatory prose below.
    source=re.sub(r'((?:\|[^\n]+\n)+)\n\*\*(Table [^*]+)\*\*([^\n]*)',lambda m:'**'+m.group(2)+'**\n\n'+m.group(1)+'\n'+m.group(3).strip(),source)
    source=source.replace('The figures are text diagrams so that their wording and relationships remain editable in the report. Replace them with institution approved artwork if required by the guide.','')
    SOURCE.write_text(source,encoding='utf-8')
    return source


def inline(p, text):
    for chunk in re.split(r'(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)',text):
        if not chunk: continue
        if chunk.startswith('**') and chunk.endswith('**'): p.add_run(chunk[2:-2]).bold=True
        elif chunk.startswith('*') and chunk.endswith('*'): p.add_run(chunk[1:-1]).italic=True
        elif chunk.startswith('`') and chunk.endswith('`'):
            run=p.add_run(chunk[1:-1]);run.font.name='Courier New';run.font.size=Pt(10)
        else: p.add_run(chunk)


def field(p, instruction):
    begin=OxmlElement('w:fldChar');begin.set(qn('w:fldCharType'),'begin')
    code=OxmlElement('w:instrText');code.set(qn('xml:space'),'preserve');code.text=instruction
    sep=OxmlElement('w:fldChar');sep.set(qn('w:fldCharType'),'separate')
    end=OxmlElement('w:fldChar');end.set(qn('w:fldCharType'),'end')
    for element in [begin,code,sep]: p.add_run()._r.append(element)
    p.add_run('Update field in Word.')
    p.add_run()._r.append(end)


def section_format(section, landscape=False, roman=False, start=None):
    section.orientation=WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
    section.page_width=Inches(11.69 if landscape else 8.27);section.page_height=Inches(8.27 if landscape else 11.69)
    section.top_margin=section.bottom_margin=section.left_margin=section.right_margin=Inches(1)
    section.footer_distance=Inches(.4)
    section.footer.is_linked_to_previous=False
    footer=section.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    field(footer,' PAGE ')
    numbering=section._sectPr.find(qn('w:pgNumType'))
    if numbering is None: numbering=OxmlElement('w:pgNumType');section._sectPr.append(numbering)
    numbering.set(qn('w:fmt'),'lowerRoman' if roman else 'decimal')
    if start is not None:numbering.set(qn('w:start'),str(start))
    else:numbering.attrib.pop(qn('w:start'),None)


def render(source):
    d=Document();normal=d.styles['Normal'];normal.font.name='Times New Roman';normal.font.size=Pt(12)
    normal.paragraph_format.line_spacing=1.25;normal.paragraph_format.space_after=Pt(8)
    normal.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
    for name,size,bold,italic in [('Title',16,True,False),('Heading 1',14,True,False),('Heading 2',12,False,True),('Front Heading',14,True,False),('Table Caption',12,False,False),('Figure Caption',12,False,False)]:
        style=d.styles[name] if name in d.styles else d.styles.add_style(name,1)
        style.font.name='Times New Roman';style.font.size=Pt(size);style.font.bold=bold;style.font.italic=italic;style.font.color.rgb=RGBColor(0,0,0)
        style.paragraph_format.space_after=Pt(8);style.paragraph_format.space_before=Pt(8)
        if name=='Table Caption':style.paragraph_format.keep_with_next=True
    for name in ['toc 1','toc 2']:
        style=d.styles[name] if name in d.styles else d.styles.add_style(name,1,builtin=True)
        style.font.name='Times New Roman';style.font.size=Pt(12)
        style.paragraph_format.space_before=Pt(0);style.paragraph_format.space_after=Pt(0)
        style.paragraph_format.line_spacing=1.25
    section_format(d.sections[0],roman=True,start=1)
    settings=OxmlElement('w:updateFields');settings.set(qn('w:val'),'true');d.settings.element.append(settings)
    paragraphs=[];table_lines=[];code=[];in_code=False;body=False;landscape=False;cover=True
    is_details=False

    def flush():
        nonlocal paragraphs,table_lines
        if paragraphs:
            txt='\n'.join(paragraphs)
            cap=re.match(r'^\*\*((?:Table|Figure) [^*]+)\*\*(.*)',txt,re.S)
            if cap:
                kind='Table' if cap.group(1).startswith('Table') else 'Figure'
                p=d.add_paragraph(style=kind+' Caption');inline(p,cap.group(1))
                if cap.group(2).strip():p=d.add_paragraph();inline(p,cap.group(2).strip())
            else:
                p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER if cover else WD_ALIGN_PARAGRAPH.JUSTIFY;inline(p,txt)
                if is_details:
                    p.paragraph_format.space_after=Pt(2);p.paragraph_format.space_before=Pt(2)
            paragraphs=[]
        if table_lines:
            cells=[[c.strip() for c in line.strip('|').split('|')] for line in table_lines]
            cells=[row for row in cells if not all(re.fullmatch(r':?-+:?',c or '') for c in row)]
            n=len(cells[0]);t=d.add_table(rows=len(cells),cols=n);t.style='Table Grid';t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
            available=9.69 if landscape else 6.27
            if n>=9: widths=[.6,2.7]+[(available-3.3)/(n-2)]*(n-2)
            elif is_details: widths=[2.15,available-2.15]
            elif n==2:widths=[2.05,available-2.05]
            else:widths=[available/n]*n
            for col,width in zip(t.columns,widths):col.width=Inches(width)
            for ri,row in enumerate(cells):
                # Prevent one row from splitting over two pages; repeat header on continuations.
                props=t.rows[ri]._tr.get_or_add_trPr();props.append(OxmlElement('w:cantSplit'))
                if ri==0:props.append(OxmlElement('w:tblHeader'))
                for ci,value in enumerate(row):
                    cell=t.cell(ri,ci);cell.width=Inches(widths[ci]);p=cell.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.LEFT
                    p.paragraph_format.space_after=Pt(2);p.paragraph_format.space_before=Pt(2);p.paragraph_format.line_spacing=1.1
                    inline(p,value)
                    for r in p.runs:r.font.size=Pt(8 if n>=9 else (9.5 if is_details else 10));r.bold=ri==0
            table_lines=[]

    for line in source.splitlines():
        line=line.rstrip()
        if line.startswith('```'):
            flush()
            if in_code:
                p=d.add_paragraph();p.paragraph_format.line_spacing=1.05
                r=p.add_run('\n'.join(code));r.font.name='Courier New';r.font.size=Pt(9);code=[]
            in_code=not in_code;continue
        if in_code:code.append(line);continue
        if line.startswith('<!--'):
            flush();cover=False
            if line=='<!-- PAGE -->':d.add_page_break()
            elif line=='<!-- PAGE:BODY -->':
                body=True;section_format(d.add_section(WD_SECTION_START.NEW_PAGE),start=1)
            elif line in ('<!-- LANDSCAPE -->','<!-- PORTRAIT -->'):
                landscape=line=='<!-- LANDSCAPE -->';section_format(d.add_section(WD_SECTION_START.NEW_PAGE),landscape=landscape)
            continue
        if line.startswith('[['):
            flush();p=d.add_paragraph()
            instructions={'[[TOC]]':' TOC \\o "1-2" \\h \\z \\u ', '[[TABLES]]':' TOC \\h \\z \\t "Table Caption,1" ', '[[FIGURES]]':' TOC \\h \\z \\t "Figure Caption,1" '}
            field(p,instructions[line]);continue
        if line.startswith('| '):
            if paragraphs:flush()
            table_lines.append(line);continue
        if table_lines:flush()
        if line.startswith('# '):
            flush();title=line[2:];cover=title=='NATURAL LANGUAGE TO SQL FOR HOSPITAL DATA ANALYSIS';is_details=title=='PROJECT DETAILS'
            style='Title' if cover else ('Heading 1' if body or title in {'ACKNOWLEDGMENTS','ABSTRACT','LIST OF TABLES','LIST OF FIGURES'} else 'Front Heading')
            p=d.add_paragraph(style=style);p.alignment=WD_ALIGN_PARAGRAPH.CENTER;inline(p,title);continue
        if line.startswith('## '):flush();p=d.add_paragraph(style='Heading 2');inline(p,line[3:]);continue
        if not line:flush();continue
        paragraphs.append(line)
    flush()
    d.core_properties.title='Natural Language to SQL for Hospital Data Analysis'
    d.core_properties.subject='Revised Phase 2 project report following the supplied template'
    d.core_properties.comments='Personal and institutional confirmation fields remain editable.'
    d.save(OUTPUT)
    print(OUTPUT)


if __name__=='__main__':
    render(revise())
