package org.communityapp;

import org.communityapp.data.UserDAO;
import org.communityapp.model.User;
import java.util.Scanner;

public class Main {
    public static void main(String[] args) {
        Scanner scanner = new Scanner(System.in);
        UserDAO dao = new UserDAO();

        while (true) {
            System.out.println("\n=== CommunityApp Secure Auth Demo ===");
            System.out.println("1. Register New User");
            System.out.println("2. Login");
            System.out.println("3. Exit");
            System.out.print("Select option: ");
            String choice = scanner.nextLine();

            if (choice.equals("1")) {
                System.out.print("Username: ");
                String username = scanner.nextLine();
                System.out.print("Password: ");
                String password = scanner.nextLine();
                System.out.print("Email: ");
                String email = scanner.nextLine();

                User newUser = new User(username, password, email, "MEMBER");
                if (dao.registerUser(newUser)) {
                    System.out.println("✅ Registration successful!");
                } else {
                    System.out.println("❌ Registration failed.");
                }

            } else if (choice.equals("2")) {
                System.out.print("Username: ");
                String username = scanner.nextLine();
                System.out.print("Password: ");
                String password = scanner.nextLine();

                User loggedIn = dao.authenticateUser(username, password);
                if (loggedIn != null) {
                    System.out.println("✅ Welcome, " + loggedIn.getUsername() + " (Role: " + loggedIn.getUserRole() + ")");
                } else {
                    System.out.println("❌ Access Denied: Invalid credentials.");
                }

            } else if (choice.equals("3")) {
                break;
            }
        }
        scanner.close();
    }
}