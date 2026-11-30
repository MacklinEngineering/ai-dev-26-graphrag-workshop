#!/usr/bin/env python3
"""Load (or reset) the workshop data in your Aura instance.

Runs the statements in ../aura/seed.cypher. It only touches nodes with the
AI_DEV26_WORKSHOP label, so running it again gives you a clean start.
"""

import os
import re

from app import connect, load_env

SEED_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "aura", "seed.cypher"
)


def main():
    load_env()
    with open(SEED_FILE) as handle:
        source = re.sub(r"(?m)^\s*//.*$", "", handle.read())
    statements = [statement for statement in source.split(";") if statement.strip()]

    driver = connect()
    try:
        with driver.session(database=os.environ.get("NEO4J_DATABASE", "neo4j")) as session:
            for statement in statements:
                session.run(statement).consume()
            count = session.run(
                "MATCH (n:AI_DEV26_WORKSHOP) RETURN count(n) AS nodes"
            ).single()["nodes"]
    finally:
        driver.close()

    print(f"Workshop data loaded: {count} nodes.")
    print("Next: python app.py --strategy baseline --check")


if __name__ == "__main__":
    main()
