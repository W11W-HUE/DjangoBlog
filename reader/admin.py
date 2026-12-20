from django.contrib import admin

from .models import AskLog, LLMProvider


@admin.register(LLMProvider)
class LLMProviderAdmin(admin.ModelAdmin):
    list_display = ('name', 'model', 'base_url', 'timeout', 'enabled',
                    'created_time')
    list_editable = ('enabled',)


@admin.register(AskLog)
class AskLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'article', 'action', 'status', 'elapsed_ms',
                    'created_time')
    list_filter = ('action', 'status')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
