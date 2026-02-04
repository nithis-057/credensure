# CredenSure Frontend

Behavioral Intelligence Platform for financial analysis.

## Quick Start

```bash
# Install dependencies
npm install

# Run development server
npm run dev
```

## Project Structure

```
frontend/
├── app/                    # Next.js app directory
│   ├── layout.jsx          # Root layout
│   ├── page.jsx            # Home (redirects to login)
│   ├── globals.css         # Global styles
│   ├── login/page.jsx      # Login page
│   └── users/
│       ├── page.jsx        # Users list
│       └── [id]/page.jsx   # User detail dashboard
├── components/             # Reusable components
├── lib/                    # Utility functions
└── public/                 # Static assets
```

## Environment Variables

Create a `.env.local` file:

```
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```
