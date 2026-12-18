from django.db.models import Count
from django.utils import timezone


def with_comment_count(queryset):
    return queryset.annotate(comment_count=Count('comments')).order_by(
        '-pub_date', '-pk',
    )


def published_posts(queryset):
    return queryset.filter(
        is_published=True,
        pub_date__lte=timezone.now(),
        category__is_published=True,
    ).select_related('author', 'category', 'location')
