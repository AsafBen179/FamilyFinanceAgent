import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import async_session, init_db
from app.models import Family, User, WhatsAppGroup


async def seed():
    await init_db()

    async with async_session() as session:
        family = Family(
            id="family-001",
            name="Ben Family"
        )
        session.add(family)

        user = User(
            id="user-001",
            name="Asaf",
            whatsapp_id="972521234567@c.us",
            family_id="family-001"
        )
        session.add(user)

        group = WhatsAppGroup(
            group_id="1203631234567890@g.us",
            family_id="family-001",
            name="Family Expenses"
        )
        session.add(group)

        await session.commit()
        print("Seed data created successfully!")
        print("Update the whatsapp_id and group_id with your actual values")


if __name__ == "__main__":
    asyncio.run(seed())
