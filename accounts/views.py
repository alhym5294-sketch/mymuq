from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from .forms import CustomUserCreationForm, CustomAuthenticationForm
from .models import User


def index_view(request):
    """ط§ظ„طµظپط­ط© ط§ظ„ط±ط¦ظٹط³ظٹط© - طھط³ط¬ظٹظ„ ط§ظ„ط¯ط®ظˆظ„ ظˆط§ظ„طھط³ط¬ظٹظ„"""
    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect('admin_panel:dashboard')
        if request.user.account_type == 'trainer':
            return redirect('coaches:dashboard')
        if request.user.account_type == 'store_owner':
            return redirect('/products/owner-dashboard/')
        else:
            return redirect('users:dashboard')

    login_form = CustomAuthenticationForm()
    register_form = CustomUserCreationForm()

    context = {
        'login_form': login_form,
        'register_form': register_form,
    }
    return render(request, 'index.html', context)


def login_page_view(request):
    """ط¹ط±ط¶ طµظپط­ط© طھط³ط¬ظٹظ„ ط§ظ„ط¯ط®ظˆظ„ ط§ظ„ظ…ظ†ظپطµظ„ط©"""
    if request.user.is_authenticated:
        if request.user.is_superuser:
            return redirect('admin_panel:dashboard')
        if request.user.account_type == 'trainer':
            return redirect('coaches:dashboard')
        if request.user.account_type == 'store_owner':
            return redirect('/products/owner-dashboard/')
        else:
            return redirect('users:dashboard')

    login_form = CustomAuthenticationForm()
    return render(request, 'accounts/login.html', {'login_form': login_form})


def login_view(request):
    """ظ…ط¹ط§ظ„ط¬ط© طھط³ط¬ظٹظ„ ط§ظ„ط¯ط®ظˆظ„ ظ…ط¨ط³ط·"""
    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')

        # ط§ظ„طھط­ظ‚ظ‚ ظ…ظ† ط£ظ† ط¬ظ…ظٹط¹ ط§ظ„ط­ظ‚ظˆظ„ ظ…ظˆط¬ظˆط¯ط©
        if not username or not password:
            messages.error(request, 'ط¬ظ…ظٹط¹ ط§ظ„ط­ظ‚ظˆظ„ ظ…ط·ظ„ظˆط¨ط©')
            return redirect('accounts:login')

        try:
            # ط§ظ„ظ…طµط§ط¯ظ‚ط©
            authenticated_user = authenticate(request, username=username, password=password)

            if authenticated_user:
                # طھط³ط¬ظٹظ„ ط§ظ„ط¯ط®ظˆظ„
                login(request, authenticated_user)

                # ط§ظ„طھظˆط¬ظٹظ‡ ط­ط³ط¨ ظ†ظˆط¹ ط§ظ„ط­ط³ط§ط¨
                if authenticated_user.is_superuser or authenticated_user.is_staff:
                    messages.success(request, f'ظ…ط±ط­ط¨ط§ظ‹ ط¨ظƒ {authenticated_user.username}!')
                    return redirect('/admin-panel/')
                elif authenticated_user.account_type == 'trainer':
                    messages.success(request, f'ظ…ط±ط­ط¨ط§ظ‹ ط¨ظƒ ظ…ط¯ط±ط¨ {authenticated_user.username}!')
                    return redirect('coaches:dashboard')
                elif authenticated_user.account_type == 'gym_manager':
                    messages.success(request, f'ظ…ط±ط­ط¨ط§ظ‹ ط¨ظƒ ظ…ط¯ظٹط± ط§ظ„ظ†ط§ط¯ظٹ {authenticated_user.username}!')
                    return redirect('admin_panel:gym_dashboard')
                elif authenticated_user.account_type == 'store_owner':
                    messages.success(request, f'ظ…ط±ط­ط¨ط§ظ‹ ط¨ظƒ طµط§ط­ط¨ ط§ظ„ظ…طھط¬ط± {authenticated_user.username}!')
                    return redirect('/products/owner-dashboard/')
                else:
                    messages.success(request, f'ظ…ط±ط­ط¨ط§ظ‹ ط¨ظƒ {authenticated_user.username}!')
                    return redirect('users:dashboard')
            else:
                messages.error(request, 'ط§ط³ظ… ط§ظ„ظ…ط³طھط®ط¯ظ… ط£ظˆ ظƒظ„ظ…ط© ط§ظ„ظ…ط±ظˆط± ط؛ظٹط± طµط­ظٹط­ط©')
                return redirect('accounts:login')

        except User.DoesNotExist:
            messages.error(request, 'ط§ط³ظ… ط§ظ„ظ…ط³طھط®ط¯ظ… ط؛ظٹط± ظ…ظˆط¬ظˆط¯')
            return redirect('accounts:login')
        except Exception as e:
            messages.error(request, f'ط­ط¯ط« ط®ط·ط£: {str(e)}')
            return redirect('accounts:login')

    return redirect('accounts:login')


def register_view(request):
    """ظ…ط¹ط§ظ„ط¬ط© ط¥ظ†ط´ط§ط، ط­ط³ط§ط¨ ط¬ط¯ظٹط¯"""
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.account_type = request.POST.get('account_type', 'trainee')
            user.save()
            
            messages.success(request, 'طھظ… ط¥ظ†ط´ط§ط، ط§ظ„ط­ط³ط§ط¨ ط¨ظ†ط¬ط§ط­! ظٹظ…ظƒظ†ظƒ ط§ظ„ط¢ظ† طھط³ط¬ظٹظ„ ط§ظ„ط¯ط®ظˆظ„.')
            return redirect('accounts:login')
        else:
            for error in form.errors.values():
                messages.error(request, error)
    
    return redirect('accounts:login')


def logout_view(request):
    """طھط³ط¬ظٹظ„ ط§ظ„ط®ط±ظˆط¬"""
    logout(request)
    messages.success(request, 'طھظ… طھط³ط¬ظٹظ„ ط§ظ„ط®ط±ظˆط¬ ط¨ظ†ط¬ط§ط­')
    return redirect('accounts:login')


@login_required
def dashboard_view(request):
    """ظ„ظˆط­ط© ط§ظ„طھط­ظƒظ… ط§ظ„ط±ط¦ظٹط³ظٹط©"""
    if request.user.is_superuser:
        return redirect('admin_panel:dashboard')
    if request.user.account_type == 'trainer':
        return redirect('coaches:dashboard')
    if request.user.account_type == 'store_owner':
        return redirect('/products/owner-dashboard/')
    else:
        return redirect('users:dashboard')


@login_required
def check_username(request):
    """ط§ظ„طھط­ظ‚ظ‚ ظ…ظ† ظˆط¬ظˆط¯ ط§ط³ظ… ط§ظ„ظ…ط³طھط®ط¯ظ… (AJAX)"""
    username = request.GET.get('username', '')
    exists = User.objects.filter(username=username).exists()
    return JsonResponse({'exists': exists})
