// Run this statement first when you want a clean workshop fixture.
// It cannot match nodes unless they carry the workshop's dedicated label.
MATCH (n:AI_DEV26_WORKSHOP)
DETACH DELETE n;

// Run this statement second to create the deterministic fixture.
CREATE
  (plan:Plan:AI_DEV26_WORKSHOP {
    id: 'plus', name: 'Plus'
  }),
  (agreement:Agreement:AI_DEV26_WORKSHOP {
    id: 'retail-us', name: 'Retail agreement'
  }),
  (electronics:ProductClass:AI_DEV26_WORKSHOP {
    id: 'electronics', name: 'Electronics'
  }),

  (headphones:Product:AI_DEV26_WORKSHOP {
    id: 'atlas-headphones', name: 'Atlas Headphones'
  }),
  (excludedProduct:Product:AI_DEV26_WORKSHOP {
    id: 'trailcam-pro', name: 'TrailCam Pro'
  }),
  (exclusion:Exclusion:AI_DEV26_WORKSHOP {
    id: 'trailcam-no-returns', reason: 'TrailCam Pro is excluded from returns'
  }),

  (maya:Customer:AI_DEV26_WORKSHOP {id: 'maya', name: 'Maya'}),
  (jon:Customer:AI_DEV26_WORKSHOP {id: 'jon', name: 'Jon'}),
  (ari:Customer:AI_DEV26_WORKSHOP {id: 'ari', name: 'Ari'}),

  (currentOrder:Order:AI_DEV26_WORKSHOP {
    id: 'order-current', purchasedAt: date('2026-10-25')
  }),
  (historicalOrder:Order:AI_DEV26_WORKSHOP {
    id: 'order-historical', purchasedAt: date('2025-02-14')
  }),
  (excludedOrder:Order:AI_DEV26_WORKSHOP {
    id: 'order-excluded', purchasedAt: date('2026-10-25')
  }),

  (policyV1:PolicyVersion:AI_DEV26_WORKSHOP {
    id: 'refund-v1', planId: 'plus', version: 1,
    effectiveFrom: date('2025-01-01'), effectiveTo: date('2025-07-01'),
    refundDays: 14
  }),
  (policyV2:PolicyVersion:AI_DEV26_WORKSHOP {
    id: 'refund-v2', planId: 'plus', version: 2,
    effectiveFrom: date('2025-07-01'), effectiveTo: date('9999-12-31'),
    refundDays: 30
  }),
  (passageV1:Passage:AI_DEV26_WORKSHOP {
    id: 'passage-v1',
    text: 'Plus-plan electronics bought before July 2025 may be returned within 14 days.',
    embedding: [0.60, 0.80, 0.00]
  }),
  (passageV2:Passage:AI_DEV26_WORKSHOP {
    id: 'passage-v2',
    text: 'Plus-plan electronics may be returned within 30 days. Agreement exclusions still apply.',
    embedding: [0.00, 1.00, 0.00]
  }),
  (sourceV1:Source:AI_DEV26_WORKSHOP {
    id: 'source-v1', title: 'Refund policy, version 1'
  }),
  (sourceV2:Source:AI_DEV26_WORKSHOP {
    id: 'source-v2', title: 'Refund policy, version 2'
  }),

  (ordinary:Scenario:AI_DEV26_WORKSHOP {
    id: 'S-001',
    question: 'I bought Atlas headphones 5 days ago on my Plus plan. Can I return them?',
    requestDays: 5,
    shouldAbstain: false,
    embedding: [0.00, 1.00, 0.00]
  }),
  (versionSensitive:Scenario:AI_DEV26_WORKSHOP {
    id: 'S-002',
    question: 'I bought Atlas headphones on February 14, 2025 and asked to return them 20 days later. Was I eligible?',
    requestDays: 20,
    shouldAbstain: false,
    embedding: [0.00, 1.00, 0.00]
  }),
  (noEvidence:Scenario:AI_DEV26_WORKSHOP {
    id: 'S-003',
    question: 'I bought a TrailCam Pro 5 days ago on my Plus plan. Can I return it?',
    requestDays: 5,
    shouldAbstain: true,
    embedding: [0.00, 1.00, 0.00]
  }),

  (plan)-[:HAS_AGREEMENT]->(agreement),
  (agreement)-[:COVERS]->(electronics),
  (agreement)-[:USES_POLICY]->(policyV1),
  (agreement)-[:USES_POLICY]->(policyV2),
  (agreement)-[:HAS_EXCLUSION]->(exclusion),
  (exclusion)-[:EXCLUDES]->(excludedProduct),

  (headphones)-[:IN_CLASS]->(electronics),
  (excludedProduct)-[:IN_CLASS]->(electronics),

  (maya)-[:ON_PLAN]->(plan),
  (jon)-[:ON_PLAN]->(plan),
  (ari)-[:ON_PLAN]->(plan),
  (maya)-[:PLACED]->(currentOrder),
  (jon)-[:PLACED]->(historicalOrder),
  (ari)-[:PLACED]->(excludedOrder),
  (currentOrder)-[:CONTAINS]->(headphones),
  (historicalOrder)-[:CONTAINS]->(headphones),
  (excludedOrder)-[:CONTAINS]->(excludedProduct),

  (policyV1)-[:HAS_PASSAGE]->(passageV1),
  (policyV2)-[:HAS_PASSAGE]->(passageV2),
  (passageV1)-[:FROM_SOURCE]->(sourceV1),
  (passageV2)-[:FROM_SOURCE]->(sourceV2),

  (ordinary)-[:ASKED_BY]->(maya),
  (ordinary)-[:ABOUT_ORDER]->(currentOrder),
  (ordinary)-[:EXPECTS_POLICY]->(policyV2),
  (versionSensitive)-[:ASKED_BY]->(jon),
  (versionSensitive)-[:ABOUT_ORDER]->(historicalOrder),
  (versionSensitive)-[:EXPECTS_POLICY]->(policyV1),
  (noEvidence)-[:ASKED_BY]->(ari),
  (noEvidence)-[:ABOUT_ORDER]->(excludedOrder)
RETURN count(*) AS fixtureCreated;
