# AutoDoc Frontend

The React app for managing projects, answering the organization questionnaire, and filling out forms.

## Run locally

From the repository root, using Node.js 22:

```bash
cd frontend
npm ci
npm run dev
```

Open the URL Vite prints (usually `http://localhost:5173`). Vite forwards `/api` requests to the [backend](../backend/README.md) at `http://127.0.0.1:8000`.

Run `npm run lint` to check the code or `npm run build` to build the site into `dist/`. For Docker setup, see the [root README](../README.md#docker).
