# bills/admin.py
from django.contrib import admin
from django.utils.html import format_html
from .models import Bill, ExplanatoryNote, NoteParagraph, RegenerationHistory

@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ['title', 'original_filename', 'status', 'file_size_mb', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['title', 'original_filename']
    readonly_fields = ['id', 'created_at', 'updated_at', 'file_size']
    
    fieldsets = [
        ('Основна інформація', {
            'fields': ['title', 'file', 'original_filename']
        }),
        ('Контент', {
            'fields': ['content_text'],
            'classes': ['collapse']
        }),
        ('Статус', {
            'fields': ['status']
        }),
        ('Метадані', {
            'fields': ['id', 'file_size', 'created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def file_size_mb(self, obj):
        return f"{obj.file_size / 1024 / 1024:.2f} MB"
    file_size_mb.short_description = "Розмір файлу"

class NoteParagraphInline(admin.TabularInline):
    model = NoteParagraph
    extra = 0
    readonly_fields = ['id', 'regeneration_count', 'created_at', 'updated_at']
    fields = ['section_type', 'order', 'regeneration_count', 'current_content']

@admin.register(ExplanatoryNote)
class ExplanatoryNoteAdmin(admin.ModelAdmin):
    list_display = ['bill_title', 'model_used', 'status', 'generation_time_display', 'created_at']
    list_filter = ['model_used', 'status', 'created_at']
    search_fields = ['bill__title']
    readonly_fields = ['id', 'created_at', 'updated_at', 'generation_time', 'prompt_tokens', 'completion_tokens']
    inlines = [NoteParagraphInline]
    
    fieldsets = [
        ('Основна інформація', {
            'fields': ['bill', 'model_used', 'status']
        }),
        ('Згенерований контент', {
            'fields': ['generated_content'],
            'classes': ['collapse']
        }),
        ('Помилки', {
            'fields': ['error_message'],
            'classes': ['collapse']
        }),
        ('Метрики генерації', {
            'fields': ['generation_time', 'prompt_tokens', 'completion_tokens'],
            'classes': ['collapse']
        }),
        ('Метадані', {
            'fields': ['id', 'created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def bill_title(self, obj):
        return obj.bill.title[:50] + "..." if len(obj.bill.title) > 50 else obj.bill.title
    bill_title.short_description = "Назва законопроєкту"
    
    def generation_time_display(self, obj):
        if obj.generation_time:
            return f"{obj.generation_time:.2f}s"
        return "-"
    generation_time_display.short_description = "Час генерації"

class RegenerationHistoryInline(admin.TabularInline):
    model = RegenerationHistory
    extra = 0
    readonly_fields = ['created_at', 'generation_time']
    fields = ['user_prompt', 'model_used', 'generation_time', 'created_at']

@admin.register(NoteParagraph)
class NoteParagraphAdmin(admin.ModelAdmin):
    list_display = ['section_type', 'explanatory_note_title', 'regeneration_count', 'updated_at']
    list_filter = ['section_type', 'updated_at']
    search_fields = ['explanatory_note__bill__title']
    readonly_fields = ['id', 'original_content', 'regeneration_count', 'created_at', 'updated_at']
    inlines = [RegenerationHistoryInline]
    
    fieldsets = [
        ('Основна інформація', {
            'fields': ['explanatory_note', 'section_type', 'order']
        }),
        ('Контент', {
            'fields': ['original_content', 'current_content']
        }),
        ('Регенерація', {
            'fields': ['regeneration_count', 'last_regeneration_prompt'],
            'classes': ['collapse']
        }),
        ('Метадані', {
            'fields': ['id', 'created_at', 'updated_at'],
            'classes': ['collapse']
        })
    ]
    
    def explanatory_note_title(self, obj):
        return obj.explanatory_note.bill.title[:30] + "..."
    explanatory_note_title.short_description = "Законопроєкт"

@admin.register(RegenerationHistory)
class RegenerationHistoryAdmin(admin.ModelAdmin):
    list_display = ['paragraph_section', 'model_used', 'generation_time_display', 'created_at']
    list_filter = ['model_used', 'created_at']
    readonly_fields = ['id', 'created_at', 'generation_time']
    
    fieldsets = [
        ('Основна інформація', {
            'fields': ['paragraph', 'model_used']
        }),
        ('Запит та результат', {
            'fields': ['user_prompt', 'old_content', 'new_content']
        }),
        ('Метрики', {
            'fields': ['generation_time'],
            'classes': ['collapse']
        }),
        ('Метадані', {
            'fields': ['id', 'created_at'],
            'classes': ['collapse']
        })
    ]
    
    def paragraph_section(self, obj):
        return f"{obj.paragraph.get_section_type_display()}"
    paragraph_section.short_description = "Розділ"
    
    def generation_time_display(self, obj):
        if obj.generation_time:
            return f"{obj.generation_time:.2f}s"
        return "-"
    generation_time_display.short_description = "Час генерації"