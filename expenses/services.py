from django.db.models import Sum
from datetime import date
from .models import Expense, Budget

def get_budget_alerts(user):
    today = date.today()
    alerts = []

    budgets = Budget.objects.filter(
        user=user,
        month__year=today.year,
        month__month=today.month
    )

    for budget in budgets:
        spent = Expense.objects.filter(
            user=user,
            category=budget.category,
            date__year=today.year,
            date__month=today.month
        ).aggregate(total=Sum('amount'))['total'] or 0

        usage_percentage = (spent / budget.limit) * 100

        if usage_percentage >= 100:
            level = 'DANGER'
        elif usage_percentage >= 85:
            level = 'WARNING'
        else:
            continue  # No alert

        alerts.append({
            'category': budget.category.name,
            'budget': budget.limit,
            'spent': spent,
            'percentage': round(usage_percentage, 2),
            'level': level
        })

    return alerts

