import os
import tempfile
import aiohttp
import openpyxl
from openpyxl.utils import get_column_letter
from asgiref.sync import sync_to_async
from django.db import transaction

from vkbottle.bot import Message
from vkbottle import DocMessagesUploader

from main.models import (
    BotAnswer,
    BotNode,
    SchoolHoliday,
    BotUser,
)

EXPECTED_HEADERS = {
    "Ответы бота": ["Ключ ответа (ID, не менять)", "Служебная заметка", "Текст ответа бота"],
    "Кнопки меню": ["ID узла (не менять)", "Родительский ID", "Текст на кнопке", "Ключ ответа (answer_key)", "Порядок сортировки"],
    "Праздники": ["ID (не менять)", "День", "Месяц", "Название праздника", "Текст поздравления", "Активен (Да/Нет)"],
}


@sync_to_async
def _build_excel_file(filepath: str):
    wb = openpyxl.Workbook()

    ws_ans = wb.active
    ws_ans.title = "Ответы бота"
    ws_ans.append(EXPECTED_HEADERS["Ответы бота"])

    for ans in BotAnswer.objects.all().order_by("answer_key"):
        ws_ans.append([
            ans.answer_key,
            ans.description or "",
            ans.answer_text,
        ])

    ws_nodes = wb.create_sheet(title="Кнопки меню")
    ws_nodes.append(EXPECTED_HEADERS["Кнопки меню"])

    for node in BotNode.objects.select_related("parent", "answer").all().order_by("parent__node_id", "sort_order"):
        ws_nodes.append([
            node.node_id,
            node.parent.node_id if node.parent else "",
            node.button_text or "",
            node.answer.answer_key,
            node.sort_order,
        ])

    ws_hol = wb.create_sheet(title="Праздники")
    ws_hol.append(EXPECTED_HEADERS["Праздники"])

    for h in SchoolHoliday.objects.all().order_by("holiday_month", "holiday_day"):
        ws_hol.append([
            h.id,
            h.holiday_day,
            h.holiday_month,
            h.title,
            h.greeting_text or "",
            "Да" if h.is_active else "Нет",
        ])

    for ws in wb.worksheets:
        for col_idx in range(1, ws.max_column + 1):
            ws.column_dimensions[get_column_letter(col_idx)].width = 30

    wb.save(filepath)


@sync_to_async
def _validate_and_import_excel(filepath: str) -> list[str]:
    errors = []
    try:
        wb = openpyxl.load_workbook(filepath, data_only=True)
    except Exception as e:
        return [f"Не удалось открыть файл Excel: {e}"]

    for sheet_name, expected_cols in EXPECTED_HEADERS.items():
        if sheet_name not in wb.sheetnames:
            errors.append(f"Отсутствует обязательный лист «{sheet_name}».")
            continue
        ws = wb[sheet_name]
        actual_cols = [ws.cell(row=1, column=i + 1).value for i in range(len(expected_cols))]
        if actual_cols != expected_cols:
            errors.append(f"На листе «{sheet_name}» изменены заголовки колонок. Не меняйте первую строку шаблона!")

    if errors:
        return errors

    def parse_bool(val, sheet, row_idx):
        s = str(val or "").strip().lower()
        if s in ("да", "1", "true", "+"):
            return True
        if s in ("нет", "0", "false", "-"):
            return False
        errors.append(f"Лист «{sheet}», строка {row_idx}: в колонке активности должно быть «Да» или «Нет» (указано: «{val}»).")
        return None

    ans_rows = []
    seen_ans_keys = set()
    ws_ans = wb["Ответы бота"]
    for r in range(2, ws_ans.max_row + 1):
        row_vals = [ws_ans.cell(row=r, column=c).value for c in range(1, 4)]
        if not any(row_vals):
            continue
        ans_key, desc, ans_text = row_vals
        ans_key_str = str(ans_key or "").strip()
        ans_text_str = str(ans_text or "").strip()

        if not ans_key_str:
            errors.append(f"Лист «Ответы бота», строка {r}: пустой «Ключ ответа (ID)».")
        if not ans_text_str:
            errors.append(f"Лист «Ответы бота», строка {r}: пустой «Текст ответа бота».")

        seen_ans_keys.add(ans_key_str)
        ans_rows.append((ans_key_str, str(desc or "").strip(), ans_text_str))

    existing_ans_keys = set(BotAnswer.objects.values_list("answer_key", flat=True)) | seen_ans_keys

    node_rows = []
    ws_nodes = wb["Кнопки меню"]
    for r in range(2, ws_nodes.max_row + 1):
        row_vals = [ws_nodes.cell(row=r, column=c).value for c in range(1, 6)]
        if not any(row_vals):
            continue
        node_id, parent_id, btn_text, ans_key, sort_order = row_vals
        node_id_str = str(node_id or "").strip()
        parent_id_str = str(parent_id or "").strip() or None
        btn_text_str = str(btn_text or "").strip() or None
        ans_key_str = str(ans_key or "").strip()

        if not node_id_str:
            errors.append(f"Лист «Кнопки меню», строка {r}: пустой «ID узла».")
        if ans_key_str not in existing_ans_keys:
            errors.append(f"Лист «Кнопки меню», строка {r}: неизвестный ключ ответа «{ans_key_str}».")
        try:
            order_int = int(sort_order) if sort_order is not None else 0
        except ValueError:
            errors.append(f"Лист «Кнопки меню», строка {r}: порядок сортировки должен быть числом.")
            order_int = 0

        node_rows.append((node_id_str, parent_id_str, btn_text_str, ans_key_str, order_int))

    hol_rows = []
    ws_hol = wb["Праздники"]
    for r in range(2, ws_hol.max_row + 1):
        row_vals = [ws_hol.cell(row=r, column=c).value for c in range(1, 7)]
        if not any(row_vals):
            continue
        row_id, day_val, month_val, title, greeting, active_raw = row_vals
        title_str = str(title or "").strip()
        if not title_str:
            errors.append(f"Лист «Праздники», строка {r}: пустое «Название праздника».")

        try:
            day_int = int(day_val)
            month_int = int(month_val)
            if not (1 <= day_int <= 31 and 1 <= month_int <= 12):
                raise ValueError
        except (TypeError, ValueError):
            errors.append(f"Лист «Праздники», строка {r}: некорректные день ({day_val}) или месяц ({month_val}).")
            day_int, month_int = 1, 1

        is_active = parse_bool(active_raw, "Праздники", r)
        hol_rows.append((row_id, day_int, month_int, title_str, str(greeting or "").strip(), is_active))

    if errors:
        return errors

    with transaction.atomic():
        for ans_key_str, desc_str, ans_text_str in ans_rows:
            BotAnswer.objects.update_or_create(
                answer_key=ans_key_str,
                defaults={
                    "description": desc_str,
                    "answer_text": ans_text_str,
                }
            )

        for node_id_str, parent_id_str, btn_text_str, ans_key_str, order_int in node_rows:
            BotNode.objects.update_or_create(
                node_id=node_id_str,
                defaults={
                    "parent_id": parent_id_str,
                    "button_text": btn_text_str,
                    "answer_id": ans_key_str,
                    "sort_order": order_int,
                }
            )

        for row_id, day_int, month_int, title_str, greeting_str, is_active in hol_rows:
            defaults = {
                "holiday_day": day_int,
                "holiday_month": month_int,
                "title": title_str,
                "greeting_text": greeting_str,
                "is_active": is_active,
            }
            if row_id:
                SchoolHoliday.objects.update_or_create(id=int(row_id), defaults=defaults)
            else:
                SchoolHoliday.objects.create(**defaults)

    return []


async def handle_editor_action(message: Message, user: BotUser, doc_uploader: DocMessagesUploader) -> bool:
    if not user.is_editor:
        return False

    text = (message.text or "").strip().lower()

    if text in ["/export", "/выгрузить", "/шаблон", "/экспорт"]:
        with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            await _build_excel_file(tmp_path)
            doc_id = await doc_uploader.upload(
                file_source=tmp_path,
                peer_id=message.peer_id,
                title="baza_znaniy_dshi.xlsx",
            )
            await message.answer(
                "📊 Файл с актуальной базой готов!\n\n"
                "Как с ним работать:\n"
                "1. Внизу таблицы переключайтесь между тремя листами: «Ответы бота», «Кнопки меню» и «Праздники».\n"
                "2. Отредактируйте нужные тексты или даты (колонки с ID и названия столбцов менять нельзя).\n"
                "3. Сохраните файл и отправьте его обратно в этот диалог.",
                attachment=doc_id,
            )
            
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        return True

    if message.attachments:
        for att in message.attachments:
            if att.doc and att.doc.ext == "xlsx":
                with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as tmp:
                    tmp_path = tmp.name

                try:
                    async with aiohttp.ClientSession() as session:
                        async with session.get(att.doc.url) as resp:
                            if resp.status == 200:
                                content = await resp.read()
                                with open(tmp_path, "wb") as f:
                                    f.write(content)

                    errors = await _validate_and_import_excel(tmp_path)
                    if errors:
                        err_text = "\n".join(f"• {e}" for e in errors[:15])
                        await message.answer(f"❌ Обнаружены ошибки в файле, изменения НЕ применены:\n\n{err_text}")
                    else:
                        await message.answer("✅ База данных чат-бота успешно обновлена из Excel!")
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                return True

    return False
