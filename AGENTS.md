# D:\AINOC — AGENTS.md

Two-project monorepo: `backend/` (Express.js + TypeScript API) and `frontend/` (Next.js 14 + TypeScript app).

## Quickstart

### Backend (`cd backend`)

| Command | Description |
|---|---|
| `npm install` | Install dependencies |
| `cp .env.example .env` | Fill in `DATABASE_URL` |
| `npm run migrate` | Run database migrations |
| `npm run verify` | Verify database connection |
| `npm run dev` | Start dev server with hot reload (`ts-node-dev`) |
| `npm run build` | TypeScript compilation (`tsc`) |
| `npm run start` | Start production (`node dist/server.js`) |
| `npm test` | Run test suite (`jest`) — sequential (`maxWorkers: 1`) |
| `npm test:watch` | Run tests in watch mode |

### Frontend (`cd frontend`)

| Command | Description |
|---|---|
| `npm install` | Install dependencies |
| `cp .env.example .env.local` | From `.env.example` |
| `npm run dev` | Start dev server (`next dev`) |
| `npm run build` | Build for production (`next build`) |
| `npm start` | Start production (`next start`) |
| `npm run lint` | Run ESLint (`next lint`) |
| `npm test` | Run test suite (`jest`) |
| `npm test:watch` | Run tests in watch mode |

### Root-level flow (order matters)

1. `cd backend && npm install && cp .env.example .env` (fill in `DATABASE_URL`)
2. `cd ../frontend && npm install && cp .env.example .env.local`
3. `cd backend && npm run migrate && npm run verify`
4. `cd backend && npm run dev` (port 3001) & `cd frontend && npm run dev` (port 3000)

## Database

- PostgreSQL via Supabase
- Required order: `migrate` → `verify` → (optional) `seed`
- `.env` must exist in `backend/` with `DATABASE_URL`
- `.env.local` in `frontend/` only needs `NEXT_PUBLIC_API_URL`

## Testing quirks

- Backend tests run sequentially (`maxWorkers: 1`) to avoid database conflicts
- Frontend tests use `jest-environment-jsdom` with `@testing-library/react`
- Property-based tests use `fast-check` — 39 formally specified properties
- Do not remove or redesign properties without updating both the design doc and tests

## Key entry points

- Backend: `backend/src/server.ts`
- Frontend: `frontend/src/app/page.tsx` (landing), `frontend/src/app/layout.tsx` (root layout)

## Development flow

1. `cd backend && npm install && cp .env.example .env` (fill in `DATABASE_URL`)
2. `cd ../frontend && npm install && cp .env.example .env.local`
3. `cd backend && npm run migrate && npm run verify`
4. `cd backend && npm run dev` (port 3001) & `cd frontend && npm run dev` (port 3000)
5. Run tests: `cd backend && npm test` and `cd frontend && npm test`