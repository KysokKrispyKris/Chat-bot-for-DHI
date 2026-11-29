from django.contrib import admin
from django.utils import timezone
from .models import (
    BotAnswer,
    AnswerAttachment,
    BotNode,
    BotUser,
    UserQuestion,
    SchoolHoliday,
)


class AnswerAttachmentInline(admin.TabularInline):
    """Позволяет добавлять фото, документы и ссылки прямо внутри карточки ответа"""
    model = AnswerAttachment
    extra = 1  # Количество пустых строк для новых вложений


@admin.register(BotAnswer)
class BotAnswerAdmin(admin.ModelAdmin):
    list_display = ('answer_key', 'description', 'short_text', 'attachments_count')
    search_fields = ('answer_key', 'description', 'answer_text')
    inlines = [AnswerAttachmentInline]

    def short_text(self, obj):
        return obj.answer_text[:80] + '...' if len(obj.answer_text) > 80 else obj.answer_text
    short_text.short_description = "Текст ответа"

    def attachments_count(self, obj):
        return obj.attachments.count()
    attachments_count.short_description = "Вложений"


@admin.register(AnswerAttachment)
class AnswerAttachmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'answer', 'attachment_type', 'caption', 'attachment_id')
    list_filter = ('attachment_type', 'answer')
    search_fields = ('caption', 'attachment_id', 'answer__answer_key')


@admin.register(BotNode)
class BotNodeAdmin(admin.ModelAdmin):
    list_display = ('node_id', 'button_text', 'parent', 'answer', 'sort_order')
    list_filter = ('parent',)
    list_editable = ('sort_order',)
    search_fields = ('node_id', 'button_text')


@admin.register(BotUser)
class BotUserAdmin(admin.ModelAdmin):
    list_display = ('vk_id', 'full_name', 'current_node', 'current_state', 'is_editor', 'is_specialist', 'created_at')
    list_filter = ('is_editor', 'is_specialist', 'current_state', 'created_at')
    list_editable = ('is_editor', 'is_specialist')
    search_fields = ('vk_id', 'first_name', 'last_name')
    readonly_fields = ('created_at',)

    def full_name(self, obj):
        name = f"{obj.first_name} {obj.last_name}".strip()
        return name if name else "—"
    full_name.short_description = "Имя и фамилия"


@admin.register(UserQuestion)
class UserQuestionAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'short_question', 'status', 'created_at', 'answered_at')
    list_filter = ('status', 'created_at')
    search_fields = ('user__vk_id', 'user__first_name', 'user__last_name', 'question_text')
    readonly_fields = ('user', 'question_text', 'created_at')

    def short_question(self, obj):
        return obj.question_text[:60] + '...' if len(obj.question_text) > 60 else obj.question_text
    short_question.short_description = "Вопрос"

    def save_model(self, request, obj, form, change):
        # Автоматически ставим статус "Отвечен" и фиксируем время, если сотрудник вписал ответ
        if obj.admin_reply and obj.status == 'new':
            obj.status = 'answered'
            obj.answered_at = timezone.now()
        super().save_model(request, obj, form, change)


@admin.register(SchoolHoliday)
class SchoolHolidayAdmin(admin.ModelAdmin):
    list_display = ('formatted_date', 'title', 'is_active')
    list_filter = ('is_active', 'holiday_month')
    list_editable = ('is_active',)
    search_fields = ('title', 'greeting_text')

    def formatted_date(self, obj):
        return f"{obj.holiday_day:02d}.{obj.holiday_month:02d}"
    formatted_date.short_description = "Дата"
