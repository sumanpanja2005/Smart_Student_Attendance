# Render Deployment Guide: Smart Attendance & Student Analytics System

This guide outlines how to deploy both the **FastAPI Backend** and the **React + Vite Frontend** to [Render](https://render.com) using the included `render.yaml` Blueprint file.

---

## Architecture Overview

```
                      +-----------------------------+
                      |   MongoDB Atlas (Free M0)   |
                      +--------------+--------------+
                                     ^
                                     | MONGODB_URI
                                     v
+------------------------+      +-------------------------------+
|  Render Static Site    | ---> |  Render Python Web Service    |
|  (React 18 + Vite)     |      |  (FastAPI + ML Model Engine)  |
|  smart-attendance-ui   |      |  smart-attendance-api         |
+------------------------+      +-------------------------------+
```

---

## Step 1: Set Up MongoDB Atlas (Free Cloud Database)

Since Render does not provide a native managed MongoDB database, use MongoDB Atlas (Free Tier):

1. Go to [mongodb.com/atlas](https://www.mongodb.com/cloud/atlas) and sign up or log in.
2. Create a free shared cluster (**M0 Free Tier**).
3. **Database Access:** Create a database user with read/write privileges (e.g. `attendance_admin` and a secure password).
4. **Network Access:** Under *Network Access*, add IP address `0.0.0.0/0` (Allow Access from Anywhere) so Render's dynamic IP instances can connect.
5. Click **Connect** -> **Drivers** -> Copy the connection string:
   ```text
   mongodb+srv://<username>:<password>@cluster0.xxxx.mongodb.net/?retryWrites=true&w=majority
   ```
   *(Replace `<username>` and `<password>` with your credentials).*

---

## Step 2: Push the Repository to GitHub

Ensure all recent files (including `render.yaml` and `backend/requirements.txt`) are committed and pushed:

```bash
git add .
git commit -m "Configure Render Blueprint deployment and ML model integration"
git push origin main
```

---

## Step 3: Deploy via Render Blueprint (One-Click)

1. Log in to [dashboard.render.com](https://dashboard.render.com/).
2. In the top-right corner, click **New +** -> **Blueprint**.
3. Connect your GitHub repository (`Smart Attendance`).
4. Render will automatically detect `render.yaml` and prepare two services:
   * **`smart-attendance-backend`** (Python Web Service)
   * **`smart-attendance-frontend`** (Static Site)
5. You will be prompted to enter the missing environment variables:
   * **`MONGODB_URI`**: Paste your MongoDB Atlas connection string from Step 1.
   * **`VITE_API_BASE_URL`**: Leave blank for now, or enter `https://smart-attendance-backend.onrender.com/api` (Render will generate the exact URL on creation).
6. Click **Apply**. Render will automatically build and start deploying both services.

---

## Step 4: Link Frontend to Backend URL

1. Once the backend deployment completes, copy its public URL from the Render Dashboard (e.g. `https://smart-attendance-backend.onrender.com`).
2. Go to your **`smart-attendance-frontend`** service -> **Environment**.
3. Set or update:
   ```env
   VITE_API_BASE_URL=https://smart-attendance-backend.onrender.com/api
   ```
4. Click **Save Changes**. Render will automatically trigger a re-build of the frontend so the API endpoint is baked into the client bundle.

---

## Step 5: Create Initial Administrator Account

To bootstrap the first administrator account:

### Option A: From Render Backend Shell
1. In the Render Dashboard, click on **`smart-attendance-backend`**.
2. Go to the **Shell** tab (or connect via SSH).
3. Run the admin CLI script:
   ```bash
   python app/cli/create_admin.py
   ```
4. Follow the interactive prompts to enter email, name, and admin password.

### Option B: Run locally against MongoDB Atlas
You can also run `create_admin.py` from your local terminal with your Atlas URI in `backend/.env`.

---

## Step 6: Verify Deployment

1. **Backend Health Check:**
   Visit: `https://<your-backend>.onrender.com/api/health`
   Should return:
   ```json
   {
     "status": "ok",
     "message": "Smart Attendance API is running",
     "database": "connected",
     "face_model": "ready"
   }
   ```

2. **ML Risk Model Status:**
   Visit: `https://<your-backend>.onrender.com/api/v1/ml/status`
   Should return:
   ```json
   {
     "status": "ready",
     "model_name": "RandomForest",
     "model_type": "RandomForestClassifier",
     "feature_count": 8
   }
   ```

3. **Frontend Application:**
   Open `https://<your-frontend>.onrender.com/login` and log in with your admin credentials.

---

## Important Production Notes

* **Render Free Tier Spin-Down:** Free web services sleep after 15 minutes of inactivity. The first request after sleep may take ~30–50 seconds to boot up.
* **CORS Settings:** In `render.yaml`, `CORS_ORIGINS` defaults to `*`. Once you have your finalized frontend domain, you can restrict it in the backend environment variables to `https://<your-frontend>.onrender.com`.
