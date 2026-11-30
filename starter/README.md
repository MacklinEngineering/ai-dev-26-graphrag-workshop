# Evidence-Aware GraphRAG Agent

This is a build-along, not a finished demo. You'll repair two Cypher queries
and one Python decision branch, run the agent, and inspect the resulting proof
subgraph in Neo4j Aura. You don't need to know Cypher: every change is already
in the files, switched off, and you'll switch it on as we go.

## What you leave with

```text
(GraphRAGBuild)-[:RAN]->(RetrievalRun)-[:FOR]->(Scenario)
                              |
                              +--[:USED]->(Passage)<-[:HAS_PASSAGE]-(PolicyVersion)
                              +--[:REJECTED]->(Passage)
```

The app ranks passages with live `vector.similarity.cosine()` calls over
precomputed teaching embeddings. It works out which evidence is eligible before
ranking, then stores the decision and evidence trail in your Aura database.

## Setup

Do this on your laptop. Both links are on the screen.

1. **Get your Aura credit and database.** Open the Aura link and sign up or sign
   in. The event credit is applied for you, and redeeming it is your entry for
   the prize at the end. Then create an instance and download the credentials
   file when Aura offers it. Aura only shows the password once.

2. **Open the coding environment.** While your instance starts, open the
   Codespace link and select **Create codespace**. It takes a minute or two, and
   this README opens when it's ready.

3. **Add your credentials.** In the Codespace, open `starter/.env`, select
   everything, and replace it with the contents of the credentials file you
   downloaded. Save the file.

4. **Load the workshop data.** In the Codespace terminal, run:

   ```bash
   cd starter
   python seed.py
   ```

   Expected: `Workshop data loaded: 21 nodes.`

## Workshop checkpoints

Run these from the `starter` folder.

1. See the broken baseline:

   ```bash
   python app.py --strategy baseline --check
   ```

   Expected: **1/3** checks pass.

2. Complete **TODO 1** in `queries.py`: delete the `//` at the start of the
   three marked lines. Then run:

   ```bash
   python app.py --strategy date --check
   ```

   Expected: **2/3** checks pass.

3. Complete **TODO 2** in `queries.py`: delete the `//` at the start of the six
   lines between "TODO 2 starts" and "TODO 2 ends". Then run:

   ```bash
   python app.py --strategy graph --check
   ```

   Retrieval is now correct, but the app still treats empty evidence as an
   answer. The safe-answer check stays red.

4. Complete **TODO 3** in `app.py`: select the two commented lines under it and
   press Cmd+/ (Mac) or Ctrl+/ (Windows, Linux) to uncomment them. Then rerun
   the graph check.

   Expected: **3/3** checks pass.

5. Save the final run and prove it:

   ```bash
   python app.py --strategy graph --all
   ```

   Open `aura/verify.cypher` in the Codespace. Copy the first statement (down to
   the first `;`), paste it into Aura Query, and run it: it returns three `PASS`
   rows. Then run the second statement and switch the result to **Graph** view
   to see the build, runs, policies, and the evidence that was used or rejected.

## If something goes wrong

| You see | Do this |
|---|---|
| `Your Aura connection details are missing` | Paste your credentials file into `starter/.env` and save it. |
| `Aura rejected the username or password` | The values in `starter/.env` don't match your instance. Paste the credentials file again. |
| `Can't reach your Aura instance` | Wait until the instance shows **Running** in the Aura console, then retry. |
| `No workshop data found` | Run `python seed.py`. |
| A Cypher syntax error | You deleted `//` from a marker line or from a note at the end of a line. Put it back. |
| `IndentationError` in `app.py` | Undo (Cmd+Z), then use Cmd+/ or Ctrl+/ for TODO 3. |
| Anything else in Aura looks wrong | `python seed.py` resets the workshop data. |

## Optional: AI-written answers

If you've been given model access, set `AI_API_KEY` and `AI_MODEL` in
`starter/.env` and add `--with-model` to the command in checkpoint 5.

## Running locally instead

```bash
cd starter
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then paste your Aura credentials into .env
python seed.py
python app.py --strategy baseline --check
```

Never commit your `.env` file or paste a key into source code.
