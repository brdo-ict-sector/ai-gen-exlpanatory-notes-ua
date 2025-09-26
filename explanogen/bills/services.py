# bills/services.py
import os
import json
import logging
from typing import Dict, Any, Tuple
from io import BytesIO
import docx
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
import PyPDF2
import anthropic
from django.conf import settings

logger = logging.getLogger(__name__)

class FileProcessorService:
    """Service for processing uploaded files and extracting text content"""
    
    def extract_text_from_file(self, file_path: str, file_extension: str) -> str:
        """Extract text content from uploaded file"""
        try:
            if file_extension in ['.doc', '.docx']:
                return self._extract_from_docx(file_path)
            elif file_extension == '.pdf':
                return self._extract_from_pdf(file_path)
            elif file_extension == '.txt':
                return self._extract_from_txt(file_path)
            else:
                raise ValueError(f"Unsupported file format: {file_extension}")
        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {str(e)}")
            raise Exception(f"Не вдалося обробити файл: {str(e)}")
    
    def _extract_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX file"""
        try:
            doc = docx.Document(file_path)
            text_content = []
            
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_content.append(paragraph.text.strip())
            
            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text_content.append(cell.text.strip())
            
            return '\n\n'.join(text_content)
        except Exception as e:
            raise Exception(f"Помилка обробки DOCX файлу: {str(e)}")
    
    def _extract_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file"""
        try:
            text_content = []
            
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page in pdf_reader.pages:
                    text = page.extract_text()
                    if text.strip():
                        text_content.append(text.strip())
            
            return '\n\n'.join(text_content)
        except Exception as e:
            raise Exception(f"Помилка обробки PDF файлу: {str(e)}")
    
    def _extract_from_txt(self, file_path: str) -> str:
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            # Try with different encoding if UTF-8 fails
            try:
                with open(file_path, 'r', encoding='windows-1251') as file:
                    return file.read()
            except Exception as e:
                raise Exception(f"Помилка читання текстового файлу: {str(e)}")
        except Exception as e:
            raise Exception(f"Помилка обробки текстового файлу: {str(e)}")

class ClaudeService:
    """Service for interacting with Claude API"""
    
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.CLAUDE_API_KEY)
        self.json_schema = self._load_json_schema()
        self.example_notes = self._load_example_notes()
    
    def _load_json_schema(self) -> Dict[str, Any]:
        """Load the JSON schema for explanatory notes structure"""
        import json
        schema_path = os.path.join(settings.BASE_DIR.parent, 'prompt_files', 'json schema 2025-09-11.json')
        try:
            with open(schema_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading JSON schema: {str(e)}")
            # Fallback to basic schema
            return {
                "type": "object",
                "properties": {
                    "project_title": {"type": "string"},
                    "sections": {
                        "type": "object",
                        "properties": {
                            "purpose": {"type": "string"},
                            "justification": {"type": "string"},
                            "main_provisions": {"type": "string"},
                            "legal_aspects": {"type": "string"},
                            "financial_economic": {"type": "string"},
                            "stakeholders_position": {"type": "string"},
                            "compliance_assessment": {"type": "string"},
                            "expected_results": {"type": "string"}
                        }
                    }
                }
            }

    def _load_example_notes(self) -> Dict[str, str]:
        """Load example explanatory notes for reference"""
        examples = {}

        # Load PDF example (already extracted as text from the document)
        examples['example1'] = """
ПОЯСНЮВАЛЬНА ЗАПИСКА
до проєкту Закону України
«Про внесення змін до Податкового кодексу України та деяких інших
законодавчих актів України щодо впровадження міжнародного
автоматичного обміну інформацією про доходи, отримані через
цифрові платформи»

1. Мета
Проєкт Закону розроблено з метою забезпечення запровадження в Україні
міжнародного автоматичного обміну інформацією про доходи, отримані через
цифрові платформи, та з метою гармонізації національного податкового
законодавства з правом Європейського Союзу та Організації економічного
співробітництва та розвитку (далі – ОЕСР)...

2. Обґрунтування необхідності прийняття акта
Запровадження міжнародного автоматичного обміну інформацією про
доходи, отримані через цифрові платформи, шляхом імплементації Модельних
правил ОЕСР та Директиви DAC 7 є міжнародним зобов'язанням України...

3. Основні положення проєкту акта
Проєктом Закону передбачено внесення змін до Податкового кодексу
України (далі – Кодекс) та деяких інших законодавчих актів...

4. Правові аспекти
Акти законодавства та нормативно-правові акти, що діють у відповідній
сфері суспільних відносин:
Податковий кодекс України;
Господарський кодекс України;...

5. Фінансово-економічне обґрунтування
Реалізація норм проєкту Закону не потребуватиме додаткового
фінансування з Державного бюджету України в поточному бюджетному періоді.

6. Позиція заінтересованих сторін
Проєкт Закону погоджено без зауважень Міністерством економіки України...

7. Оцінка відповідності
У проєкті Закону відсутні положення, що:
стосуються прав та свобод, гарантованих Конвенцією про захист прав людини...

8. Прогноз результатів
Реалізація положень проєкту Закону за предметом правового регулювання
не матиме безпосереднього впливу на розвиток окремих регіонів...
"""

        # Load DOCX example (extract first part)
        try:
            docx_path = os.path.join(settings.BASE_DIR.parent, 'prompt_files', 'explanatory note - example 2.docx')
            import docx
            doc = docx.Document(docx_path)
            text_content = []
            for para in doc.paragraphs:
                if para.text.strip():
                    text_content.append(para.text.strip())

            examples['example2'] = '\n'.join(text_content[:50])  # First 50 paragraphs
        except Exception as e:
            logger.error(f"Error loading DOCX example: {str(e)}")
            examples['example2'] = "Другий приклад пояснювальної записки..."

        return examples
    
    def generate_explanatory_note(self, bill_text: str, bill_title: str, model: str) -> Dict[str, Any]:
        """Generate a complete explanatory note for a bill"""

        prompt = self._build_generation_prompt(bill_text, bill_title)

        try:
            if model in ['claude-sonnet-4', 'claude-opus-4']:
                # Handle Claude models
                if model == 'claude-sonnet-4':
                    model_name = 'claude-sonnet-4-20250514'
                else:  # claude-opus-4
                    model_name = 'claude-opus-4-1-20250805'

                response = self.client.messages.create(
                    model=model_name,
                    max_tokens=4000,
                    temperature=0.3,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                response_text = response.content[0].text

            elif model == 'grok-4':
                # For now, fallback to Claude until Grok API is implemented
                logger.warning("Grok-4 not yet implemented, falling back to Claude Sonnet 4")
                response = self.client.messages.create(
                    model='claude-sonnet-4-20250514',
                    max_tokens=4000,
                    temperature=0.3,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                response_text = response.content[0].text

            elif model == 'gpt-5':
                # For now, fallback to Claude until OpenAI GPT-5 API is implemented
                # When implemented, would use: openai.ChatCompletion.create(model='gpt-5-2025-08-07')
                logger.warning("GPT-5 (gpt-5-2025-08-07) not yet implemented, falling back to Claude Sonnet 4")
                response = self.client.messages.create(
                    model='claude-sonnet-4-20250514',
                    max_tokens=4000,
                    temperature=0.3,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                response_text = response.content[0].text

            else:
                # Default fallback to Claude Sonnet 4
                response = self.client.messages.create(
                    model='claude-sonnet-4-20250514',
                    max_tokens=4000,
                    temperature=0.3,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                response_text = response.content[0].text
            
            # Parse the response and structure it according to schema
            generated_content = self._parse_claude_response(response_text)
            
            return {
                "project_title": bill_title,
                "sections": generated_content,
                "metadata": {
                    "model_used": model,
                    "input_tokens": response.usage.input_tokens,
                    "output_tokens": response.usage.output_tokens
                }
            }
            
        except Exception as e:
            logger.error(f"Claude API error: {str(e)}")
            raise Exception(f"Помилка генерації через Claude API: {str(e)}")
    
    def regenerate_paragraph(self, bill_text: str, bill_title: str, section_type: str, 
                           current_content: str, user_prompt: str, model: str) -> str:
        """Regenerate a specific paragraph/section"""
        
        prompt = self._build_regeneration_prompt(
            bill_text, bill_title, section_type, current_content, user_prompt
        )
        
        try:
            if model in ['claude-sonnet-4', 'claude-opus-4']:
                # Handle Claude models
                if model == 'claude-sonnet-4':
                    model_name = 'claude-sonnet-4-20250514'
                else:  # claude-opus-4
                    model_name = 'claude-opus-4-1-20250805'

                response = self.client.messages.create(
                    model=model_name,
                    max_tokens=1500,
                    temperature=0.3,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                return response.content[0].text.strip()

            elif model == 'grok-4':
                # For now, fallback to Claude until Grok API is implemented
                logger.warning("Grok-4 not yet implemented for regeneration, falling back to Claude Sonnet 4")
                response = self.client.messages.create(
                    model='claude-sonnet-4-20250514',
                    max_tokens=1500,
                    temperature=0.3,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                return response.content[0].text.strip()

            elif model == 'gpt-5':
                # For now, fallback to Claude until OpenAI GPT-5 API is implemented
                logger.warning("GPT-5 (gpt-5-2025-08-07) not yet implemented for regeneration, falling back to Claude Sonnet 4")
                response = self.client.messages.create(
                    model='claude-sonnet-4-20250514',
                    max_tokens=1500,
                    temperature=0.3,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                return response.content[0].text.strip()

            else:
                # Default fallback to Claude Sonnet 4
                response = self.client.messages.create(
                    model='claude-sonnet-4-20250514',
                    max_tokens=1500,
                    temperature=0.3,
                    messages=[{
                        "role": "user",
                        "content": prompt
                    }]
                )
                return response.content[0].text.strip()
            
        except Exception as e:
            logger.error(f"Claude API error during regeneration: {str(e)}")
            raise Exception(f"Помилка генерації через Claude API: {str(e)}")
    
    def _build_generation_prompt(self, bill_text: str, bill_title: str) -> str:
        """Build prompt for generating complete explanatory note"""

        # Format the JSON schema for inclusion in prompt
        schema_description = """
Структура JSON-відповіді повинна відповідати наступному формату:
- project_title: назва проєкту акта
- sections: об'єкт з розділами пояснювальної записки
  - purpose: мета прийняття акта (1-2 речення, очікуваний результат)
  - justification: обґрунтування необхідності (підстава розроблення, суть проблеми)
  - main_provisions: основні положення та механізм реалізації
  - legal_aspects: правові аспекти (нормативна база, суміжні акти)
  - financial_economic: фінансово-економічне обґрунтування
  - stakeholders_position: позиція заінтересованих сторін (за потреби)
  - compliance_assessment: оцінка відповідності (за потреби)
  - expected_results: прогноз результатів (за потреби)
"""

        # Get example structure
        example_structure = """
ПРИКЛАД СТРУКТУРИ та СТИЛЮ:

Розділ 1. Мета - коротко, одним реченням очікуваний результат
Розділ 2. Обґрунтування - детальне обґрунтування необхідності, посилання на міжнародні зобов'язання
Розділ 3. Основні положення - конкретні зміни до законодавства
Розділ 4. Правові аспекти - перелік актів законодавства
Розділ 5. Фінансово-економічне обґрунтування - вплив на бюджет
Розділи 6-8 - за потреби

СТИЛЬ ПИСЬМА:
- Професійна юридична мова
- Конкретні посилання на законодавство
- Структурована подача інформації
- Відповідність українським стандартам
"""

        return f"""
Ви - експерт з юридичного письма, що спеціалізується на створенні пояснювальних записок до українських законопроєктів відповідно до офіційних стандартів та вимог.

ЗАВДАННЯ:
Створіть пояснювальну записку до наступного законопроєкту:

НАЗВА: {bill_title}

ТЕКСТ ЗАКОНОПРОЄКТУ:
{bill_text}

{schema_description}

{example_structure}

ВИМОГИ:
1. Дотримуйтесь офіційного формату пояснювальних записок України
2. Включіть обов'язкові розділи 1-5, додаткові 6-8 за потреби
3. Використовуйте професійну юридичну мову
4. Посилайтесь на конкретні акти законодавства
5. Обґрунтовуйте необхідність прийняття закону
6. Враховуйте українське законодавство та міжнародні стандарти

Поверніть відповідь у структурованому форматі з розділами:

**1. Мета**
[конкретна мета одним реченням]

**2. Обґрунтування необхідності прийняття акта**
[детальне обґрунтування з посиланнями]

**3. Основні положення проєкту акта**
[конкретні зміни та механізми]

**4. Правові аспекти**
[перелік релевантних актів законодавства]

**5. Фінансово-економічне обґрунтування**
[вплив на бюджет та економіку]

**6. Позиція заінтересованих сторін** (за потреби)
[результати консультацій]

**7. Оцінка відповідності** (за потреби)
[відповідність міжнародним стандартам]

**8. Прогноз результатів** (за потреби)
[очікувані наслідки та показники]
"""
    
    def _build_regeneration_prompt(self, bill_text: str, bill_title: str, 
                                 section_type: str, current_content: str, user_prompt: str) -> str:
        """Build prompt for regenerating specific section"""
        
        section_names = {
            'purpose': 'Мета',
            'justification': 'Обґрунтування необхідності прийняття акта',
            'main_provisions': 'Основні положення проєкту акта',
            'legal_aspects': 'Правові аспекти',
            'financial_economic': 'Фінансово-економічне обґрунтування',
            'stakeholders_position': 'Позиція заінтересованих сторін',
            'compliance_assessment': 'Оцінка відповідності',
            'expected_results': 'Прогноз результатів'
        }
        
        section_name = section_names.get(section_type, section_type)
        
        prompt = f"""
Ви - експерт з юридичного письма. Перепишіть розділ пояснювальної записки з урахуванням побажань користувача.

КОНТЕКСТ:
Законопроєкт: {bill_title}
Розділ: {section_name}

ПОТОЧНИЙ ТЕКСТ РОЗДІЛУ:
{current_content}

ПОБАЖАННЯ КОРИСТУВАЧА:
{user_prompt if user_prompt else "Покращіть текст, зберігаючи структуру та зміст"}

ВИМОГИ:
- Збережіть професійну юридичну мову
- Враховуйте специфіку українського законодавства
- Текст має бути логічним та обґрунтованим
- Дотримуйтесь стилю пояснювальних записок

Поверніть тільки оновлений текст розділу без заголовків та додаткових коментарів.
"""
        return prompt
    
    def _parse_claude_response(self, response_text: str) -> Dict[str, str]:
        """Parse Claude's response into structured sections"""
        sections = {}
        current_section = None
        current_content = []
        
        lines = response_text.split('\n')
        
        section_mappings = {
            '**1. мета**': 'purpose',
            '**2. обґрунтування необхідності прийняття акта**': 'justification',
            '**3. основні положення проєкту акта**': 'main_provisions',
            '**4. правові аспекти**': 'legal_aspects',
            '**5. фінансово-економічне обґрунтування**': 'financial_economic',
            '**6. позиція заінтересованих сторін**': 'stakeholders_position',
            '**7. оцінка відповідності**': 'compliance_assessment',
            '**8. прогноз результатів**': 'expected_results'
        }
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check if this is a section header - exact match with section titles
            line_lower = line.lower()
            if line.startswith('**'):
                # Save previous section
                if current_section and current_content:
                    sections[current_section] = '\n'.join(current_content).strip()

                # Identify new section using exact header matching
                found_section = None
                for header_pattern, section_key in section_mappings.items():
                    if line_lower == header_pattern.lower():
                        found_section = section_key
                        break

                if found_section:
                    current_section = found_section
                    current_content = []
                else:
                    # If it's a header but not recognized, continue with current section
                    if current_section:
                        current_content.append(line)
            else:
                if current_section:
                    current_content.append(line)
        
        # Don't forget the last section
        if current_section and current_content:
            sections[current_section] = '\n'.join(current_content).strip()
        
        return sections

class DocumentGeneratorService:
    """Service for generating downloadable documents"""
    
    def generate_docx(self, explanatory_note) -> Tuple[bytes, str]:
        """Generate DOCX document from explanatory note"""
        
        document = docx.Document()
        
        # Set document title
        title = document.add_heading('ПОЯСНЮВАЛЬНА ЗАПИСКА', 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Add subtitle
        subtitle = document.add_paragraph()
        subtitle.add_run(f'до проєкту {explanatory_note.bill.title}').bold = True
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Add sections
        sections_order = [
            ('purpose', '1. Мета'),
            ('justification', '2. Обґрунтування необхідності прийняття акта'),
            ('main_provisions', '3. Основні положення проєкту акта'),
            ('legal_aspects', '4. Правові аспекти'),
            ('financial_economic', '5. Фінансово-економічне обґрунтування'),
            ('stakeholders_position', '6. Позиція заінтересованих сторін'),
            ('compliance_assessment', '7. Оцінка відповідності'),
            ('expected_results', '8. Прогноз результатів'),
        ]
        
        for section_key, section_title in sections_order:
            paragraph = explanatory_note.paragraphs.filter(section_type=section_key).first()
            if paragraph and paragraph.current_content:
                # Add section heading
                heading = document.add_heading(section_title, level=1)
                # Add section content
                document.add_paragraph(paragraph.current_content)
                document.add_paragraph()  # Add space
        
        # Save to BytesIO
        doc_io = BytesIO()
        document.save(doc_io)
        doc_io.seek(0)
        
        filename = f"poyasnyuvalna_zapyska_{explanatory_note.bill.title[:30]}.docx"
        filename = "".join(c for c in filename if c.isalnum() or c in (' ', '-', '_', '.')).rstrip()
        
        return doc_io.getvalue(), filename
    
    
    def generate_txt(self, explanatory_note) -> Tuple[bytes, str]:
        """Generate plain text document from explanatory note"""
        
        content_lines = []
        content_lines.append("ПОЯСНЮВАЛЬНА ЗАПИСКА")
        content_lines.append("=" * 50)
        content_lines.append("")
        content_lines.append(f"до проєкту {explanatory_note.bill.title}")
        content_lines.append("")
        
        sections_order = [
            ('purpose', '1. Мета'),
            ('justification', '2. Обґрунтування необхідності прийняття акта'),
            ('main_provisions', '3. Основні положення проєкту акта'),
            ('legal_aspects', '4. Правові аспекти'),
            ('financial_economic', '5. Фінансово-економічне обґрунтування'),
            ('stakeholders_position', '6. Позиція заінтересованих сторін'),
            ('compliance_assessment', '7. Оцінка відповідності'),
            ('expected_results', '8. Прогноз результатів'),
        ]
        
        for section_key, section_title in sections_order:
            paragraph = explanatory_note.paragraphs.filter(section_type=section_key).first()
            if paragraph and paragraph.current_content:
                content_lines.append(section_title)
                content_lines.append("-" * len(section_title))
                content_lines.append("")
                content_lines.append(paragraph.current_content)
                content_lines.append("")
        
        content = "\n".join(content_lines)
        
        filename = f"poyasnyuvalna_zapyska_{explanatory_note.bill.title[:30]}.txt"
        filename = "".join(c for c in filename if c.isalnum() or c in (' ', '-', '_', '.')).rstrip()
        
        return content.encode('utf-8'), filename