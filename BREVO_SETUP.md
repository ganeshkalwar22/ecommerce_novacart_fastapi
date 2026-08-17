# NovaCart — Brevo Email Setup

NovaCart now sends transactional emails through Brevo's HTTPS API. No direct Gmail SMTP connection is required.

## 1. Verify the sender in Brevo

In Brevo, go to **Settings → Senders, domains, IPs → Senders** and verify the sender email you want to use.

For the supplied project, the configured sender is:

```text
gkalwar51@gmail.com
```

## 2. Create a Brevo API key

Go to **Settings → SMTP & API → API Keys** and create a new API key.

Do not commit the API key to GitHub or share it publicly.

## 3. Configure `.env`

Open `.env` and replace:

```env
BREVO_API_KEY=PASTE_YOUR_BREVO_API_KEY_HERE
```

with your actual Brevo API key.

The relevant settings are:

```env
EMAIL_PROVIDER=brevo
BREVO_API_KEY=your_brevo_api_key
EMAIL_FROM=gkalwar51@gmail.com
EMAIL_FROM_NAME=NovaCart
FRONTEND_BASE_URL=http://localhost:8000
```

## 4. Rebuild the Docker application

From the project directory:

```bash
docker compose down
docker compose up -d --build
```

Check the containers:

```bash
docker compose ps
```

The `db` container should be healthy and the `web` container should be running.

## 5. Test Brevo directly from the web container

```bash
docker compose exec web python -c "from app.services.email import send_email; print(send_email('YOUR_TEST_RECIPIENT@gmail.com', 'NovaCart Brevo Test', 'This is a test email from NovaCart.'))"
```

A successful request prints:

```text
True
```

## 6. Test NovaCart features

The existing application code already calls the common `send_email()` function for:

- registration/welcome emails
- buyer order confirmation
- relevant seller order notification
- forgot-password email
- password-changed confirmation

No frontend changes are required for the Brevo migration.

## Important

If an API key was previously exposed or committed, revoke/rotate it in the provider dashboard and use a new key.
