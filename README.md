# FamilyFinanceAgent

Autonomous family finance tracking agent via WhatsApp. Uses LLM function calling to understand natural language, manage expenses, track income, and provide smart budget insights.

## Features

- **Natural Language**: "50 pizza", "got salary 15000", "how much can I still spend?"
- **Income & Expense Tracking**: Track both money in and money out
- **Smart Budgeting**: Suggests budgets based on spending history
- **Proactive Alerts**: Warns when you're on track to overspend
- **Financial Summary**: See disposable income, remaining budget at a glance
- **Conversation Memory**: Remembers context within a chat session
- **Semantic Search**: Finds similar past expenses using vector embeddings
- **Multi-Provider LLM**: Works with OpenRouter (cloud) or Ollama (local)
- **Hebrew + English**: Supports both languages

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────────────────────────┐
│  WhatsApp   │────▶│ WhatsAppAPI │────▶│     FamilyFinanceAgent          │
│   (Phone)   │◀────│ (Node:3000) │◀────│        (Python:8000)            │
└─────────────┘     └─────────────┘     │                                 │
                                        │  ┌───────────┐  ┌────────────┐  │
                                        │  │   Agent   │──│ LLM Client │  │
                                        │  │  Service  │  │ (OpenAI)   │  │
                                        │  └─────┬─────┘  └────────────┘  │
                                        │        │                        │
                                        │  ┌─────┴─────┐  ┌────────────┐  │
                                        │  │   Tools   │──│ Financial  │  │
                                        │  ├───────────┤  │   Engine   │  │
                                        │  │ SQLite    │  └────────────┘  │
                                        │  │ ChromaDB  │                  │
                                        │  └───────────┘                  │
                                        └─────────────────────────────────┘
```

## Requirements

- Python 3.11+
- WhatsAppAPI (Node.js) at `http://localhost:3000`
- LLM provider: OpenRouter API key OR local Ollama

## Installation

### 1. Clone and setup

```bash
cd C:\Projects\FamilyFinanceAgent
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

pip install -r requirements.txt
```

### 2. Configure environment

Create `.env` file:

```env
# Database
DATABASE_PATH=./data/family_finance.db

# WhatsApp API
WHATSAPP_API_URL=http://localhost:3000
WHATSAPP_API_KEY=your-whatsapp-api-key

# LLM Provider (choose one)
# Option A: OpenRouter (cloud)
LLM_PROVIDER=openrouter
LLM_API_KEY=sk-or-v1-xxxxxxxxxxxx
LLM_MODEL=anthropic/claude-3.5-sonnet

# Option B: Ollama (local)
# LLM_PROVIDER=local
# LLM_MODEL=llama3.2
```

### 3. Run the application

**Terminal 1 - WhatsAppAPI:**
```bash
cd C:\Projects\WhatsAppAPI
npm start
```

**Terminal 2 - Agent:**
```bash
cd C:\Projects\FamilyFinanceAgent
venv\Scripts\activate
uvicorn app.main:app --port 8000
```

## Usage Examples

### Record Expenses
```
50 pizza
קפה 15
paid 200 for groceries
rent 3500 (fixed expense)
```

### Record Income
```
got salary 15000
received 500 freelance payment
```

### Financial Overview
```
show my financial summary
how much can I still spend?
what's my burn rate?
```

### Budget Management
```
suggest a budget for food
set food budget to 500
check my food budget
```

### Reports
```
how much did I spend this month?
show me food expenses
what's my transport spending trend?
```

### Search History
```
did I buy pizza before?
how do I usually categorize uber?
```

## Agent Tools

### Expense Tools
| Tool | Description |
|------|-------------|
| `add_expense` | Record expense with amount, description, category, is_fixed flag |
| `get_expenses_report` | Monthly breakdown by category |
| `get_category_summary` | Spending trend for a category over months |
| `search_similar_expenses` | Semantic search for past expenses |

### Income Tools
| Tool | Description |
|------|-------------|
| `add_income` | Record income (salary, freelance, gifts) with is_fixed flag |

### Financial Tools
| Tool | Description |
|------|-------------|
| `get_financial_summary` | Income, fixed expenses, disposable income, remaining |
| `get_burn_rate` | Daily spending rate and month-end projection |

### Budget Tools
| Tool | Description |
|------|-------------|
| `suggest_budget` | Get budget recommendation based on 3-month history |
| `set_budget` | Set monthly limit for a category |
| `check_budget` | Check spending vs limit for a category |

## Financial Concepts

- **Fixed Expenses**: Rent, subscriptions, bills - deducted from income first
- **Variable Expenses**: Food, transport, entertainment - tracked against disposable income
- **Disposable Income**: Income minus fixed expenses - your actual spending budget
- **Burn Rate**: Daily spending pace - warns if on track to overspend

## Categories

`food`, `transport`, `groceries`, `entertainment`, `utilities`, `health`, `shopping`, `other`

## Testing

Run all tests (78 total including LLM integration):

```bash
pytest tests/ -v
```

Run only unit tests (fast, no LLM):
```bash
pytest tests/ -v --ignore=tests/test_integration.py
```

Run integration tests (requires valid LLM_API_KEY):
```bash
pytest tests/test_integration.py -v -s
```

## Project Structure

```
FamilyFinanceAgent/
├── app/
│   ├── main.py                 # FastAPI entry point
│   ├── config.py               # Environment settings
│   ├── database.py             # SQLAlchemy async setup
│   ├── models/
│   │   ├── expense.py          # Expense with is_fixed flag
│   │   ├── income.py           # Income tracking
│   │   ├── budget.py           # Category budget limits
│   │   ├── recurring.py        # Recurring expense patterns
│   │   ├── user.py
│   │   ├── family.py
│   │   └── whatsapp_group.py
│   ├── api/
│   │   └── webhook.py          # WhatsApp webhook handler
│   ├── services/
│   │   ├── agent.py            # Main agent with tool execution
│   │   ├── llm_client.py       # OpenAI-compatible LLM client
│   │   ├── financial_engine.py # Core financial calculations
│   │   ├── vector_db.py        # ChromaDB for semantic search
│   │   ├── message_processor.py
│   │   └── whatsapp_client.py
│   └── tools/
│       ├── registry.py         # Tool definitions (OpenAI format)
│       ├── expense_tools.py    # add_expense with proactive alerts
│       ├── report_tools.py     # get_expenses_report, get_category_summary
│       ├── financial_tools.py  # income, budget, burn rate tools
│       └── memory_tools.py     # search_similar_expenses
├── tests/
│   ├── conftest.py             # Shared test fixtures
│   ├── test_models.py          # Database model tests
│   ├── test_financial_engine.py
│   ├── test_financial_tools.py
│   ├── test_expense_tools.py
│   ├── test_report_tools.py
│   ├── test_memory_tools.py
│   ├── test_agent.py
│   ├── test_api.py
│   └── test_integration.py     # End-to-end LLM tests
├── data/
│   └── family_finance.db       # SQLite database
├── chroma_db/                  # Vector embeddings
├── requirements.txt
├── pytest.ini
├── CHANGELOG.md
└── .env
```

## LLM Providers

### OpenRouter (Recommended)

Access to Claude, GPT-4, Llama, Mistral, and more.

```env
LLM_PROVIDER=openrouter
LLM_API_KEY=sk-or-v1-xxxx
LLM_MODEL=anthropic/claude-3.5-sonnet
```

Popular models:
- `anthropic/claude-3.5-sonnet` - Best quality
- `openai/gpt-4o-mini` - Fast and cheap
- `meta-llama/llama-3.1-70b-instruct` - Open source
- `xiaomi/mimo-v2-flash:free` - Free tier

### Ollama (Local)

Run models locally with no API costs.

```bash
# Install Ollama, then:
ollama pull llama3.2
ollama serve
```

```env
LLM_PROVIDER=local
LLM_MODEL=llama3.2
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /` | API info |
| `GET /health` | Health check |
| `POST /webhook/whatsapp` | WhatsApp message webhook |

## Version

**v3.1.0** - Financial Brain + Test Suite
