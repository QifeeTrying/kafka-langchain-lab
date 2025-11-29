import logging
import os
import json
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

# Pydantic модель для структурованого виводу
class MessageAnalysis(BaseModel):
    category: str = Field(description="Категорія: billing, technical, delivery, complaint, question, compliment")
    priority: str = Field(description="Пріоритет: low, normal, high, critical")
    sentiment: str = Field(description="Емоційний тон: positive, neutral, negative")
    auto_response: str = Field(description="Автоматична відповідь клієнту (до 100 слів)")

class LangChainProcessor:
    def __init__(self):
        # Визначаємо провайдера AI
        self.ai_provider = os.getenv('AI_PROVIDER', 'openai').lower()
        
        # Ініціалізуємо схеми відповідей та промпт (спільні для всіх провайдерів)
        self._setup_prompt()
        
        # Ініціалізуємо основний провайдер
        if self.ai_provider == 'claude':
            self._init_claude()
        elif self.ai_provider == 'auto':
            self._init_auto()
        else:  # openai за замовчуванням
            self._init_openai()
        
        logger.info(f"🤖 AI Provider: {self.ai_provider} (model: {getattr(self.llm, 'model_name', 'claude-3-sonnet')})")
    
    def _setup_prompt(self):
        """Налаштування промпту та парсера"""
        # JSON output parser з Pydantic моделлю
        self.output_parser = JsonOutputParser(pydantic_object=MessageAnalysis)
        
        # Створюємо промпт
        self.prompt = ChatPromptTemplate.from_template(
            template="""
Ти - асистент служби підтримки клієнтів. Проаналізуй повідомлення клієнта.

Повідомлення клієнта: {message}

Визнач:
1. **category** - Тип проблеми:
   - billing: питання про рахунки, платежі, повернення коштів
   - technical: технічні проблеми, помилки, збої
   - delivery: проблеми з доставкою, відстеженням
   - complaint: скарги на сервіс або продукт
   - question: загальні запитання про продукт/сервіс
   - compliment: позитивні відгуки, подяки

2. **priority** - Терміновість:
   - critical: серйозні проблеми з безпекою, платежами
   - high: технічні проблеми, скарги
   - normal: стандартні запити
   - low: загальні запитання, компліменти

3. **sentiment** - Емоційний тон:
   - positive: задоволений клієнт
   - neutral: нейтральне повідомлення
   - negative: незадоволений клієнт

4. **auto_response** - Згенеруй професійну відповідь українською мовою (до 100 слів):
   - Привітайся з клієнтом
   - Подякуй за звернення
   - Коротко відповідь на проблему або запитання
   - Запропонуй подальші дії якщо потрібно

{format_instructions}
"""
        )
    
    def _init_openai(self):
        """Ініціалізація OpenAI GPT"""
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise ValueError("OPENAI_API_KEY не встановлено!")
        
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3,
            openai_api_key=api_key
        )
        self.fallback_llm = None
        
        # Спроба налаштувати Claude як fallback
        anthropic_key = os.getenv('ANTHROPIC_API_KEY')
        if anthropic_key:
            try:
                self.fallback_llm = ChatAnthropic(
                    model="claude-3-5-sonnet-20241022",
                    temperature=0.3,
                    anthropic_api_key=anthropic_key
                )
                logger.info("✅ Claude fallback налаштовано")
            except Exception as e:
                logger.warning(f"⚠️ Не вдалось налаштувати Claude fallback: {e}")
    
    def _init_claude(self):
        """Ініціалізація Anthropic Claude"""
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY не встановлено!")
        
        self.llm = ChatAnthropic(
            model="claude-3-5-sonnet-20241022",
            temperature=0.3,
            anthropic_api_key=api_key
        )
        self.fallback_llm = None
        
        # Спроба налаштувати OpenAI як fallback
        openai_key = os.getenv('OPENAI_API_KEY')
        if openai_key:
            try:
                self.fallback_llm = ChatOpenAI(
                    model="gpt-4o-mini",
                    temperature=0.3,
                    openai_api_key=openai_key
                )
                logger.info("✅ OpenAI fallback налаштовано")
            except Exception as e:
                logger.warning(f"⚠️ Не вдалось налаштувати OpenAI fallback: {e}")
    
    def _init_auto(self):
        """Автоматичний вибір: спочатку OpenAI, потім Claude"""
        openai_key = os.getenv('OPENAI_API_KEY')
        anthropic_key = os.getenv('ANTHROPIC_API_KEY')
        
        if openai_key:
            self._init_openai()
            logger.info("🔄 Auto mode: OpenAI primary")
        elif anthropic_key:
            self._init_claude()
            logger.info("🔄 Auto mode: Claude primary")
        else:
            raise ValueError("Потрібен хоча б один API ключ: OPENAI_API_KEY або ANTHROPIC_API_KEY")
    
    async def process_message(self, message: str) -> dict:
        """
        Обробка повідомлення через LangChain + AI (з fallback підтримкою)
        """
        # Створюємо chain з промптом та парсером
        format_instructions = self.output_parser.get_format_instructions()
        chain = self.prompt | self.llm | self.output_parser
        
        # Спроба 1: Основний провайдер
        try:
            logger.info("🤖 Обробка через основний провайдер...")
            parsed_output = await chain.ainvoke({
                "message": message,
                "format_instructions": format_instructions
            })
            
            provider_name = "OpenAI" if isinstance(self.llm, ChatOpenAI) else "Claude"
            logger.info(
                f"✅ [{provider_name}] Повідомлення оброблено: "
                f"category={parsed_output['category']}, "
                f"priority={parsed_output['priority']}"
            )
            
            return parsed_output
            
        except Exception as e:
            logger.error(f"❌ Помилка основного провайдера: {e}")
            
            # Спроба 2: Fallback провайдер (якщо налаштовано)
            if self.fallback_llm:
                try:
                    logger.warning("🔄 Перемикаємось на fallback провайдер...")
                    fallback_chain = self.prompt | self.fallback_llm | self.output_parser
                    parsed_output = await fallback_chain.ainvoke({
                        "message": message,
                        "format_instructions": format_instructions
                    })
                    
                    fallback_name = "Claude" if isinstance(self.fallback_llm, ChatAnthropic) else "OpenAI"
                    logger.info(
                        f"✅ [{fallback_name} FALLBACK] Повідомлення оброблено: "
                        f"category={parsed_output['category']}, "
                        f"priority={parsed_output['priority']}"
                    )
                    
                    return parsed_output
                    
                except Exception as fallback_error:
                    logger.error(f"❌ Fallback провайдер також не вдався: {fallback_error}")
            
            # Спроба 3: Повертаємо базову відповідь
            logger.warning("⚠️ Всі AI провайдери недоступні - використовуємо базову відповідь")
            return {
                "category": "question",
                "priority": "normal",
                "sentiment": "neutral",
                "auto_response": "Дякуємо за ваше звернення! Наш спеціаліст розгляне ваш запит найближчим часом."
            }

# Singleton
langchain_processor = LangChainProcessor()