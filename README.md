# DineWise

**Team Culinary Coders** · NYU Tandon LeetCode Bootcamp · Spring 2026

A single-page web application that lets users discover, compare, locate,
and save local restaurants — powered by live data from the Yelp Fusion API.

---

## What's in this folder

```
dinewise/
├── backend/                  ← Flask API server
│   ├── app.py                ← Main entrypoint (run this)
│   ├── config.py             ← Yelp API key + base URLs
│   ├── database.py           ← SQLite schema + init (6 tables, 3NF)
│   ├── requirements.txt      ← Python dependencies
│   ├── .env.example          ← Sample environment file
│   └── routes/               ← One module per feature
│       ├── autocomplete.py   ← /api/autocomplete
│       ├── search.py         ← /api/search and /api/business/<id>
│       ├── reviews.py        ← /api/reviews
│       ├── compare.py        ← /api/compare (popularity heuristic)
│       ├── locator.py        ← /api/locator (geospatial)
│       ├── wishlist.py       ← /api/wishlist (GET/POST/DELETE)
│       └── notifications.py  ← /api/notifications
│
└── frontend/                 ← Single-page app (vanilla JS, served by Flask)
    ├── index.html            ← Markup + structure
    ├── style.css             ← Editorial dark theme
    └── app.js                ← All interactivity & API calls
```

---

## How to run it (for the demo tomorrow)

You'll run this **locally** on your laptop. **Do NOT use Google Colab** — this
is a Flask web server, it needs to listen on a real port that your browser
can reach. Colab is for notebooks, not web servers.

### Step 1 — Open a terminal in this folder

On macOS: open **Terminal**, then type `cd ` and drag the `dinewise` folder
into the window. Press Enter.

On Windows: open **Command Prompt** or **PowerShell**, then `cd path\to\dinewise`.

### Step 2 — Install Python dependencies

```bash
cd backend
pip install -r requirements.txt
```

If `pip` doesn't work, try `pip3` or `python3 -m pip install -r requirements.txt`.

### Step 3 — Run the server

```bash
python app.py
```

(Or `python3 app.py` if `python` isn't recognized.)

You should see:

```
============================================================
  DineWise Backend - Culinary Coders
  NYU Tandon LeetCode Bootcamp
============================================================
  Server running at: http://127.0.0.1:5000
  Open that URL in your browser to view the demo!
============================================================
 * Running on http://127.0.0.1:5000
```

### Step 4 — Open the app

Go to **http://127.0.0.1:5000** in your browser. The DineWise UI loads,
runs an initial search, and you're ready to demo.

To stop the server: press **Ctrl + C** in the terminal.

---

## Demo walkthrough (suggested order for the presentation)

1. **Open the app** → the home page loads with a default search showing
   live pizza places in NYC.

2. **Type "del"** in the "What" field → live autocomplete dropdown appears
   showing "Delivery", "Delis", and matching businesses. *Talking point:
   debounced API calls protect the rate limit.*

3. **Run a search** → grid populates with cards. Click any card → modal
   opens showing details + 3 review excerpts. *Talking point: two parallel
   API calls (details + reviews) using `Promise.all`.*

4. **Click "☆ Save"** on a card → toast appears, wishlist counter increments.

5. **Click "Compare"** in the nav → run the default Katz's vs L'Industrie
   comparison. *Talking point: the popularity heuristic = rating × review
   count, plus the animated bar showing relative score.*

6. **Click "Near Me"** → defaults to NYU Tandon coordinates. Press
   "Find restaurants" → 1-mile radius results sorted by distance, with
   distance pills on each card.

7. **Click "Wishlist"** → see what you saved earlier.

8. **Click "Alerts"** → seeded notifications show up, demonstrating the
   Notification + Event tables joined together. Mark one as read.

---

## What's covered from the syllabus

| Syllabus requirement                                     | Status |
| -------------------------------------------------------- | ------ |
| Search & Browse with location/cuisine/price/rating       | ✅     |
| Restaurant details (reviews, ratings, photos, Yelp link) | ✅     |
| Side-by-side comparison with algorithm                   | ✅     |
| Store Locator (geospatial)                               | ✅     |
| Wishlist with relational mapping                         | ✅     |
| Event/Promotion notifications                            | ✅     |
| 3NF SQLite schema (6 tables, parameterized queries)      | ✅     |
| Robust HTTP error handling (no more 404 crashes)         | ✅     |
| User authentication (Firebase JWT)                       | 🔜 planned |

---

## Troubleshooting

**"ModuleNotFoundError: No module named 'flask'"**
You skipped `pip install -r requirements.txt`. Run that first.

**"Address already in use"**
Something else is on port 5000. Either close the other thing, or change the
port in the last line of `app.py` to e.g. `app.run(port=5001)` and visit
`http://127.0.0.1:5001`.

**"Yelp API request timed out" or 401 errors**
The Yelp API key may have been revoked. Generate a fresh one from
https://docs.developer.yelp.com/, paste it into a new file called `.env`
inside `backend/` (use `.env.example` as a template), then restart.

**404 on the reviews endpoint**
This was the bug in the original midterm demo. It's now handled gracefully —
you'll see a clean "Business not found" message instead of a crash. The Yelp
ID `katzs-delicatessen-new-york` works reliably; some legacy aliases like
`joes-pizza-new-york-5` have been retired by Yelp.
