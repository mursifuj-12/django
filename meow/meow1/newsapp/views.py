from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.contrib import messages
from django.db.models import Q
from .models import News, Comment
from .forms import RegisterForm, CommentForm, UserUpdateForm, NewsForm


def index(request):
    latest_news = News.objects.all()[:3]
    return render(request, 'index.html', {'latest_news': latest_news})


def contacts(request):
    return render(request, 'contacts.html')


def news_list(request):
    news = News.objects.all()
    sort_by = request.GET.get('sort', 'newest')
    search_query = request.GET.get('search', '')

    if search_query:
        news = news.filter(Q(title__icontains=search_query) | Q(content__icontains=search_query))

    if sort_by == 'newest':
        news = news.order_by('-created_at')
    elif sort_by == 'oldest':
        news = news.order_by('created_at')

    return render(request, 'news_list.html', {
        'news': news,
        'search_query': search_query,
        'current_sort': sort_by,
    })


def news_detail(request, news_id):
    news = get_object_or_404(News, id=news_id)
    comments = news.comments.filter(is_approved=True)

    if request.method == 'POST' and request.user.is_authenticated:
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.news = news
            comment.user = request.user
            comment.save()
            return redirect('news_detail', news_id=news.id)
    else:
        form = CommentForm()

    return render(request, 'news_detail.html', {
        'news': news,
        'comments': comments,
        'form': form,
    })


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('index')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})


def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('index')
    else:
        form = AuthenticationForm()
    return render(request, 'registration/login.html', {'form': form})


def user_logout(request):
    logout(request)
    return redirect('index')


@login_required
def profile(request):
    user_comments = Comment.objects.filter(user=request.user).select_related('news').order_by('-created_at')

    if request.method == 'POST':
        form = UserUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль успешно обновлён!')
            return redirect('profile')
    else:
        form = UserUpdateForm(instance=request.user)

    return render(request, 'profile.html', {
        'form': form,
        'user_comments': user_comments,
    })


@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, ' Пароль успешно изменён!')
            return redirect('profile')
        else:
            messages.error(request, ' Пожалуйста, исправьте ошибки.')
    else:
        form = PasswordChangeForm(request.user)

    return render(request, 'change_password.html', {'form': form})


@login_required
def my_comments(request):
    comments = Comment.objects.filter(user=request.user).select_related('news').order_by('-created_at')
    return render(request, 'my_comments.html', {'comments': comments})


@login_required
def news_create(request):
    if not request.user.is_staff:
        messages.error(request, ' У вас нет прав для создания новостей.')
        return redirect('index')

    if request.method == 'POST':
        form = NewsForm(request.POST, request.FILES)
        if form.is_valid():
            news = form.save(commit=False)
            news.author = request.user
            news.save()
            messages.success(request, ' Новость успешно создана!')
            return redirect('news_detail', news_id=news.id)
    else:
        form = NewsForm()

    return render(request, 'news_form.html', {'form': form, 'is_edit': False})


@login_required
def news_edit(request, news_id):
    if not request.user.is_staff:
        messages.error(request, ' У вас нет прав для редактирования новостей.')
        return redirect('index')

    news = get_object_or_404(News, id=news_id)

    if request.method == 'POST':
        form = NewsForm(request.POST, request.FILES, instance=news)
        if form.is_valid():
            form.save()
            messages.success(request, ' Новость успешно обновлена!')
            return redirect('news_detail', news_id=news.id)
    else:
        form = NewsForm(instance=news)

    return render(request, 'news_form.html', {'form': form, 'news': news, 'is_edit': True})


@login_required
def news_delete(request, news_id):
    if not request.user.is_staff:
        messages.error(request, ' У вас нет прав для удаления новостей.')
        return redirect('index')

    news = get_object_or_404(News, id=news_id)

    if request.method == 'POST':
        news.delete()
        messages.success(request, 'Новость успешно удалена!')
        return redirect('news_list')

    return render(request, 'news_confirm_delete.html', {'news': news})