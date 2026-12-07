# Google Drive / Google Sheets Setup Guide (100% Free)

Follow these steps once to connect the WWE Universe Tracker to a Google Sheet stored in your Google Drive. No credit card or paid plan is required.

---

## 1. Create Your Google Sheet in Google Drive

1. Open [Google Drive](https://drive.google.com/) and create a **New → Google Sheets** workbook (e.g., name it `WWE Universe Tracker`).
2. Copy the **Spreadsheet ID** from your browser URL:
   ```text
   https://docs.google.com/spreadsheets/d/THIS_PART_IS_THE_SPREADSHEET_ID/edit
   ```
   *(The app also accepts the full URL if you prefer pasting the whole link.)*

---

## 2. Create a Free Google Cloud Service Account

1. Go to the [Google Cloud Console](https://console.cloud.google.com/) and sign in with your Google account.
2. Click **Select a project → New Project**, name it `wwe-universe-tracker`, and click **Create**.
3. Enable the two required APIs (both are free for personal usage):
   - Open **APIs & Services → Library**, search **Google Sheets API**, and click **Enable**.
   - Search **Google Drive API**, and click **Enable**.
4. Create the Service Account:
   - Go to **APIs & Services → Credentials → Create Credentials → Service Account**.
   - Give it a name (e.g., `wwe-tracker-bot`) and click **Create and Continue → Done**.
5. Download its JSON key:
   - Click on the newly created service account email.
   - Open the **Keys** tab → **Add Key → Create new key → JSON → Create**.
   - Keep this downloaded `.json` file private (**never commit it to Git**).

---

## 3. Share Your Google Sheet With the Service Account

1. Open the downloaded `.json` key file and copy the `"client_email"` address (looks like `wwe-tracker-bot@....iam.gserviceaccount.com`).
2. Open your `WWE Universe Tracker` Google Sheet in Google Drive.
3. Click **Share**, paste that `client_email`, set role to **Editor**, uncheck *Notify people*, and click **Share**.

---

## 4. Configure Local Secrets (`.streamlit/secrets.toml`)

1. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` (already gitignored).
2. Set `storage_backend = "gsheets"`.
3. Paste your Spreadsheet ID under `[gsheets]`.
4. Copy the fields from your downloaded `.json` key file into `[gcp_service_account]`.
   > [!IMPORTANT]
   > `.toml` files use `key = "value"` with **equals signs (`=`)** and **no trailing commas** (unlike `.json` which uses `key: "value",`). Keep `private_key` on a single line with `\n` escapes just as it appears in the JSON file.

   ```toml
   storage_backend = "gsheets"

   [gsheets]
   spreadsheet_id = "YOUR_SPREADSHEET_ID_HERE"

   [gcp_service_account]
   type = "service_account"
   project_id = "..."
   private_key_id = "..."
   private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
   client_email = "..."
   client_id = "..."
   auth_uri = "https://accounts.google.com/o/oauth2/auth"
   token_uri = "https://oauth2.googleapis.com/token"
   auth_provider_x509_cert_url = "https://www.googleapis.com/oauth2/v1/certs"
   client_x509_cert_url = "..."
   ```
5. Run `streamlit run app.py`.
6. Open **💾 Data & Backup** and click **📑 Sync All Sheet Tabs** (or simply start using the app — missing reference tabs `roster`, `shows`, `match_types`, and `titles` will auto-populate from `data/*.csv` automatically!).

> [!TIP]
> You can switch back to local CSV mode anytime by setting `storage_backend = "local"` in `.streamlit/secrets.toml`.

---

## Troubleshooting

- **`invalid_grant: Invalid JWT ... Check your iat and exp values`:** Your computer's system clock/date is out of sync with Google's servers. On Windows, open **Settings → Time & language → Date & time**, enable **Set time automatically**, and click **Sync now**, then refresh the app.
- **`SpreadsheetNotFound` / permission error:** Make sure your Google Sheet is shared as **Editor** with the exact `client_email` from your service account JSON.
