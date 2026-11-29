@auth
Feature: KitDesk Authentication and Session Lifecycle
  Students and lab TAs sign in to KitDesk using validated university accounts.

  @smoke
  Scenario Outline: Data-driven login validation from Excel sheet
    Given the user opens the KitDesk sign-in page
    When the user signs in with Excel case "<case_id>" from "login_users"
    Then the authentication outcome matches the Excel case

    Examples:
      | case_id          |
      | valid_student    |
      | valid_ta         |
      | invalid_password |
      | locked_account   |

  Scenario: Sign in from SQLite database fixture and sign out
    Given the user opens the KitDesk sign-in page
    When the user signs in with Database case "db_usman_login" from "login_users"
    Then the header shows the signed-in student from Database
    When the user signs out from KitDesk
    Then the browser returns to the sign-in screen
