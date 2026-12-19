from pathlib import Path
from html import escape
from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message
from app.database.queries import get_catalog_items, get_user_language
from app.domain.menu_categories import category_key, category_label
from app.keyboards.inline_menu import get_category_keyboard, get_pizza_keyboard

router = Router()

PIZZA_UZ = {
    "Маргарита": ("Margarita", "Pomidor sousi, motsarella va pomidor"),
    "Пепперони": ("Pepperoni", "Pomidor sousi, motsarella va pepperoni"),
    "4 сыра": ("4 xil pishloq", "Motsarella, parmezan, dorblyu va cheddar"),
    "Гавайская": ("Gavayi", "Tovuq, ananas va motsarella"),
    "Мясная": ("Go'shtli", "Mol go'shti, tovuq, pepperoni va pishloq"),
}

SAMPLE_MENU = {
    "salad": [
        ("Цезарь с курицей", "Tovuqli Sezar",
         "Курица, салат ромэн, пармезан, сухарики и соус «Цезарь».",
         "Tovuq, romen salati, parmesan, suxari va Sezar sousi.", "caesar.jpg"),
        ("Греческий салат", "Yunoncha salat",
         "Помидоры, огурцы, перец, оливки и сыр фета.",
         "Pomidor, bodring, qalampir, zaytun va feta pishlog‘i.", "greek.jpg"),
    ],
    "snack": [
        ("Картофель фри", "Kartoshka fri",
         "Хрустящий картофель с морской солью.",
         "Dengiz tuzi bilan qarsildoq kartoshka.", "fries.jpg"),
        ("Чесночный хлеб с сыром", "Pishloqli sarimsoqli non",
         "Запечённый хлеб с чесноком, розмарином и моцареллой.",
         "Sarimsoq, rozmarin va motsarella bilan qizartirilgan non.", "garlic.jpg"),
    ],
}

@router.message(F.text.in_({"🍕 Меню", "🍕 Menyu"}))
async def show_menu(message: Message):
    language = await get_user_language(message.from_user.id)
    items = await get_catalog_items()
    await message.answer(
        "Выберите раздел меню" if language == "ru" else "Menyu bo‘limini tanlang",
        reply_markup=get_category_keyboard(language, any(category_key(item.category) == "other" for item in items)),
    )


@router.callback_query(F.data == "menu_categories")
async def show_categories(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    language = await get_user_language(callback.from_user.id)
    items = await get_catalog_items()
    await callback.message.edit_text(
        "Выберите раздел меню" if language == "ru" else "Menyu bo‘limini tanlang",
        reply_markup=get_category_keyboard(language, any(category_key(item.category) == "other" for item in items)),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("menu_category:"))
async def show_category(callback: CallbackQuery):
    key = callback.data.split(":", 1)[1]
    if key not in {"pizza", "salad", "snack", "other"}:
        await callback.answer()
        return
    language = await get_user_language(callback.from_user.id)
    items = [item for item in await get_catalog_items() if category_key(item.category) == key]
    choices = []
    icon = {"pizza": "🍕", "salad": "🥗", "snack": "🍟", "other": "🍽"}[key]
    for item in items:
        name, description = (item.name, item.description or "") if language == "ru" else PIZZA_UZ.get(item.name, (item.name, item.description or ""))
        choices.append((item.id, name, description, item.price))
        caption = f"{icon} <b>{escape(name)}</b>\n{escape(description)}\n\n💰 {item.price:,.0f} " + ("so'm" if language == "uz" else "сум")
        image = Path(item.photo_path) if item.photo_path else None
        if image and not image.is_absolute():
            image = Path(__file__).resolve().parents[2] / image
        if image and image.is_file():
            await callback.message.answer_photo(FSInputFile(image), caption=caption, parse_mode="HTML")
        else:
            await callback.message.answer(caption, parse_mode="HTML")
    title = category_label(key, language)
    if not items and key in SAMPLE_MENU:
        demo_root = Path(__file__).resolve().parents[2] / "miniapp" / "assets" / "demo"
        for name_ru, name_uz, desc_ru, desc_uz, filename in SAMPLE_MENU[key]:
            name, description = (name_ru, desc_ru) if language == "ru" else (name_uz, desc_uz)
            sample_caption = (
                "🧪 <b>Тестовый образец — пока нельзя заказать</b>\n"
                if language == "ru" else "🧪 <b>Sinov namunasi — hozircha buyurtma qilib bo‘lmaydi</b>\n"
            )
            sample_caption += f"\n<b>{escape(name)}</b>\n{escape(description)}"
            image = demo_root / filename
            if image.is_file():
                await callback.message.answer_photo(FSInputFile(image), caption=sample_caption, parse_mode="HTML")
            else:
                await callback.message.answer(sample_caption, parse_mode="HTML")
        title += "\n" + ("Тестовые примеры." if language == "ru" else "Sinov namunalari.")
    elif not choices:
        title += "\n" + ("Bu bo‘limda hozircha mahsulot yo‘q." if language == "uz" else "В этом разделе пока нет позиций.")
    await callback.message.edit_text(title, reply_markup=get_pizza_keyboard(choices, language, icon, back=True))
    await callback.answer()
