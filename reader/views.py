import json
import time

from django.core.cache import cache
from django.http import JsonResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404
from django.utils.html import strip_tags
from django.views.decorators.http import require_POST

from blog.models import Article
from servermanager.api.llmclient import LLMClient, LLMTimeout, LLMError
from .models import AskLog, LLMProvider

SELECTION_LIMIT = 2000
SUMMARY_BODY_LIMIT = 3000
RATE_LIMIT = 20
RATE_WINDOW = 3600

MSG_LOGIN = '请先登录'
MSG_BAD_ARTICLE = '文章参数无效'
MSG_EMPTY = '请先选中一段文字再提问'
MSG_NO_PROVIDER = 'AI 阅读助手暂未启用'
MSG_LIMITED = '提问太频繁，稍后再试'
MSG_FAILED = 'AI 暂时不可用，请稍后重试'


def _rate_limited(user_id, article_id):
    """按用户 + 文章计数，超限返回 True"""
    key = 'reader:rl:%s:%s' % (user_id, article_id)
    count = cache.get(key, 0)
    if count >= RATE_LIMIT:
        return True
    if count == 0:
        cache.set(key, 1, RATE_WINDOW)
    else:
        cache.incr(key)
    return False


def _sse(payload):
    return ('data: %s\n\n' % json.dumps(payload, ensure_ascii=False)).encode('utf-8')


def _build_prompt(action, article, selection, question):
    if action == 'summary':
        body = strip_tags(article.body)[:SUMMARY_BODY_LIMIT]
        return ('请用三句话概括下面这篇文章的要点，直接说内容，不要罗列条目：\n\n%s' % body)
    return ('我在读一篇题为《%s》的文章。下面是我选中的片段，它可能来自正文，'
            '也可能来自图表里的标签文字（顺序可能不完整）。\n'
            '请只依据这段片段回答，答案要具体、不要复述我的问题；'
            '如果片段确实不足以回答，就先说明信息不足，再写你能确定的部分。\n\n'
            '片段：\n%s\n\n问题：%s'
            % (article.title, selection, question or '请解释这段片段在说什么'))


def _stream(client, prompt, request, article, action, started):
    status = 'ok'
    try:
        for piece in client.stream_chat(prompt):
            yield _sse({'delta': piece})
    except LLMTimeout:
        status = 'timeout'
        yield _sse({'error': MSG_FAILED})
    except LLMError:
        status = 'error'
        yield _sse({'error': MSG_FAILED})
    finally:
        AskLog.objects.create(
            user=request.user,
            article=article,
            action=action,
            status=status,
            elapsed_ms=int((time.time() - started) * 1000))

    yield _sse({'done': True})


@require_POST
def ask(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': MSG_LOGIN}, status=401)

    article_id = (request.POST.get('article_id') or '').strip()
    if not article_id.isdigit():
        return JsonResponse({'error': MSG_BAD_ARTICLE}, status=400)
    article = get_object_or_404(Article, pk=article_id, status='p')
    action = request.POST.get('action') or 'ask'
    if action not in ('summary', 'ask'):
        action = 'ask'
    selection = (request.POST.get('selection') or '').strip()[:SELECTION_LIMIT]
    question = (request.POST.get('question') or '').strip()[:200]

    if action == 'ask' and not selection:
        return JsonResponse({'error': MSG_EMPTY}, status=400)

    provider = LLMProvider.objects.filter(enabled=True).first()
    if provider is None:
        return JsonResponse({'error': MSG_NO_PROVIDER}, status=503)

    client = LLMClient(base_url=provider.base_url, model=provider.model,
                       timeout=provider.timeout)
    if not client.configured:
        return JsonResponse({'error': MSG_NO_PROVIDER}, status=503)

    if _rate_limited(request.user.id, article.id):
        AskLog.objects.create(user=request.user, article=article,
                              action=action, status='limited', elapsed_ms=0)
        return JsonResponse({'error': MSG_LIMITED}, status=429)

    prompt = _build_prompt(action, article, selection, question)
    started = time.time()
    response = StreamingHttpResponse(
        _stream(client, prompt, request, article, action, started),
        content_type='text/event-stream; charset=utf-8')
    response['Cache-Control'] = 'no-cache'
    response['X-Accel-Buffering'] = 'no'
    return response
