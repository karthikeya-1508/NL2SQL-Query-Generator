# NL2SQL Agent Skill Files

This folder contains instruction files for the agents in the NL2SQL project.
Each file is written so it can be loaded as a system prompt or developer prompt
for a LangChain/LangGraph node.

Recommended workflow order:

1. `rewrite_agent.md`
2. `table_selection_agent.md`
3. `sql_generation_agent.md`
4. `sql_validation_agent.md`
5. `sql_execution_agent.md`
6. `final_response_agent.md`

Every agent must also receive `shared_context.md` because it contains the
database schema, table relationships, naming rules, and safety rules.

The SQL Generation Agent must additionally receive
`sql_generation_playbook.md`. That playbook contains reusable MySQL query
patterns, join recipes, aggregation examples, sorting rules, and common mistake
warnings.

The main design rule is simple:

Each agent should do one job, return structured output, and never silently do
another agent's responsibility.
