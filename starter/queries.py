"""Queries attendees repair during the workshop."""

BASELINE_QUERY = """
MATCH (scenario:Scenario:AI_DEV26_WORKSHOP {id: $scenario_id})
      -[:ASKED_BY]->(:Customer)-[:ON_PLAN]->(plan:Plan)
MATCH (scenario)-[:ABOUT_ORDER]->(order:Order)-[:CONTAINS]->(product:Product)
MATCH (policy:PolicyVersion)-[:HAS_PASSAGE]->(passage:Passage)
WITH scenario, order, product, plan, policy, passage,
     vector.similarity.cosine(scenario.embedding, passage.embedding) AS score
ORDER BY score DESC
LIMIT 1
RETURN scenario.id AS scenarioId, scenario.question AS question,
       scenario.requestDays AS requestDays, order.purchasedAt AS purchasedAt,
       product.id AS productId, product.name AS productName,
       plan.id AS planId, policy.id AS policyId,
       policy.version AS policyVersion, policy.refundDays AS refundDays,
       passage.id AS passageId, passage.text AS passageText, score
"""

# TODO 1: Only rank policies that belong to the customer's plan and were in
# force on the purchase date.
#
# In the query below, delete the // at the very start of the three lines that
# begin with "// WHERE" and "//   AND". Leave the notes at the end of each line.
# Then run:  python app.py --strategy date --check
DATE_AWARE_QUERY = """
MATCH (scenario:Scenario:AI_DEV26_WORKSHOP {id: $scenario_id})
      -[:ASKED_BY]->(:Customer)-[:ON_PLAN]->(plan:Plan)
MATCH (scenario)-[:ABOUT_ORDER]->(order:Order)-[:CONTAINS]->(product:Product)
MATCH (policy:PolicyVersion)-[:HAS_PASSAGE]->(passage:Passage)
// WHERE policy.planId = plan.id                   // the customer's plan
//   AND order.purchasedAt >= policy.effectiveFrom // started by the purchase date
//   AND order.purchasedAt < policy.effectiveTo    // not yet replaced
WITH scenario, order, product, plan, policy, passage,
     vector.similarity.cosine(scenario.embedding, passage.embedding) AS score
ORDER BY score DESC
LIMIT 1
RETURN scenario.id AS scenarioId, scenario.question AS question,
       scenario.requestDays AS requestDays, order.purchasedAt AS purchasedAt,
       product.id AS productId, product.name AS productName,
       plan.id AS planId, policy.id AS policyId,
       policy.version AS policyVersion, policy.refundDays AS refundDays,
       passage.id AS passageId, passage.text AS passageText, score
"""

# TODO 2: Follow the graph. Only rank policies that the customer's agreement
# uses for this kind of product, and skip products the agreement excludes.
#
# The plan and date rules from TODO 1 are already switched on here. In the
# query below, delete the // at the very start of the six lines between
# "TODO 2 starts" and "TODO 2 ends". Leave the notes at the end of each line.
# Then run:  python app.py --strategy graph --check
GRAPH_AWARE_QUERY = """
MATCH (scenario:Scenario:AI_DEV26_WORKSHOP {id: $scenario_id})
      -[:ASKED_BY]->(:Customer)-[:ON_PLAN]->(plan:Plan)
MATCH (scenario)-[:ABOUT_ORDER]->(order:Order)-[:CONTAINS]->(product:Product)
MATCH (policy:PolicyVersion)-[:HAS_PASSAGE]->(passage:Passage)
WHERE policy.planId = plan.id
  AND order.purchasedAt >= policy.effectiveFrom
  AND order.purchasedAt < policy.effectiveTo
// ---- TODO 2 starts ----
// MATCH (product)-[:IN_CLASS]->(productClass:ProductClass)  // the product's class
// MATCH (plan)-[:HAS_AGREEMENT]->(agreement:Agreement)
//       -[:COVERS]->(productClass)                        // agreement covers it
// MATCH (agreement)-[:USES_POLICY]->(policy)              // and uses this policy
// WHERE NOT EXISTS { MATCH (agreement)-[:HAS_EXCLUSION]->(:Exclusion)
//                          -[:EXCLUDES]->(product) }      // product not excluded
// ---- TODO 2 ends ----
WITH scenario, order, product, plan, policy, passage,
     vector.similarity.cosine(scenario.embedding, passage.embedding) AS score
ORDER BY score DESC
LIMIT 1
RETURN scenario.id AS scenarioId, scenario.question AS question,
       scenario.requestDays AS requestDays, order.purchasedAt AS purchasedAt,
       product.id AS productId, product.name AS productName,
       plan.id AS planId, policy.id AS policyId,
       policy.version AS policyVersion, policy.refundDays AS refundDays,
       passage.id AS passageId, passage.text AS passageText, score
"""


# Supplied diagnostic plumbing: explains why the globally top-ranked passage is
# invalid after attendees repair retrieval. It is not used to select evidence.
DIAGNOSTIC_QUERY = """
MATCH (scenario:Scenario:AI_DEV26_WORKSHOP {id: $scenario_id})
      -[:ASKED_BY]->(:Customer)-[:ON_PLAN]->(plan:Plan)
MATCH (scenario)-[:ABOUT_ORDER]->(order:Order)
      -[:CONTAINS]->(product:Product)-[:IN_CLASS]->(productClass:ProductClass)
MATCH (policy:PolicyVersion)-[:HAS_PASSAGE]->(passage:Passage)
OPTIONAL MATCH (plan)-[:HAS_AGREEMENT]->(agreement:Agreement)
               -[:COVERS]->(productClass)
WITH scenario, order, product, plan, agreement, policy, passage,
     vector.similarity.cosine(scenario.embedding, passage.embedding) AS score
ORDER BY score DESC
LIMIT 1
RETURN passage.id AS passageId, policy.id AS policyId, score,
       CASE
         WHEN policy.planId <> plan.id THEN 'WRONG_PLAN'
         WHEN order.purchasedAt < policy.effectiveFrom
           OR order.purchasedAt >= policy.effectiveTo
           THEN 'OUTSIDE_EFFECTIVE_WINDOW'
         WHEN agreement IS NULL THEN 'NO_COVERAGE_PATH'
         WHEN EXISTS {
           MATCH (agreement)-[:HAS_EXCLUSION]->(:Exclusion)-[:EXCLUDES]->(product)
         } THEN 'PRODUCT_EXCLUDED'
         ELSE null
       END AS reason
"""
