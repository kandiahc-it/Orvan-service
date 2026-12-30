# ORVAN AI Frontend & Enterprise Dashboard

This directory documents the frontend application structure for the ORVAN AI Customer Support Employee Platform.

## Architecture & Routes
The frontend integrates both the public high-converting landing page and the authenticated enterprise control plane:

- **Public Welcome Page**: Route `/` (rendered via `src/pages/LandingPage.js`)
- **Tenant Sign In**: Route `/login` (rendered via `src/pages/Login.js`)
- **Tenant Onboarding / Register**: Route `/register` (rendered via `src/pages/Register.js`)
- **Enterprise Control Plane**: Route `/dashboard` (rendered via `src/pages/DashboardLayout.js` and `src/pages/DashboardHome.js`)
- **AI Employee Identity Designer**: Route `/dashboard/ai-employee` (Task 5.1, `src/pages/AIEmployeeDesigner.js`)
- **Shared Human Support Inbox**: Route `/dashboard/inbox` (Task 5.2, `src/pages/SupportInbox.js`)
- **Knowledge Gap Backlog**: Route `/dashboard/knowledge-gaps` (Task 5.3, `src/pages/KnowledgeGaps.js`)

## API Client
The frontend interacts with the FastAPI backend via `src/services/api.js`, automatically attaching JWT tokens and `X-Tenant-ID` headers to preserve strict tenant isolation.
