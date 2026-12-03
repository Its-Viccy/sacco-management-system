from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from members.models import Member
from savings.models import SavingsAccount, SavingsTransaction
from loans.models import Loan


@login_required
def dashboard(request):
    chama = getattr(request.user, 'managed_chama', None)

    if chama:
        members_qs = Member.objects.filter(chama=chama)
        savings_qs = SavingsAccount.objects.filter(member__chama=chama)
        loans_qs = Loan.objects.filter(member__chama=chama)
        transactions_qs = SavingsTransaction.objects.filter(savings_account__member__chama=chama)
    else:
        members_qs = Member.objects.none()
        savings_qs = SavingsAccount.objects.none()
        loans_qs = Loan.objects.none()
        transactions_qs = SavingsTransaction.objects.none()

    total_members = members_qs.filter(status='active').count()
    total_savings = savings_qs.aggregate(Sum('balance'))['balance__sum'] or 0
    total_loans_disbursed = loans_qs.aggregate(Sum('principal_amount'))['principal_amount__sum'] or 0
    total_outstanding_loans = loans_qs.aggregate(Sum('balance'))['balance__sum'] or 0

    recent_transactions = transactions_qs.order_by('-date')[:5]
    recent_loans = loans_qs.order_by('-application_date')[:5]

    context = {
        'chama': chama,
        'total_members': total_members,
        'total_savings': total_savings,
        'total_loans_disbursed': total_loans_disbursed,
        'total_outstanding_loans': total_outstanding_loans,
        'recent_transactions': recent_transactions,
        'recent_loans': recent_loans,
    }
    return render(request, 'dashboard.html', context)