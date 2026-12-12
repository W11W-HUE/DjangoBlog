from django.urls import path

from . import views

app_name = 'collection'

urlpatterns = [
    path(
        'article/<int:article_id>/favorite/',
        views.FavoriteToggleView.as_view(),
        name='toggle_favorite'),
    path(
        'favorites/',
        views.favorite_list,
        name='favorite_list'),
    path(
        'notes/',
        views.note_list,
        name='note_list'),
    path(
        'note/save/',
        views.note_save,
        name='note_save'),
    path(
        'note/<int:note_id>/delete/',
        views.note_delete,
        name='note_delete'),
]
