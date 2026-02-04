# 📚 FastAPI API Documentation

Full reference for the AA Data Generator API.

## Base URL
`http://localhost:8000`

---

## 🏥 Health & Utility

### `GET /health`
Returns the status of the API.
**Response**: `HealthResponse` model.

### `GET /api/profiles`
Returns descriptions of all 7 user profiles supported by the generator.

---

## 🛠️ Data Generation

### `POST /api/generate_aa_data`
Generates a new set of synthetic AA data.
**Request Body**: `GenerateDataRequest`
- `profile` (optional): Generate only for a specific profile.
- `num_users` (optional): Defaults to 10 for single profile.
- `include_all_profiles` (bool): Defaults to true.
- `filter_upi` (bool): Only return UPI transactions.

**Response**: Returns data and a `cache_key`.

---

## 🔍 Data Retrieval

### `GET /api/user_data/{user_id}`
Fetches all transactions for a specific user ID (e.g., `U001`).
**Query Params**:
- `cache_key`: Required. From the generation step.

### `GET /api/sample/{profile}`
Returns 50 sample transactions for a specific profile without running a full generation.

### `GET /api/stats`
Returns statistical analysis of the currently generated data (Credit/Debit ratio, UPI %, etc.).

---

## 💾 Export & Validation

### `POST /api/download/{format}`
Exports the cached data to a file.
**Path Param**: `json` or `csv`.
**Request Body**: `{ "cache_key": "..." }`

### `POST /api/validate`
Upload a list of transactions to see if they match the AA schema and are normalized correctly.

---

## 📘 Schema Reference

All data follows the Account Aggregator standard format:
- `internal_user_id`: Unique identifier.
- `timestamp`: ISO 8601.
- `amount`: Float.
- `direction`: "credit" | "debit".
- `is_merchant`: Boolean.
- `is_upi`: Boolean.
- `balance_after`: Running balance.
