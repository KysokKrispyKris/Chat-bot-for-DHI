from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class BotAnswer(models.Model):
    answer_key = models.CharField(
        max_length=50,
        primary_key=True,
        verbose_name="Ключ ответа (ID)"
    )
    answer_text = models.TextField(
        verbose_name="Текст ответа бота"
    )
    description = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name="Служебная заметка"
    )

    class Meta:
        verbose_name = "Ответ бота"
        verbose_name_plural = "1. Ответы бота"
        ordering = ['answer_key']

    def __str__(self):
        return f"{self.answer_key} ({self.description or 'без описания'})"


class AnswerAttachment(models.Model):
    class AttachmentType(models.TextChoices):
        PHOTO = "photo", "Изображение"
        DOCUMENT = "document", "Документ"
        LINK = "link", "Ссылка"

    answer = models.ForeignKey(
        BotAnswer,
        on_delete=models.CASCADE,
        related_name="attachments",
        verbose_name="Ответ бота"
    )
    attachment_type = models.CharField(
        max_length=30,
        choices=AttachmentType.choices,
        verbose_name="Тип вложения"
    )
    attachment_id = models.TextField(
        verbose_name="ID файла или URL"
    )
    caption = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Описание"
    )

    def __str__(self):
        return f"{self.answer.answer_key} — {self.get_attachment_type_display()}"

    class Meta:
        verbose_name = "Вложение к ответу"
        verbose_name_plural = "2. Вложения к ответам"


class BotNode(models.Model):
    node_id = models.CharField(
        max_length=50,
        primary_key=True,
        verbose_name="ID узла"
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='children',
        verbose_name="Родительский узел"
    )
    button_text = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Текст на кнопке"
    )
    answer = models.ForeignKey(
        BotAnswer,
        on_delete=models.RESTRICT,
        related_name='nodes',
        verbose_name="Ответ при нажатии"
    )
    sort_order = models.IntegerField(
        default=0,
        verbose_name="Порядок сортировки"
    )

    class Meta:
        verbose_name = "Кнопка / Узел меню"
        verbose_name_plural = "3. Дерево меню (кнопки)"
        ordering = ['parent__node_id', 'sort_order']

    def __str__(self):
        btn = self.button_text if self.button_text else "СТАРТ"
        return f"[{self.node_id}] {btn}"


class BotUser(models.Model):
    vk_id = models.BigIntegerField(
        unique=True,
        verbose_name="ID пользователя ВКонтакте"
    )
    first_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Имя"
    )
    last_name = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Фамилия"
    )
    current_node = models.ForeignKey(
        BotNode,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
        verbose_name="Текущий раздел"
    )
    current_state = models.CharField(
        max_length=50,
        default="menu",
        verbose_name="Состояние пользователя"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата регистрации"
    )
    is_editor = models.BooleanField(
        default=False,
        verbose_name="Права редактора"
    )
    is_specialist = models.BooleanField(
        default=False,
        verbose_name="Специалист (получает вопросы)"
    )
    
    def __str__(self):
        full_name = f"{self.first_name} {self.last_name}".strip()
        return f"{full_name} ({self.vk_id})" if full_name else str(self.vk_id)

    class Meta:
        verbose_name = "Пользователь бота"
        verbose_name_plural = "4. Пользователи бота"


class UserQuestion(models.Model):
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('in_progress', 'В работе'),
        ('answered', 'Отвечен'),
    ]

    user = models.ForeignKey(
        BotUser,
        on_delete=models.CASCADE,
        related_name="questions",
        verbose_name="Пользователь"
    )
    question_text = models.TextField(
        verbose_name="Текст вопроса"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='new',
        verbose_name="Статус"
    )
    admin_reply = models.TextField(
        blank=True,
        null=True,
        verbose_name="Ответ специалиста ДШИ"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания"
    )
    answered_at = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name="Дата ответа"
    )

    class Meta:
        verbose_name = "Вопрос специалисту"
        verbose_name_plural = "5. Вопросы пользователей"
        ordering = ['-created_at']

    def __str__(self):
        return f"Вопрос #{self.id} от {self.user}"


class SchoolHoliday(models.Model):
    holiday_month = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(12)],
        verbose_name="Месяц (1–12)"
    )
    holiday_day = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(31)],
        verbose_name="День (1–31)"
    )
    title = models.CharField(
        max_length=255,
        verbose_name="Название праздника"
    )
    greeting_text = models.TextField(
        blank=True,
        null=True,
        verbose_name="Текст поздравления для рассылки"
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Рассылка активна"
    )

    class Meta:
        verbose_name = "Праздник ДШИ"
        verbose_name_plural = "6. Календарь праздников"
        ordering = ['holiday_month', 'holiday_day']

    def __str__(self):
        return f"{self.holiday_day:02d}.{self.holiday_month:02d} — {self.title}"
