from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from decimal import Decimal, InvalidOperation
import uuid
from .models import SavingsAccount, SavingsTransaction


@login_required
def savings_list(request):
    chama = getattr(request.user, 'managed_chama', None)
    if not chama:
        messages.warning(request, "No Chama workspace is linked to this account.")
        return redirect('dashboard')

    accounts = SavingsAccount.objects.filter(member__chama=chama).select_related('member').order_by('account_number')
    return render(request, 'savings/savings_list.html', {
        'chama': chama,
        'accounts': accounts
    })


@login_required
def account_detail(request, account_id):
    chama = getattr(request.user, 'managed_chama', None)
    account = get_object_or_404(SavingsAccount, id=account_id, member__chama=chama)
    transactions = account.transactions.all().order_by('-date')
    return render(request, 'savings/account_detail.html', {
        'chama': chama,
        'account': account,
        'transactions': transactions
    })


@login_required
def deposit_funds(request, account_id):
    chama = getattr(request.user, 'managed_chama', None)
    account = get_object_or_404(SavingsAccount, id=account_id, member__chama=chama)

    if request.method == 'POST':
        raw_amount = request.POST.get('amount', '0')
        payment_method = request.POST.get('payment_method', 'mpesa')
        description = request.POST.get('description', '')

        try:
            amount = Decimal(raw_amount)
        except InvalidOperation:
            messages.error(request, "Invalid amount entered.")
            return redirect('deposit_funds', account_id=account.id)

        if amount <= 0:
            messages.error(request, "Deposit amount must be greater than zero.")
            return redirect('deposit_funds', account_id=account.id)

        ref_num = f"DEP-{uuid.uuid4().hex[:8].upper()}"

        with transaction.atomic():
            account.balance += amount
            account.save()

            SavingsTransaction.objects.create(
                savings_account=account,
                transaction_type='deposit',
                amount=amount,
                payment_method=payment_method,
                reference_number=ref_num,
                description=description
            )

        messages.success(request, f"Successfully deposited KES {amount:,.2f}. Ref: {ref_num}")
        return redirect('account_detail', account_id=account.id)

    return render(request, 'savings/deposit.html', {'chama': chama, 'account': account})


@login_required
def withdraw_funds(request, account_id):
    chama = getattr(request.user, 'managed_chama', None)
    account = get_object_or_404(SavingsAccount, id=account_id, member__chama=chama)

    if request.method == 'POST':
        raw_amount = request.POST.get('amount', '0')
        payment_method = request.POST.get('payment_method', 'mpesa')
        description = request.POST.get('description', '')

        try:
            amount = Decimal(raw_amount)
        except InvalidOperation:
            messages.error(request, "Invalid amount entered.")
            return redirect('withdraw_funds', account_id=account.id)

        if amount <= 0:
            messages.error(request, "Withdrawal amount must be greater than zero.")
            return redirect('withdraw_funds', account_id=account.id)

        if amount > account.balance:
            messages.error(request, f"Insufficient balance! Current balance is KES {account.balance:,.2f}.")
            return redirect('withdraw_funds', account_id=account.id)

        ref_num = f"WTH-{uuid.uuid4().hex[:8].upper()}"

        with transaction.atomic():
            account.balance -= amount
            account.save()

            SavingsTransaction.objects.create(
                savings_account=account,
                transaction_type='withdrawal',
                amount=amount,
                payment_method=payment_method,
                reference_number=ref_num,
                description=description
            )

        messages.success(request, f"Successfully withdrew KES {amount:,.2f}. Ref: {ref_num}")
        return redirect('account_detail', account_id=account.id)

    return render(request, 'savings/withdraw.html', {'chama': chama, 'account': account})