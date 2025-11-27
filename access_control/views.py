from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.core.paginator import Paginator
from django.core.mail import send_mail
from django.conf import settings
from .forms import RegisterForm, LoginForm, ProfileForm
from .models import CustomUser


def home(request):
    return render(request, 'access_control/home.html') 

# ================= Register =================
def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)

            # ===== Send email to admin =====
            admin_email = settings.EMAIL_HOST_USER  # Replace if multiple admins
            subject = "New User Registration"
            message = f"User {user.username} has registered and requires approval."

            # Debug print
            print(f"[DEBUG] Sending email to admin for user: {user.username}")
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [admin_email])
            print("[DEBUG] Email sent to admin (console backend)")

            return redirect('dashboard')
        else:
            # Debug print for form errors
            print("[DEBUG] Registration form errors:", form.errors)
    else:
        form = RegisterForm()
    return render(request, 'access_control/register.html', {'form': form})

# ================= Login =================
def login_view(request):
    if request.method == 'POST':
        form = LoginForm(data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect('dashboard')
        else:
            # Debug print for login errors
            print("[DEBUG] Login form errors:", form.errors)
    else:
        form = LoginForm()
    return render(request, 'access_control/login.html', {'form': form})

# ================= Logout =================
def logout_view(request):
    logout(request)
    return redirect('login')

# ================= Profile =================
@login_required
def profile_view(request):
    user = request.user
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            print(f"[DEBUG] Profile updated for user: {user.username}")
            return redirect('dashboard')
        else:
            print("[DEBUG] Profile form errors:", form.errors)
    else:
        form = ProfileForm(instance=user)
    return render(request, 'access_control/profile.html', {'form': form})

# ================= Dashboard =================
@login_required
def dashboard(request):
    user = request.user

    if user.is_superuser:
        all_users = CustomUser.objects.all().order_by('username')
        all_departments = CustomUser.objects.values_list('department', flat=True).distinct()

        # 🔹 Search
        query = request.GET.get('q')
        if query:
            all_users = all_users.filter(
                Q(username__icontains=query) |
                Q(email__icontains=query) |
                Q(department__icontains=query)
            )

        # 🔹 Filter by department
        department_filter = request.GET.get('department')
        if department_filter:
            all_users = all_users.filter(department=department_filter)

        # 🔹 Pagination
        paginator = Paginator(all_users, 5)
        page_number = request.GET.get('page')
        all_users = paginator.get_page(page_number)

        template_role = 'admin'

    elif hasattr(user, 'role') and user.role == 'manager':
        all_users = CustomUser.objects.filter(department=user.department).order_by('username')
        template_role = 'manager'
        all_departments = []

    else:
        all_users = CustomUser.objects.filter(id=user.id)
        template_role = 'user'
        all_departments = []

    return render(request, 'access_control/dashboard.html', {
        'user': user,
        'all_users': all_users,
        'template_role': template_role,
        'all_departments': all_departments
    })

# ================= Approve / Reject =================
@login_required
def approve_user(request, user_id):
    if not request.user.is_superuser:
        return redirect('dashboard')
    
    user_to_approve = get_object_or_404(CustomUser, id=user_id)
    user_to_approve.is_approved = True
    user_to_approve.save()

    # 🔹 Send email to user
    subject = "Your account is approved"
    message = "Congratulations! Your account has been approved by the admin. You can now log in."

    # Debug prints
    print(f"[DEBUG] Sending approval email to user: {user_to_approve.username}")
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user_to_approve.email])
    print("[DEBUG] Approval email sent (console backend)")

    return redirect('dashboard')


@login_required
def reject_user(request, user_id):
    if not request.user.is_superuser:
        return redirect('dashboard')
    
    user_to_reject = get_object_or_404(CustomUser, id=user_id)

    # Send email to user
    subject = "Your account is rejected"
    message = "We are sorry! Your account has been rejected by the admin."

    # Debug prints
    print(f"[DEBUG] Sending rejection email to user: {user_to_reject.username}")
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user_to_reject.email])
    print("[DEBUG] Rejection email sent (console backend)")

    # Delete rejected user from database
    user_to_reject.delete()

    return redirect('dashboard')
