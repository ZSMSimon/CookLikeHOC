#!/usr/bin/env python3
"""Extract dish-card data and the standalone nutrition table from the report."""

import json
import re
from pathlib import Path

from pypdf import PdfReader


INPUT = Path("老乡鸡菜品溯源报告 2.0.pdf")
OUTPUT = Path("output/laoxiangji_dish_and_nutrition.json")
CATEGORIES = ("正餐菜品", "主食", "早餐", "炸品", "饮料")


def clean(value: str) -> str:
    value = re.sub(r"\s+", " ", value).strip()
    # The PDF text layer sometimes inserts a line-break space inside a Chinese word.
    return re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", value)


def clean_lines(value: str) -> str:
    """Preserve source-table rows instead of collapsing them into one opaque string."""
    return "\n".join(clean(line) for line in value.splitlines() if clean(line))


def number(value: str):
    parsed = float(value)
    return int(parsed) if parsed.is_integer() else parsed


NUTRIENT_KEYS = ("energy_kcal", "protein_g", "fat_g", "carbohydrate_g", "sodium_mg")


def section(text: str, start: str, end: str) -> str:
    """Return the text stored between two card labels, preserving its content."""
    match = re.search(re.escape(start) + r"\s*(.*?)\s*" + re.escape(end), text, re.S)
    return clean_lines(match.group(1)) if match else ""


def parse_card_nutrients(nutrition_text: str) -> dict:
    """Get the five values in a card's nutrition panel, or nulls when absent."""
    normalized = clean(nutrition_text)
    match = re.search(
        r"(?:^|\s)(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+"
        r"(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)(?:\s|$)",
        normalized,
    )
    if not match:
        return dict.fromkeys(NUTRIENT_KEYS)
    return dict(zip(NUTRIENT_KEYS, map(number, match.groups())))


def parse_delivery(delivery_text: str) -> dict:
    """Normalize the two delivery fields while retaining the full source text."""
    method_match = re.search(r"配送方式\s*(.*?)\s*配送周期", delivery_text, re.S)
    cycle_match = re.search(r"配送周期\s*(.*)", delivery_text, re.S)
    return {
        "delivery_method": clean(method_match.group(1)) if method_match else None,
        "delivery_cycle": clean(cycle_match.group(1)) if cycle_match else None,
        "source_text": delivery_text,
    }


def extract_nutrition(reader: PdfReader) -> list[dict]:
    """Read the 191 rows in the report's standalone nutrition table (PDF pp. 27-32)."""
    lines: list[str] = []
    for page_index in range(26, 32):
        lines.extend((reader.pages[page_index].extract_text() or "").splitlines())

    rows: list[dict] = []
    category = None
    row_number = None
    buffer: list[str] = []

    def flush() -> None:
        nonlocal category, row_number, buffer
        if row_number is None:
            return
        content = clean(" ".join(buffer))
        for candidate in CATEGORIES:
            if content.startswith(candidate + " "):
                category = candidate
                content = content[len(candidate):].strip()
                break
        # The five nutrient columns are the final numeric values in each row.
        match = re.match(
            r"^(.*?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+"
            r"(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)$",
            content,
        )
        if match:
            name, *values = match.groups()
            nutrients = dict(zip(("energy_kcal", "protein_g", "fat_g", "carbohydrate_g", "sodium_mg"), map(number, values)))
        else:
            name = content
            nutrients = dict.fromkeys(("energy_kcal", "protein_g", "fat_g", "carbohydrate_g", "sodium_mg"))
        rows.append({"serial_number": row_number, "category": category, "name": clean(name), **nutrients})
        row_number, buffer = None, []

    for raw_line in lines:
        line = clean(raw_line)
        if line.startswith("五、问题回馈与改进方向"):
            flush()
            break
        if not line or line.startswith("老乡鸡菜品溯源报告") or line.startswith("-"):
            continue
        if "菜品营养成分信息" in line or line.startswith("序号 产品类别"):
            continue
        match = re.match(r"^(\d{1,3})(?:\s+(.*))?$", line)
        if match and 1 <= int(match.group(1)) <= 191:
            flush()
            row_number = int(match.group(1))
            if match.group(2):
                buffer.append(match.group(2))
        elif row_number is not None:
            buffer.append(line)
    flush()
    return rows


def extract_dish_cards(reader: PdfReader) -> list[dict]:
    cards: list[dict] = []
    pattern = re.compile(
        r"基本信息\s*(.*?)\s*味型\s*(.*?)\s*最佳风味期\s*(.*?)\s*"
        r"加工等级\s*(.*?)\s*配料(?:表)?\s*(.*?)\s*营养(?:成分|成本|信息)",
        re.S,
    )
    # The report's 175 restaurant dish traceability cards run from PDF p. 37 to p. 217.
    # A few large cards flow onto one or more following pages without repeating “基本信息”.
    page_indexes = range(36, 217)
    card_starts = [index for index in page_indexes if "基本信息" in (reader.pages[index].extract_text() or "")]
    for start_position, page_index in enumerate(card_starts):
        next_page_index = card_starts[start_position + 1] if start_position + 1 < len(card_starts) else 217
        text = "\n".join((reader.pages[index].extract_text() or "") for index in range(page_index, next_page_index))
        text = re.sub(r"老乡鸡菜品溯源报告\s*-\s*\d+\s*-", "", text)
        for match in pattern.finditer(text):
            name, flavor, period, processing_level, ingredients = map(clean, match.groups())
            if not name:
                # One card (豉汁鱼块) has its title in a separately positioned text box,
                # emitted after the footer by the PDF text layer.
                name = clean(text.rsplit("老乡鸡菜品溯源报告", 1)[-1])
            if not name:
                raise RuntimeError(f"Dish title missing on PDF page {page_index + 1}")
            # The cards use three header variants: 营养成分, 营养成本, 营养信息.
            nutrition_match = re.search(r"营养(?:成分|成本|信息)\s*(.*?)\s*原料(?:来源|信息)", text, re.S)
            nutrition_text = clean(nutrition_match.group(1)) if nutrition_match else ""
            ingredient_source_match = re.search(r"原料(?:来源|信息)\s*(.*?)\s*原料加工", text, re.S)
            ingredient_source = clean_lines(ingredient_source_match.group(1)) if ingredient_source_match else ""
            ingredient_processing = section(text, "原料加工", "原料配送")
            delivery_text = section(text, "原料配送", "餐厅")
            operation_match = re.search(r"餐厅\s*操作工艺\s*(.*?)\s*老乡鸡菜品溯源报告", text, re.S)
            operation_text = operation_match.group(1) if operation_match else ""
            cooking_match = re.search(r"烹饪方式\s*(.*?)\s*制作工艺", operation_text, re.S)
            process_match = re.search(r"制作工艺\s*(.*)", operation_text, re.S)
            cards.append({
                "name": name,
                "flavor": flavor,
                "best_flavor_period": period,
                "processing_level": processing_level,
                "ingredients": ingredients,
                "nutrition_per_100g": parse_card_nutrients(nutrition_text),
                "ingredient_sources": ingredient_source,
                "ingredient_processing": ingredient_processing,
                "ingredient_delivery": parse_delivery(delivery_text),
                "cooking_method": clean(cooking_match.group(1)) if cooking_match else None,
                "production_process": clean_lines(process_match.group(1)) if process_match else None,
                "source_pdf_page": page_index + 1,
            })
    return cards


def main() -> None:
    reader = PdfReader(INPUT)
    nutrition = extract_nutrition(reader)
    cards = extract_dish_cards(reader)
    if len(nutrition) != 191:
        raise RuntimeError(f"Expected 191 nutrition rows, extracted {len(nutrition)}")
    if len(cards) != 175:
        raise RuntimeError(f"Expected 175 dish cards, extracted {len(cards)}")
    result = {
        "source_file": INPUT.name,
        "source_pdf_pages": len(reader.pages),
        "nutrition_per_100g": nutrition,
        "dish_information": cards,
        "notes": [
            "nutrition_per_100g is transcribed from the standalone '菜品营养成分信息（每 100g）' table.",
            "dish_information is extracted independently from the 175 dish traceability cards.",
            "The report's row 61 ('咸蛋黄狮子头') has no nutrient values printed; its values are null.",
        ],
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}: {len(nutrition)} nutrition rows, {len(cards)} dish cards")


if __name__ == "__main__":
    main()
