# bills/serializers.py
from rest_framework import serializers
from .models import Bill, ExplanatoryNote, NoteParagraph, RegenerationHistory

class BillUploadSerializer(serializers.ModelSerializer):
    """Serializer for uploading bill files"""
    
    class Meta:
        model = Bill
        fields = ['id', 'title', 'file', 'original_filename', 'status', 'created_at']
        read_only_fields = ['id', 'original_filename', 'status', 'created_at']
    
    def create(self, validated_data):
        # Extract original filename from uploaded file
        file = validated_data['file']
        validated_data['original_filename'] = file.name
        validated_data['file_size'] = file.size
        return super().create(validated_data)

class BillListSerializer(serializers.ModelSerializer):
    """Serializer for listing bills"""
    
    explanatory_notes_count = serializers.SerializerMethodField()
    file_size_mb = serializers.SerializerMethodField()
    
    class Meta:
        model = Bill
        fields = [
            'id', 'title', 'original_filename', 'status', 
            'file_size_mb', 'explanatory_notes_count', 'created_at', 'updated_at'
        ]
    
    def get_explanatory_notes_count(self, obj):
        return obj.explanatory_notes.count()
    
    def get_file_size_mb(self, obj):
        return round(obj.file_size / 1024 / 1024, 2)

class NoteParagraphSerializer(serializers.ModelSerializer):
    """Serializer for explanatory note paragraphs"""
    
    section_name = serializers.CharField(source='get_section_type_display', read_only=True)
    
    class Meta:
        model = NoteParagraph
        fields = [
            'id', 'section_type', 'section_name', 'current_content', 
            'original_content', 'regeneration_count', 'order', 'updated_at'
        ]
        read_only_fields = ['id', 'original_content', 'regeneration_count', 'updated_at']

class ExplanatoryNoteSerializer(serializers.ModelSerializer):
    """Serializer for explanatory notes"""
    
    paragraphs = NoteParagraphSerializer(many=True, read_only=True)
    bill_title = serializers.CharField(source='bill.title', read_only=True)
    model_display = serializers.CharField(source='get_model_used_display', read_only=True)
    
    class Meta:
        model = ExplanatoryNote
        fields = [
            'id', 'bill', 'bill_title', 'model_used', 'model_display',
            'generated_content', 'status', 'error_message', 
            'generation_time', 'paragraphs', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'generated_content', 'status', 'error_message', 
            'generation_time', 'created_at', 'updated_at'
        ]

class ExplanatoryNoteCreateSerializer(serializers.Serializer):
    """Serializer for creating explanatory notes"""
    
    bill_id = serializers.UUIDField()
    model_choice = serializers.ChoiceField(choices=ExplanatoryNote.MODEL_CHOICES)
    
    def validate_bill_id(self, value):
        try:
            bill = Bill.objects.get(id=value)
            if bill.status != 'completed':
                raise serializers.ValidationError(
                    "Законопроєкт ще не завершив обробку. Будь ласка, зачекайте."
                )
            return value
        except Bill.DoesNotExist:
            raise serializers.ValidationError("Законопроєкт не знайдено.")

class ParagraphRegenerateSerializer(serializers.Serializer):
    """Serializer for regenerating specific paragraphs"""
    
    paragraph_id = serializers.UUIDField()
    user_prompt = serializers.CharField(max_length=1000, required=False, allow_blank=True)
    model_choice = serializers.ChoiceField(choices=ExplanatoryNote.MODEL_CHOICES)
    
    def validate_paragraph_id(self, value):
        try:
            paragraph = NoteParagraph.objects.get(id=value)
            return value
        except NoteParagraph.DoesNotExist:
            raise serializers.ValidationError("Параграф не знайдено.")

class RegenerationHistorySerializer(serializers.ModelSerializer):
    """Serializer for regeneration history"""
    
    model_display = serializers.CharField(source='get_model_used_display', read_only=True)
    
    class Meta:
        model = RegenerationHistory
        fields = [
            'id', 'user_prompt', 'old_content', 'new_content',
            'model_used', 'model_display', 'generation_time', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

class DocumentExportSerializer(serializers.Serializer):
    """Serializer for document export options"""
    
    EXPORT_FORMATS = [
        ('docx', 'Microsoft Word (.docx)'),
        ('txt', 'Plain Text (.txt)'),
    ]
    
    explanatory_note_id = serializers.UUIDField()
    format = serializers.ChoiceField(choices=EXPORT_FORMATS, default='docx')
    
    def validate_explanatory_note_id(self, value):
        try:
            note = ExplanatoryNote.objects.get(id=value)
            if note.status != 'completed':
                raise serializers.ValidationError(
                    "Пояснювальна записка ще генерується. Будь ласка, зачекайте."
                )
            return value
        except ExplanatoryNote.DoesNotExist:
            raise serializers.ValidationError("Пояснювальна записка не знайдена.")