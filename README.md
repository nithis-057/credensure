# CredenSure

[Open the live dashboard](https://credensure-rust.vercel.app/) · [Frontend guide](frontend/README.md) · [Generator API](backend/member1-aa-generator/API_DOCUMENTATION_FASTAPI.md)

CredenSure is a hackathon prototype for reviewing irregular income. Two merchants can earn the same amount in a month and still have very different amounts of cash available between payments. CredenSure shows when payments arrive, how much money goes out and how steady the balance remains.

## Explore the demo

The [Vercel demo](https://credensure-rust.vercel.app/) opens directly to **U-103**, a fictional retail merchant with **423 transactions over six months**. No login or upload is required.

1. Compare monthly inflows and outflows in **Behavior Snapshot**. Hover over the bars to inspect the values.
2. Look at **Income Stability**, **Cash Reliability** and **Risk Flags** alongside the activity heatmap.
3. Expand **How to read these factors** to see how payer diversity, settlement timing and closing balances affect the review.

The **78%** shown on the dashboard is a fixed illustration of cash-flow stability. It does not predict loan approval. The demo uses synthetic data and makes no lending decisions.

## Run locally

Clone the repository once. Both the dashboard and data generator are on `main`.

```sh
git clone https://github.com/nithis-057/credensure.git
cd credensure
```

### Dashboard

The frontend uses Next.js, React, Tailwind CSS and Recharts. With Node.js and npm installed, run these commands from the repository root.

```sh
cd frontend
npm ci
npm run dev
```

Open [localhost:3000](http://localhost:3000), sign in with `demo@example.com` and `demo`, then open [the sample merchant](http://localhost:3000/users/U-103). The mock login stores a demo token in your browser. Use dummy credentials and synthetic data only.

### Synthetic transaction generator

The FastAPI service generates Account Aggregator (AA) style statements for profiles such as retail merchants and gig workers. To try it independently, use Python 3.11 in a second terminal from the repository root.

```sh
cd backend/member1-aa-generator/backend
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open the [interactive API docs](http://127.0.0.1:8000/docs) or request a [retail merchant sample](http://127.0.0.1:8000/api/sample/retail_merchant).

## Integration status

| Component | Current behavior |
| --- | --- |
| [Public demo](https://credensure-rust.vercel.app/) | Standalone static export of the merchant dashboard. It runs without a backend or model service. |
| [Development frontend](frontend/) | Includes mock sign-in and a fixed sample profile. The user list and upload form need a separate analysis API. |
| [AA generator](backend/member1-aa-generator/) | Generates, validates and exports synthetic transactions. It does not implement the frontend’s user list or analysis endpoints. |

The Vercel demo was deployed directly. Pushing to GitHub does not automatically update the live site.

## License

[MIT](LICENSE)
