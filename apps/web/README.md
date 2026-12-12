# AI Marketing OS — Web

Next.js App Router frontend for the AI Marketing OS.

## Requirements
- Node.js 20.9 or later
- npm

## Local setup
1. Copy `.env.example` to `.env.local`.
2. Add the URL and publishable key from the dedicated **development** Supabase project.
3. From this directory run:

```bash
npm install
npm run dev
```

Open http://localhost:3000.

## Validation

```bash
npm run lint
npm run typecheck
npm run build
```

The current overview is a static foundation screen. Authentication, tenant selection, database-backed metrics, and operational actions are not yet implemented. Do not add production Supabase credentials.
