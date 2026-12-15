# Glossary

The project's shared terms. Code, documents and commands use these words with these meanings. M1's goal asks for this list.

## What the user owns

| Term | Meaning |
|---|---|
| **Task** | Something to do. Open or done, with an optional due date |
| **Event** | Something on the calendar, with a start, an end and a time zone for each |
| **Note** | Free text with a title |
| **Conversation** | An ordered set of messages between the user and an assistant |
| **Message** | One entry in a conversation |
| **Memory** | A fact the assistant has learned about the user, with its source (M7) |
| **Workflow** | A routine the user has defined (M9) |
| **Record** | Any of the above when stored. Has an ID, a version and timestamps |

## How the system works

| Term | Meaning |
|---|---|
| **Assistant** | An agent the user can talk to, such as the calendar assistant |
| **Tool** | An action an assistant may ask for. It calls a service |
| **Service** | Code that holds the business rules for one area (M3) |
| **Gateway** | The only route to LLM providers (M5) |
| **Boundary** | The folders the user allows the assistant to touch (M3) |
| **Job** | Work that runs in the background (M4) |

## Foundation (M1)

| Term | Meaning |
|---|---|
| **Home** | Folder holding settings, secrets and state. Default `%LOCALAPPDATA%\lda` |
| **Data folder** | Folder holding everything the user owns. The user chooses where it is |
| **Identity file** | `.lda-data.json` in the data folder. Holds the ID by which we recognise it |
| **State file** | `state.json` in home. Remembers which data folder we expect |
| **Setting** | A named value that changes behaviour |
| **Source** | Where a setting came from: override, environment, `.env`, file or default |
| **Profile** | A set of settings that belong together, such as "deep-work" in the seed data |
| **Live setting** | A setting that takes effect while the app is running |
| **Restart setting** | A setting that takes effect the next time the app starts |
| **Secret** | An API key or token. Never stored in `config.toml`, data, logs or run records |
| **Run** | One thing the user or system asked for, from start to finish, with a unique run ID |
| **Parent run** | The run that started another run |
| **Unfinished run** | A run with no end: it is still going, or the app was stopped |
| **Entry** | One line in a run's file |
| **Step** | A timed part of a run |
| **Log** | Messages for finding the cause of a problem |
| **Observability record** | Structured facts about a run: time, status, duration, cost |
| **Schema version** | Number saying which layout a record was saved in |
| **Upgrade step** | Code that turns a record of one version into the next |
