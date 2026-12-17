# My GenAI learning projects

This page lists the projects I'm building while I learn Generative AI, Retrieval-Augmented Generation (RAG) and agentic AI. They are **learning projects, not finished products.** Most of the code is still stubs: each function has a description and tests, but no working logic yet. Writing that logic is the learning.

All repositories are public, in the GitHub account [sidddataanalytics](https://github.com/sidddataanalytics).

---

## The projects

| Repository | What it's for | Current status |
|---|---|---|
| [genai-learning-lab](https://github.com/sidddataanalytics/genai-learning-lab) | A RAG learning project that answers questions about public banking-regulation documents. | **One step works:** downloading the documents and turning them into text. Every other step is a tested stub with a guide: chunking, embedding, retrieval, the answer step, a command line, evaluation, guardrails, hybrid search, a usage and cost log, agent memory, structured-output validation, and tools plus an agent. |
| [sql-agent-lab](https://github.com/sidddataanalytics/sql-agent-lab) | A learning project for a text-to-SQL agent: you ask a question in plain words and the agent writes the SQL. | Stubs and tests, with synthetic (made-up) data. Not implemented yet. |
| [dq-agent-lab](https://github.com/sidddataanalytics/dq-agent-lab) | A learning project for data-quality rules, and an agent that works with them. | Stubs and tests, with synthetic data that has documented defects for the rules to find. Not implemented yet. |
| [agentic-ai-labs](https://github.com/sidddataanalytics/agentic-ai-labs) | Two agentic-AI learning projects: `tool-server-lab` and `multi-agent-lab`. | [PLACEHOLDER: status of tool-server-lab and multi-agent-lab] |
| [capstone-starter](https://github.com/sidddataanalytics/capstone-starter) | A template for planning a capstone project: planning documents, risk and cost templates, and a skeleton for an API and Docker. | A template with blank sections and skeleton code to fill in. It isn't a capstone project itself. |

---

## How they fit together

This is the order I'm working through them in, from the basics to a final project:

1. **genai-learning-lab: the foundations.** You find the right passages in your documents, then give them to a language model with the question. Most of the later ideas start here: chunking, embeddings, retrieval, evaluation and guardrails.
2. **sql-agent-lab and dq-agent-lab: the same ideas applied to data work.** Here an agent works with tables and data-quality rules instead of documents. Both use synthetic data, so no real or private data is involved.
3. **agentic-ai-labs: going further with agents.** `tool-server-lab` is about tools, and `multi-agent-lab` is about several agents working together.
4. **capstone-starter: putting it together.** A place to plan a capstone project, with its documents, risks and costs, before writing its code.

```mermaid
flowchart LR
    A["genai-learning-lab<br/>RAG foundations"] --> B["sql-agent-lab<br/>text-to-SQL"]
    A --> C["dq-agent-lab<br/>data quality"]
    B --> D["agentic-ai-labs<br/>tool-server-lab, multi-agent-lab"]
    C --> D
    D --> E["capstone-starter<br/>capstone plan"]
```

---

## How these were made

These are learning projects, and they were built with an AI coding assistant (Claude Code). The work is split like this:

- **The assistant wrote the scaffolding:** the folder layout, the guides, and for each step a *stub*. A stub is a function with a clear description of what it must do, and a set of tests that check it. At the start, every test fails.
- **I write the implementations myself.** I make the tests pass one at a time, and ask for a review of my attempt, not a finished answer. A step only counts as done when its tests pass with my code.
- **Only public or synthetic data is used.** The RAG project uses publicly published regulation documents, which are downloaded locally and not stored in the repositories. The other projects use made-up data.

So a passing test in these repositories shows that I've done that step. A failing test shows a step that's still to do. It isn't hidden.

---

## Ready-to-post paragraphs (for LinkedIn)

Fill in the placeholders before posting.

> I'm learning GenAI, RAG and agentic AI hands-on, one small step at a time. Each project starts as stubs and tests, and I write the code that makes the tests pass. This week I worked on [PLACEHOLDER: which step or project]. What I learned: [PLACEHOLDER: what I learned this week].

> My main project is a small RAG assistant over public banking-regulation documents. So far, one step works: downloading the documents and turning them into text. Chunking, embedding, retrieval and the answer step are next, and each one already has tests waiting. [PLACEHOLDER: what I learned this week]

> These are learning projects, built with an AI coding assistant for the scaffolding and with my own code for the logic. All the data is public or synthetic. The repositories are public, so the progress is visible, including what isn't done yet: [PLACEHOLDER: link to this page]. [PLACEHOLDER: what I learned this week]

---

## What is NOT done yet

To be clear about what doesn't work yet:

- **genai-learning-lab:** everything after the download step is a stub. That covers chunking, embedding, retrieval, the answer step, the command line, evaluation, guardrails, hybrid search, the usage and cost log, agent memory, structured-output validation, and tools plus the agent. **The assistant can't answer questions yet.**
- **sql-agent-lab:** the text-to-SQL agent is not implemented. It's stubs and tests only.
- **dq-agent-lab:** the data-quality rules and the agent are not implemented. It's stubs and tests only.
- **agentic-ai-labs:** [PLACEHOLDER: what is not done yet in tool-server-lab and multi-agent-lab]
- **capstone-starter:** it's a template. The API and Docker parts are a skeleton, not a working application.
- **No project here is production software,** and none of them gives legal, regulatory or compliance advice.
