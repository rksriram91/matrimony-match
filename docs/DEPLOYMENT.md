# Jadhagam Lab — Running, Autoscaling & Android Packaging

## 1. Local Development

Run the FastAPI server (uses local SQLite at `storage/analytics.db` by default):

```bash
.venv/bin/uvicorn main:app --reload --port 8080
```

Run the React frontend (dev server with `/api` proxy to `:8080`):

```bash
cd web
npm install
npm run dev
```

Or build the frontend once and let FastAPI serve both API + UI on `http://localhost:8080`:

```bash
cd web && npm run build
cd .. && .venv/bin/uvicorn main:app --port 8080
```

---

## 2. Autoscalable Cloud Run Deployment (GCP)

The multi-stage `Dockerfile` builds `web/dist` and bundles it into a single stateless Python 3.11 container serving both `/api/*` and the PWA.

`terraform/main.tf` configures:
- **Scale to zero** (`min_instance_count = 0`) up to **20 instances** (`max_instance_count = 20`) at **80 concurrent requests per instance** (~1,600 concurrent users out of the box).
- **`STORAGE_BACKEND=firestore`** so all replicas write anonymized analytics (`analytics_sessions`, `claim_feedback`, `blind_test_runs`, `what_if_events`, `match_feedback`) and server-side Blind Test keys (`blind_test_pending`) to GCP Firestore with zero local disk state.
- **Secret Manager** injection for optional `LLM_API_KEY`.

---

## 3. Packaging as a Native Android App (Capacitor)

Once your Cloud Run URL is live (e.g. `https://jadhagam-lab-xxxxx.a.run.app`):

```bash
cd web
npm install @capacitor/core @capacitor/cli @capacitor/android
VITE_API_BASE=https://<your-cloud-run-url> npm run build
npx cap add android
npx cap sync android
npx cap open android
```

From Android Studio, generate a signed `.aab` for Google Play Store or an `.apk` for direct distribution.

---

## 4. Analytics Tables (Privacy-First, Zero PII)

No names, exact birth dates, exact birth times, or personal identifiers are stored.

| Table / Collection | Purpose |
|---|---|
| `analytics_sessions` | Anonymized session UUID, birth decade (`1990s`), country, Lagna, Moon sign, Nakshatra |
| `claim_feedback` | Every `spot_on` / `partial` / `bullshit` / `too_early` vote tagged with `rule_id`, `domain`, `is_real_chart` (`1` vs `0`), and `source_mode` |
| `blind_test_runs` | Real-chart accuracy %, Decoy-chart accuracy %, and Net Lift % per blind test |
| `what_if_events` | Shift delta (time/date/place), whether Lagna/yogas flipped, and whether user preferred Real vs. Alternate |
| `match_feedback` | Predicted Porutham/Guna/Dosha verdict vs. real-world relationship outcome |
