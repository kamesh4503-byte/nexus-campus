# Nexus Campus — Futuristic Student Portal

A student portal frontend with an animated cyberpunk login screen, a colorful glass-card dashboard, and mock-data-first architecture so it works standalone before your backend exists.

## What's new

- **Dark/light theme toggle** — click the ☀️/🌙 button (top-right on login, top of sidebar elsewhere). Persists across visits via localStorage.
- **Skeleton loading shimmer** — cards and tables show an animated shimmer placeholder while mock/real data loads, instead of plain "Loading…" text.
- **Live ticking clock** — top of the sidebar on every page, updates every second.
- **Admin dashboard** (`admin.html`) — separate from student login, password-gated, shows total logins, a bar chart of logins per day, and a table of recent login timestamps + IPs. **Never shows usernames or passwords** — only the same event metadata `server.py` already logs.
  - Default password: `nexus-admin-2026` — **change this** by editing `ADMIN_PASSWORD` near the top of `server.py` before sharing your link with anyone.
  - This is a lightweight gate for casual class testing, not real security — don't reuse a password you care about, and don't rely on it to protect sensitive data.

## Files

```
futuristic-portal/
├── index.html          Animated login (particle network + glowing logo)
├── dashboard.html       Colorful metric cards + progress ring
├── attendance.html      Neon punch-card attendance view
├── assignments.html     Assignment list + submit
├── timetable.html       Color-coded weekly timetable
├── chatbot.html         AI assistant chat
├── admin.html            Password-gated login-activity dashboard
├── css/style.css        All styling — single design system, dark + light themes
├── js/
│   ├── api.js           Talks to backend, falls back to mock data
│   ├── auth.js          Login guard + sidebar + clock + theme wiring
│   ├── login-fx.js      Particle background + mouse parallax + typing effect
│   └── theme.js         Shared dark/light theme toggle module
├── server.py             Serves the site + login-event logging + admin API
└── README.md
```

## How to run it

```bash
cd futuristic-portal
python server.py
```
Open **http://localhost:5500**. Any username/password logs you in — it's running on mock data.

## Making this genuinely public (not just localhost)

**Important: this project will NOT fully work on Netlify, Vercel, or GitHub Pages.** Those are static-file hosts only — they can't run `server.py`, so login logging, the admin dashboard, and the PDF library API will all fail on them (though the student-facing pages will still *look* fine, since they fall back to mock data automatically).

To get a permanent public link where everything works, deploy to a host that runs Python continuously — **Render.com** is free and straightforward:

1. Push this folder to a GitHub repo (Render deploys from Git).
2. On [render.com](https://render.com), sign up free and click **New → Web Service**, connect your repo.
3. Render should auto-detect `render.yaml` in this folder. If not, set manually: Environment = Python 3, Build Command = *(leave blank)*, Start Command = `python server.py`.
4. In the service's **Environment** tab, add `ADMIN_PASSWORD` with your own value (don't rely on the code default once this is public).
5. Deploy. You'll get a permanent URL like `https://nexus-campus-xxxx.onrender.com` — share that, not a Netlify link.

Free tier note: the service sleeps after 15 minutes of no traffic and takes ~1 minute to wake up on the next visit. Fine for class testing, not for production use.

`server.py` records that a login happened — timestamp, IP, and a running count — to `login_log.txt`. It **never writes the username or password to disk or to the terminal.** The typed username is only echoed back to your own browser so the dashboard can say "Welcome, [name]" — it's not stored anywhere on the server.

## Connecting your friend's real backend

Open `js/api.js` and change one line:
```js
const API_BASE_URL = "https://your-backend-url.example.com";
```

Your backend needs to implement:

| Method | Route                          | Request body           | Response                                              |
|--------|---------------------------------|-------------------------|--------------------------------------------------------|
| POST   | `/api/login`                    | `{ username, password }` | `{ token, name, roll_no }`                             |
| GET    | `/api/attendance`               | —                        | `{ percentage, records: [{date, status}] }`             |
| GET    | `/api/assignments`              | —                        | `[{ id, title, subject, due_date, status }]`            |
| POST   | `/api/assignments/{id}/submit`  | `{ text }`               | `{ status: "submitted" }`                               |
| GET    | `/api/timetable`                | —                        | `{ days: [...], periods: [...], grid: [[...]] }`         |
| POST   | `/api/chatbot`                  | `{ message }`            | `{ reply }`                                             |

The frontend sends the login token as `Authorization: Bearer <token>` on every request after login. If any route is unreachable or 404s, the app **automatically falls back to mock data** instead of breaking — so you can wire routes up one at a time. Once everything's live, set `USE_MOCK_IF_UNREACHABLE = false` in `js/api.js` to turn the fallback off.

**CORS**: if the frontend and backend run on different origins, your backend needs CORS middleware, e.g. for FastAPI:
```python
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # or your frontend's exact origin
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Design notes
Colors, fonts, and every animation live in `css/style.css` as CSS variables at the top — change `--cyan`, `--magenta`, `--purple`, etc. to retheme the whole app in one place.
