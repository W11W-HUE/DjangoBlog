import logging

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render, redirect
from django.views import View

from djangoblog.utils import sanitize_html
from blog.models import Article
from .models import Favorite, Note

logger = logging.getLogger(__name__)


class FavoriteToggleView(View):
    """切换收藏：未收藏则收藏，已收藏则取消。仅登录用户可操作。"""

    def post(self, request, article_id):
        if not request.user.is_authenticated:
            return JsonResponse(
                {'success': False, 'error': 'login required'}, status=401)
        article = get_object_or_404(Article, pk=article_id, status='p')
        favorite, created = Favorite.objects.get_or_create(
            user=request.user, article=article)
        if created:
            action = 'added'
        else:
            favorite.delete()
            action = 'removed'
        return JsonResponse({
            'success': True,
            'favorited': created,
            'action': action,
            'article_id': article.id,
        })


@login_required
def favorite_list(request):
    favorites = Favorite.objects.filter(
        user=request.user).select_related('article').order_by('-created_time')
    paginator = Paginator(favorites, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    return render(request, 'collection/favorite_list.html', {
        'page_obj': page_obj,
        'favorites': page_obj.object_list,
    })


@login_required
def note_list(request):
    notes = Note.objects.filter(
        user=request.user).select_related('article').order_by('-modify_time')
    paginator = Paginator(notes, 20)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    return render(request, 'collection/note_list.html', {
        'page_obj': page_obj,
        'notes': page_obj.object_list,
    })


@login_required
def note_save(request):
    """新建或更新笔记；编辑时带 note_id。正文入库前经 bleach 过滤。"""
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')
    article = get_object_or_404(
        Article, pk=request.POST.get('article_id'), status='p')
    content = sanitize_html(request.POST.get('content', '').strip())
    note_id = request.POST.get('note_id')
    if note_id:
        note = get_object_or_404(Note, pk=note_id, user=request.user)
        note.article = article
        note.content = content
        note.save()
    else:
        Note.objects.create(
            user=request.user, article=article, content=content)
    return redirect('collection:note_list')


@login_required
def note_delete(request, note_id):
    """删除笔记；只能删本人笔记，他人记不到 → 404。"""
    if request.method != 'POST':
        return HttpResponseBadRequest('POST required')
    note = get_object_or_404(Note, pk=note_id, user=request.user)
    note.delete()
    return redirect('collection:note_list')
