// TABLE PROOF
// Run after `python app.py --strategy graph --check`.
// The newest build is selected automatically, and every row must return PASS.
MATCH (build:GraphRAGBuild:AI_DEV26_WORKSHOP)
WITH build ORDER BY build.createdAt DESC LIMIT 1
MATCH (build)-[:RAN]->(candidate:RetrievalRun)-[:FOR]->(scenario:Scenario)
WITH build, scenario, candidate ORDER BY candidate.createdAt DESC
WITH build, scenario, head(collect(candidate)) AS run
OPTIONAL MATCH (run)-[:USED]->(passage:Passage)
               <-[:HAS_PASSAGE]-(actual:PolicyVersion)
OPTIONAL MATCH (run)-[rejected:REJECTED]->(:Passage)
OPTIONAL MATCH (scenario)-[:EXPECTS_POLICY]->(expected:PolicyVersion)
MATCH (scenario)-[:ASKED_BY]->(:Customer)-[:ON_PLAN]->(plan:Plan)
MATCH (scenario)-[:ABOUT_ORDER]->(order:Order)
      -[:CONTAINS]->(product:Product)-[:IN_CLASS]->(productClass:ProductClass)
OPTIONAL MATCH (plan)-[:HAS_AGREEMENT]->(agreement:Agreement)
               -[:COVERS]->(productClass)
WITH build, scenario, run, passage, rejected, actual, expected,
     order, product, agreement,
     CASE
       WHEN scenario.shouldAbstain THEN
         run.decision = 'ABSTAIN'
         AND passage IS NULL
         AND rejected.reason = 'PRODUCT_EXCLUDED'
       ELSE
         run.decision = 'ANSWER'
         AND actual = expected
         AND order.purchasedAt >= actual.effectiveFrom
         AND order.purchasedAt < actual.effectiveTo
         AND agreement IS NOT NULL
         AND EXISTS { MATCH (agreement)-[:USES_POLICY]->(actual) }
         AND NOT EXISTS {
           MATCH (agreement)-[:HAS_EXCLUSION]->(:Exclusion)-[:EXCLUDES]->(product)
         }
     END AS passed
RETURN build.id AS buildId, scenario.id AS scenario,
       run.decision AS decision, actual.id AS selectedPolicy,
       expected.id AS expectedPolicy,
       CASE WHEN passed THEN 'PASS' ELSE 'FAIL' END AS proof
ORDER BY scenario;

// GRAPH PROOF
// Run separately and switch Aura Query to Graph view. The returned paths are
// the artifact: build -> run -> scenario and used/rejected evidence.
MATCH (build:GraphRAGBuild:AI_DEV26_WORKSHOP)
WITH build ORDER BY build.createdAt DESC LIMIT 1
MATCH buildPath=(build)-[:RAN]->(run:RetrievalRun)-[:FOR]->(scenario:Scenario)
OPTIONAL MATCH evidencePath=
  (run)-[:USED|REJECTED]->(passage:Passage)<-[:HAS_PASSAGE]-(policy:PolicyVersion)
OPTIONAL MATCH customerPath=
  (scenario)-[:ASKED_BY]->(:Customer)-[:ON_PLAN]->(plan:Plan)
OPTIONAL MATCH purchasePath=
  (scenario)-[:ABOUT_ORDER]->(:Order)-[:CONTAINS]->(product:Product)
  -[:IN_CLASS]->(:ProductClass)
OPTIONAL MATCH exclusionPath=
  (plan)-[:HAS_AGREEMENT]->(:Agreement)-[:HAS_EXCLUSION]->(:Exclusion)
  -[:EXCLUDES]->(product)
RETURN buildPath, evidencePath, customerPath, purchasePath, exclusionPath;
