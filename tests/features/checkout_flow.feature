@checkout
Feature: Request Tray Management and Lab Kit Checkout
  Signed-in students add kits to their tray, adjust quantities, and submit reservations.

  @smoke
  Scenario Outline: Database-driven kit reservation and validation
    Given a student is signed in on the KitDesk catalog
    When the student executes checkout Database case "<case_id>" from "checkout_cases"
    Then the checkout result matches the Database expectation

    Examples:
      | case_id                |
      | valid_counter_checkout |
      | valid_locker_checkout  |
      | invalid_roll_checkout  |

  Scenario: Redis-backed tray adjustment updates stock and records order in ledger
    Given the student loads Redis bundle "anas_checkout_bundle" from "session_profiles"
    When the student adds the Redis bundle kit, increments its quantity, and confirms checkout
    Then a confirmed reservation appears in the Orders ledger and reduces catalog stock
