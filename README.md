# FamilyFinanceAgent2

Family expense tracking via WhatsApp with **fromMe support** - track expenses from your own connected phone.

## Requirements

- **Python 3.11 or 3.12** (Python 3.14 has compatibility issues with some dependencies)
- **WhatsAppAPI** (Node.js) running at `http://localhost:3000`

## Architecture

```
+------------------+       +----------------------+  webhook   +------------------+
|   WhatsApp       |<----->|   WhatsAppAPI        |----------->| FamilyFinance    |
|   (Phone)        |       |   (Node.js:3000)     |            | Agent2           |
|                  |       |                      |<-----------|  (Python:8000)   |
+------------------+       +----------------------+  send API  +------------------+
                                    |                                  |
                                    v                                  v
                           +----------------+               +------------------+
                           | SQLite         |               | SQLite           |
                           | (messages)     |               | (expenses/users) |
                           +----------------+               +------------------+
```

## Key Features

- **fromMe support**: Track expenses sent from your own phone (the phone connected to WhatsApp API)
- **Webhook-based**: Real-time message processing
- **SQLite**: No Docker or PostgreSQL required
- **Hebrew support**: Parses Hebrew expense messages

## Installation

### 1. Set up WhatsAppAPI (Node.js)

```bash
cd C:\Projects\WhatsAppAPI
npm install
npm start
```

Configure `.env` in WhatsAppAPI:
```env
WEBHOOK_URL=http://localhost:8000/webhook/whatsapp
```

### 2. Set up FamilyFinanceAgent2 (Python)

```bash
cd C:\Projects\FamilyFinanceAgent2
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

pip install -r requirements.txt
```

Configure `.env`:
```env
DATABASE_PATH=./data/family_finance.db
WHATSAPP_API_URL=http://localhost:3000
WHATSAPP_API_KEY=your-api-key
GEMINI_API_KEY=your-gemini-key
```

### 3. Initialize Database

```bash
python seed_data.py
```

Edit `seed_data.py` to set your actual WhatsApp IDs:
- `whatsapp_id`: Your phone number in format `972501234567@c.us`
- `group_id`: Your family group ID in format `123456789012345678@g.us`

## Running

### Start WhatsAppAPI (Terminal 1)
```bash
cd C:\Projects\WhatsAppAPI
npm start
```

### Start FamilyFinanceAgent2 (Terminal 2)
```bash
cd C:\Projects\FamilyFinanceAgent2
source venv/Scripts/activate  # or venv\Scripts\activate on Windows
uvicorn app.main:app --port 8000
```

## Usage

Send messages to your WhatsApp (group or direct):

```
50 pizza
100 שקל סופר
דלק 200
```

For monthly report:
```
דוח
report
סיכום
```

## API Endpoints

- `GET /` - API info
- `GET /health` - Health check
- `POST /webhook/whatsapp` - Webhook endpoint for WhatsAppAPI

## Project Structure

```
FamilyFinanceAgent2/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app
│   ├── config.py                  # Settings
│   ├── database.py                # SQLite connection
│   ├── models/                    # SQLAlchemy models
│   │   ├── base.py
│   │   ├── family.py
│   │   ├── user.py
│   │   ├── expense.py
│   │   └── whatsapp_group.py
│   ├── api/
│   │   └── webhook.py             # Webhook endpoint
│   └── services/
│       ├── whatsapp_client.py     # HTTP client for WhatsAppAPI
│       ├── message_processor.py   # Message handling + fromMe logic
│       ├── expense_parser.py      # Expense parsing
│       ├── gemini_client.py       # AI parsing fallback
│       └── report_generator.py    # Monthly reports
├── data/
│   └── family_finance.db          # SQLite database
├── requirements.txt
├── seed_data.py
└── .env
```
