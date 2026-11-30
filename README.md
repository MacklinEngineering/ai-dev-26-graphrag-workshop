# Implement GraphRAG with Knowledge Graphs

A 40-minute guided build-along from AI Dev 26 NYC. You'll repair a small
GraphRAG agent so it only uses evidence that actually applies, run it against
your own Neo4j Aura database, and inspect the proof as a graph.

No Cypher experience needed: every change is already in the files, switched off,
and you'll switch it on step by step.

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/MacklinEngineering/ai-dev-26-graphrag-workshop?quickstart=1)

**Start here: [starter/README.md](starter/README.md)**

## What's in this repo

- `starter/`: the agent you'll repair, the data loader, and step-by-step
  instructions.
- `aura/seed.cypher`: the workshop data, loaded by `starter/seed.py`.
- `aura/verify.cypher`: queries that prove your agent chose correctly.
