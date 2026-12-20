from django import template

from reader.models import LLMProvider
from servermanager.api.llmclient import LLMClient

register = template.Library()


@register.simple_tag
def reader_available():
    """有启用的供应商且密钥已配置时返回 True"""
    provider = LLMProvider.objects.filter(enabled=True).first()
    if provider is None:
        return False
    client = LLMClient(base_url=provider.base_url, model=provider.model,
                       timeout=provider.timeout)
    return client.configured
