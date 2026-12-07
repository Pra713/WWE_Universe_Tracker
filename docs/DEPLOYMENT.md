# Free Cloud Deployment & Android Setup Guide

Deploy the WWE Universe Tracker for **\$0** on **Streamlit Community Cloud** so you can use it from both your laptop and your Android phone anywhere.

---

## 1. Verify Secrets Are Not Tracked by Git

Before pushing to GitHub, verify `.streamlit/secrets.toml` is ignored by `.gitignore`:

```bat
git status
```

`.streamlit/secrets.toml` must **never** appear in `git status` or be committed to GitHub.

---

## 2. Push Your Code to GitHub

1. Create a free repository on [GitHub](https://github.com/new) (public or private).
2. Commit and push your project from Miniforge Prompt:
   ```bat
   git add .
   git commit -m "Complete WWE Universe Tracker"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO_NAME.git
   git push -u origin main
   ```

---

## 3. Deploy for Free on Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with your GitHub account.
2. Click **Create app → Yup, I have an app**.
3. Select:
   - **Repository:** `YOUR_USERNAME/YOUR_REPO_NAME`
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. Click **Advanced settings…** and open the **Secrets** box.
5. Copy the entire contents of your local `.streamlit/secrets.toml` and paste it into the **Secrets** box.
6. Click **Save** and **Deploy!**.

In ~1–2 minutes your app will be live at `https://your-app-name.streamlit.app`.

---

## 4. Pin to Your Android Phone Home Screen

1. Open your live `https://...streamlit.app` URL in **Chrome on Android**.
2. Tap the **⋮** menu in the top-right corner of Chrome.
3. Tap **Add to Home screen** → **Install / Add**.
4. You now have a one-tap **WWE Universe Tracker** icon on your Android home screen that syncs straight to your Google Sheet on Google Drive.
