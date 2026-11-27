# VOYAGER --- Local Knowledge Harvester

## Agent Onboarding & Project Handoff

**Document purpose:** Bring any coding/research agent up to date before
it works inside `research/`. **Project:** VOYAGER (Godot 4) **Current
project root:** `E:\Krillion\voyager-godot\` **Current status:** R1
infrastructure is in progress. Logging test passed; this README is being
added because the previous README was missing. The complete R1 file list
has not yet been re-verified. R2 is **not authorized**.

------------------------------------------------------------------------

## 1. What VOYAGER is

VOYAGER is a space-exploration rarity-trivia game inspired by
Krillion.io.

The player answers a question by entering a valid answer. Rarer accepted
answers earn more points and move the player's ship farther through a
progression anchored to real astronomical objects. The broader game
vision includes:

-   **Daily Expedition:** a shared daily challenge.
-   **Personal Exploration:** persistent exploration and discoveries.
-   **Zen Mode:** relaxed exploration without questions, timers, or
    competition.

The game needs a large, varied, carefully reviewed pool of interesting
questions and defensible answer sets. The research harvester exists to
help build that content.

## 2. Purpose of this research folder

`research/` is a **separate, local-first knowledge-acquisition and
research pipeline** for VOYAGER.

Its job is to collect, normalize, preserve, organize, and export factual
knowledge that can later be examined by humans and AI agents to discover
good question ideas and build reliable answer pools.

It is not the game runtime, and it must not directly modify gameplay
data or code unless the project owner explicitly authorizes a later
integration task.

The goal is not simply to download an encyclopedia. The goal is to build
a reusable, relationship-rich knowledge base that can support
interesting questions across domains.

Examples of useful knowledge: - Europa is a natural satellite of
Jupiter. - Jupiter is a planet in the Solar System. - Galileo Galilei is
associated with the discovery of Jupiter's four largest moons. - A
record should preserve where its facts came from, not just the final
text.

Relationships and provenance matter because isolated entity names are
much less useful for generating varied, cross-domain questions.

## 3. Roles and decision authority

Follow this chain of responsibility:

  -----------------------------------------------------------------------
  Role                                Responsibility
  ----------------------------------- -----------------------------------
  **User / Project Owner**            Final authority. Approves scope,
                                      architecture, implementation
                                      stages, and milestone closure.

  **ChatGPT --- Lead Designer /       Owns product intent,
  Foreman**                           research-pipeline architecture
                                      review, scope control, milestone
                                      approvals, agent prompts, and
                                      quality review.

  **OpenCode --- Implementation       Implements only the explicitly
  Agent**                             approved task and files. Inspects
                                      the repository, explains changes,
                                      runs permitted tests, and reports
                                      results.

  **Claude --- Independent Reviewer** Optional second-opinion review of
                                      architecture, code, data quality,
                                      and implementation risks.

  **DeepSeek --- Godot Technical      Primarily supports Godot gameplay
  Mentor**                            implementation and instruction. It
                                      is not required for
                                      research-pipeline work.
  -----------------------------------------------------------------------

### Authority rules for implementation agents

1.  Do not independently change the approved architecture.
2.  Do not expand the task or move to the next milestone without
    explicit approval from the project owner.
3.  Do not modify files outside the authorized scope.
4.  Do not claim a test passed unless it was actually run; report the
    exact command and result.
5.  Do not claim a file was created or modified unless the filesystem
    confirms it.
6.  If an architecture conflict, ambiguous requirement, or data-quality
    concern appears, stop and report it rather than silently choosing a
    design.
7.  Never modify the original web prototype as part of this
    research-folder work.
8.  Do not edit Godot gameplay files or existing game datasets unless a
    task explicitly authorizes it.

## 4. Repository boundaries

The Godot project is located at:

`E:\Krillion\voyager-godot\`

The original web prototype is located at:

`E:\Krillion\voyager\`

**The original web project must remain untouched.**

The research pipeline lives inside the Godot project under:

`E:\Krillion\voyager-godot\research\`

Keep research implementation, temporary downloads, raw responses,
databases, logs, and exports inside the research area unless the owner
explicitly approves another location.

The research pipeline is a separate workstream from gameplay milestones.
Do not assume that progress in one completes or authorizes work in the
other.

## 5. Approved architecture decisions

These decisions have already been reviewed and should be treated as
constraints unless the project owner explicitly changes them.

### 5.1 Canonical storage

-   SQLite is intended to be the canonical source of truth for collected
    entities and their relationships.
-   JSONL and CSV exports should be **regenerated from SQLite**, not
    maintained as independent append-only sources of truth.
-   This allows exports to be rebuilt, metadata corrected, and
    interrupted runs resumed without accumulating duplicate records.

### 5.2 Entity identity and categories

A single real-world entity may belong to multiple categories.

-   Do not use a schema where `stable_id` alone as the primary key
    prevents an entity from appearing in multiple categories.
-   Preferred design: one canonical entity table plus an entity-category
    association table.
-   A simpler composite `(stable_id, category)` design is possible only
    if the owner approves the trade-off.

### 5.3 Relationships and provenance

Preserve structured relationships between entities where available, as
well as source/provenance information.

Do not reduce the database to a flat list of names and descriptions.
Provenance is important because Wikidata and other source statements can
be incomplete or incorrect and will need review.

### 5.4 Wikidata identifiers must be verified

Known identifiers:

  Wikidata ID   Meaning
  ------------- ----------------------------------
  `Q6256`       Country
  `Q3624078`    Sovereign state --- **not** city
  `Q515`        City
  `Q16521`      Taxon
  `Q11344`      Chemical element
  `Q634`        Planet
  `Q2537`       Natural satellite
  `Q2095`       Food
  `Q7462`       Song dynasty --- **not** food

Verify every additional class/property identifier against its actual
Wikidata item before adding it to configuration or query logic. Never
infer an identifier's meaning from memory or a guessed label.

### 5.5 Python and Windows

-   The target environment is Windows 11.
-   Python is not guaranteed to be preinstalled on Windows.
-   Documentation must explain how to install Python and verify it from
    PowerShell (for example, `python --version`).
-   Standard-library-only Python is preferred initially to reduce
    dependencies, unless an approved task justifies otherwise.

### 5.6 Data volume and completeness

-   Initial target: up to 500 entities per category, configurable.
-   This is an initial collection cap, **not a claim of completeness**.
-   A target count must never be presented as proof that all relevant
    entities were collected.

## 6. Wikidata / WDQS operational constraints

Any future network collector must be polite, resumable, and compliant
with the source's usage guidance.

Important constraints already identified for the Wikidata Query Service
(WDQS):

-   Query execution has a 60-second deadline.
-   Service usage is rate-limited; avoid rapid repeated requests.
-   Do not run parallel WDQS requests from this collector.
-   Respect HTTP `429` responses and the `Retry-After` header.
-   Use small, deterministic batches.
-   Save checkpoints after successful batches so interrupted work can
    resume.
-   Use a meaningful descriptive User-Agent. Do not invent a contact
    email or claim a contact address that the project owner has not
    supplied.
-   Prefer deterministic ordering and stable-ID continuation/checkpoint
    logic over fragile OFFSET-only pagination.
-   Log requests, retries, failures, and checkpoints sufficiently for
    later diagnosis.

Before implementing a collector, inspect current official
Wikidata/Wikimedia guidance. Do not assume old rate-limit details are
permanent; verify current policy when R2 begins.

## 7. Approved milestone roadmap

The roadmap is staged. **Only R1 has been authorized so far.**

  -----------------------------------------------------------------------
  Milestone               Scope                   Authorization
  ----------------------- ----------------------- -----------------------
  **R1**                  Folder skeleton,        Authorized;
                          configuration, README,  verification still
                          `.gdignore`,            incomplete
                          paths/logging, CLI      
                          entry point, root       
                          `.gitignore`            

  **R2**                  HTTP layer, caching,    Not authorized
                          rate limiting,          
                          policy-compliant        
                          requests                

  **R3**                  Canonical SQLite entity Not authorized
                          store, category         
                          relationships,          
                          checkpoints             

  **R4**                  Geography collector as  Not authorized
                          the first end-to-end    
                          collector               

  **R5**                  Five additional         Not authorized
                          collectors              

  **R6**                  Rebuildable JSONL/CSV   Not authorized
                          exports                 

  **R7**                  Documentation, Git      Not authorized
                          hygiene,                
                          promotion/review        
                          workflow                
  -----------------------------------------------------------------------

Geography may eventually include countries, cities, rivers, mountains,
islands, and other reliably classifiable entities. Do not implement this
until its milestone is authorized.

NASA data integration has been deferred until astronomy coverage from
the initial sources has been evaluated.

## 8. Current R1 status

The approved R1 file list is:

``` text
research/
├── README.md
├── .gdignore
├── config/
│   ├── categories.json
│   └── collector.json
├── scripts/
│   ├── paths.py
│   ├── logging_setup.py
│   └── main.py
└── logs/                 # runtime output; verify actual ignore policy
```

Root project file: - `.gitignore` --- extend the existing root ignore
file; do not replace it blindly.

### Known test result

The user ran the dummy command:

``` powershell
python research\scripts\main.py collect
```

The command successfully created a log file in `research/logs/`. This
confirms the logging path was exercised successfully.

Running:

``` powershell
python research\scripts\main.py --help
```

does not necessarily create a log file. `argparse` handles `--help` and
exits before normal application initialization; this is expected.

### What remains before R1 can close

-   Create/verify `research/README.md`.
-   Verify every file in the approved R1 list exists and is accurate.
-   Verify root `.gitignore` was extended correctly.
-   Confirm no collectors, network requests, or gameplay modifications
    were introduced during R1.

**R1 is not officially closed yet. R2 must not begin until the owner
reviews and closes R1.**

## 9. Working protocol for OpenCode

At the start of a task:

1.  Read this README completely.
2.  Inspect the actual repository and relevant files.
3.  Report the current state and any discrepancy between this handoff
    and the filesystem.
4.  Restate the exact authorized scope and list the files that would be
    changed.
5.  Wait for approval if the task has not already been explicitly
    authorized.

During implementation:

-   Make the smallest coherent change that satisfies the approved task.
-   Keep unrelated work out of the change.
-   Avoid destructive edits and broad refactors.
-   Do not silently overwrite user data, raw source responses,
    databases, or configuration.
-   Explain meaningful design choices briefly so the owner can learn and
    review them.

At completion, report:

1.  Exact files created, modified, and deleted.
2.  What changed in each file.
3.  Commands actually run.
4.  Test results, including failures and warnings.
5.  Any manual steps the owner must perform in Godot, PowerShell, or
    another tool.
6.  Known limitations and unresolved questions.
7.  Confirmation that no out-of-scope files were changed.

Do not advance to the next milestone automatically.

## 10. First task for the incoming agent

**Do not start R2.**

First, inspect the `research/` folder and the root `.gitignore`. Confirm
which R1 files actually exist. The logging test has already passed, but
the README was reported missing.

Then create or complete **only** `research/README.md`, if it is still
missing, and report the exact result. Do not modify other files during
this task.

After the owner verifies the R1 deliverables, wait for explicit
authorization before implementing R2.

------------------------------------------------------------------------

**End of handoff.**
