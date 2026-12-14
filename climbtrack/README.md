# ClimbTrack — Climbing Gym Reception

A starter reception application built with Python 3, Flask, SQLite, HTML and CSS.

## Features

- First-run administrator setup and login
- Member records and search
- Member waiver, orientation, membership and emergency-contact tracking
- Member certifications, including belay certification
- Staff records and staff certifications (CPR, AED, First Aid, etc.)
- Certification-type management
- Dashboard counts

## Run locally

1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Create and activate a virtual environment:

   **Windows**
   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   ```

   **macOS/Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

5. Start the app:
   ```bash
   python app.py
   ```

6. Open http://127.0.0.1:5000 in your browser.
7. Choose **initial setup** and create the first administrator account.

The SQLite database file (`climbtrack.db`) is created automatically on first run.

## GitHub

Upload the project source to a private or public GitHub repository. The `.gitignore` intentionally excludes the local database and virtual environment. Do not commit real member information, passwords, or the database file.

## Security notes

- SQL statements use SQLite parameter placeholders (`?`) rather than concatenating user input.
- Passwords are stored as Werkzeug password hashes, not plaintext.
- The first administrator is created through the one-time setup page; there is no hardcoded default password.
- The app uses Flask sessions. Set a long random `SECRET_KEY` environment variable before deployment.
- `debug=True` is for local development only. Do not expose the development server to the public internet.
- This is a classroom prototype, not a production system for sensitive personal data. Before real gym use, add CSRF protection, HTTPS, stronger role permissions, audit logs, backups, privacy controls, and a review of applicable waiver and data-retention requirements.
- A blank certification expiry date means no expiry date has been entered; it should not be treated as proof that a certification is current. Staff should verify the issuing organization's rules and the gym's policy.
