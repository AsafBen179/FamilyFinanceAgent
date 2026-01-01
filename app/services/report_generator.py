import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract
from datetime import datetime
import tempfile
import os
from app.models import Expense
import logging

logger = logging.getLogger(__name__)

plt.rcParams['font.family'] = 'DejaVu Sans'


class ReportGenerator:
    async def generate_monthly_report(self, session: AsyncSession, family_id: str) -> tuple[str, float]:
        now = datetime.utcnow()
        current_month = now.month
        current_year = now.year

        query = (
            select(
                Expense.category,
                func.sum(Expense.amount).label("total")
            )
            .where(Expense.family_id == family_id)
            .where(extract("month", Expense.timestamp) == current_month)
            .where(extract("year", Expense.timestamp) == current_year)
            .group_by(Expense.category)
        )

        result = await session.execute(query)
        data = result.all()

        if not data:
            return None, 0

        categories = []
        amounts = []
        for row in data:
            categories.append(row.category or "other")
            amounts.append(float(row.total))

        total_spend = sum(amounts)

        fig, ax = plt.subplots(figsize=(8, 6))

        colors = plt.cm.Set3(range(len(categories)))
        wedges, texts, autotexts = ax.pie(
            amounts,
            labels=categories,
            autopct=lambda pct: f'{pct:.1f}%\n({pct/100*total_spend:.0f})',
            colors=colors,
            startangle=90
        )

        ax.set_title(f'Monthly Expenses - {now.strftime("%B %Y")}\nTotal: {total_spend:.2f} ILS')

        for autotext in autotexts:
            autotext.set_fontsize(9)

        plt.tight_layout()

        temp_dir = tempfile.gettempdir()
        image_path = os.path.join(temp_dir, f"report_{family_id}_{now.strftime('%Y%m')}.png")
        plt.savefig(image_path, dpi=150, bbox_inches='tight', facecolor='white')
        plt.close(fig)

        logger.info(f"Report generated: {image_path}")
        return image_path, total_spend


report_generator = ReportGenerator()
