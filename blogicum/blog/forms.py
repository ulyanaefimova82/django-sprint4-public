"""Forms for posts, comments and profiles."""
from django import forms

from .models import Comment, Post, User


class PostForm(forms.ModelForm):
    """Edit a post and its publication settings without changing its author."""

    class Meta:
        model = Post
        fields = (
            'title', 'text', 'pub_date', 'location', 'category', 'image',
            'is_published',
        )
        widgets = {'pub_date': forms.DateTimeInput(attrs={
            'type': 'datetime-local',
        }, format='%Y-%m-%dT%H:%M:%S')}


class CommentForm(forms.ModelForm):
    """Edit the text of a comment."""

    class Meta:
        model = Comment
        fields = ('text',)


class ProfileForm(forms.ModelForm):
    """Edit the signed-in user's profile."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'username', 'email')
