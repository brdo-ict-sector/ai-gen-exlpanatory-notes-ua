# bills/models.py
from django.db import models
from django.contrib.auth.models import User
import uuid
import os

def bill_upload_path(instance, filename):
    """Generate upload path for bill files"""
    return f'bills/{instance.id}/{filename}'

def generated_note_path(instance, filename):
    """Generate upload path for generated explanatory notes"""
    return f'explanatory_notes/{instance.id}/{filename}'

class Bill(models.Model):
    """Model for storing uploaded bill drafts"""
    
    PROCESSING_STATUS_CHOICES = [
        ('uploaded', 'Завантажено'),
        ('processing', 'Обробка'),
        ('completed', 'Завершено'),
        ('error', 'Помилка'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=500, verbose_name="Назва законопроєкту")
    file = models.FileField(upload_to=bill_upload_path, verbose_name="Файл законопроєкту")
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField(help_text="Size in bytes")
    content_text = models.TextField(blank=True, help_text="Extracted text content from file")
    
    # Processing status
    status = models.CharField(
        max_length=20, 
        choices=PROCESSING_STATUS_CHOICES, 
        default='uploaded',
        verbose_name="Статус обробки"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Optional: user association (for future user management)
    # user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    
    class Meta:
        verbose_name = "Законопроєкт"
        verbose_name_plural = "Законопроєкти"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title[:50]}..."
    
    def get_file_extension(self):
        return os.path.splitext(self.original_filename)[1].lower()

class ExplanatoryNote(models.Model):
    """Model for storing generated explanatory notes"""
    
    MODEL_CHOICES = [
        ('claude-sonnet-4', 'Claude Sonnet 4'),
        ('claude-opus-4', 'Claude Opus 4.1'),
        ('grok-4', 'Grok 4'),
        ('gpt-5', 'GPT-5'),
    ]
    
    GENERATION_STATUS_CHOICES = [
        ('generating', 'Генерація'),
        ('completed', 'Завершено'),
        ('error', 'Помилка'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name='explanatory_notes')
    
    # AI Model used for generation
    model_used = models.CharField(
        max_length=20, 
        choices=MODEL_CHOICES, 
        verbose_name="Використана модель"
    )
    
    # Generated content (JSON structure following your schema)
    generated_content = models.JSONField(verbose_name="Згенерований контент")
    
    # Status
    status = models.CharField(
        max_length=20, 
        choices=GENERATION_STATUS_CHOICES, 
        default='generating',
        verbose_name="Статус генерації"
    )
    
    # Error information (if any)
    error_message = models.TextField(blank=True, null=True)
    
    # Generation metadata
    generation_time = models.FloatField(null=True, blank=True, help_text="Generation time in seconds")
    prompt_tokens = models.PositiveIntegerField(null=True, blank=True)
    completion_tokens = models.PositiveIntegerField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Пояснювальна записка"
        verbose_name_plural = "Пояснювальні записки"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Пояснювальна записка до {self.bill.title[:30]}..."

class NoteParagraph(models.Model):
    """Model for individual paragraphs/sections of explanatory notes"""
    
    SECTION_TYPES = [
        ('purpose', 'Мета'),
        ('justification', 'Обґрунтування'),
        ('main_provisions', 'Основні положення'),
        ('legal_aspects', 'Правові аспекти'),
        ('financial_economic', 'Фінансово-економічне обґрунтування'),
        ('stakeholders_position', 'Позиція заінтересованих сторін'),
        ('compliance_assessment', 'Оцінка відповідності'),
        ('expected_results', 'Прогноз результатів'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    explanatory_note = models.ForeignKey(
        ExplanatoryNote, 
        on_delete=models.CASCADE, 
        related_name='paragraphs'
    )
    
    section_type = models.CharField(
        max_length=30, 
        choices=SECTION_TYPES,
        verbose_name="Тип розділу"
    )
    
    # Content
    original_content = models.TextField(verbose_name="Оригінальний контент")
    current_content = models.TextField(verbose_name="Поточний контент")
    
    # Regeneration history
    regeneration_count = models.PositiveIntegerField(default=0)
    last_regeneration_prompt = models.TextField(blank=True, null=True)
    
    # Order within the note
    order = models.PositiveIntegerField(default=0)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Параграф пояснювальної записки"
        verbose_name_plural = "Параграфи пояснювальних записок"
        ordering = ['order']
    
    def __str__(self):
        return f"{self.get_section_type_display()} - {self.explanatory_note.bill.title[:30]}..."

class RegenerationHistory(models.Model):
    """Model for tracking paragraph regeneration history"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    paragraph = models.ForeignKey(
        NoteParagraph, 
        on_delete=models.CASCADE, 
        related_name='regeneration_history'
    )
    
    # Regeneration details
    user_prompt = models.TextField(verbose_name="Запит користувача")
    old_content = models.TextField(verbose_name="Старий контент")
    new_content = models.TextField(verbose_name="Новий контент")
    
    # Metadata
    model_used = models.CharField(max_length=20, choices=ExplanatoryNote.MODEL_CHOICES)
    generation_time = models.FloatField(null=True, blank=True)
    
    # Timestamp
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Історія регенерації"
        verbose_name_plural = "Історії регенерації"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Регенерація {self.paragraph.section_type} - {self.created_at.strftime('%d.%m.%Y %H:%M')}"