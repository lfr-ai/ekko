---
name: sdd
description: Specification-Driven Development using concrete Given-When-Then scenarios, executable tests, and living documentation. Use when defining application requirements or keeping behavior specs and tests aligned.
---

# Specification-Driven Development

Describe observable behavior before implementation. Keep requirements in
`docs/specs/`, organized by domain concept, and link scenarios to automated tests.
No change-management CLI, generated artifacts, or repository index is required.

## Spec-first workflow

1. Inspect existing requirements, contracts, implementation, and tests.
2. Write or update a scenario with concrete inputs and expected outcomes.
3. Add a focused test citing the spec path and exact scenario title.
4. Confirm the test fails for the intended missing behavior.
5. Implement the smallest complete change, then run the test and relevant gates.
6. Review requirement, test, and implementation together; remove obsolete cases.

Preserved requirements are not proof of implementation. Verify their test
mapping before claiming a scenario passes, and distinguish planned behavior
from current behavior.

## Scenario format

Use one file per domain concept, at most ten scenarios per file. Describe WHAT
the user or caller observes, not classes, SDKs, or internal call sequences.

```markdown
# Order fulfillment

## Requirement: Available inventory fulfills orders

### Scenario: Valid order with available inventory is fulfilled

- GIVEN an order for 5 units of product "WIDGET-001"
- AND 10 units of "WIDGET-001" are available
- WHEN the order is fulfilled
- THEN its status is "FULFILLED"
- AND 5 units of "WIDGET-001" remain available
```

## Concrete values

| Avoid | Prefer |
| --- | --- |
| Some data | An order for 5 units of "WIDGET-001" |
| A valid request | A POST to `/orders` with quantity 5 |
| An error occurs | The response status is 422 with a field error for quantity |
| Data is saved | Reloading the order shows status "FULFILLED" |

Cover meaningful success, failure, and boundary cases without restating framework
behavior. Use `testing-conventions` for Python and `frontend/testing` or
`frontend/playwright` for frontend boundaries.

## Synchronization

When behavior changes, update the scenario first, then its test and
implementation in the same change-set. Validate scenario links and run the
matching tests; a prose review alone is not executable verification.
