@request_form
Feature: Custom Component and Print Request Submission
  Students submit special requisitions with server-side field validation and ledger tracking.

  @smoke
  Scenario Outline: Excel-driven custom request validation and submission
    Given a student is signed in on the custom request page
    When the student submits request Excel case "<case_id>" from "request_forms"
    Then the request submission outcome matches the Excel case

    Examples:
      | case_id                  |
      | valid_imu_request        |
      | invalid_email_request    |
      | invalid_roll_request     |
      | unchecked_policy_request |

  Scenario: Redis-seeded requisition draft persists to Orders ledger and API
    Given a student loads custom request draft "redis_pcb_draft" from Redis "request_drafts"
    When the student submits the Redis requisition draft
    Then the new ticket is visible on the Orders page and via the orders API
