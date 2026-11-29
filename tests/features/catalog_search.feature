@catalog
Feature: Lab Kit Catalog Search, Filtering, and Sorting
  Students browse, filter, and inspect kit availability before adding items to their tray.

  @smoke
  Scenario Outline: Search and filter catalog using Excel test cases
    Given a student is signed in on the KitDesk catalog
    When the student runs catalog search for Excel case "<case_id>" from "search_queries"
    Then the catalog results match the Excel expectation

    Examples:
      | case_id         |
      | esp32_search    |
      | sensor_category |
      | logic_sku       |
      | missing_item    |

  Scenario: Out-of-stock item is disabled and deposit sort orders items ascending
    Given a student is signed in on the KitDesk catalog
    When the student sorts the catalog by deposit ascending
    Then out-of-stock kit "KD-MCU-03" cannot be added to the tray
    And the first visible kit is "KD-GDE-01"
