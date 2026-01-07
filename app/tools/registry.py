"""Tool definitions in OpenAI function calling format."""
from app.categories import CATEGORY_ENUM

TOOLS = [
    # === Expense Tools ===
    {
        "type": "function",
        "function": {
            "name": "add_expense",
            "description": "Record a new expense. Use when the user reports spending money.",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {
                        "type": "number",
                        "description": "The amount of money spent"
                    },
                    "description": {
                        "type": "string",
                        "description": "What was purchased (e.g., 'pizza', 'taxi ride')"
                    },
                    "category": {
                        "type": "string",
                        "enum": CATEGORY_ENUM,
                        "description": "Expense category"
                    },
                    "currency": {
                        "type": "string",
                        "description": "Currency code (default: ILS)"
                    },
                    "is_fixed": {
                        "type": "boolean",
                        "description": "True for fixed expenses like rent, subscriptions. False for variable expenses."
                    }
                },
                "required": ["amount", "description", "category"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_expenses_report",
            "description": "Get expense report for a specific month.",
            "parameters": {
                "type": "object",
                "properties": {
                    "month": {"type": "integer", "description": "Month (1-12)"},
                    "year": {"type": "integer", "description": "Year"},
                    "category": {"type": "string", "description": "Filter by category"}
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_category_summary",
            "description": "Get spending trends for a category over months.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": CATEGORY_ENUM
                    },
                    "months_back": {"type": "integer", "description": "Months to analyze (default: 3)"}
                },
                "required": ["category"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_similar_expenses",
            "description": "Search for similar past expenses.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "limit": {"type": "integer", "description": "Max results"}
                },
                "required": ["query"]
            }
        }
    },

    # === Income Tools ===
    {
        "type": "function",
        "function": {
            "name": "add_income",
            "description": "Record income (salary, freelance, gift, etc.).",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {"type": "number", "description": "Income amount"},
                    "source": {
                        "type": "string",
                        "description": "Income source (salary, freelance, gift, refund, etc.)"
                    },
                    "is_fixed": {
                        "type": "boolean",
                        "description": "True for regular income (salary), false for one-time"
                    },
                    "description": {"type": "string", "description": "Optional details"}
                },
                "required": ["amount", "source"]
            }
        }
    },

    # === Financial Analysis Tools ===
    {
        "type": "function",
        "function": {
            "name": "get_financial_summary",
            "description": "Get financial overview: income, fixed expenses, disposable income, remaining budget.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_burn_rate",
            "description": "Get daily spending rate and projection. Shows warning if on track to overspend.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },

    # === Budget Tools ===
    {
        "type": "function",
        "function": {
            "name": "suggest_budget",
            "description": "Get a budget suggestion for a category based on past spending. Use before setting a budget.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": CATEGORY_ENUM
                    }
                },
                "required": ["category"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_budget",
            "description": "Set a monthly budget limit for a category. Only use after user confirms the amount.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": CATEGORY_ENUM
                    },
                    "limit_amount": {"type": "number", "description": "Monthly limit in ILS"}
                },
                "required": ["category", "limit_amount"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_budget",
            "description": "Check current spending vs budget limit for a category.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": CATEGORY_ENUM
                    }
                },
                "required": ["category"]
            }
        }
    }
]
