import os
import re
import random
import django
from dotenv import load_dotenv
from loguru import logger
from vkbottle.modules import logger as vkbottle_logger

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "myproject.settings")
django.setup()

from editor_handlers import handle_editor_action
from django.db.models import Q
from main.models import (
    BotNode,
    BotAnswer,
    BotUser,
    UserQuestion,
)

from vkbottle.bot import Bot, Message
from vkbottle import Keyboard, KeyboardButtonColor, Text
from vkbottle_types.events import GroupEventType
from vkbottle import PhotoMessageUploader, DocMessagesUploader

load_dotenv()
TOKEN = os.getenv("VK_TOKEN", "ВСТАВЬТЕ_ВАШ_ТОКЕН_СЮДА")

ADMIN_ID = 551044386

bot = Bot(token=TOKEN)

doc_uploader = DocMessagesUploader(bot.api)
photo_uploader = PhotoMessageUploader(bot.api)

STOP_WORDS = {
    "как", "что", "где", "когда", "сколько", "можно", "ли", "на", "в", "по",
    "с", "для", "и", "а", "у", "к", "о", "из", "до", "от", "нужно", "надо", "есть",
    "какой", "какая", "какое", "какие", "каких", "нужен", "нужна", "нужны"
}


def _normalize_words(text: str) -> set[str]:
    words = re.findall(r"[а-яёa-z0-9]+", text.lower())
    stems = set()
    for w in words:
        if w in STOP_WORDS or len(w) < 3:
            continue
        stem = w[:5] if len(w) > 5 else w[:4] if len(w) > 4 else w
        stems.add(stem)
    return stems

async def get_start_node() -> BotNode | None:
    return await BotNode.objects.filter(node_id="START").select_related("answer").afirst()


async def get_or_create_user(vk_id: int) -> BotUser:
    user = await BotUser.objects.filter(vk_id=vk_id).select_related(
        "current_node",
        "current_node__parent",
        "current_node__parent__answer",
        "current_node__answer",
    ).afirst()
    if not user:
        try:
            users_info = await bot.api.users.get(vk_id)
            first_name = users_info[0].first_name
            last_name = users_info[0].last_name
        except Exception:
            first_name, last_name = "", ""
        start_node = await get_start_node()
        user = await BotUser.objects.acreate(
            vk_id=vk_id,
            first_name=first_name,
            last_name=last_name,
            current_node=start_node,
        )
    return user


async def build_menu_keyboard(current_node: BotNode | None) -> str:
    kb = Keyboard(one_time=False, inline=False)

    if current_node is None:
        current_node = await get_start_node()

    children_qs = BotNode.objects.filter(parent=current_node).order_by("sort_order", "node_id")
    children = [node async for node in children_qs]

    is_root = current_node is None or current_node.node_id == "START"

    for idx, child in enumerate(children):
        if idx > 0 and idx % 2 == 0:
            kb.row()
        color = KeyboardButtonColor.PRIMARY if is_root else KeyboardButtonColor.SECONDARY
        kb.add(Text(child.button_text or child.node_id), color=color)

    if not is_root:
        if children:
            kb.row()
        kb.add(Text("⬅️ Назад"), color=KeyboardButtonColor.NEGATIVE)

    if not is_root or children:
        kb.row()
    kb.add(Text("🆘 Позвать сотрудника"), color=KeyboardButtonColor.NEGATIVE)

    return kb.get_json()


async def format_attachments(attachments_qs, peer_id: int) -> tuple[str | None, str]:
    vk_attachments = []
    links_text = []

    async for att in attachments_qs:
        val = att.attachment_id.strip()

        if att.attachment_type == "link":
            title = att.caption or "Ссылка"
            links_text.append(f"🔗 {title}: {val}")
            continue

        if not val.startswith(("photo", "doc")):
            if not os.path.exists(val):
                print(f"❌ Файл не найден на диске: {val}")
                continue
            try:
                if att.attachment_type == "photo":
                    uploaded_id = await photo_uploader.upload(file_source=val, peer_id=peer_id)
                elif att.attachment_type == "document":
                    title = att.caption or os.path.basename(val)
                    uploaded_id = await doc_uploader.upload(file_source=val, peer_id=peer_id, title=title)
                else:
                    continue

                att.attachment_id = uploaded_id
                await att.asave(update_fields=["attachment_id"])
                val = uploaded_id
            except Exception as e:
                print(f"❌ Ошибка загрузки вложения {val}: {e}")
                continue

        vk_attachments.append(val)

    att_str = ",".join(vk_attachments) if vk_attachments else None
    extra_text = ("\n\n" + "\n".join(links_text)) if links_text else ""
    return att_str, extra_text


async def send_node(peer_id: int, user: BotUser, node: BotNode | None):
    if node is None:
        node = await get_start_node()
    else:
        node = await BotNode.objects.filter(node_id=node.node_id).select_related("answer", "parent").afirst()


    user.current_node = node
    user.current_state = "menu"
    await user.asave(update_fields=["current_node", "current_state"])

    kb = await build_menu_keyboard(node)

    if node is None:
        await bot.api.messages.send(
            peer_id=peer_id,
            message="Укажите интересующее вас направление:",
            keyboard=kb,
            random_id=random.randint(1, 2147483647),
        )
        return

    text = node.answer.answer_text
    att_str, links_text = await format_attachments(node.answer.attachments.all(), peer_id)
    text += links_text

    await bot.api.messages.send(
        peer_id=peer_id,
        message=text,
        attachment=att_str,
        keyboard=kb,
        random_id=random.randint(1, 2147483647),
    )


async def send_leaf_answer(peer_id: int, leaf_node: BotNode, menu_level: BotNode | None):
    text = leaf_node.answer.answer_text
    att_str, links_text = await format_attachments(leaf_node.answer.attachments.all(), peer_id)
    kb = await build_menu_keyboard(menu_level)

    await bot.api.messages.send(
        peer_id=peer_id,
        message=text + links_text,
        attachment=att_str,
        keyboard=kb,
        random_id=random.randint(1, 2147483647),
    )


async def search_knowledge_base(query_text: str) -> BotAnswer | None:
    query_stems = _normalize_words(query_text)
    if not query_stems:
        return None

    excluded_keys = ["ANS_START", "ANS_CHOOSE_ABOUT", "ANS_HOW_TO_APPLY"]
    answers = [
        ans async for ans in BotAnswer.objects.exclude(answer_key__in=excluded_keys)
    ]

    best_answer = None
    best_score = 0

    for ans in answers:
        desc_stems = _normalize_words(ans.description or "")
        text_stems = _normalize_words(ans.answer_text)

        matches = len(query_stems & desc_stems) * 2 + len(query_stems & text_stems)
        if matches > best_score:
            best_score = matches
            best_answer = ans

    return best_answer if best_score >= 1 else None




@bot.on.raw_event(GroupEventType("message_allow"))
async def handle_allow(event):
    user = await get_or_create_user(event.object.user_id)
    start_node = await get_start_node()
    await send_node(event.object.user_id, user, start_node)


@bot.on.message()
async def handle_all_messages(message: Message):
    print(f"📩 {message.from_id}: {message.text}")
    text = (message.text or "").strip()
    user = await get_or_create_user(message.from_id)

    if await handle_editor_action(message, user, doc_uploader):
        return

    if text.lower() in ["начать", "меню", "привет", "старт"]:
        start_node = await get_start_node()
        await send_node(message.peer_id, user, start_node)
        return

    if text == "🆘 Позвать сотрудника":
        user.current_state = "waiting_for_human"
        await user.asave(update_fields=["current_state"])
        kb = Keyboard(one_time=False).add(Text("⬅️ Назад"), color=KeyboardButtonColor.NEGATIVE).get_json()
        await message.answer(
            "Напишите ваш вопрос одним сообщением — мы передадим его специалисту ДШИ, и он ответит вам здесь.",
            keyboard=kb,
        )
        return

    if text == "⬅️ Назад":
        if user.current_state == "waiting_for_human":
            await send_node(message.peer_id, user, user.current_node)
            return

        parent_node = user.current_node.parent if user.current_node else None
        await send_node(message.peer_id, user, parent_node)
        return

    if user.current_state == "waiting_for_human":
        specialists = [s async for s in BotUser.objects.filter(is_specialist=True)]
        if not specialists and ADMIN_ID:
            recipient_ids = [ADMIN_ID]
        else:
            recipient_ids = [s.vk_id for s in specialists]

        for spec_id in recipient_ids:
            try:
                await bot.api.messages.send(
                    peer_id=spec_id,
                    message=f"📩 Новое обращение №{question.id} от [id{user.vk_id}|{user.first_name} {user.last_name}]:\n\n{text}",
                    random_id=random.randint(1, 2147483647),
                )
            except Exception as e:
                print(f"Не удалось отправить уведомление специалисту {spec_id}: {e}")


        kb = await build_menu_keyboard(user.current_node)
        await message.answer(
            f"✅ Ваше обращение №{question.id} зарегистрировано! Специалист скоро ответит вам.",
            keyboard=kb,
        )
        return

    current_parent = user.current_node or await get_start_node()

    clicked_node = await BotNode.objects.filter(
        parent=current_parent,
        button_text=text,
    ).select_related("answer", "parent").afirst()

    if not clicked_node:
        clicked_node = await BotNode.objects.filter(
            button_text=text
        ).select_related("answer", "parent").afirst()

    if clicked_node:
        has_children = await BotNode.objects.filter(parent=clicked_node).aexists()
        if has_children:
            await send_node(message.peer_id, user, clicked_node)
        else:
            user.current_node = clicked_node.parent
            await user.asave(update_fields=["current_node"])
            await send_leaf_answer(message.peer_id, clicked_node, clicked_node.parent)
        return

    found_answer = await search_knowledge_base(text)
    if found_answer:
        att_str, links_text = await format_attachments(found_answer.attachments.all(), message.peer_id)
        kb = await build_menu_keyboard(user.current_node)
        hint = "\n\n💡 Если это не то, что вы искали — нажмите «🆘 Позвать сотрудника» и напишите ваш вопрос."
        await message.answer(found_answer.answer_text + links_text + hint, attachment=att_str, keyboard=kb)
        return

    user.current_state = "waiting_for_human"
    await user.asave(update_fields=["current_state"])
    kb = Keyboard(one_time=False).add(Text("⬅️ Назад"), color=KeyboardButtonColor.NEGATIVE).get_json()
    await message.answer(
        "К сожалению, в базе не нашлось готового ответа на этот вопрос.\n"
        "Напишите ваш вопрос еще раз (или уточните детали) — я сразу передам его специалисту ДШИ, и он ответит вам здесь.",
        keyboard=kb,
    )



if __name__ == "__main__":
    print("🤖 Бот ДШИ запущен и подключен к базе Django...")
    bot.run()
