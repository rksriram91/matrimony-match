# Proposed Production Architecture: Matrimony Match Platform

This document outlines the cloud-neutral, enterprise-ready serverless architecture proposed for the **Matrimony Match Platform** on Google Cloud Platform (GCP).

---

## 1. High-Level Architectural Flow

The platform separates user management, the front-end user experience, database storage, and the deterministic Python calculations from the AI synthesis layers.

```
┌────────────────────────────────────────────────────────┐
│               Android Mobile Frontend                  │
│       (React Native / Flutter + Firebase SDK)          │
└──────────────────────────┬─────────────────────────────┘
                           │
                           │ HTTPS (with Firebase Auth Token)
                           ▼
┌────────────────────────────────────────────────────────┐
│                 GCP Cloud Run (API)                    │
│        (Dockerized FastAPI Core + pyswisseph)          │
└──────────┬─────────────────┬───────────────────┬───────┘
           │                 │                   │
           │ Read/Write      │ Read Secrets      │ Call Model
           ▼                 ▼                   ▼
┌────────────────────┐ ┌──────────────┐ ┌────────────────┐
│   GCP Firestore    │ │ GCP Secret   │ │ Vertex AI /    │
│ (User Profiles &   │ │   Manager    │ │ Gemini API     │
│  Saved Readings)   │ │(API Keys, etc)│ │ (AI Interpret) │
└────────────────────┘ └──────────────┘ └────────────────┘
```

---

## 2. Component Design & Technologies

### A. Mobile Client
*   **Framework:** React Native or Flutter.
*   **Authentication:** Firebase Auth SDK (Social Sign-in, Email/Password). It handles login sessions and passes JWT ID tokens to our backend API to securely authenticate each API call.

### B. Backend Web API (GCP Cloud Run)
*   **Framework:** **FastAPI (Python)**. High-performance, automatic OpenAPI docs, and natively async.
*   **Calculations:** Calls the existing `astro.py`, `yogas.py`, and `matching.py` modules.
*   **Containerization (Docker):** Bundles Python 3.11, the `pyswisseph` compiled C bindings, and Swiss Ephemeris data files.
*   **Execution:** Deployed to **GCP Cloud Run** for serverless autoscaling (scales down to 0 when idle to minimize costs, and handles thousands of parallel calls instantly).

### C. Database (GCP Firestore)
*   **Database Engine:** **Firestore (Native Mode)**. Fully managed, serverless NoSQL document store.
*   **Data Models:**
    *   `users`: Stores matchmaker meta-data.
    *   `profiles`: Contains raw birth details, geocodes, and the **compiled astro factsheet JSON** (calculated once, cached forever).
    *   `matches`: Stores calculated compatibility stats (Guna points, Porutham) and saved LLM reading texts (career, marriage, etc.) to prevent expensive repeat LLM invocations.

### D. Security & Secrets (GCP Secret Manager)
*   **Secret Manager:** Stores system-level credentials such as Gemini or OpenAI API keys. The Cloud Run service account is granted read-only access to specific secrets, which are loaded into backend environment variables at startup.

---

## 3. CI/CD Pipeline (GitHub Actions + Artifact Registry)

Every code push to the `main` branch triggers an automated build and deploy process:

```
┌──────────────┐      ┌─────────────────┐      ┌─────────────────────┐
│ Git Push to  │ ───> │ GitHub Actions  │ ───> │ GCP Artifact        │
│ main branch  │      │  (Test & Build) │      │  Registry (Docker)  │
└──────────────┘      └─────────────────┘      └──────────┬──────────┘
                                                          │
                                                          ▼ Deploy
                                                       ┌──────────────┐
                                                       │  GCP Cloud   │
                                                       │  Run Service │
                                                       └──────────────┘
```

1.  **Continuous Integration:** GitHub Actions checks out the code, runs linter checks, and executes Python tests.
2.  **Docker Build & Push:** Builds the Docker container, tags it with the Git SHA, authenticates with GCP using OIDC (Workload Identity Federation - no hardcoded credentials), and pushes the image to **GCP Artifact Registry**.
3.  **Continuous Deployment:** Updates Cloud Run to point to the new image, executing a zero-downtime rolling update.

---

## 4. Key Security Policies

1.  **Multi-Tenant Isolation:** Every single database query strictly filters documents based on the calling user's authenticated `matchmaker_id`.
2.  **No Secret Commits:** API keys are never written to the source code or git commits. They are injected into containers dynamically via GCP Secret Manager.
3.  **Principle of Least Privilege:** Cloud Run runs under a dedicated service account having *only* the specific Firestore and Secret Manager access permissions required.
