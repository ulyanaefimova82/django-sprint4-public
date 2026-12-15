"""Public pages and author-only editing for Blogicum."""
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post, User
from .queries import published_posts

POSTS_ON_MAIN_PAGE = 10


def _page(request, posts):
    posts = posts.select_related('author', 'category', 'location').annotate(
        comment_count=Count('comments'),
    ).order_by('-pub_date', '-pk')
    return Paginator(posts, POSTS_ON_MAIN_PAGE).get_page(
        request.GET.get('page'),
    )


def _visible_post(request, post_id):
    public = published_posts(Post.objects.all())
    posts = Post.objects.select_related('author', 'category', 'location')
    access = Q(pk__in=public.values('pk'))
    if request.user.is_authenticated:
        access |= Q(author=request.user)
    return get_object_or_404(posts.filter(access), pk=post_id)


def index(request):
    """Show the latest published posts."""
    return render(request, 'blog/index.html', {
        'page_obj': _page(request, published_posts(Post.objects.all())),
    })


def post_detail(request, post_id):
    """Show a visible post and its comments."""
    post = _visible_post(request, post_id)
    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': post.comments.select_related('author'),
        'form': CommentForm(),
    })


def category_posts(request, category_slug):
    """Show public posts in a published category."""
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True,
    )
    return render(request, 'blog/category.html', {
        'category': category,
        'page_obj': _page(request, published_posts(category.posts.all())),
    })


def profile(request, username):
    """Show a user's posts, including drafts to their author."""
    author = get_object_or_404(User, username=username)
    posts = author.posts.all()
    if request.user != author:
        posts = published_posts(posts)
    return render(request, 'blog/profile.html', {
        'profile': author, 'page_obj': _page(request, posts),
    })


@login_required
def edit_profile(request):
    """Update only the current user's profile."""
    data = request.POST if request.method == 'POST' else None
    form = ProfileForm(data, instance=request.user)
    if form.is_valid():
        author = form.save()
        return redirect('blog:profile', username=author.username)
    return render(request, 'blog/user.html', {'form': form})


@login_required
def create_post(request):
    """Create a publication owned by the current user."""
    data = request.POST if request.method == 'POST' else None
    form = PostForm(data, request.FILES or None)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


def edit_post(request, post_id):
    """Edit a post only if the current user owns it."""
    post = _visible_post(request, post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post.pk)
    data = request.POST if request.method == 'POST' else None
    form = PostForm(data, request.FILES or None, instance=post)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post.pk)
    return render(request, 'blog/create.html', {'form': form})


@login_required
def delete_post(request, post_id):
    """Confirm and delete a publication owned by the current user."""
    post = _visible_post(request, post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post.pk)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {
        'form': PostForm(instance=post),
    })


@login_required
@require_POST
def add_comment(request, post_id):
    """Attach a comment to a publication visible to the current user."""
    post = _visible_post(request, post_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        return redirect('blog:post_detail', post_id=post.pk)
    return render(request, 'blog/detail.html', {
        'post': post,
        'comments': post.comments.select_related('author'),
        'form': form,
    })


@login_required
def edit_comment(request, post_id, comment_id):
    """Edit a comment by its author."""
    post = _visible_post(request, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post=post)
    if comment.author != request.user:
        return HttpResponseForbidden()
    data = request.POST if request.method == 'POST' else None
    form = CommentForm(data, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post.pk)
    return render(request, 'blog/comment.html', {
        'form': form, 'comment': comment,
    })


@login_required
def delete_comment(request, post_id, comment_id):
    """Confirm and delete a comment by its author."""
    post = _visible_post(request, post_id)
    comment = get_object_or_404(Comment, pk=comment_id, post=post)
    if comment.author != request.user:
        return HttpResponseForbidden()
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post.pk)
    return render(request, 'blog/comment.html', {'comment': comment})
