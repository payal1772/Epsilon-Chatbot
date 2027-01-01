# Epsilon data assistant

Tells users which table and column holds their data.

## Layout

    app.py                      start the web app
    epsilon/
      config.py                 .env, file paths
      audit.py                  write and read audit.log
      web/
        routes.py               the chat page and /chat
        security.py             sign-in and rate limit
        templates/, static/     the front end
      chat/
        service.py              chooses how to answer
        quick.py                greetings and fixed questions
        metadata_questions.py   "what is this table/column for?"
        llm.py                  Azure OpenAI call and prompt
        replies.py              reply texts and formatting
      catalog/
        store.py                read and write catalog.db
        descriptions.py         read data/descriptions.csv
        catalog.py              name lookup
        loader.py               reload when files change
        search.py               pick relevant tables for the model
      fabric/
        client.py               the only Fabric connection
        guard.py                read-only rules
        metadata.py             description table queries
    scripts/                    command-line tools

## Run (from this folder)

    pip install -r requirements.txt
    python -m scripts.sync_catalog     # build catalog.db
    python app.py                      # http://localhost:5000
    python -m scripts.run_eval         # score tests/questions.csv
    python -m scripts.usage_report     # token use
    python -m scripts.check_access     # check the login is read-only

`.env`, `catalog.db`, `audit.log`, `data/` and `tests/` stay in this folder.
