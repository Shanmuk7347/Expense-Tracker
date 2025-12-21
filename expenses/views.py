from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Expense, Income, Category, Budget
from .forms import ExpenseForm, IncomeForm, BudgetForm, CategoryForm
import datetime
from django.db.models import Sum
from .services import get_budget_alerts

# Create your views here.

@login_required
def add_category(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            raw_name = form.cleaned_data['name'].strip()
            category = form.save(commit=False)
            category.user = request.user
            if Category.objects.filter(user =request.user, name__iexact = raw_name).exists():
                form.add_error('name', 'This Category already exists')
            else:
                category.save()
                return redirect('add_expense')
    else:
        form = CategoryForm()

    return render(request, 'expenses/add_category.html',{'form': form})

@login_required
def add_expense(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST, user= request.user)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.user = request.user
            expense.save()
            return redirect('expense_list')
    else:
        form = ExpenseForm(user= request.user)

    return render(request, 'expenses/add_expenses.html', {'form': form})

@login_required
def expense_list(request):
    expenses = Expense.objects.filter(user = request.user).order_by('-date')
    return render(request, 'expenses/expenses_list.html', {'expenses': expenses})

@login_required
def edit_expense(request, pk):
    expense = get_object_or_404(
        Expense,
        pk=pk,
        user=request.user
    )
    
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            form.save()
            return redirect('expense_list')
        
    else:
        form = ExpenseForm(instance=expense, user= request.user)

    return render(request, 'expenses/edit_expenses.html', {'form': form})

@login_required
def delete_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)

    if request.method == 'POST':
        expense.delete()
        return redirect('expense_list')
    
    return render(request, 'expenses/delete_expenses.html', {'expense': expense})

@login_required
def add_income(request):
    if request.method == 'POST':
        form = IncomeForm(request.POST)
        if form.is_valid():
            income = form.save(commit=False)
            income.user = request.user
            income.save()
            return redirect('income_list')
        
    else:
        form = IncomeForm()

    return render(request, 'expenses/add_income.html', {'form': form})

@login_required
def income_list(request):
    incomes = Income.objects.filter(user=request.user).order_by('-date')
    total_income = incomes.aggregate(total =Sum('amount'))['total'] or 0
    return render(request, 'expenses/income_list.html', {'incomes': incomes, 'total': total_income})
    
@login_required
def dashboard(request):
    today = datetime.date.today()
    month = today.month
    year = today.year

    expenses = Expense.objects.filter(user=request.user, date__month = month, date__year = year)

    incomes = Income.objects.filter(user=request.user, date__month = month, date__year = year)  

    total_expense = expenses.aggregate(total= Sum('amount'))['total'] or 0

    total_income = incomes.aggregate(total= Sum('amount'))['total'] or 0

    savings = total_income - total_expense  

    category_data = expenses.values('category__name').annotate(total=Sum('amount')).order_by('-total')
    recent_expenses = Expense.objects.order_by('-date').filter(user = request.user, date__month = month, date__year = year)[:5]

    alerts = get_budget_alerts(request.user)
    context = {'total_expense': total_expense, 'expenses': recent_expenses,'total_income': total_income, 'savings': savings, 'category_data': category_data, 'alerts': alerts}

    return render(request, 'expenses/dashboard.html', context)

@login_required
def add_budget(request):
    if request.method == 'POST':
        form = BudgetForm(request.POST, user=request.user)
        if form.is_valid():
            
            category_obj = form.cleaned_data['category'] 
            month_date = form.cleaned_data['month']      
            if Budget.objects.filter(user=request.user, category=category_obj, month=month_date).exists():
                form.add_error('category', f'A budget for {category_obj.name} already exists for this month.')
            else:
                budget = form.save(commit=False)
                budget.user = request.user
                budget.save()
                return redirect('budget')
    else:
        form = BudgetForm(user=request.user)
        
    return render(request, 'expenses/add_budget.html', {'form': form})

@login_required
def view_budget(request):
    budgets = Budget.objects.filter(user = request.user).order_by('-month')
    for budget in budgets:      
        total_spent = Expense.objects.filter(
            user=request.user,
            category=budget.category,
            date__year=budget.month.year,
            date__month=budget.month.month
        ).aggregate(total=Sum('amount'))['total'] or 0
        budget.spent = total_spent
        budget.percentage = (total_spent / budget.limit)*100
    context = {'budgets': budgets}
    return render(request, 'expenses/budgets_list.html', context)