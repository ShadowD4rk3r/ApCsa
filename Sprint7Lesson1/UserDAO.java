package org.communityapp.data;

import org.communityapp.model.User;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;

public class UserDAO {

    public List<User> getAllUsers() {
        List<User> users = new ArrayList<>();
        String sql = "SELECT user_id, username, email, user_role FROM users";

        try (Connection conn = DatabaseConnection.getConnection();
             Statement stmt = conn.createStatement();
             ResultSet rs = stmt.executeQuery(sql)) {

            while (rs.next()) {
                int id = rs.getInt("user_id");
                String username = rs.getString("username");
                String email = rs.getString("email");
                String role = rs.getString("user_role");

                users.add(new User(id, username, email, role));
            }

        } catch (SQLException e) {
            System.err.println("Database Error: " + e.getMessage());
        }

        return users;
    }

    public boolean registerUser(User user) {
        // 1. Validate inputs using SecurityUtils before touching the DB
        if (!SecurityUtils.isValidInput(user.getUsername(), 30) ||
            !SecurityUtils.isValidInput(user.getPasswordHash(), 64) ||
            !SecurityUtils.isValidInput(user.getEmail(), 50)) {
            System.err.println("Registration Rejected: Invalid or empty user fields.");
            return false;
        }

        String sql = "INSERT INTO users (username, password_hash, email, user_role) VALUES (?, ?, ?, ?)";

        try (Connection conn = DatabaseConnection.getConnection();
             PreparedStatement pstmt = conn.prepareStatement(sql)) {

            pstmt.setString(1, SecurityUtils.sanitize(user.getUsername()));
            pstmt.setString(2, user.getPasswordHash());
            pstmt.setString(3, SecurityUtils.sanitize(user.getEmail()));
            pstmt.setString(4, SecurityUtils.sanitize(user.getUserRole()));

            int rowsAffected = pstmt.executeUpdate();
            return rowsAffected > 0;

        } catch (SQLException e) {
            System.err.println("Registration Error (Duplicate username/email?): " + e.getMessage());
            return false;
        }
    }

    public User authenticateUser(String username, String passwordHash) {
        // Reject blank inputs immediately
        if (!SecurityUtils.isValidInput(username, 30) ||
            !SecurityUtils.isValidInput(passwordHash, 64)) {
            return null;
        }

        String sql = "SELECT user_id, username, email, user_role FROM users WHERE username = ? AND password_hash = ?";

        try (Connection conn = DatabaseConnection.getConnection();
             PreparedStatement pstmt = conn.prepareStatement(sql)) {

            pstmt.setString(1, SecurityUtils.sanitize(username));
            pstmt.setString(2, passwordHash);

            try (ResultSet rs = pstmt.executeQuery()) {
                if (rs.next()) {
                    return new User(
                        rs.getInt("user_id"),
                        rs.getString("username"),
                        rs.getString("email"),
                        rs.getString("user_role")
                    );
                }
            }

        } catch (SQLException e) {
            System.err.println("Authentication Error: " + e.getMessage());
        }

        return null;
    }
}