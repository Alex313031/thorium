#!/usr/bin/env python3
# Copyright (c) 2026 Alex313031 and gz83.

"""Ordered Thorium product-name replacements shared by GRD and XTB tools."""

import re


PRODUCT_TEXT_REPLACEMENTS_BEFORE_CHROME = (
    ("Chromebook Recovery Utility", "ThoriumOS Recovery Utility"),
    ("Chromebook Plus", "ThoriumOS Plus device"),
    ("Chromebook experience", "ThoriumOS experience"),
    ("Chromebook community", "ThoriumOS community"),
    ("Chromebook help forum", "ThoriumOS help forum"),
    ("Chromebook questions", "ThoriumOS questions"),
    ("features of Chromebook", "features of ThoriumOS"),
    ("Chromebooks", "ThoriumOS devices"),
    ("Chromebook", "ThoriumOS device"),
    ("Chromium", "Thorium"),
)
PRODUCT_TEXT_REPLACEMENTS_AFTER_CHROME = (
    ("Google Thorium", "Thorium"),
    ("Google\u00a0Thorium", "Thorium"),
    ("Google\u202fThorium", "Thorium"),
    ("Google recommends Thorium", "Alex313031 recommends Thorium"),
    ("ThoriumOS Flex", "ThoriumOS"),
    ("made possible by Thorium", "made possible by Chromium"),
)


def _apply_product_text_replacements(
    text: str,
    *,
    replace_chrome: bool,
) -> str:
    """Apply product replacements while optionally preserving Chrome names."""
    for old, new in PRODUCT_TEXT_REPLACEMENTS_BEFORE_CHROME:
        text = text.replace(old, new)
    if replace_chrome:
        text = text.replace("Chrome", "Thorium")
    for old, new in PRODUCT_TEXT_REPLACEMENTS_AFTER_CHROME:
        text = text.replace(old, new)
    return text


def apply_ordered_replacements(text: str) -> str:
    """Apply reviewed Thorium replacements in their required order."""
    text = _apply_product_text_replacements(text, replace_chrome=True)
    text = re.sub(r"(?<!Thorium )Experiments", "Thorium Experiments", text)
    for old, new in (
        ("Aw, Snap!", "Aw, #@%!, this tab's process has gone bye bye..."),
        ("Thorium Web Store", "Chrome Web Store"),
        ("Thorium web store", "Chrome web store"),
        ("Thorium Remote Desktop", "Chrome Remote Desktop"),
    ):
        text = text.replace(old, new)
    return text


def apply_replacements_preserving_chrome(text: str) -> str:
    """Apply product replacements while preserving Chrome-owned service names."""
    text = _apply_product_text_replacements(text, replace_chrome=False)
    text = re.sub(r"(?<!Thorium )Experiments", "Thorium Experiments", text)
    text = text.replace(
        "Aw, Snap!", "Aw, #@%!, this tab's process has gone bye bye..."
    )
    text = text.replace("Thorium Remote Desktop", "Chrome Remote Desktop")
    return text


def normalize_xtb_translation_text(text: str) -> str:
    """Normalize copied Thorium XTB text after branding replacements."""
    for old, new in (
        ("ThoriumOS Flex", "ThoriumOS"),
        ("ThoriumOS\u00a0Flex", "ThoriumOS"),
        ("Thorium OS Flex", "ThoriumOS"),
        ("Thorium\u00a0OS Flex", "ThoriumOS"),
        ("Thorium OS\u00a0Flex", "ThoriumOS"),
        ("Thorium\u00a0OS\u00a0Flex", "ThoriumOS"),
        ("ThoriumOs Flex", "ThoriumOS"),
        ("ThoriumOs\u00a0Flex", "ThoriumOS"),
        ("Thorium Flex", "ThoriumOS"),
        ("Thorium\u00a0Flex", "ThoriumOS"),
    ):
        text = text.replace(old, new)
    return "\n".join(line.rstrip() for line in text.splitlines())

