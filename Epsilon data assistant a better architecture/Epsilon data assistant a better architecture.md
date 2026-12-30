# Epsilon data assistant: a better architecture

Dec 30, 2026 · @payal

## Recommendation

Keep Flask and the single model call, and put a **metadata catalog** between Fabric and the chatbot. A separate sync job reads Fabric and writes the catalog. The web app reads only the catalog, so it holds no Fabric password.

Your core design is sound: the model picks names and code writes the data-location answers. The weak parts are around it: sign-in, descriptions, startup loading and testing.

| Use | For |
| --- | --- |
| Scheduled sync job with a service principal | Reading table and column names from Fabric |
| SQLite file as the catalog | Names, types, descriptions and synonyms, keyed by table and column |
| Exact-name lookup in code | Questions such as “What is PROJECT\_CODE?”, with no model call |
| One structured model call (`gpt-6-luna`, as now) | Questions in everyday words |
| A set of real test questions | Deciding every later change |

**Leave out for now:** MCP, a vector database, an agent framework and SQL generation. None of them fixes a problem found in this code.

## Problems in the current code

The first three can stop the app or its setup check from working. These come from reading the files; nothing was run against Fabric or OpenAI.

| Problem | Where | Fix |
| --- | --- | --- |
| The check script tests `EPSILON_SERVER`, `EPSILON_DB`, `DB_USERNAME`, `DB_PASSWORD`, but the connection reads `FABRIC_SERVER`, `FABRIC_DATABASE`, `FABRIC_USER`, `FABRIC_PASSWORD` | `check_fabric.py`, `Fabric_db.py` | Use the `FABRIC_` names in both |
| `pyodbc` is not listed | `requirements.txt` | Add it |
| Username and password sign-in is [deprecated and may fail where MFA is enforced](https://learn.microsoft.com/en-us/sql/connect/odbc/using-azure-active-directory?view=sql-server-ver17) | `Fabric_db.py` | Use `ActiveDirectoryServicePrincipal`, or a managed identity on Azure |
| No sign-in and no rate limit | `/chat` in `app.py` | Add both before sharing |
| One description applies to every column with that name | `MEANINGS` | Key by database, schema, table and column |
| Schema is read at startup, so a Fabric outage stops the app and new tables wait for a restart | `load_schema` | Move to the sync job |
| Columns past 5,000 per database are dropped without a warning | `load_schema` | Read in pages |
| Every `.txt`, `.md` and `.csv` file in `data/` goes to OpenAI | `DOCS` | Load one reviewed description file |

⚠️ Your architecture notes list a `SELECT`-only check, rate limit, audit log, “Why” line and SQL filter. None of these is in the attached `app.py` or `Fabric_db.py`. Either these files are older than the notes, or those guardrails still need building.

## Target architecture

![Diagram: The web app reads a catalog and never connects to Fabric (target architecture · request path and sync path)](images/chart-da6f896be6c27823.png)

*The text below describes the image above and may be incomplete or inexact.*

+ For each question · On a schedule
+ Browser chat · Same page as today
+ Sign-in, rate limit, input checks · Flask
+ Exact table or column name? · Yes: skip the model and write the answer · No: continue
+ Model picks matching names · Small catalog: send all of it · Large catalog: keyword search first
+ Code checks names and writes the answer (highlighted) · Unknown names are dropped · Table, column and description
+ Log and feedback · Matched names, misses, thumbs up or down
+ Fabric metadata · Names and types, no rows
+ Sync job · Service principal · Keeps the old copy if it fails
+ Catalog (SQLite) (highlighted) · Names, types, descriptions · Synonyms from your team
+ Browser chat → Sign-in, rate limit, input checks
+ Sign-in, rate limit, input checks → Exact table or column name?
+ Exact table or column name? → Model picks matching names
+ Model picks matching names → Code checks names and writes the answer
+ Code checks names and writes the answer → Log and feedback
+ Exact table or column name? → Code checks names and writes the answer
+ Fabric metadata → Sync job
+ Sync job → Catalog (SQLite)
+ Catalog (SQLite) → Exact table or column name?
+ Catalog (SQLite) → Model picks matching names

Both paths meet only at the catalog, so a Fabric outage or a paused capacity leaves the chatbot working on the last copy.

**Code layout:** `sync_catalog.py` (the only file that connects to Fabric), `catalog.py` (load and search), `assistant.py` (model call and reply), `app.py` (routes, sign-in, limits). Move `Fabric_db.py` out of `data/`.

**Permissions for the service principal:** share each warehouse with [connect-only Read, without ReadData](https://learn.microsoft.com/en-us/fabric/data-warehouse/share-warehouse-manage-permissions), and keep it out of workspace roles. Then grant `VIEW DEFINITION` on the schemas it should list. This should expose names but not rows; test that the names appear and that a `SELECT` is refused.

## Options compared

The catalog design fits a bot that says where data lives. Change course only if the goal changes.

| Option | What you gain | What it costs | Verdict |
| --- | --- | --- | --- |
| Catalog plus one model call | Fast, cheap, no live Fabric link in the web app | A sync job to run | **Build this** |
| Add keyword search (SQLite FTS5) | Smaller prompts on large schemas | A search can miss the right column | Add when tests or prompt size call for it |
| Add embeddings or a vector database | Matches different wording | More parts and another index to refresh | Only if synonyms and keyword search still miss |
| Tool-calling agent or MCP server | The model or other clients can search the schema | More calls, another service, more to secure | Wait for a second client |
| [Fabric data agent](https://sparklesolutions.ee/en/insights/fabric-data-agent/) | Microsoft’s ready-made chat that queries data under each user’s permissions | [Paid F2 or P1 capacity](https://avantiico.com/fabric-data-agents/); it returns data, not just locations | Consider if people want the actual numbers |

**You probably do not need search yet.** Assuming about 20 tokens per column name, 5,000 columns is about 100,000 tokens. At [$0.10 per million input tokens](https://swapbiswas.com/blog/gpt-6-pricing/), that is about $0.01 a question, or less when the prompt is cached. A [2024 study](https://arxiv.org/abs/2408.07702) also found that strong models can do well with the full schema when it fits. It tested SQL generation, so check this on your own questions.

## Build order and testing

Fix what is broken first, then measure before adding anything.

1. **Make it run.** Fix the variable names and requirements, switch to a service principal, and make one real Fabric call and one real model call.
2. **Split off the catalog.** Write the sync job and have the app read SQLite. Get approval to send schema names and descriptions to OpenAI.
3. **Make it safe to share.** Add sign-in, a rate limit and logging.
4. **Write the test set.** Collect 30 to 50 real questions, each with the correct table and column. Include some with no answer.
5. **Improve descriptions.** Add meanings and synonyms where the tests fail. Then try keyword search if needed.

| Measure | Suggested target before wider use |
| --- | --- |
| Correct column in the top 3 | 90% or more |
| Questions with no answer that get “not found” | 90% or more |
| Made-up names shown | None |
| Typical reply time | Under 3 seconds |

Run the test set again after any change to the model, prompt, descriptions or search. A name that exists can still be the wrong column, and only these tests will show how often.
