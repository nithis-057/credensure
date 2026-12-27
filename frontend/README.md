# CredenSure frontend

[Live dashboard](https://credensure-rust.vercel.app/) · [Project overview](../README.md) · [AA generator reference](../backend/member1-aa-generator/API_DOCUMENTATION_FASTAPI.md)

The development app uses the Next.js App Router, React, Tailwind CSS and Recharts. The public demo opens the synthetic merchant profile directly. This app also includes a mock login, a user list and an upload form.

## Run the dashboard

From the repository root, run the following commands.

```sh
cd frontend
npm ci
npm run dev
```

1. Open [the login page](http://localhost:3000/login). Use `demo@example.com` and `demo`. The mock login accepts any valid email format and nonempty password.
2. After signing in, open [the U-103 dashboard](http://localhost:3000/users/U-103). You can go directly there even when the user list is empty.
3. Compare the monthly totals with the activity heatmap. Every profile ID displays the same synthetic merchant in this prototype.

For a production build, run `npm run build` followed by `npm start` from this directory. This starts the multi-page development app in production mode. The [Vercel demo](https://credensure-rust.vercel.app/) is a separate static export.

## Connect an analysis API

The sample profile works without an API. To use the user list or upload form, configure a compatible service in `frontend/.env.local` and restart Next.js. The default value is shown below.

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

| Feature | Request using the default base URL | Expected response |
| --- | --- | --- |
| User list | `GET /api/users` | JSON object containing a `users` array |
| Statement upload | `POST /api/analyze` with multipart field `file` | JSON object containing `user_id` |

The bundled generator provides neither endpoint. Running it alone leaves the user list empty. Use only synthetic files and dummy login details. Mock authentication does not protect sensitive data.

## Source guide

- [Login and session handling](lib/auth.js) stores a mock token in local storage.
- [API client](lib/axios.js) sets the base URL and attaches the token.
- [User list](app/users/page.jsx) loads profiles and handles uploads.
- [Merchant dashboard](app/users/%5Bid%5D/page.jsx) contains the sample data, charts and risk indicators.
