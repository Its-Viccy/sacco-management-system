from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from decimal import Decimal, InvalidOperation
import uuid
from members.models import Member
from .models import Loan, LoanRepayment


@login_required
def loan_list(request):
    chama = getattr(request.user, 'managed_chama', None)
    if not chama:
        messages.warning(request, "No Chama workspace is linked to this account.")
        return redirect('dashboard')

    loans = Loan.objects.filter(member__chama=chama).select_related('member').order_by('-application_date')
    return render(request, 'loans/loan_list.html', {
        'chama': chama,
        'loans': loans
    })


@login_required
def loan_detail(request, loan_id):
    chama = getattr(request.user, 'managed_chama', None)
    loan = get_object_or_404(Loan, id=loan_id, member__chama=chama)
    repayments = loan.repayments.all().order_by('-date')
    return render(request, 'loans/loan_detail.html', {
        'chama': chama,
        'loan': loan,
        'repayments': repayments
    })


@login_required
def apply_loan(request):
    chama = getattr(request.user, 'managed_chama', None)
    if not chama:
        messages.warning(request, "No Chama workspace is linked to this account.")
        return redirect('dashboard')

    members = Member.objects.filter(chama=chama, status='active').order_by('first_name')

    if request.method == 'POST':
        member_id = request.POST.get('member_id')
        raw_principal = request.POST.get('principal_amount', '0')
        raw_interest = request.POST.get('interest_rate', '12.0')
        duration_months = int(request.POST.get('duration_months', 12))

        member = get_object_or_404(Member, id=member_id, chama=chama)

        try:
            principal = Decimal(raw_principal)
            interest_rate = Decimal(raw_interest)
        except InvalidOperation:
            messages.error(request, "Invalid numeric input for loan amount or interest rate.")
            return redirect('apply_loan')

        if principal <= 0:
            messages.error(request, "Loan principal must be greater than zero.")
            return redirect('apply_loan')

        loan_num = f"LN-{uuid.uuid4().hex[:8].upper()}"

        loan = Loan.objects.create(
            member=member,
            loan_number=loan_num,
            principal_amount=principal,
            interest_rate=interest_rate,
            duration_months=duration_months,
            status='pending'
        )

        messages.success(request, f"Loan application submitted for {member.first_name} {member.last_name}. Ref: {loan_num}")
        return redirect('loan_detail', loan_id=loan.id)

    return render(request, 'loans/apply_loan.html', {
        'chama': chama,
        'members': members
    })


@login_required
def update_loan_status(request, loan_id, action):
    chama = getattr(request.user, 'managed_chama', None)
    loan = get_object_or_404(Loan, id=loan_id, member__chama=chama)

    if request.method == 'POST':
        if action == 'disburse' and loan.status in ('pending', 'approved'):
            loan.status = 'disbursed'
            loan.disbursement_date = timezone.now()
            loan.save()
            messages.success(request, f"Loan {loan.loan_number} approved and disbursed!")
        elif action == 'reject' and loan.status == 'pending':
            loan.status = 'rejected'
            loan.save()
            messages.info(request, f"Loan {loan.loan_number} has been rejected.")

    return redirect('loan_detail', loan_id=loan.id)


@login_required
def make_repayment(request, loan_id):
    chama = getattr(request.user, 'managed_chama', None)
    loan = get_object_or_404(Loan, id=loan_id, member__chama=chama)

    if loan.status not in ('approved', 'disbursed'):
        messages.warning(request, "Repayments can only be recorded on approved or disbursed loans.")
        return redirect('loan_detail', loan_id=loan.id)

    if request.method == 'POST':
        raw_amount = request.POST.get('amount', '0')
        payment_method = request.POST.get('payment_method', 'mpesa')
        remarks = request.POST.get('remarks', '')

        try:
            amount = Decimal(raw_amount)
        except InvalidOperation:
            messages.error(request, "Invalid repayment amount entered.")
            return redirect('make_repayment', loan_id=loan.id)

        if amount <= 0:
            messages.error(request, "Repayment amount must be greater than zero.")
            return redirect('make_repayment', loan_id=loan.id)

        if amount > loan.balance:
            messages.error(request, f"Repayment exceeds outstanding balance of KES {loan.balance:,.2f}.")
            return redirect('make_repayment', loan_id=loan.id)

        ref_num = f"PAY-{uuid.uuid4().hex[:8].upper()}"

        with transaction.atomic():
            loan.balance -= amount
            if loan.balance == Decimal('0.00'):
                loan.status = 'cleared'
            loan.save()

            LoanRepayment.objects.create(
                loan=loan,
                amount=amount,
                reference_number=ref_num,
                payment_method=payment_method,
                remarks=remarks
            )

        messages.success(request, f"Repayment of KES {amount:,.2f} recorded! Outstanding Balance: KES {loan.balance:,.2f}")
        return redirect('loan_detail', loan_id=loan.id)

    return render(request, 'loans/repayment.html', {'chama': chama, 'loan': loan})