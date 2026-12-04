package org.communityapp;

import org.communityapp.data.DatabaseConnection;
import org.communityapp.data.UserDAO;
import org.communityapp.model.User;

import java.sql.Connection;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;

public class Sprint7AutoRunner {

    public static void main(String[] args) {
        UserDAO dao = new UserDAO();

        System.out.println("==========================================");
        System.out.println("  SPRINT 7 AUTOMATED VERIFICATION SUITE   ");
        System.out.println("==========================================\n");

        // ---------------------------------------------------------
        // PART 1: LESSON 3 END-TO-END REGISTRATION & LOGIN
        // ---------------------------------------------------------
        System.out.println("--- [1] Lesson 3: End-to-End Registration & Login ---");
        String testUser = "sprint7_tester";
        String testPass = "SecurePass123";
        String testEmail = "tester@communityapp.org";

        User newUser = new User(testUser, testPass, testEmail, "MEMBER");
        boolean registered = dao.registerUser(newUser);
        System.out.println("Register new user ('" + testUser + "'): " + (registered ? "SUCCESS" : "FAILED (May already exist)"));

        User loggedIn = dao.authenticateUser(testUser, testPass);
        System.out.println("Authenticate valid user: " + (loggedIn != null ? "SUCCESS -> Logged in as " + loggedIn.getUsername() : "FAILED"));

        // ---------------------------------------------------------
        // PART 2: LESSON 3 & 4 BOUNDARY INPUT TESTS
        // ---------------------------------------------------------
        System.out.println("\n--- [2] Boundary Input Tests (SecurityUtils) ---");
        boolean emptyTest = dao.registerUser(new User("", "pass123", "empty@test.com", "MEMBER"));
        System.out.println("Empty username \"\" blocked: " + (!emptyTest ? "PASS" : "FAIL"));

        boolean spacesTest = dao.registerUser(new User("     ", "pass123", "spaces@test.com", "MEMBER"));
        System.out.println("Whitespace username \"     \" blocked: " + (!spacesTest ? "PASS" : "FAIL"));

        String longName = "a".repeat(50);
        boolean longTest = dao.registerUser(new User(longName, "pass123", "long@test.com", "MEMBER"));
        System.out.println("Oversized username (50 chars) blocked: " + (!longTest ? "PASS" : "FAIL"));

        // ---------------------------------------------------------
        // PART 3: LESSON 4 RED-TEAM PENETRATION TEST (BEFORE vs AFTER)
        // ---------------------------------------------------------
        System.out.println("\n--- [3] Red-Team SQL Injection Audit ---");
        String[] payloads = {
            "' OR '1'='1",
            "admin'--",
            "'; DROP TABLE users;--"
        };

        for (String payload : payloads) {
            System.out.println("\nTesting Payload: " + payload);

            // A. Vulnerable Login (Before)
            boolean breached = testVulnerableLogin(payload, "anything");
            System.out.println("  [BEFORE - Vulnerable] Breached? " + (breached ? "YES (VULNERABLE)" : "NO"));

            // B. Hardened Login (After)
            User hardenedResult = dao.authenticateUser(payload, "anything");
            System.out.println("  [AFTER  - Hardened]   Breached? " + (hardenedResult != null ? "YES (FAIL)" : "NO (BLOCKED)"));
        }

        // Verify users table still exists after DROP TABLE payload
        System.out.println("\n--- [4] Database Integrity Check ---");
        System.out.println("Total users in database: " + dao.getAllUsers().size());
        System.out.println("==========================================");
    }

    // Simulates VulnerableLoginTest without needing Scanner input
    private static boolean testVulnerableLogin(String userInput, String passInput) {
        String sql = "SELECT * FROM users WHERE username = '" + userInput + "' AND password_hash = '" + passInput + "'";
        try (Connection conn = DatabaseConnection.getConnection();
             Statement stmt = conn.createStatement();
             ResultSet rs = stmt.executeQuery(sql)) {
            return rs.next();
        } catch (SQLException e) {
            System.out.println("  [BEFORE - Vulnerable] SQL Error thrown: " + e.getMessage());
            return false;
        }
    }
}