# bills/views.py
import os
import time
import logging
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.views import APIView
from django.shortcuts import render
from django.views.generic import TemplateView

class HomeView(TemplateView):
    """Main application view"""
    template_name = 'bills/index.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Генератор пояснювальних записок'
        return context


from .models import Bill, ExplanatoryNote, NoteParagraph, RegenerationHistory
from .serializers import (
    BillUploadSerializer, BillListSerializer, ExplanatoryNoteSerializer,
    ExplanatoryNoteCreateSerializer, NoteParagraphSerializer,
    ParagraphRegenerateSerializer, DocumentExportSerializer
)
from .services import (
    FileProcessorService, ClaudeService, DocumentGeneratorService
)

logger = logging.getLogger(__name__)

class BillViewSet(viewsets.ModelViewSet):
    """ViewSet for managing bills"""
    
    queryset = Bill.objects.all()
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [permissions.AllowAny]  # For MVP, no authentication
    
    def get_serializer_class(self):
        if self.action == 'create':
            return BillUploadSerializer
        return BillListSerializer
    
    def create(self, request, *args, **kwargs):
        """Upload a new bill file"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Save the bill
        bill = serializer.save()
        
        try:
            # Process the uploaded file asynchronously (or synchronously for MVP)
            file_processor = FileProcessorService()
            content_text = file_processor.extract_text_from_file(bill.file.path, bill.get_file_extension())
            
            # Update bill with extracted content
            bill.content_text = content_text
            bill.status = 'completed'
            bill.save()
            
        except Exception as e:
            logger.error(f"Error processing bill {bill.id}: {str(e)}")
            bill.status = 'error'
            bill.save()
            return Response(
                {'error': 'Помилка під час обробки файлу'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        return Response(
            BillListSerializer(bill).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['get'])
    def content(self, request, pk=None):
        """Get extracted text content of a bill"""
        bill = self.get_object()
        return Response({
            'id': bill.id,
            'title': bill.title,
            'content': bill.content_text,
            'status': bill.status
        })
    
    @action(detail=True, methods=['get'])
    def explanatory_notes(self, request, pk=None):
        """Get all explanatory notes for a bill"""
        bill = self.get_object()
        notes = bill.explanatory_notes.all()
        serializer = ExplanatoryNoteSerializer(notes, many=True)
        return Response(serializer.data)

class ExplanatoryNoteViewSet(viewsets.ModelViewSet):
    """ViewSet for managing explanatory notes"""
    
    queryset = ExplanatoryNote.objects.all()
    serializer_class = ExplanatoryNoteSerializer
    permission_classes = [permissions.AllowAny]
    
    def create(self, request, *args, **kwargs):
        """Generate a new explanatory note"""
        serializer = ExplanatoryNoteCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        bill_id = serializer.validated_data['bill_id']
        model_choice = serializer.validated_data['model_choice']
        
        bill = get_object_or_404(Bill, id=bill_id)
        
        # Create explanatory note record
        explanatory_note = ExplanatoryNote.objects.create(
            bill=bill,
            model_used=model_choice,
            generated_content={},  # Initialize with empty dict
            status='generating'
        )
        
        try:
            # Generate explanatory note using Claude
            claude_service = ClaudeService()
            start_time = time.time()
            
            generated_content = claude_service.generate_explanatory_note(
                bill_text=bill.content_text,
                bill_title=bill.title,
                model=model_choice
            )
            
            generation_time = time.time() - start_time
            
            # Update explanatory note with generated content
            explanatory_note.generated_content = generated_content
            explanatory_note.status = 'completed'
            explanatory_note.generation_time = generation_time
            explanatory_note.save()
            
            # Create paragraph records
            self._create_paragraphs(explanatory_note, generated_content)
            
        except Exception as e:
            logger.error(f"Error generating explanatory note {explanatory_note.id}: {str(e)}")
            explanatory_note.status = 'error'
            explanatory_note.error_message = str(e)
            explanatory_note.save()
            
            return Response(
                {'error': 'Помилка під час генерації пояснювальної записки'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        return Response(
            ExplanatoryNoteSerializer(explanatory_note).data,
            status=status.HTTP_201_CREATED
        )
    
    def _create_paragraphs(self, explanatory_note, generated_content):
        """Create paragraph records from generated content"""
        sections = generated_content.get('sections', {})
        order = 0
        
        for section_type, content in sections.items():
            if content:
                NoteParagraph.objects.create(
                    explanatory_note=explanatory_note,
                    section_type=section_type,
                    original_content=content,
                    current_content=content,
                    order=order
                )
                order += 1
    
    @action(detail=True, methods=['get'])
    def paragraphs(self, request, pk=None):
        """Get all paragraphs of an explanatory note"""
        note = self.get_object()
        paragraphs = note.paragraphs.all()
        serializer = NoteParagraphSerializer(paragraphs, many=True)
        return Response(serializer.data)

class ParagraphRegenerateView(APIView):
    """View for regenerating specific paragraphs"""
    
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = ParagraphRegenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        paragraph_id = serializer.validated_data['paragraph_id']
        user_prompt = serializer.validated_data.get('user_prompt', '')
        model_choice = serializer.validated_data['model_choice']
        
        paragraph = get_object_or_404(NoteParagraph, id=paragraph_id)
        
        try:
            # Save old content for history
            old_content = paragraph.current_content
            
            # Regenerate paragraph using Claude
            claude_service = ClaudeService()
            start_time = time.time()
            
            new_content = claude_service.regenerate_paragraph(
                bill_text=paragraph.explanatory_note.bill.content_text,
                bill_title=paragraph.explanatory_note.bill.title,
                section_type=paragraph.section_type,
                current_content=old_content,
                user_prompt=user_prompt,
                model=model_choice
            )
            
            generation_time = time.time() - start_time
            
            # Update paragraph
            paragraph.current_content = new_content
            paragraph.regeneration_count += 1
            paragraph.last_regeneration_prompt = user_prompt
            paragraph.save()
            
            # Save to history
            RegenerationHistory.objects.create(
                paragraph=paragraph,
                user_prompt=user_prompt,
                old_content=old_content,
                new_content=new_content,
                model_used=model_choice,
                generation_time=generation_time
            )
            
            return Response(
                NoteParagraphSerializer(paragraph).data,
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            logger.error(f"Error regenerating paragraph {paragraph_id}: {str(e)}")
            return Response(
                {'error': 'Помилка під час генерації параграфа'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class DocumentExportView(APIView):
    """View for exporting explanatory notes as documents"""
    
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = DocumentExportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        note_id = serializer.validated_data['explanatory_note_id']
        export_format = serializer.validated_data['format']
        
        explanatory_note = get_object_or_404(ExplanatoryNote, id=note_id)
        
        try:
            # Generate document
            document_generator = DocumentGeneratorService()
            
            if export_format == 'docx':
                file_data, filename = document_generator.generate_docx(explanatory_note)
                content_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            else:  # txt
                file_data, filename = document_generator.generate_txt(explanatory_note)
                content_type = 'text/plain'
            
            response = HttpResponse(file_data, content_type=content_type)
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
            
        except Exception as e:
            logger.error(f"Error exporting document {note_id}: {str(e)}")
            return Response(
                {'error': 'Помилка під час експорту документа'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class HealthCheckView(APIView):
    """Simple health check view"""
    
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        return Response({
            'status': 'OK',
            'message': 'Explanogen API is running',
            'timestamp': time.time()
        })