from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from main.models import (
    BotAnswer,
    AnswerAttachment,
    BotNode,
    BotUser,
    SchoolHoliday,
)


class Command(BaseCommand):
    help = "Загружает админов, редакторов ВК, вложения, меню, ответы и праздники ДШИ"

    def handle(self, *args, **kwargs):
        admins_data = [
            {
                'username': 'Kris',
                'email': 'simkaks111@gmail.com',
                'password': 'pbkdf2_sha256$1500000$8tVxrtDufQzaUlw9nEzZV9$s0XJs10M5zjFYQ6E0dKjFxY8xSKfK80rHB+f5RXyobA=',
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'username': 'Vania228',
                'email': '',
                'password': 'pbkdf2_sha256$1500000$SzInM6opYmzeSfS7Zcnt5p$XD0QOzHySbUisFvw1rtGJEMpsJ5zep1z3U5oqsAivP4=',
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'username': 'Anastasia',
                'email': '',
                'password': 'pbkdf2_sha256$1500000$xAeMPipZtyqez9yEOlLyB5$7y/SuVmffL+GgoZjBZZA4d8kkdUR06/OufsXTQBGR3M=',
                'is_staff': True,
                'is_superuser': False,
            },
            {
                'username': 'Ja_kub',
                'email': '',
                'password': 'pbkdf2_sha256$1500000$hNPZkFo2ciTnj1v4ffXsYB$A7Z3HYH22aimWOhzDfVbEBq9aKrCkYMqCgutc2NuQlU=',
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'username': 'Victoria',
                'email': '',
                'password': 'pbkdf2_sha256$1500000$b4CAYqBhKe6YF5y2WH6P06$c3iKjIsGssPcrsjCyMlOTqq2Z4uWCZFcSVbL67JhDQs=',
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'username': 'Angelina',
                'email': '',
                'password': 'pbkdf2_sha256$1500000$gszKAOe4EZcQDSM9YpCY8e$146uFAN/lhnBoOuZM3++fKcHP/hXB/1yteZ8Bc34h0o=',
                'is_staff': True,
                'is_superuser': True,
            },
        ]

        for adm in admins_data:
            User.objects.update_or_create(
                username=adm['username'],
                defaults={
                    'email': adm['email'],
                    'password': adm['password'],
                    'is_staff': adm['is_staff'],
                    'is_superuser': adm['is_superuser'],
                    'is_active': True,
                }
            )

        answers_data = [
            ('ANS_START', 'Здравствуйте! Мы — команда чат-бота Детской школы искусств. Очень надеемся, что наш бот поможет разъяснить все ваши вопросы касаемо обучения. Если не получится найти то, что вас интересует — вы можете написать нам и получить ответ от компетентного специалиста из ДШИ. Укажите интересующее вас направление:', 'Приветствие и главное меню'),
            ('ANS_CHOOSE_M', 'Вы выбрали музыкальное направление. Выберите интересующий раздел:', 'Раздел музыкального направления'),
            ('ANS_CHOOSE_A', 'Вы выбрали художественное направление. Выберите интересующий раздел:', 'Раздел художественного направления'),
            ('ANS_CHOOSE_ABOUT', 'Выберите раздел с информацией о школе:', 'Раздел О ДШИ'),
            ('ANS_HOW_TO_APPLY', 'Что именно вас интересует по поступлению?', 'Подменю Как поступить'),
            ('ANS_PHONE', 'По всем вопросам обращайтесь в учебную часть по телефону: 300-323 (доб. 2).', 'Единый контакт учебной части'),
            ('ANS_DOCS', 'Пакет документов единый на оба отделения:\n• Заявление\n• Свидетельство о рождении\n• Свидетельство о регистрации\n• Паспорт любого из родителей\n• Фото 3×4 (1 шт.)\n• Согласие на обработку персональных данных', 'Единый список документов'),
            ('ANS_DATES', 'Приемная кампания проходит ежегодно с 15 апреля по 15 мая.', 'Сроки подачи документов'),
            ('ANS_PROGRAMS', 'Обучение в ДШИ осуществляется по двум программам:\n\n1. Предпрофессиональные программы (приемный возраст с 6,5 до 9 лет):\n• Срок обучения: 8 лет или 5 лет.\n• Особенности: наличие переводных экзаменов, нацеленность на поступление в ВУЗы и СУЗы.\n\n2. Общеразвивающие программы (приемный возраст с 7 до 10 лет):\n• Срок обучения: 4 года.\n• Основная задача: эстетическое воспитание.', 'Отличия программ и возраст приема'),
            ('ANS_M_EXAM', 'Вступительные испытания для музыкантов:\n• Прочитать стихотворение\n• Спеть песню (1 куплет, 1 припев)\n• Прохлопать ритмический рисунок\n• Определить на слух количество звуков\n• Повторить (спеть) короткую мелодию', 'Экзамен на музыкальное отделение'),
            ('ANS_A_EXAM', 'Вступительные испытания для художников:\n• Нарисовать с натуры натюрморт из 2-х предметов. Рисунок должен быть конструктивный.', 'Экзамен на художественное отделение'),
            ('ANS_A_MATERIALS', 'Необходимые материалы для вступительных испытаний на художественное отделение:\n• Белая бумага формата А3\n• Простой графитный карандаш\n• Ластик\n• Точилка', 'Материалы для экзамена художников'),
            ('ANS_AB_INFO', 'Приемная кампания в ДШИ проходит ежегодно с 15 апреля по 15 мая.\n\nСледите за новостями и жизнью школы в наших официальных сообществах:\n• Группа ВКонтакте: [вставить ссылку]\n• Канал в МАХ: [вставить ссылку]', 'Общая информация и соцсети'),
            ('ANS_AB_DEPARTMENTS', 'Отделения, на которых можно обучаться в ДШИ:\n• Фортепианное отделение\n• Хоровое пение\n• Сольное пение (академическое, народное)\n• Музыкальный фольклор\n• Народное отделение (баян, аккордеон, гитара, домра, балалайка)\n• Струнные инструменты (скрипка)\n• Духовые инструменты (флейта)\n• Живопись', 'Список всех отделений школы'),
            ('ANS_AB_HOLIDAYS', 'Праздники и памятные даты ДШИ:\n• 1 октября — Международный день музыки\n• 5 октября — День учителя\n• 17 октября — Международный день пения\n• 8 ноября — Международный день пианиста\n• 8 декабря — Всемирный день хорового пения, Международный день художника\n• 13 декабря — Международный день скрипки\n• 21 февраля — Международный день вокала\n• 15 марта — Всероссийский день баяна, аккордеона\n• 29 марта — Всемирный день фортепиано\n• 1 июня — День защиты детей\n• 23 июня — День балалайки\n• 17 июля — Всероссийский день фольклора', 'Календарь праздников'),
        ]

        for key, text, desc in answers_data:
            BotAnswer.objects.update_or_create(
                answer_key=key,
                defaults={'answer_text': text, 'description': desc}
            )

        attachments_data = [
            ('ANS_AB_INFO', 'link', 'https://gosuslugi.ru', 'Официальный сайт школы'),
            ('ANS_DOCS', 'document', 'documents/blank_zayavleniya.docx', 'Шаблон заявления.docx'),
            ('ANS_CHOOSE_M', 'photo', 'photo602480103_457241417_003ea8d9b162404f5d', 'Фото музыкального направления'),
            ('ANS_CHOOSE_A', 'photo', 'photo602480103_457241418_f2fa50107266c8e84a', 'Фото художественного направления'),
        ]

        for ans_key, att_type, att_id, caption in attachments_data:
            AnswerAttachment.objects.update_or_create(
                answer_id=ans_key,
                attachment_id=att_id,
                defaults={
                    'attachment_type': att_type,
                    'caption': caption,
                }
            )

        nodes_data = [
            ('START', None, None, 'ANS_START', 0),
            ('BRANCH_M', 'START', 'Музыкальное направление', 'ANS_CHOOSE_M', 1),
            ('BRANCH_A', 'START', 'Художественное направление', 'ANS_CHOOSE_A', 2),
            ('BRANCH_ABOUT', 'START', 'О ДШИ', 'ANS_CHOOSE_ABOUT', 3),

            ('M_HOW', 'BRANCH_M', 'Как поступить?', 'ANS_HOW_TO_APPLY', 1),
            ('M_CONT', 'BRANCH_M', 'Как связаться?', 'ANS_PHONE', 2),
            ('M_EXAM', 'M_HOW', 'Порядок поступления', 'ANS_M_EXAM', 1),
            ('M_DOCS', 'M_HOW', 'Документы', 'ANS_DOCS', 2),
            ('M_DATES', 'M_HOW', 'Сроки', 'ANS_DATES', 3),
            ('M_OTHER', 'M_HOW', 'Другое (Программы)', 'ANS_PROGRAMS', 4),

            ('A_HOW', 'BRANCH_A', 'Как поступить?', 'ANS_HOW_TO_APPLY', 1),
            ('A_CONT', 'BRANCH_A', 'Как связаться?', 'ANS_PHONE', 2),
            ('A_EXAM', 'A_HOW', 'Порядок поступления', 'ANS_A_EXAM', 1),
            ('A_DOCS', 'A_HOW', 'Документы', 'ANS_DOCS', 2),
            ('A_DATES', 'A_HOW', 'Сроки', 'ANS_DATES', 3),
            ('A_MAT', 'A_HOW', 'Материалы для подготовки', 'ANS_A_MATERIALS', 4),
            ('A_OTHER', 'A_HOW', 'Другое (Программы)', 'ANS_PROGRAMS', 5),

            ('AB_INFO', 'BRANCH_ABOUT', 'Общая информация и соцсети', 'ANS_AB_INFO', 1),
            ('AB_DEP', 'BRANCH_ABOUT', 'Отделения школы', 'ANS_AB_DEPARTMENTS', 2),
            ('AB_HOL', 'BRANCH_ABOUT', 'Праздники ДШИ', 'ANS_AB_HOLIDAYS', 3),
        ]

        for node_id, parent_id, btn_text, ans_key, order in nodes_data:
            BotNode.objects.update_or_create(
                node_id=node_id,
                defaults={
                    'parent_id': parent_id,
                    'button_text': btn_text,
                    'answer_id': ans_key,
                    'sort_order': order
                }
            )

        editors_data = [
            (602480103, 'Ксения', 'Симонова', True),
            (2551044386, '', '', True),
        ]

        for vk_id, first_name, last_name, is_editor in editors_data:
            BotUser.objects.update_or_create(
                vk_id=vk_id,
                defaults={
                    'first_name': first_name,
                    'last_name': last_name,
                    'is_editor': is_editor,
                }
            )

        holidays_data = [
            (10, 1, 'Международный день музыки', 'Поздравляем с Международным днем музыки! Пусть в жизни всегда звучат гармоничные мелодии.'),
            (10, 5, 'День учителя', 'С Днем учителя! Благодарим преподавателей за вдохновение, терпение и любовь к искусству.'),
            (10, 17, 'Международный день пения', 'Поздравляем с Международным днем пения!'),
            (11, 8, 'Международный день пианиста', 'С Международным днем пианиста! Желаем вдохновения и красивых выступлений.'),
            (12, 8, 'Всемирный день хорового пения и Международный день художника', 'Поздравляем с Всемирным днем хорового пения и Международным день художника!'),
            (12, 13, 'Международный день скрипки', 'С Международным днем скрипки!'),
            (2, 21, 'Международный день вокала', 'Поздравляем с Международным днем вокала!'),
            (3, 15, 'Всероссийский день баяна, аккордеона', 'С Всероссийским днем баяна и аккордеона!'),
            (3, 29, 'Всемирный день фортепиано', 'С Всемирным днем фортепиано!'),
            (6, 1, 'День защиты детей', 'С Днем защиты детей! Желаем яркого творчества, радости и новых открытий в мире искусства.'),
            (6, 23, 'День балалайки', 'Поздравляем с Днем балалайки!'),
            (7, 17, 'Всероссийский день фольклора', 'С Всероссийским днем фольклора!'),
        ]

        for month, day, title, greeting in holidays_data:
            SchoolHoliday.objects.update_or_create(
                holiday_month=month,
                holiday_day=day,
                title=title,
                defaults={'greeting_text': greeting, 'is_active': True}
            )

        self.stdout.write(self.style.SUCCESS('База данных успешно создана: админы, редакторы, вложения, меню и праздники загружены!'))