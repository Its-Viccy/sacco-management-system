from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import transaction
from .models import Chama, Member
from .forms import ChamaRegistrationForm, MemberRegistrationForm


def register_chama(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = ChamaRegistrationForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = User.objects.create_user(
                    username=form.cleaned_data['username'],
                    email=form.cleaned_data['email'],
                    password=form.cleaned_data['password']
                )
                chama = Chama.objects.create(
                    name=form.cleaned_data['chama_name'],
                    registration_number=form.cleaned_data['registration_number'],
                    phone_number=form.cleaned_data['phone_number'],
                    leader=user
                )
            login(request, user)
            messages.success(request, f"Welcome! '{chama.name}' has been created.")
            return redirect('dashboard')
    else:
        form = ChamaRegistrationForm()

    return render(request, 'members/register_chama.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, 'members/login.html')


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')


@login_required
def member_list(request):
    chama = getattr(request.user, 'managed_chama', None)
    if not chama:
        messages.warning(request, "No Chama workspace is linked to this account.")
        return redirect('dashboard')

    members = Member.objects.filter(chama=chama).order_by('-date_joined', '-id')
    return render(request, 'members/member_list.html', {
        'chama': chama,
        'members': members
    })


@login_required
def add_member(request):
    chama = getattr(request.user, 'managed_chama', None)
    if not chama:
        messages.warning(request, "No Chama workspace is linked to this account.")
        return redirect('dashboard')

    if request.method == 'POST':
        form = MemberRegistrationForm(request.POST)
        if form.is_valid():
            member = form.save(commit=False)
            member.chama = chama
            member.save()
            messages.success(request, f"Member {member.first_name} {member.last_name} ({member.member_number}) registered successfully!")
            return redirect('member_list')
    else:
        form = MemberRegistrationForm()

    return render(request, 'members/add_member.html', {
        'chama': chama,
        'form': form
    })