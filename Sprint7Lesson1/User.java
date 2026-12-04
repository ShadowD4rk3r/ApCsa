package org.communityapp.model;

public class User {

    private int userId;
    private String username;
    private String passwordHash;
    private String email;
    private String userRole;

    // Constructor for reading existing users from the database
    public User(int userId, String username, String email, String userRole) {
        this.userId = userId;
        this.username = username;
        this.email = email;
        this.userRole = userRole;
    }

    // Overloaded constructor for registering a new user (no ID yet)
    public User(String username, String passwordHash, String email, String userRole) {
        this.username = username;
        this.passwordHash = passwordHash;
        this.email = email;
        this.userRole = userRole;
    }

    public int getUserId() {
        return userId;
    }

    public String getUsername() {
        return username;
    }

    public String getPasswordHash() {
        return passwordHash;
    }

    public String getEmail() {
        return email;
    }

    public String getUserRole() {
        return userRole;
    }
}