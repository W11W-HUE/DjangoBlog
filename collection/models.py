from django.conf import settings
from django.db import models
from django.utils.timezone import now
from django.utils.translation import gettext_lazy as _

from blog.models import Article


class Favorite(models.Model):
    """收藏：用户与文章组合唯一"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('user'),
        on_delete=models.CASCADE)
    article = models.ForeignKey(
        Article,
        verbose_name=_('article'),
        on_delete=models.CASCADE)
    created_time = models.DateTimeField(_('creation time'), default=now)

    class Meta:
        ordering = ['-created_time']
        verbose_name = _('favorite')
        verbose_name_plural = verbose_name
        unique_together = ('user', 'article')
        indexes = [
            models.Index(fields=['user', '-created_time'],
                         name='idx_fav_user_time'),
        ]

    def __str__(self):
        return f'{self.user.username} -> {self.article.title}'


class Note(models.Model):
    """私有笔记：仅本人可见"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_('user'),
        on_delete=models.CASCADE)
    article = models.ForeignKey(
        Article,
        verbose_name=_('article'),
        on_delete=models.CASCADE)
    content = models.TextField(_('content'))
    group_name = models.CharField(_('group name'), max_length=50,
                                  blank=True, default='')
    is_private = models.BooleanField(_('is private'), default=True)
    created_time = models.DateTimeField(_('creation time'), default=now)
    modify_time = models.DateTimeField(_('modify time'), auto_now=True)

    class Meta:
        ordering = ['-modify_time']
        verbose_name = _('note')
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=['user', 'article'],
                         name='idx_note_user_article'),
        ]

    def __str__(self):
        return f'{self.user.username} note on {self.article.title}'
