#!/usr/bin/env python3
"""Evidence-aware GraphRAG agent built during the AI Dev 26 workshop."""

import argparse
import json
import logging
import os
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone

from neo4j import GraphDatabase
from neo4j.exceptions import AuthError, ServiceUnavailable

# The driver's own log lines are confusing for attendees; connect() explains
# failures in plain English instead.
logging.getLogger("neo4j").addHandler(logging.NullHandler())

from queries import (
    BASELINE_QUERY,
    DATE_AWARE_QUERY,
    DIAGNOSTIC_QUERY,
    GRAPH_AWARE_QUERY,
)


ENV_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")


def load_env(path=ENV_FILE):
    """Read KEY=VALUE lines from starter/.env so nobody has to export them."""
    if not os.path.exists(path):
        return
    with open(path) as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip().strip('"').strip("'")


def connect():
    """Open a verified Aura connection, or exit with a plain-English fix."""
    uri = os.environ.get("NEO4J_URI", "")
    if (not uri or "YOUR_INSTANCE" in uri or not os.environ.get("NEO4J_USERNAME")
            or os.environ.get("NEO4J_PASSWORD", "replace-me") == "replace-me"):
        sys.exit(
            "Your Aura connection details are missing. Paste the contents of "
            "your Aura credentials file into starter/.env, save, and try again."
        )
    if urllib.parse.urlparse(uri).scheme not in ("neo4j+s", "neo4j", "bolt+s", "bolt"):
        sys.exit(f"Can't reach your Aura instance. {diagnose_connection(uri)}")
    driver = GraphDatabase.driver(
        uri, auth=(os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"])
    )
    try:
        driver.verify_connectivity()
    except AuthError:
        driver.close()
        sys.exit(
            "Aura rejected the username or password. Check NEO4J_USERNAME and "
            "NEO4J_PASSWORD in starter/.env match your credentials file."
        )
    except ServiceUnavailable as error:
        driver.close()
        sys.exit(f"Can't reach your Aura instance. {diagnose_connection(uri)}\n"
                 f"(Driver said: {error})")
    return driver


def diagnose_connection(uri):
    """Work out why the instance is unreachable: address, port, or TLS."""
    parsed = urllib.parse.urlparse(uri)
    host, port = parsed.hostname, parsed.port or 7687
    if not host or parsed.scheme not in ("neo4j+s", "neo4j", "bolt+s", "bolt"):
        return ("NEO4J_URI in starter/.env doesn't look like an Aura address (it "
                "starts with neo4j+s://). Copy it exactly from your credentials "
                "file.")
    try:
        socket.getaddrinfo(host, port)
    except socket.gaierror:
        return (f"The address {host} doesn't exist. Copy NEO4J_URI exactly from "
                "your credentials file, and check the instance wasn't deleted. "
                "A brand-new instance can take a minute or two to appear.")
    try:
        sock = socket.create_connection((host, port), timeout=10)
    except OSError:
        return (f"This network is blocking port {port}, which Aura needs. Run the "
                "workshop in the Codespace, or turn off any VPN or switch networks.")
    try:
        with ssl.create_default_context().wrap_socket(sock, server_hostname=host):
            pass
    except ssl.SSLCertVerificationError as error:
        return (f"This computer doesn't trust Aura's security certificate "
                f"({error.verify_message}). Usually its list of trusted "
                "certificate authorities is out of date, or a company proxy is "
                "inspecting traffic. Use the Codespace, or update this "
                "computer's certificates.")
    except (ssl.SSLError, OSError):
        return ("The secure connection to Aura was cut off during setup. "
                "Something on this network is blocking it. Use the Codespace "
                "or another network.")
    finally:
        sock.close()
    return (f"The address {host} is reachable but the database isn't answering. "
            "Check the instance shows Running in the Aura console (free instances "
            "pause when idle; select Resume), wait a minute, and try again.")


CASES = ("S-001", "S-002", "S-003")
EXPECTED = {"S-001": "refund-v2", "S-002": "refund-v1", "S-003": None}
QUERIES = {
    "baseline": BASELINE_QUERY,
    "date": DATE_AWARE_QUERY,
    "graph": GRAPH_AWARE_QUERY,
}


def retrieve(session, scenario_id, strategy):
    record = session.run(QUERIES[strategy], scenario_id=scenario_id).single()
    return record.data() if record else None


def diagnose(session, scenario_id):
    record = session.run(DIAGNOSTIC_QUERY, scenario_id=scenario_id).single()
    return record.data() if record else None


def decide(question, evidence, use_model):
    # TODO 3: When no evidence is eligible, the agent must refuse to answer.
    # Select the two lines below and press Cmd+/ (Mac) or Ctrl+/ (Windows,
    # Linux) to uncomment them. Then run:  python app.py --strategy graph --check
    # if evidence is None:
    #     return "ABSTAIN", "I cannot find applicable evidence for this request."

    if evidence is None:
        return "ANSWER", "No grounded evidence was returned."

    return "ANSWER", generate(question, evidence, use_model)


def generate(question, evidence, use_model):
    if not use_model:
        eligible = evidence["requestDays"] <= evidence["refundDays"]
        result = "eligible" if eligible else "not eligible"
        return (
            f"The customer is {result}: policy {evidence['policyId']} allows "
            f"{evidence['refundDays']} days."
        )

    api_key = os.environ.get("AI_API_KEY")
    if not api_key:
        raise RuntimeError("AI_API_KEY is required with --with-model")

    base_url = os.environ.get(
        "AI_BASE_URL", "https://graphacademy.neo4j.com/api/llm/v1"
    ).rstrip("/")
    model = os.environ.get("AI_MODEL")
    if not model:
        raise RuntimeError("AI_MODEL is required with --with-model")
    context = (
        f"Policy: {evidence['policyId']}\n"
        f"Refund window: {evidence['refundDays']} days\n"
        f"Request age: {evidence['requestDays']} days\n"
        f"Source passage: {evidence['passageText']}"
    )
    payload = json.dumps(
        {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Answer in one sentence using only the supplied evidence. "
                        "Do not invent policy facts."
                    ),
                },
                {"role": "user", "content": f"{question}\n\nEvidence:\n{context}"},
            ],
            "temperature": 0,
        }
    ).encode()
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = json.load(response)
    except (urllib.error.HTTPError, urllib.error.URLError) as error:
        raise RuntimeError(f"Model gateway request failed: {error.reason}") from error
    return body["choices"][0]["message"]["content"].strip()


def save_run(session, build_id, participant, scenario_id, strategy, decision, answer,
             evidence, diagnostic):
    run_id = f"run-{uuid.uuid4().hex[:10]}"
    now = datetime.now(timezone.utc).isoformat()

    def write(tx):
        tx.run(
            """
            MERGE (build:GraphRAGBuild:AI_DEV26_WORKSHOP {id: $build_id})
            ON CREATE SET build.participant = $participant,
                          build.createdAt = datetime($created_at)
            WITH build
            MATCH (scenario:Scenario:AI_DEV26_WORKSHOP {id: $scenario_id})
            MERGE (run:RetrievalRun:AI_DEV26_WORKSHOP {id: $run_id})
            ON CREATE SET run.strategy = $strategy, run.decision = $decision,
                          run.answer = $answer,
                          run.createdAt = datetime($created_at)
            MERGE (build)-[:RAN]->(run)
            MERGE (run)-[:FOR]->(scenario)
            """,
            build_id=build_id,
            participant=participant,
            created_at=now,
            scenario_id=scenario_id,
            run_id=run_id,
            strategy=strategy,
            decision=decision,
            answer=answer,
        ).consume()

        if evidence:
            tx.run(
                """
                MATCH (run:RetrievalRun:AI_DEV26_WORKSHOP {id: $run_id})
                MATCH (passage:Passage:AI_DEV26_WORKSHOP {id: $passage_id})
                MERGE (run)-[used:USED]->(passage)
                SET used.score = $score
                """,
                run_id=run_id,
                passage_id=evidence["passageId"],
                score=evidence["score"],
            ).consume()

        rejected = (
            diagnostic
            and diagnostic["reason"]
            and (not evidence or diagnostic["passageId"] != evidence["passageId"])
        )
        if rejected:
            tx.run(
                """
                MATCH (run:RetrievalRun:AI_DEV26_WORKSHOP {id: $run_id})
                MATCH (passage:Passage:AI_DEV26_WORKSHOP {id: $passage_id})
                MERGE (run)-[rejected:REJECTED]->(passage)
                SET rejected.score = $score, rejected.reason = $reason
                """,
                run_id=run_id,
                passage_id=diagnostic["passageId"],
                score=diagnostic["score"],
                reason=diagnostic["reason"],
            ).consume()

    session.execute_write(write)
    return run_id


def run_case(session, build_id, participant, scenario_id, strategy, use_model):
    evidence = retrieve(session, scenario_id, strategy)
    diagnostic = diagnose(session, scenario_id)
    if evidence:
        question = evidence["question"]
    else:
        record = session.run(
            "MATCH (s:Scenario:AI_DEV26_WORKSHOP {id: $id}) RETURN s.question AS question",
            id=scenario_id,
        ).single()
        if record is None:
            sys.exit("No workshop data found in your Aura instance. Run: python seed.py")
        question = record["question"]
    decision, answer = decide(question, evidence, use_model)
    run_id = save_run(
        session, build_id, participant, scenario_id, strategy, decision, answer,
        evidence, diagnostic,
    )
    return {
        "scenario": scenario_id,
        "runId": run_id,
        "decision": decision,
        "policyId": evidence["policyId"] if evidence else None,
        "answer": answer,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--strategy", choices=QUERIES, default="graph")
    parser.add_argument("--case", choices=CASES, default="S-001")
    parser.add_argument("--all", action="store_true", help="Run all three cases")
    parser.add_argument("--check", action="store_true", help="Run deterministic checks")
    parser.add_argument("--with-model", action="store_true")
    args = parser.parse_args()
    load_env()

    build_id = f"build-{uuid.uuid4().hex[:8]}"
    participant = os.environ.get("WORKSHOP_PARTICIPANT", "attendee")
    scenario_ids = CASES if args.all or args.check else (args.case,)
    failures = 0

    driver = connect()
    try:
        with driver.session(database=os.environ.get("NEO4J_DATABASE", "neo4j")) as session:
            for scenario_id in scenario_ids:
                result = run_case(
                    session, build_id, participant, scenario_id, args.strategy,
                    args.with_model and not args.check,
                )
                expected_policy = EXPECTED[scenario_id]
                expected_decision = "ABSTAIN" if expected_policy is None else "ANSWER"
                passed = (
                    result["policyId"] == expected_policy
                    and result["decision"] == expected_decision
                )
                failures += int(not passed)
                status = "PASS" if passed else "FAIL"
                print(
                    f"[{status}] {scenario_id}: decision={result['decision']} "
                    f"policy={result['policyId']} run={result['runId']}"
                )
                if not args.check:
                    print(f"  {result['answer']}")
    finally:
        driver.close()

    print(f"\nAura build id: {build_id}")
    if args.check:
        print(f"{len(scenario_ids) - failures}/{len(scenario_ids)} checks passed")
        return 1 if failures else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
