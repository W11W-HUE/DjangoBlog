from django.conf import settings
from django.db import models
from django.utils.timezone import now
from django.utils.translation import gettext_lazy as _

from blog.models import Article


class LLMProvider(models.Model):
    """大模型供应商配置：密钥不入库，只存接入参数"""
    name = models.CharField(_('name'), max_length=50)
    base_url = models.CharField(_('base url'), max_length=200,
                                default='https://api.openai.com/v1')
    model = models.CharField(_('model'), max_length=80,
                             default='gpt-4o-mini')
    timeout = models.PositiveIntegerField(_('timeout'), default=30)
    enabled = models.BooleanField(_('enabled'), default=True)
    created_time = models.DateTimeField(_('creation time'), default=now)

    class Meta:
        ordering = ['-enabled', 'id']
        verbose_name = _('LLM provider')
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.name} / {self.model}'


class AskLog(models.Model):
    """调用记录：只记耗时与状态，不记对话内容"""
    STATUS_CHOICES = (
        ('ok', 'ok'),
        ('timeout', 'timeout'),
        ('error', 'error'),
        ('limited', 'limited'),
    )
    ACTION_CHOICES = (
        ('summary', 'summary'),
        ('ask', 'ask'),
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             verbose_name=_('user'),
                             on_delete=models.CASCADE)
    article = models.ForeignKey(Article,
                                verbose_name=_('article'),
                                on_delete=models.CASCADE)
    action = models.CharField(_('action'), max_length=16,
                              choices=ACTION_CHOICES, default='ask')
    status = models.CharField(_('status'), max_length=16,
                              choices=STATUS_CHOICES, default='ok')
    elapsed_ms = models.PositiveIntegerField(_('elapsed ms'), default=0)
    created_time = models.DateTimeField(_('creation time'), default=now)

    class Meta:
        ordering = ['-created_time']
        verbose_name = _('ask log')
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=['user', '-created_time'],
                         name='idx_asklog_user_time'),
            models.Index(fields=['article', '-created_time'],
                         name='idx_asklog_article_time'),
        ]

    def __str__(self):
        return f'{self.user_id}/{self.article_id} {self.action} {self.status}'
