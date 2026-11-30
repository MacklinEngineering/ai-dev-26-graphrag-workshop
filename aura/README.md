# Aura fixture and proof

Aura is the workshop's source of truth and final presentation surface.

## Loading the data

From the `starter` folder, run `python seed.py`. It runs the two statements in
`seed.cypher`: the first deletes only nodes with the dedicated
`AI_DEV26_WORKSHOP` label, and the second creates the synthetic domain graph.
Run it again at any time for a clean start.

The `Scenario` and `Passage` nodes contain small deterministic teaching vectors.
The attendee app calculates real cosine similarity with
`vector.similarity.cosine()`; no `SCORED` relationship contains the answer in
advance.

## During the session

The Python app writes:

```text
(GraphRAGBuild)-[:RAN]->(RetrievalRun)-[:FOR]->(Scenario)
(RetrievalRun)-[:USED {score}]->(Passage)
(RetrievalRun)-[:REJECTED {score, reason}]->(Passage)
```

The selected policy is derived through:

```text
(RetrievalRun)-[:USED]->(Passage)<-[:HAS_PASSAGE]-(PolicyVersion)
```

## Final verification

After the final `--strategy graph --check`, run the statements in
`verify.cypher` separately:

1. The table proof must show `PASS` for `S-001`, `S-002`, and `S-003`.
2. Switch the graph proof result to Graph view and expand the build, runs,
   scenarios, policies, selected evidence, and rejected evidence.

`S-003` is correct only when its run says `ABSTAIN` and has no `USED` edge.
Generated answer prose is never used as the oracle.
