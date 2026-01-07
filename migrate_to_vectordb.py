"""One-time script to migrate existing expenses to VectorDB."""
import asyncio
from sqlalchemy import select
from app.database import async_session
from app.models import Expense
from app.services.vector_db import vector_db


async def migrate():
    print("Migrating expenses to VectorDB...")
    vector_db.initialize_collection()

    async with async_session() as session:
        result = await session.execute(select(Expense))
        expenses = result.scalars().all()
        print(f"Found {len(expenses)} expenses")

        count = 0
        for exp in expenses:
            if not exp.description:
                continue

            try:
                vector_db.add_expense(
                    expense_id=str(exp.id),
                    expense_text=exp.description,
                    metadata={
                        "category": exp.category or "other",
                        "amount": exp.amount or 0.0,
                        "family_id": exp.family_id
                    }
                )
                count += 1
            except Exception as e:
                print(f"Error migrating expense {exp.id}: {e}")

        print(f"Migrated {count} expenses")


if __name__ == "__main__":
    asyncio.run(migrate())
