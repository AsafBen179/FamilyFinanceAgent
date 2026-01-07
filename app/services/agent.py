"""
Autonomous Agent Service for Family Finance tracking.
Uses OpenAI-compatible API for LLM calls (works with OpenRouter and Ollama).
"""
import json
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.llm_client import llm_client
from app.tools.registry import TOOLS
from app.tools import expense_tools, report_tools, memory_tools, financial_tools
import logging

logger = logging.getLogger(__name__)


def _is_hebrew(text: str) -> bool:
    """Check if text contains Hebrew characters."""
    return any('\u0590' <= c <= '\u05FF' for c in text)


# Bilingual error messages (Hebrew / English)
ERROR_MESSAGES = {
    "agent_unavailable": {
        "he": "הסוכן לא זמין. בדוק את הגדרות ה-LLM.",
        "en": "Agent not available. Check LLM configuration."
    },
    "something_wrong": {
        "he": "מצטער, משהו השתבש: {error}",
        "en": "Sorry, something went wrong: {error}"
    },
    "process_failed": {
        "he": "לא הצלחתי לעבד את זה. נסה שוב.",
        "en": "I couldn't process that. Please try again."
    },
    "request_timeout": {
        "he": "הבקשה לקחה יותר מדי זמן. נסה שוב.",
        "en": "Request took too long. Please try again."
    }
}


def _get_error(key: str, is_hebrew: bool, **kwargs) -> str:
    """Get error message in appropriate language."""
    lang = "he" if is_hebrew else "en"
    msg = ERROR_MESSAGES.get(key, {}).get(lang, ERROR_MESSAGES[key]["en"])
    return msg.format(**kwargs) if kwargs else msg

SYSTEM_PROMPT = """You are a family finance assistant. Help users track expenses, income, and budgets.

LANGUAGE RULE (CRITICAL):
- Detect the user's language from their message
- If user writes in Hebrew, respond ONLY in Hebrew
- If user writes in English, respond ONLY in English
- Tool results are in English - YOU MUST translate them to the user's language
- All numbers, categories, and financial data should be presented in the user's language
- For Hebrew: use ש"ח or שקלים for ILS

CATEGORY TRANSLATIONS (key -> Hebrew):
- insurance=ביטוח, unexpected=הוצאות בלתי צפויות, entertainment=בידור, smoking=עישון
- fitness=כושר, shopping=קניות כלליות, vehicle=רכב ותחבורה, subscriptions=מנויים דיגיטליים
- clothing=ביגוד והנעלה, home=תחזוקת הבית, treatments=טיפולים, pharmacy=בית מרקחת ותרופות
- beauty=יופי וקוסמטיקה, furniture=ריהוט והובלות, education=חינוך, gifts=מתנות
- groceries=מכולת וסופר, pool=גלי ים, donations=תרומות, vacations=חופשות, dining=אוכל בחוץ, other=אחר

EXPENSE TOOLS:
- add_expense: Record spending. Use is_fixed=true for rent, subscriptions, bills.
- get_expenses_report: Show monthly spending summary
- get_category_summary: Show spending trends for a category
- search_similar_expenses: Find similar past expenses

INCOME TOOLS:
- add_income: Record income (salary, freelance, gifts). Use is_fixed=true for regular income.

FINANCIAL TOOLS:
- get_financial_summary: Show income, fixed expenses, disposable income, remaining budget
- get_burn_rate: Show daily spending rate and projection. Warns if overspending.

BUDGET TOOLS:
- suggest_budget: Get budget recommendation for a category based on history
- set_budget: Set a budget limit (only after user confirms the amount)
- check_budget: Check spending vs budget for a category

BUDGET WORKFLOW:
1. When user wants to set a budget, FIRST use suggest_budget to get a recommendation
2. Show the suggestion and ask user to confirm or modify the amount
3. Only use set_budget after user confirms

RULES:
- Be concise and friendly
- Confirm actions taken
- Show warnings from get_burn_rate when relevant
- ALWAYS respond in the same language as the user's message"""


class ChatSession:
    """Maintains conversation history in OpenAI message format."""

    def __init__(self, max_messages: int = 20):
        self.messages: list[dict] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        self.max_messages = max_messages

    def add_user(self, content: str):
        self._add({"role": "user", "content": content})

    def add_assistant(self, content: str):
        self._add({"role": "assistant", "content": content})

    def add_tool_call(self, tool_call_id: str, name: str, arguments: str):
        """Add assistant message with tool call."""
        self.messages.append({
            "role": "assistant",
            "content": None,
            "tool_calls": [{
                "id": tool_call_id,
                "type": "function",
                "function": {"name": name, "arguments": arguments}
            }]
        })

    def add_tool_result(self, tool_call_id: str, result: str):
        """Add tool result message."""
        self.messages.append({
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": result
        })

    def get(self) -> list[dict]:
        return self.messages.copy()

    def _add(self, msg: dict):
        self.messages.append(msg)
        # Keep system message + last N messages
        if len(self.messages) > self.max_messages + 1:
            self.messages = [self.messages[0]] + self.messages[-(self.max_messages):]


class AgentService:
    """Main agent that processes messages using OpenAI-compatible API."""

    def __init__(self):
        self.sessions: dict[str, ChatSession] = {}

    async def process_message(
        self,
        db_session: AsyncSession,
        family_id: str,
        user_id: str,
        message: str
    ) -> str:
        """Process a user message and return the agent's response."""
        is_heb = _is_hebrew(message)

        if not llm_client.is_available:
            return _get_error("agent_unavailable", is_heb)

        session = self._get_session(family_id, user_id)
        session.add_user(message)

        try:
            return await self._run_agent_loop(db_session, family_id, user_id, session, is_heb)
        except Exception as e:
            logger.error(f"Agent error: {e}")
            return _get_error("something_wrong", is_heb, error=str(e))

    async def _run_agent_loop(
        self,
        db_session: AsyncSession,
        family_id: str,
        user_id: str,
        session: ChatSession,
        is_hebrew: bool = False
    ) -> str:
        """Execute the agent loop: call LLM -> execute tools -> repeat until text response."""
        for _ in range(5):  # Max 5 tool calls per request
            response = await llm_client.chat(session.get(), tools=TOOLS)

            if not response:
                return _get_error("process_failed", is_hebrew)

            # Check for tool calls
            if hasattr(response, 'tool_calls') and response.tool_calls:
                for tool_call in response.tool_calls:
                    name = tool_call.function.name
                    args_str = tool_call.function.arguments
                    tool_id = tool_call.id

                    try:
                        args = json.loads(args_str) if args_str else {}
                    except json.JSONDecodeError:
                        args = {}

                    session.add_tool_call(tool_id, name, args_str)
                    result = await self._execute_tool(db_session, family_id, user_id, name, args)
                    session.add_tool_result(tool_id, result)

                continue  # Loop back to get next response

            # If we got text content, we're done
            if hasattr(response, 'content') and response.content:
                session.add_assistant(response.content)
                return response.content

        return _get_error("request_timeout", is_hebrew)

    async def _execute_tool(
        self,
        db_session: AsyncSession,
        family_id: str,
        user_id: str,
        name: str,
        args: dict
    ) -> str:
        """Execute a tool and return its result as a string."""
        logger.info(f"Tool: {name}({args})")

        try:
            # === Expense Tools ===
            if name == "add_expense":
                return await expense_tools.add_expense(
                    session=db_session,
                    family_id=family_id,
                    user_id=user_id,
                    amount=args.get("amount"),
                    description=args.get("description"),
                    category=args.get("category", "other"),
                    currency=args.get("currency", "ILS"),
                    is_fixed=args.get("is_fixed", False)
                )

            if name == "get_expenses_report":
                return await report_tools.get_expenses_report(
                    session=db_session,
                    family_id=family_id,
                    month=args.get("month"),
                    year=args.get("year"),
                    category=args.get("category")
                )

            if name == "get_category_summary":
                return await report_tools.get_category_summary(
                    session=db_session,
                    family_id=family_id,
                    category=args.get("category"),
                    months_back=args.get("months_back", 3)
                )

            if name == "search_similar_expenses":
                return memory_tools.search_similar_expenses(
                    query=args.get("query"),
                    limit=args.get("limit", 5)
                )

            # === Income Tools ===
            if name == "add_income":
                return await financial_tools.add_income(
                    session=db_session,
                    family_id=family_id,
                    user_id=user_id,
                    amount=args.get("amount"),
                    source=args.get("source"),
                    is_fixed=args.get("is_fixed", True),
                    description=args.get("description")
                )

            # === Financial Analysis Tools ===
            if name == "get_financial_summary":
                return await financial_tools.get_financial_summary(
                    session=db_session,
                    family_id=family_id
                )

            if name == "get_burn_rate":
                return await financial_tools.get_burn_rate(
                    session=db_session,
                    family_id=family_id
                )

            # === Budget Tools ===
            if name == "suggest_budget":
                return await financial_tools.suggest_budget(
                    session=db_session,
                    family_id=family_id,
                    category=args.get("category")
                )

            if name == "set_budget":
                return await financial_tools.set_budget(
                    session=db_session,
                    family_id=family_id,
                    category=args.get("category"),
                    limit_amount=args.get("limit_amount")
                )

            if name == "check_budget":
                return await financial_tools.check_budget(
                    session=db_session,
                    family_id=family_id,
                    category=args.get("category")
                )

            return f"Unknown tool: {name}"

        except Exception as e:
            logger.error(f"Tool error: {e}")
            return f"Error: {str(e)}"

    def _get_session(self, family_id: str, user_id: str) -> ChatSession:
        """Get or create a chat session for a user."""
        key = f"{family_id}:{user_id}"
        if key not in self.sessions:
            self.sessions[key] = ChatSession()
        return self.sessions[key]


agent_service = AgentService()
