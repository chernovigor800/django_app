from django.contrib import admin
from .models import (
    Article,
    # Author,
    # Category,
    # Tag,
)


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'body', 'pub_date']


# @admin.register(Author)
# class AuthorAdmin(admin.ModelAdmin):
#     pass
#
#
# @admin.register(Category)
# class CategoryAdmin(admin.ModelAdmin):
#     pass
#
#
# @admin.register(Tag)
# class TagAdmin(admin.ModelAdmin):
#     pass



