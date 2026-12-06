#!/usr/bin/env python3
from __future__ import annotations
"""
Build, validate, and package the 1:1 pixel-accurate iOS 26 Native T9 skin
for Yuanshu / Hamster Input Method (.cskin).

Produces two properly structured .cskin archives (each wrapped in a single
top-level skin directory as required by Yuanshu's importer / package_skin.sh):
  1. iOS26-T9.cskin     -> Schema v2 (TestFlight 4.0.0(713+) / v2 runtime)
  2. iOS26-T9-v1.cskin  -> Schema v1 compatible (App Store 2.2.3 & auto-migrates on v2)
"""

import os
import re
import shutil
import sys
import zipfile
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent
SKIN_V2_NAME = "iOS26-T9"
SKIN_V1_NAME = "iOS26-T9-v1"
SKIN_V2_DIR = ROOT / SKIN_V2_NAME
SKIN_V1_DIR = ROOT / SKIN_V1_NAME
RELEASES_DIR = ROOT / "releases"
ASSETS_DEMO = ROOT / "assets" / "demo.png"

PALETTES = {
    "light": {
        # Alpha 01 lets iOS 26 Liquid Glass rounded keyboard platter show through
        # (no square corner clipping!) while showing native #D0D3DB in classic apps like WeChat.
        "keyboardBg": "#D0D3DB01",
        "dividerColor": "#0000001A",
        "charKeyBg": "#FFFFFF",
        "charKeyHighlight": "#ADB3BC",
        "charKeyLowerEdge": "#9B9EA6",
        "funcKeyBg": "#A9B0BA",
        "funcKeyHighlight": "#FFFFFF",
        "funcKeyLowerEdge": "#90949D",
        "accentKeyBg": "#007AFF",
        "accentKeyHighlight": "#0062CC",
        "accentKeyLowerEdge": "#0051B3",
        "textPrimary": "#000000",
        "textAccent": "#FFFFFF",
        "textDisabled": "#6C737E",
        "textMuted": "#5A606B",
        "preferredPillBg": "#F7F8FA",
        "pinyinHighlightBg": "#00000018",
        "separatorColor": "#0000001C",
        "hintPanelBg": "#FFFFFF",
        "hintSelectedBg": "#007AFF",
        "hintShadow": "#00000028",
        "filterSelectedBg": "#F7F8FA",
        "filterPressedBg": "#00000018",
    },
    "dark": {
        # Alpha 01 lets iOS 26 dark Liquid Glass rounded platter (#1B1B1D) show through cleanly.
        "keyboardBg": "#1B1B1D01",
        "dividerColor": "#FFFFFF1C",
        "charKeyBg": "#FFFFFF2A",
        "charKeyHighlight": "#FFFFFF47",
        "charKeyLowerEdge": "#00000033",
        "funcKeyBg": "#FFFFFF1A",
        "funcKeyHighlight": "#FFFFFF33",
        "funcKeyLowerEdge": "#00000033",
        "accentKeyBg": "#0A84FF",
        "accentKeyHighlight": "#0066CC",
        "accentKeyLowerEdge": "#004C99",
        "textPrimary": "#FFFFFF",
        "textAccent": "#FFFFFF",
        "textDisabled": "#8E8E93",
        "textMuted": "#AEAEB2",
        "preferredPillBg": "#FFFFFF22",
        "pinyinHighlightBg": "#FFFFFF24",
        "separatorColor": "#FFFFFF22",
        "hintPanelBg": "#38383AE6",
        "hintSelectedBg": "#0A84FF",
        "hintShadow": "#00000055",
        "filterSelectedBg": "#FFFFFF22",
        "filterPressedBg": "#FFFFFF33",
    },
}

# Hair space U+200A matches iOS T9 uppercase letter tracking (+~1.5pt per gap)
HS = "\u200A"


def yq(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def shared_header_and_areas(
    p: dict,
    preedit_h: int,
    toolbar_h: int,
    kb_h: int,
    schema_v: int,
    is_t9: bool = False,
    is_landscape: bool = False,
    need_accent: bool = False,
    need_hint_panel: bool = False,
    need_hint_selected: bool = False,
) -> str:
    top_strip_h = 24 if is_landscape else 32
    cand_row_h = toolbar_h - top_strip_h
    cand_font = 17.5 if is_landscape else 20
    pinyin_font = 15 if is_landscape else 17
    cand_inset_v = 4 if is_landscape else 7
    cand_inset_b = 5 if is_landscape else 8
    key_inset_v = 2.5 if is_landscape else 3.5
    key_inset_h = 2.5 if is_landscape else 3.0
    dis_line = "\n  disabled: true" if schema_v == 2 else ""

    optional_styles = []
    if is_t9:
        optional_styles.append(
            f"""topDividerStripBg:
  buttonStyleType: geometry
  normalColor: *keyboardBg
  normalLowerEdgeColor: *dividerColor
  lowerEdgeHeight: 1
"""
        )
    if need_accent:
        optional_styles.append(
            f"""accentKeyBg:
  buttonStyleType: geometry
  insets: {{ top: {key_inset_v}, left: {key_inset_h}, bottom: {key_inset_v}, right: {key_inset_h} }}
  cornerRadius: 5
  normalColor: *accentKeyBg
  highlightColor: *accentKeyHighlight
  normalLowerEdgeColor: *accentKeyLowerEdge
  highlightLowerEdgeColor: *accentKeyLowerEdge
  lowerEdgeHeight: 1
"""
        )
    if need_hint_panel:
        optional_styles.append(
            """hintPanelBg:
  buttonStyleType: geometry
  cornerRadius: 8
  normalColor: *hintPanelBg
  normalShadowColor: *hintShadow
  shadowOpacity: 0.55
  shadowRadius: 5
  shadowOffset: { x: 0, y: 2 }
"""
        )
    if need_hint_selected:
        optional_styles.append(
            """hintSelectedBg:
  buttonStyleType: geometry
  insets: { top: 3, left: 3, bottom: 3, right: 3 }
  cornerRadius: 5
  normalColor: *hintSelectedBg
  highlightColor: *hintSelectedBg
"""
        )

    if is_t9:
        toolbar_block = f"""
toolbarStyle:
  backgroundStyle: areaBg

toolbarLayout:
  - HStack:
      style: topStripRowStyle
      subviews:
        - Cell: toolbarTopStrip
  - HStack:
      style: candidateRowStyle
      subviews:
        - Cell: toolbarMenuBtn
        - Cell: toolbarSpacer
        - Cell: toolbarDismissBtn

topStripRowStyle:
  size: {{ height: '{top_strip_h}/{toolbar_h}' }}

candidateRowStyle:
  size: {{ height: '{cand_row_h}/{toolbar_h}' }}

toolbarTopStrip:
  backgroundStyle: topDividerStripBg
  action: none{dis_line}

toolbarMenuBtn:
  size: {{ width: 42 }}
  backgroundStyle: transparentBg
  foregroundStyle: toolbarMenuIcon
  action: {{ shortcut: '#keyboardMenu' }}

toolbarMenuIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: line.3.horizontal, android: menu }}
  fontSize: 16
  fontWeight: regular
  normalColor: *textMuted
  highlightColor: *textPrimary

toolbarSpacer:
  backgroundStyle: transparentBg{dis_line}

toolbarDismissBtn:
  size: {{ width: 42 }}
  backgroundStyle: transparentBg
  foregroundStyle: expandChevronIcon
  action: dismissKeyboard

horizontalCandidatesStyle:
  backgroundStyle: areaBg

horizontalCandidatesLayout:
  - HStack:
      style: topStripRowStyle
      subviews:
        - Cell: t9PinyinStrip
  - HStack:
      style: candidateRowStyle
      subviews:
        - Cell: horizontalCandidatesCell
        - Cell: candidateVertDivider
        - Cell: expandFilterBtn

t9PinyinStrip:
  type: t9HorizontalSymbols
  maxColumns: 9
  insets: {{ top: 0, left: 4, bottom: 1, right: 4 }}
  backgroundStyle: topDividerStripBg
  cellStyle: t9PinyinCellStyle

t9PinyinCellStyle:
  insets: {{ top: 2, left: 2, bottom: 2, right: 2 }}
  backgroundStyle: t9PinyinCellBg
  foregroundStyle: t9PinyinCellFg

t9PinyinCellBg:
  buttonStyleType: geometry
  cornerRadius: 4
  normalColor: '#00000000'
  highlightColor: *pinyinHighlightBg

t9PinyinCellFg:
  buttonStyleType: text
  fontSize: {pinyin_font}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
"""
    else:
        toolbar_block = f"""
toolbarStyle:
  backgroundStyle: areaBg

toolbarLayout:
  - HStack:
      subviews:
        - Cell: toolbarMenuBtn
        - Cell: toolbarSpacer
        - Cell: toolbarDismissBtn

toolbarMenuBtn:
  size: {{ width: 42 }}
  backgroundStyle: transparentBg
  foregroundStyle: toolbarMenuIcon
  action: {{ shortcut: '#keyboardMenu' }}

toolbarMenuIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: line.3.horizontal, android: menu }}
  fontSize: 16
  fontWeight: regular
  normalColor: *textMuted
  highlightColor: *textPrimary

toolbarSpacer:
  backgroundStyle: transparentBg{dis_line}

toolbarDismissBtn:
  size: {{ width: 42 }}
  backgroundStyle: transparentBg
  foregroundStyle: expandChevronIcon
  action: dismissKeyboard

horizontalCandidatesStyle:
  backgroundStyle: areaBg

horizontalCandidatesLayout:
  - HStack:
      subviews:
        - Cell: horizontalCandidatesCell
        - Cell: candidateVertDivider
        - Cell: expandFilterBtn
"""

    return f"""# iOS 26 Native T9 Skin (Hamster / Yuanshu Schema v{schema_v})
preeditHeight: {preedit_h}
toolbarHeight: {toolbar_h}
keyboardHeight: {kb_h}

_palette:
  # Tip: On iOS 26+, change keyboardBg to '#D0D3DB01' (light) or '#25252701' (dark)
  # if you prefer the translucent system keyboard platter to show through.
  keyboardBg: &keyboardBg '{p["keyboardBg"]}'
  dividerColor: &dividerColor '{p["dividerColor"]}'
  charKeyBg: &charKeyBg '{p["charKeyBg"]}'
  charKeyHighlight: &charKeyHighlight '{p["charKeyHighlight"]}'
  charKeyLowerEdge: &charKeyLowerEdge '{p["charKeyLowerEdge"]}'
  funcKeyBg: &funcKeyBg '{p["funcKeyBg"]}'
  funcKeyHighlight: &funcKeyHighlight '{p["funcKeyHighlight"]}'
  funcKeyLowerEdge: &funcKeyLowerEdge '{p["funcKeyLowerEdge"]}'
  accentKeyBg: &accentKeyBg '{p["accentKeyBg"]}'
  accentKeyHighlight: &accentKeyHighlight '{p["accentKeyHighlight"]}'
  accentKeyLowerEdge: &accentKeyLowerEdge '{p["accentKeyLowerEdge"]}'
  textPrimary: &textPrimary '{p["textPrimary"]}'
  textAccent: &textAccent '{p["textAccent"]}'
  textDisabled: &textDisabled '{p["textDisabled"]}'
  textMuted: &textMuted '{p["textMuted"]}'
  preferredPillBg: &preferredPillBg '{p["preferredPillBg"]}'
  pinyinHighlightBg: &pinyinHighlightBg '{p["pinyinHighlightBg"]}'
  separatorColor: &separatorColor '{p["separatorColor"]}'
  hintPanelBg: &hintPanelBg '{p["hintPanelBg"]}'
  hintSelectedBg: &hintSelectedBg '{p["hintSelectedBg"]}'
  hintShadow: &hintShadow '{p["hintShadow"]}'

areaBg:
  buttonStyleType: geometry
  normalColor: *keyboardBg

transparentBg:
  buttonStyleType: geometry
  normalColor: '#00000000'
  highlightColor: '#00000000'

charKeyBg:
  buttonStyleType: geometry
  insets: {{ top: {key_inset_v}, left: {key_inset_h}, bottom: {key_inset_v}, right: {key_inset_h} }}
  cornerRadius: 5
  normalColor: *charKeyBg
  highlightColor: *charKeyHighlight
  normalLowerEdgeColor: *charKeyLowerEdge
  highlightLowerEdgeColor: *charKeyLowerEdge
  lowerEdgeHeight: 1

funcKeyBg:
  buttonStyleType: geometry
  insets: {{ top: {key_inset_v}, left: {key_inset_h}, bottom: {key_inset_v}, right: {key_inset_h} }}
  cornerRadius: 5
  normalColor: *funcKeyBg
  highlightColor: *funcKeyHighlight
  normalLowerEdgeColor: *funcKeyLowerEdge
  highlightLowerEdgeColor: *funcKeyLowerEdge
  lowerEdgeHeight: 1

{"".join(optional_styles)}preeditStyle:
  insets: {{ top: 2, left: 10, bottom: 2, right: 10 }}
  backgroundStyle: areaBg
  foregroundStyle: preeditFg

preeditFg:
  fontSize: 15
  fontWeight: regular
  textColor: *textPrimary
{toolbar_block}
horizontalCandidatesCell:
  type: horizontalCandidates
  maxColumns: 8
  interCellSpacing: 6
  insets: {{ top: 0, left: 3, bottom: 0, right: 0 }}
  candidateStyle: horizontalCandidateStyle

horizontalCandidateStyle:
  insets: {{ top: {cand_inset_v}, left: 0, bottom: {cand_inset_b}, right: 0 }}
  backgroundCornerRadius: 5
  preferredBackgroundColor: *preferredPillBg
  highlightBackgroundColor: *preferredPillBg
  preferredTextColor: *textPrimary
  preferredCommentColor: *textMuted
  preferredIndexColor: *textMuted
  textColor: *textPrimary
  commentColor: *textMuted
  indexColor: *textMuted
  textFontSize: {cand_font}
  textFontWeight: regular
  commentFontSize: 11
  indexFontSize: 11

expandFilterBtn:
  size: {{ width: 40 }}
  backgroundStyle: transparentBg
  foregroundStyle: expandChevronIcon
  action: {{ shortcut: '#candidateFilterPanelToggle' }}

candidateVertDivider:
  size: {{ width: 1 }}
  backgroundStyle: candidateVertDividerBg{dis_line}

candidateVertDividerBg:
  buttonStyleType: geometry
  insets: {{ top: 12, left: 0, bottom: 12, right: 0 }}
  normalColor: *dividerColor
  highlightColor: *dividerColor

expandChevronIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: chevron.down, android: keyboard_arrow_down }}
  fontSize: 16
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textDisabled

candidateFilterPanelStyle:
  fontSize: 17
  normal:
    textColor: '{p["textPrimary"]}'
    backgroundColor: '#00000000'
  selected:
    textColor: '{p["textPrimary"]}'
    backgroundColor: '{p["filterSelectedBg"]}'
  pressed:
    textColor: '{p["textPrimary"]}'
    backgroundColor: '{p["filterPressedBg"]}'
  candidate:
    fontSize: 20
  stroke:
    fontSize: 17
  tool:
    fontSize: 15
    normal:
      textColor: '{p["textPrimary"]}'
      backgroundColor: '#00000000'
    pressed:
      textColor: '{p["textPrimary"]}'
      backgroundColor: '{p["filterPressedBg"]}'
  heading:
    fontSize: 13
    normal:
      textColor: '{p["textMuted"]}'
      backgroundColor: '#00000000'

candidateContextMenu:
  - name: 复制候选
    action: {{ shortcut: '#copy' }}
  - name: 删词
    action: {{ sendKeys: 'Shift+Delete' }}

keyboardStyle:
  backgroundStyle: areaBg
"""


def enter_and_backspace_styles(font_size: float, icon_size: float, schema_v: int, is_t9_or_cn: bool = True) -> str:
    if schema_v == 2:
        bs_preedit = "\n  preediting:\n    swipeUpAction: { shortcut: '#重输' }" if is_t9_or_cn else ""
        enter_preedit = (
            """
  preediting:
    disabled: false
    backgroundStyle: funcKeyBg
    foregroundStyle: enterConfirmLabel"""
            if is_t9_or_cn
            else ""
        )
        confirm_label = (
            f"""
enterConfirmLabel:
  buttonStyleType: text
  text: '确认'
  fontSize: {font_size}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary"""
            if is_t9_or_cn
            else ""
        )
        return f"""
backspaceButton:
  size: {{ height: '1/4' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: backspaceIcon
  action: backspace
  repeatAction: backspace{bs_preedit}

backspaceIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: delete.left, android: backspace }}
  highlightSystemImageName: {{ ios: delete.left.fill, android: backspace }}
  fontSize: {icon_size}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

enterButton:
  size: {{ height: '2/4' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: enterNormalLabel
  action: enter
  states:
    - when:
        returnKeyType: [1, 2, 3, 4, 5, 6, 7, 8, 9, 11]
      backgroundStyle: accentKeyBg
      foregroundStyle: enterAccentLabel
    - when:
        returnKeyEnabled: false
      disabled: true
      backgroundStyle: funcKeyBg
      foregroundStyle: enterDisabledLabel{enter_preedit}

enterNormalLabel:
  buttonStyleType: text
  text: '$returnKeyType'
  fontSize: {font_size}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

enterAccentLabel:
  buttonStyleType: text
  text: '$returnKeyType'
  fontSize: {font_size}
  fontWeight: regular
  normalColor: *textAccent
  highlightColor: *textAccent

enterDisabledLabel:
  buttonStyleType: text
  text: '$returnKeyType'
  fontSize: {font_size}
  fontWeight: regular
  normalColor: *textDisabled
  highlightColor: *textDisabled{confirm_label}
"""
    else:
        # Schema v1 notifications (compatible with App Store 2.2.3 AND auto-migrates on TF 4.0.0+)
        notifs = ["enterReturnKeyTypeNotification"]
        extra_notifs = ""
        if is_t9_or_cn:
            notifs.insert(0, "enterPreeditChangedNotification")
            extra_notifs = f"""
enterPreeditChangedNotification:
  notificationType: preeditChanged
  backgroundStyle: funcKeyBg
  foregroundStyle: enterConfirmLabel
  action: enter

enterConfirmLabel:
  buttonStyleType: text
  text: '确认'
  fontSize: {font_size}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
"""
        notif_yaml = "\n".join(f"    - {n}" for n in notifs)
        return f"""
backspaceButton:
  size: {{ height: '1/4' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: backspaceIcon
  action: backspace
  repeatAction: backspace

backspaceIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: delete.left, android: backspace }}
  highlightSystemImageName: {{ ios: delete.left.fill, android: backspace }}
  fontSize: {icon_size}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

enterButton:
  size: {{ height: '2/4' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: enterNormalLabel
  action: enter
  notification:
{notif_yaml}

enterReturnKeyTypeNotification:
  notificationType: returnKeyType
  returnKeyType: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]
  backgroundStyle: accentKeyBg
  foregroundStyle: enterAccentLabel
  action: enter
{extra_notifs}
enterNormalLabel:
  buttonStyleType: text
  text: '$returnKeyType'
  fontSize: {font_size}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

enterAccentLabel:
  buttonStyleType: text
  text: '$returnKeyType'
  fontSize: {font_size}
  fontWeight: regular
  normalColor: *textAccent
  highlightColor: *textAccent
"""


def build_pinyin_t9(mode: str, is_landscape: bool, schema_v: int) -> str:
    p = PALETTES[mode]
    preedit_h = 20 if is_landscape else 24
    toolbar_h = 62 if is_landscape else 84
    kb_h = 162 if is_landscape else 220
    f_func = 15 if is_landscape else 17
    f_t9 = 15.5 if is_landscape else 17.5
    f_punct = 16 if is_landscape else 18
    f_icon = 19 if is_landscape else 22
    kaomoji_v = 13 if is_landscape else 20
    kaomoji_h = 36 if is_landscape else 28

    header = shared_header_and_areas(
        p, preedit_h, toolbar_h, kb_h, schema_v,
        is_t9=True, is_landscape=is_landscape,
        need_accent=True, need_hint_panel=True, need_hint_selected=True,
    )

    t9_specs = [
        ("t9Key1", ",｡?!", "1", f_punct, ["，", "。", "？", "！", "……", "～", "#", "：", "、", "“”"]),
        ("t9Key2", f"A{HS}B{HS}C", "2", f_t9, ["2", "a", "b", "c"]),
        ("t9Key3", f"D{HS}E{HS}F", "3", f_t9, ["3", "d", "e", "f"]),
        ("t9Key4", f"G{HS}H{HS}I", "4", f_t9, ["4", "g", "h", "i"]),
        ("t9Key5", f"J{HS}K{HS}L", "5", f_t9, ["5", "j", "k", "l"]),
        ("t9Key6", f"M{HS}N{HS}O", "6", f_t9, ["6", "m", "n", "o"]),
        ("t9Key7", f"P{HS}Q{HS}R{HS}S", "7", f_t9, ["7", "p", "q", "r", "s"]),
        ("t9Key8", f"T{HS}U{HS}V", "8", f_t9, ["8", "t", "u", "v"]),
        ("t9Key9", f"W{HS}X{HS}Y{HS}Z", "9", f_t9, ["9", "w", "x", "y", "z"]),
    ]

    t9_blocks = []
    for kname, label, digit, fsize, hints in t9_specs:
        rows = [hints[:5], hints[5:]] if len(hints) > 5 else [hints]
        row_names = []
        item_defs = []
        for r_idx, row in enumerate(rows):
            r_cells = []
            for c_idx, sym in enumerate(row):
                sname = f"{kname}Hint_{r_idx}_{c_idx}"
                r_cells.append(sname)
                item_defs.append(
                    f"""{sname}:
  foregroundStyle: {sname}Fg
  action: {{ symbol: {yq(sym)} }}

{sname}Fg:
  buttonStyleType: text
  text: {yq(sym)}
  fontSize: 18
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textAccent
"""
                )
            row_names.append("[" + ", ".join(r_cells) + "]")

        rows_yaml = "\n".join(f"    - {rn}" for rn in row_names)
        items_yaml = "\n".join(item_defs)

        t9_blocks.append(
            f"""{kname}:
  size: {{ width: '1/3' }}
  backgroundStyle: charKeyBg
  foregroundStyle: {kname}Label
  action: {{ character: '{digit}' }}
  swipeUpAction: {{ symbol: '{digit}' }}
  hintSymbolsGridStyle: {kname}Grid

{kname}Label:
  buttonStyleType: text
  text: {yq(label)}
  fontSize: {fsize}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

{kname}Grid:
  size: {{ width: 38, height: 40 }}
  spacing: {{ horizontal: 2, vertical: 2 }}
  insets: {{ top: 4, left: 4, bottom: 4, right: 4 }}
  selected: {{ row: 0, col: 0 }}
  moveStep: {{ horizontal: 24, vertical: 24 }}
  moveThreshold: 8
  backgroundStyle: hintPanelBg
  selectedBackgroundStyle: hintSelectedBg
  symbolRows:
{rows_yaml}

{items_yaml}"""
        )

    if schema_v == 2:
        dynamic_bottom_and_split = f"""
keySelectPinyin:
  size: {{ width: '1/3' }}
  backgroundStyle: charKeyBg
  foregroundStyle: keySelectPinyinLabel
  action: none
  swipeUpAction: {{ shortcut: '#方案切换' }}
  preediting:
    action: {{ shortcut: '#重输' }}
    swipeUpAction: {{ shortcut: '#candidateFilterPanelToggle' }}

keySelectPinyinLabel:
  buttonStyleType: text
  text: '选拼音'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

spaceButton:
  size: {{ width: '2/3' }}
  backgroundStyle: charKeyBg
  foregroundStyle: spaceIdleLabel
  action: space
  preediting:
    foregroundStyle: spaceSelectLabel

spaceIdleLabel:
  buttonStyleType: text
  text: '空格'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

spaceSelectLabel:
  buttonStyleType: text
  text: '选定'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

kaomojiSplitButton:
  size: {{ height: '1/4' }}
  backgroundStyle: charKeyBg
  foregroundStyle: kaomojiIconFg
  action: {{ keyboardType: kaomoji }}
  swipeUpAction: {{ keyboardType: emojis }}
  preediting:
    foregroundStyle: splitLabel
    action: {{ character: "'" }}
    swipeUpAction: ~
"""
    else:
        dynamic_bottom_and_split = f"""
keySelectPinyin:
  size: {{ width: '1/3' }}
  backgroundStyle: charKeyBg
  foregroundStyle: keySelectPinyinLabel
  action: none
  preeditStateAction: {{ shortcut: '#重输' }}
  swipeUpAction: {{ shortcut: '#方案切换' }}

keySelectPinyinLabel:
  buttonStyleType: text
  text: '选拼音'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

spaceButton:
  size: {{ width: '2/3' }}
  backgroundStyle: charKeyBg
  foregroundStyle: spaceIdleLabel
  action: space
  notification:
    - spacePreeditChangedNotification

spacePreeditChangedNotification:
  notificationType: preeditChanged
  backgroundStyle: charKeyBg
  foregroundStyle: spaceSelectLabel
  action: space

spaceIdleLabel:
  buttonStyleType: text
  text: '空格'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

spaceSelectLabel:
  buttonStyleType: text
  text: '选定'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

kaomojiSplitButton:
  size: {{ height: '1/4' }}
  backgroundStyle: charKeyBg
  foregroundStyle: kaomojiIconFg
  action: {{ keyboardType: kaomoji }}
  preeditStateAction: {{ character: "'" }}
  swipeUpAction: {{ keyboardType: emojis }}
  notification:
    - kaomojiPreeditChangedNotification

kaomojiPreeditChangedNotification:
  notificationType: preeditChanged
  backgroundStyle: charKeyBg
  foregroundStyle: splitLabel
  action: {{ character: "'" }}
"""

    body = f"""
keyboardLayout:
  - VStack:
      style: colLeftStyle
      subviews:
        - Cell: key123
        - Cell: keySymbolic
        - Cell: keyABC
  - VStack:
      style: colCenterStyle
      subviews:
        - HStack:
            style: centerRowStyle
            subviews:
              - Cell: t9Key1
              - Cell: t9Key2
              - Cell: t9Key3
        - HStack:
            style: centerRowStyle
            subviews:
              - Cell: t9Key4
              - Cell: t9Key5
              - Cell: t9Key6
        - HStack:
            style: centerRowStyle
            subviews:
              - Cell: t9Key7
              - Cell: t9Key8
              - Cell: t9Key9
        - HStack:
            style: centerRowStyle
            subviews:
              - Cell: keySelectPinyin
              - Cell: spaceButton
  - VStack:
      style: colRightStyle
      subviews:
        - Cell: backspaceButton
        - Cell: kaomojiSplitButton
        - Cell: enterButton

colLeftStyle:
  size: {{ width: '1/5' }}

colCenterStyle:
  size: {{ width: '3/5' }}

colRightStyle:
  size: {{ width: '1/5' }}

centerRowStyle:
  size: {{ height: '1/4' }}

key123:
  size: {{ height: '1/4' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: key123Label
  action: {{ keyboardType: numeric }}

key123Label:
  buttonStyleType: text
  text: '123'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

keySymbolic:
  size: {{ height: '1/4' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: keySymbolicLabel
  action: {{ keyboardType: symbolic }}

keySymbolicLabel:
  buttonStyleType: text
  text: '#@¥'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

keyABC:
  size: {{ height: '2/4' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: keyABCLabel
  action: {{ keyboardType: alphabetic }}
  swipeUpAction: {{ shortcut: '#中英切换' }}

keyABCLabel:
  buttonStyleType: text
  text: 'ABC'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

{"".join(t9_blocks)}
{dynamic_bottom_and_split}
kaomojiIconFg:
  buttonStyleType: fileImage
  contentMode: scaleAspectFit
  insets: {{ top: {kaomoji_v}, left: {kaomoji_h}, bottom: {kaomoji_v}, right: {kaomoji_h} }}
  normalImage: {{ file: icons, image: kaomojiIcon }}
  highlightImage: {{ file: icons, image: kaomojiIcon }}

splitLabel:
  buttonStyleType: text
  text: '分隔'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
{enter_and_backspace_styles(f_func, f_icon, schema_v, is_t9_or_cn=True)}"""
    return header + body


def build_alphabetic(mode: str, is_landscape: bool, schema_v: int) -> str:
    p = PALETTES[mode]
    preedit_h = 20 if is_landscape else 24
    toolbar_h = 38 if is_landscape else 44
    kb_h = 162 if is_landscape else 220
    f_letter = 20.5 if is_landscape else 23.5
    f_func = 15 if is_landscape else 17
    f_icon = 19 if is_landscape else 22

    header = shared_header_and_areas(
        p, preedit_h, toolbar_h, kb_h, schema_v,
        is_t9=False, is_landscape=is_landscape,
        need_accent=True, need_hint_panel=True, need_hint_selected=False,
    )

    row1 = list("qwertyuiop")
    row2 = list("asdfghjkl")
    row3 = list("zxcvbnm")

    key_defs = []

    def add_letter(ch: str, width_expr: str, bounds_yaml: str = ""):
        u = ch.upper()
        if schema_v == 2:
            key_defs.append(
                f"""{ch}Button:
  size: {{ width: '{width_expr}' }}{bounds_yaml}
  backgroundStyle: charKeyBg
  foregroundStyle: {ch}LowerFg
  action: {{ symbol: '{ch}' }}
  hintStyle: {ch}Hint
  uppercased:
    foregroundStyle: {ch}UpperFg
    action: {{ symbol: '{u}' }}
    hintStyle: {ch}UpperHint

{ch}LowerFg:
  buttonStyleType: text
  text: '{ch}'
  fontSize: {f_letter}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

{ch}UpperFg:
  buttonStyleType: text
  text: '{u}'
  fontSize: {f_letter}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

{ch}Hint:
  size: {{ width: 48, height: 54 }}
  backgroundStyle: hintPanelBg
  foregroundStyle: {ch}HintFg

{ch}HintFg:
  buttonStyleType: text
  text: '{ch}'
  fontSize: 30
  fontWeight: regular
  normalColor: *textPrimary

{ch}UpperHint:
  size: {{ width: 48, height: 54 }}
  backgroundStyle: hintPanelBg
  foregroundStyle: {ch}UpperHintFg

{ch}UpperHintFg:
  buttonStyleType: text
  text: '{u}'
  fontSize: 30
  fontWeight: regular
  normalColor: *textPrimary
"""
            )
        else:
            key_defs.append(
                f"""{ch}Button:
  size: {{ width: '{width_expr}' }}{bounds_yaml}
  backgroundStyle: charKeyBg
  foregroundStyle: {ch}LowerFg
  uppercasedStateForegroundStyle: {ch}UpperFg
  action: {{ symbol: '{ch}' }}
  uppercasedStateAction: {{ symbol: '{u}' }}
  hintStyle: {ch}Hint

{ch}LowerFg:
  buttonStyleType: text
  text: '{ch}'
  fontSize: {f_letter}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

{ch}UpperFg:
  buttonStyleType: text
  text: '{u}'
  fontSize: {f_letter}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

{ch}Hint:
  size: {{ width: 48, height: 54 }}
  backgroundStyle: hintPanelBg
  foregroundStyle: {ch}HintFg

{ch}HintFg:
  buttonStyleType: text
  text: '{u}'
  fontSize: 30
  fontWeight: regular
  normalColor: *textPrimary
"""
            )

    for ch in row1:
        add_letter(ch, "1/10")
    for ch in row2:
        if ch == "a":
            add_letter(ch, "15/100", "\n  bounds: { alignment: right, width: '10/15' }")
        elif ch == "l":
            add_letter(ch, "15/100", "\n  bounds: { alignment: left, width: '10/15' }")
        else:
            add_letter(ch, "1/10")
    for ch in row3:
        add_letter(ch, "1/10")

    def subviews_yaml(names):
        return "\n".join(f"        - Cell: {n}" for n in names)

    if schema_v == 2:
        shift_and_enter = f"""
shiftButton:
  size: {{ width: '15/100' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: shiftIcon
  action: shift
  uppercased:
    backgroundStyle: charKeyBg
    foregroundStyle: shiftFillIcon
  capsLocked:
    backgroundStyle: charKeyBg
    foregroundStyle: capsLockIcon

alphaEnterButton:
  size: {{ width: '25/100' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: enterNormalLabel
  action: enter
  states:
    - when:
        returnKeyType: [1, 2, 3, 4, 5, 6, 7, 8, 9, 11]
      backgroundStyle: accentKeyBg
      foregroundStyle: enterAccentLabel
    - when:
        returnKeyEnabled: false
      disabled: true
      backgroundStyle: funcKeyBg
      foregroundStyle: enterDisabledLabel

enterDisabledLabel:
  buttonStyleType: text
  text: '$returnKeyType'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textDisabled
  highlightColor: *textDisabled
"""
    else:
        shift_and_enter = """
shiftButton:
  size: { width: '15/100' }
  backgroundStyle: funcKeyBg
  foregroundStyle: shiftIcon
  uppercasedStateForegroundStyle: shiftFillIcon
  capsLockedStateForegroundStyle: capsLockIcon
  action: shift

alphaEnterButton:
  size: { width: '25/100' }
  backgroundStyle: funcKeyBg
  foregroundStyle: enterNormalLabel
  action: enter
  notification:
    - alphaEnterReturnKeyTypeNotification

alphaEnterReturnKeyTypeNotification:
  notificationType: returnKeyType
  returnKeyType: [1, 2, 3, 4, 5, 6, 7, 8, 9, 11]
  backgroundStyle: accentKeyBg
  foregroundStyle: enterAccentLabel
"""

    body = f"""
keyboardLayout:
  - HStack:
      subviews:
{subviews_yaml([c + 'Button' for c in row1])}
  - HStack:
      subviews:
{subviews_yaml([c + 'Button' for c in row2])}
  - HStack:
      subviews:
        - Cell: shiftButton
{subviews_yaml([c + 'Button' for c in row3])}
        - Cell: alphaBackspaceButton
  - HStack:
      subviews:
        - Cell: key123
        - Cell: keyBackPinyin
        - Cell: alphaSpaceButton
        - Cell: alphaEnterButton

{"".join(key_defs)}
{shift_and_enter}
shiftIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: shift, android: arrow_upward }}
  fontSize: {f_icon}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

shiftFillIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: shift.fill, android: arrow_upward }}
  fontSize: {f_icon}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

capsLockIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: capslock.fill, android: keyboard_capslock }}
  fontSize: {f_icon}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

alphaBackspaceButton:
  size: {{ width: '15/100' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: alphaBackspaceIcon
  action: backspace
  repeatAction: backspace

alphaBackspaceIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: delete.left, android: backspace }}
  highlightSystemImageName: {{ ios: delete.left.fill, android: backspace }}
  fontSize: {f_icon}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

key123:
  size: {{ width: '15/100' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: key123Label
  action: {{ keyboardType: numeric }}

key123Label:
  buttonStyleType: text
  text: '123'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

keyBackPinyin:
  size: {{ width: '15/100' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: keyBackPinyinLabel
  action: {{ keyboardType: pinyin }}

keyBackPinyinLabel:
  buttonStyleType: text
  text: '拼音'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

alphaSpaceButton:
  size: {{ width: '45/100' }}
  backgroundStyle: charKeyBg
  foregroundStyle: alphaSpaceLabel
  action: space

alphaSpaceLabel:
  buttonStyleType: text
  text: 'space'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

enterNormalLabel:
  buttonStyleType: text
  text: '$returnKeyType'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

enterAccentLabel:
  buttonStyleType: text
  text: '$returnKeyType'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textAccent
  highlightColor: *textAccent
"""
    return header + body


def build_numeric(mode: str, is_landscape: bool, schema_v: int) -> str:
    p = PALETTES[mode]
    preedit_h = 20 if is_landscape else 24
    toolbar_h = 38 if is_landscape else 44
    kb_h = 162 if is_landscape else 220
    f_num = 20.5 if is_landscape else 23
    f_func = 15 if is_landscape else 17
    f_icon = 19 if is_landscape else 22

    header = shared_header_and_areas(
        p, preedit_h, toolbar_h, kb_h, schema_v,
        is_t9=False, is_landscape=is_landscape,
        need_accent=True, need_hint_panel=False, need_hint_selected=False,
    )

    num_defs = []
    for d in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"]:
        num_defs.append(
            f"""numKey{d}:
  size: {{ width: '1/3' }}
  backgroundStyle: charKeyBg
  foregroundStyle: numKey{d}Label
  action: {{ symbol: '{d}' }}

numKey{d}Label:
  buttonStyleType: text
  text: '{d}'
  fontSize: {f_num}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
"""
        )

    body = f"""
keyboardLayout:
  - VStack:
      style: colLeftStyle
      subviews:
        - Cell: numericSymbolsList
        - Cell: keySymbolic
  - VStack:
      style: colCenterStyle
      subviews:
        - HStack:
            style: centerRowStyle
            subviews:
              - Cell: numKey1
              - Cell: numKey2
              - Cell: numKey3
        - HStack:
            style: centerRowStyle
            subviews:
              - Cell: numKey4
              - Cell: numKey5
              - Cell: numKey6
        - HStack:
            style: centerRowStyle
            subviews:
              - Cell: numKey7
              - Cell: numKey8
              - Cell: numKey9
        - HStack:
            style: centerRowStyle
            subviews:
              - Cell: keyReturn
              - Cell: numKey0
              - Cell: keyDot
  - VStack:
      style: colRightStyle
      subviews:
        - Cell: backspaceButton
        - Cell: keyAt
        - Cell: enterButton

colLeftStyle:
  size: {{ width: '1/5' }}

colCenterStyle:
  size: {{ width: '3/5' }}

colRightStyle:
  size: {{ width: '1/5' }}

centerRowStyle:
  size: {{ height: '1/4' }}

numericSymbolsList:
  type: numericSymbols
  size: {{ height: '3/4' }}
  insets: {{ top: 4, left: 4, bottom: 4, right: 4 }}
  displaySeparatorLine: true
  separatorLineColor: *separatorColor
  backgroundStyle: funcKeyBg
  cellStyle: sideSymCellStyle

sideSymCellStyle:
  insets: {{ left: 2, right: 2 }}
  backgroundStyle: sideSymCellBg
  foregroundStyle: sideSymCellFg

sideSymCellBg:
  buttonStyleType: geometry
  cornerRadius: 4
  normalColor: '#00000000'
  highlightColor: *charKeyBg

sideSymCellFg:
  buttonStyleType: text
  fontSize: 17
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

keySymbolic:
  size: {{ height: '1/4' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: keySymbolicLabel
  action: {{ keyboardType: symbolic }}

keySymbolicLabel:
  buttonStyleType: text
  text: '#@¥'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

{"".join(num_defs)}
keyReturn:
  size: {{ width: '1/3' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: keyReturnLabel
  action: returnPrimaryKeyboard

keyReturnLabel:
  buttonStyleType: text
  text: '返回'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

keyDot:
  size: {{ width: '1/3' }}
  backgroundStyle: charKeyBg
  foregroundStyle: keyDotLabel
  action: {{ symbol: '.' }}

keyDotLabel:
  buttonStyleType: text
  text: '.'
  fontSize: {f_num}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

keyAt:
  size: {{ height: '1/4' }}
  backgroundStyle: charKeyBg
  foregroundStyle: keyAtLabel
  action: {{ symbol: '@' }}
  swipeUpAction: {{ symbol: ' ' }}

keyAtLabel:
  buttonStyleType: text
  text: '@'
  fontSize: 18
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
{enter_and_backspace_styles(f_func, f_icon, schema_v, is_t9_or_cn=False)}"""
    return header + body


def build_symbolic(mode: str, is_landscape: bool, schema_v: int) -> str:
    p = PALETTES[mode]
    preedit_h = 20 if is_landscape else 24
    toolbar_h = 38 if is_landscape else 44
    kb_h = 162 if is_landscape else 220
    f_func = 15 if is_landscape else 17
    f_icon = 19 if is_landscape else 22

    header = shared_header_and_areas(
        p, preedit_h, toolbar_h, kb_h, schema_v,
        is_t9=False, is_landscape=is_landscape,
        need_accent=False, need_hint_panel=False, need_hint_selected=False,
    )

    if schema_v == 2:
        lock_block = f"""
symLockButton:
  size: {{ width: '1/5' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: unlockIcon
  action: symbolicKeyboardLockStateToggle
  states:
    - when: {{ symbolicKeyboardLocked: true }}
      backgroundStyle: charKeyBg
      foregroundStyle: lockIcon

lockIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: lock.fill, android: lock }}
  fontSize: {f_icon - 1}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
"""
    else:
        lock_block = f"""
symLockButton:
  size: {{ width: '1/5' }}
  backgroundStyle: funcKeyBg
  foregroundStyle:
    - styleName: lockIcon
      conditionKey: $symbolicKeyboardLockState
      conditionValue: true
    - styleName: unlockIcon
      conditionKey: $symbolicKeyboardLockState
      conditionValue: false
  action: symbolicKeyboardLockStateToggle

lockIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: lock.fill, android: lock }}
  fontSize: {f_icon - 1}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
"""

    body = f"""
keyboardLayout:
  - HStack:
      style: symGridRowStyle
      subviews:
        - Cell: symCategoryList
        - Cell: symSubGrid
  - HStack:
      style: symBottomRowStyle
      subviews:
        - Cell: keyReturn
        - Cell: key123
        - Cell: symSpaceButton
        - Cell: symLockButton
        - Cell: symBackspaceButton

symGridRowStyle:
  size: {{ height: '3/4' }}

symBottomRowStyle:
  size: {{ height: '1/4' }}

symCategoryList:
  type: classifiedSymbols
  size: {{ width: '1/5' }}
  insets: {{ top: 4, left: 4, bottom: 4, right: 4 }}
  maximumRow: 5
  backgroundStyle: funcKeyBg
  cellStyle: symCatCellStyle
  dataSource: symCategories

symCatCellStyle:
  insets: {{ left: 2, right: 2 }}
  backgroundStyle: symCellBg
  foregroundStyle: symCatCellFg

symSubGrid:
  type: subClassifiedSymbols
  size: {{ width: '4/5' }}
  insets: {{ top: 4, left: 4, bottom: 4, right: 4 }}
  displaySeparatorLine: true
  separatorLineColor: *separatorColor
  maximumRow: 4
  maximumColumn: 5
  backgroundStyle: charKeyBg
  cellStyle: symSubCellStyle

symSubCellStyle:
  backgroundStyle: symCellBg
  foregroundStyle: symSubCellFg

symCellBg:
  buttonStyleType: geometry
  cornerRadius: 4
  normalColor: '#00000000'
  highlightColor: *pinyinHighlightBg

symCatCellFg:
  buttonStyleType: text
  fontSize: 15
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

symSubCellFg:
  buttonStyleType: text
  fontSize: 17
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
  badgeFontSize: 9
  badgeNormalColor: *textMuted
  badgeHighlightColor: *textPrimary

symCategories: ['常用', '中文', '英文', '数学', '序号', '箭头']
常用: ['，', '。', '？', '！', '、', '：', '；', '“', '”', '（', '）', '……', '—', '～', '·', '@', '#', '¥', '%', '&']
中文: ['，', '。', '？', '！', '、', '：', '；', '‘', '’', '“', '”', '（', '）', '《', '》', '【', '】', '「', '」', '『', '』', '——', '……', '～', '·']
英文: [',', '.', '?', '!', ':', ';', '"', "'", '(', ')', '[', ']', '{{', '}}', '<', '>', '/', '\\\\', '|', '_', '-', '~', '`', '$', '^']
数学: ['+', '-', '×', '÷', '=', '≠', '≈', '±', '<', '>', '≤', '≥', '%', '‰', '°', '℃', '√', '∞', 'π', '∑']
序号: ['①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧', '⑨', '⑩', '⒈', '⒉', '⒊', '⒋', '⒌', 'Ⅰ', 'Ⅱ', 'Ⅲ', 'Ⅳ', 'Ⅴ']
箭头: ['→', '←', '↑', '↓', '↗', '↘', '↙', '↖', '↔', '↕', '⇒', '⇐', '⇑', '⇓', '➜', '➤', '✓', '✕', '★', '☆']

keyReturn:
  size: {{ width: '1/5' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: keyReturnLabel
  action: returnPrimaryKeyboard

keyReturnLabel:
  buttonStyleType: text
  text: '返回'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

key123:
  size: {{ width: '1/5' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: key123Label
  action: {{ keyboardType: numeric }}

key123Label:
  buttonStyleType: text
  text: '123'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

symSpaceButton:
  size: {{ width: '1/5' }}
  backgroundStyle: charKeyBg
  foregroundStyle: symSpaceLabel
  action: space

symSpaceLabel:
  buttonStyleType: text
  text: '空格'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
{lock_block}
unlockIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: lock.open, android: lock_open }}
  fontSize: {f_icon - 1}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

symBackspaceButton:
  size: {{ width: '1/5' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: symBackspaceIcon
  action: backspace
  repeatAction: backspace

symBackspaceIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: delete.left, android: backspace }}
  highlightSystemImageName: {{ ios: delete.left.fill, android: backspace }}
  fontSize: {f_icon}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
"""
    return header + body


def build_kaomoji(mode: str, is_landscape: bool, schema_v: int) -> str:
    p = PALETTES[mode]
    preedit_h = 20 if is_landscape else 24
    toolbar_h = 38 if is_landscape else 44
    kb_h = 162 if is_landscape else 220
    f_func = 15 if is_landscape else 17
    f_icon = 19 if is_landscape else 22

    header = shared_header_and_areas(
        p, preedit_h, toolbar_h, kb_h, schema_v,
        is_t9=False, is_landscape=is_landscape,
        need_accent=False, need_hint_panel=False, need_hint_selected=False,
    )

    body = f"""
keyboardLayout:
  - HStack:
      style: kaoGridRowStyle
      subviews:
        - Cell: kaoCategoryList
        - Cell: kaoSubGrid
  - HStack:
      style: kaoBottomRowStyle
      subviews:
        - Cell: keyReturn
        - Cell: keyEmoji
        - Cell: kaoSpaceButton
        - Cell: kaoBackspaceButton

kaoGridRowStyle:
  size: {{ height: '3/4' }}

kaoBottomRowStyle:
  size: {{ height: '1/4' }}

kaoCategoryList:
  type: classifiedSymbols
  size: {{ width: '1/5' }}
  insets: {{ top: 4, left: 4, bottom: 4, right: 4 }}
  maximumRow: 5
  backgroundStyle: funcKeyBg
  cellStyle: kaoCatCellStyle
  dataSource: kaoCategories

kaoCatCellStyle:
  insets: {{ left: 2, right: 2 }}
  backgroundStyle: kaoCellBg
  foregroundStyle: kaoCatCellFg

kaoSubGrid:
  type: subClassifiedSymbols
  size: {{ width: '4/5' }}
  insets: {{ top: 4, left: 4, bottom: 4, right: 4 }}
  displaySeparatorLine: true
  separatorLineColor: *separatorColor
  maximumRow: 4
  maximumColumn: 3
  backgroundStyle: charKeyBg
  cellStyle: kaoSubCellStyle

kaoSubCellStyle:
  backgroundStyle: kaoCellBg
  foregroundStyle: kaoSubCellFg

kaoCellBg:
  buttonStyleType: geometry
  cornerRadius: 4
  normalColor: '#00000000'
  highlightColor: *pinyinHighlightBg

kaoCatCellFg:
  buttonStyleType: text
  fontSize: 15
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

kaoSubCellFg:
  buttonStyleType: text
  fontSize: 15
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

kaoCategories: ['常用', '开心', '卖萌', '无奈', '委屈', '动作']
常用: ['^_^', '^-^', '^_−☆', '(*^▽^*)', '(｡ì _ í｡)', '(T_T)', '(>_<)', '(・ω・)ノ', '¯\\\\_(ツ)_/¯', '(￣▽￣)', 'o(╥﹏╥)o', '(ง •̀_•́)ง']
开心: ['(*^▽^*)', '(≧▽≦)', '(o^^o)', '(⌒▽⌒)', 'ヽ(✿ﾟ▽ﾟ)ノ', '٩(˃̶͈̀௰˂̶͈́)و', '♪(´▽｀)', '(*ˉ︶ˉ*)', '(๑˃̵ᴗ˂̵)و']
卖萌: ['(｡･ω･｡)', '(・ω・)', '(๑• . •๑)', '(=^･ω･^=)', '(ฅ´ω`ฅ)', '(´･ω･`)', '(⁎⁍̴̛ᴗ⁍̴̛⁎)', '(˶‾᷄ ⁻̫ ‾᷅˵)', '( ˘ ³˘)♥']
无奈: ['¯\\\\_(ツ)_/¯', '(￣_￣|||)', '(-_-;)', '(¬_¬)', '(°_°)', '(;´д｀)', '(⊙_⊙;)', '(ー_ー)!!', '┐(´д`)┌']
委屈: ['(T_T)', '(；д；)', 'o(╥﹏╥)o', '(ಥ_ಥ)', '(｡•́︿•̀｡)', '(´;ω;`)', '(ノД`)', '(つД`)ノ', '(இдஇ; )']
动作: ['(・ω・)ノ', '(ง •̀_•́)ง', '(=ﾟωﾟ)ﾉ', '(づ￣ ³￣)づ', '(╯°□°）╯︵ ┻━┻', '┬─┬ノ( º _ ºノ)', 'm(_ _)m', '✧٩(ˊωˋ*)و✧', '(☞ﾟ∀ﾟ)☞']

keyReturn:
  size: {{ width: '1/5' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: keyReturnLabel
  action: returnPrimaryKeyboard

keyReturnLabel:
  buttonStyleType: text
  text: '返回'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

keyEmoji:
  size: {{ width: '1/5' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: keyEmojiIcon
  action: {{ keyboardType: emojis }}

keyEmojiIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: face.smiling, android: sentiment_satisfied }}
  fontSize: {f_icon}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

kaoSpaceButton:
  size: {{ width: '2/5' }}
  backgroundStyle: charKeyBg
  foregroundStyle: kaoSpaceLabel
  action: space

kaoSpaceLabel:
  buttonStyleType: text
  text: '空格'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

kaoBackspaceButton:
  size: {{ width: '1/5' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: kaoBackspaceIcon
  action: backspace
  repeatAction: backspace

kaoBackspaceIcon:
  buttonStyleType: systemImage
  systemImageName: {{ ios: delete.left, android: backspace }}
  highlightSystemImageName: {{ ios: delete.left.fill, android: backspace }}
  fontSize: {f_icon}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
"""
    return header + body


def build_config_yaml(schema_v: int) -> str:
    ver_line = "schemaVersion: 2\n" if schema_v == 2 else ""
    name = "iOS 26 原生九宫格" if schema_v == 2 else "iOS 26 原生九宫格 (v1兼容)"
    return f"""{ver_line}name: {name}
author: Antigravity

pinyin:
  phone:
    portrait: pinyinPortrait
    landscape: pinyinLandscape
  pad:
    portrait: pinyinLandscape
    landscape: pinyinLandscape
    floating: pinyinPortrait

alphabetic:
  phone:
    portrait: alphabeticPortrait
    landscape: alphabeticLandscape
  pad:
    portrait: alphabeticLandscape
    landscape: alphabeticLandscape
    floating: alphabeticPortrait

numeric:
  phone:
    portrait: numericPortrait
    landscape: numericLandscape
  pad:
    portrait: numericLandscape
    landscape: numericLandscape
    floating: numericPortrait

symbolic:
  phone:
    portrait: symbolicPortrait
    landscape: symbolicLandscape
  pad:
    portrait: symbolicLandscape
    landscape: symbolicLandscape
    floating: symbolicPortrait

kaomoji:
  phone:
    portrait: kaomojiPortrait
    landscape: kaomojiLandscape
  pad:
    portrait: kaomojiLandscape
    landscape: kaomojiLandscape
    floating: kaomojiPortrait
"""


def build_readme(schema_v: int) -> str:
    edition = "Schema v2（适用于元书 TestFlight 4.0.0(713+) 及后续 v2 正式版）" if schema_v == 2 else "Schema v1 通用兼容版（适用于元书商店 2.2.3，并支持在 4.0.0+ 自动迁移升级）"
    return f"""iOS 26 原生九宫格（T9）皮肤 — {edition}

一、特点
1. 严格按照 iOS 26 原生中文九宫格（T9）1:1 像素级复刻：
   - 5 列等宽布局，经典 5pt 圆角与 1pt 底部立体边
   - 顶部双行候选栏：上行 29pt 横向拼音音节条（t9HorizontalSymbols）+ 0.5pt 分隔线，下行 47pt 横向候选栏与首选圆角白底胶囊
   - 待机态与打字态无缝切换：空格↔选定、^^颜文字↔分隔、发送↔确认
   - 完整配套浅色 / 深色双主题，以及英文 26 键、数字九宫格、分类符号、颜文字 5 套键盘

二、推荐设置（还原截图效果）
1. 输入方案：在「RIME - 方案列表管理」中启用并置顶「中文九键（雾凇·九宫格 / t9）」方案
2. 内嵌输入：在「键盘设置」中开启「内嵌输入模式」，预编辑文本直接显示在输入框内，键盘顶部仅保留拼音条与候选栏
3. 候选注释：在「键盘设置 - 候选文字」中关闭「候选 Comment」，呈现纯净原生候选栏
4. 1 键标点候选（还原原生 iOS 顺序）：将随附的 t9.custom.yaml 放入元书 Rime/ 目录并点击「重新部署」，按下 1 键（,｡?!）即可直接弹出「， 。 ？ ！ …… ～ # ： 、 “”」候选（取代默认的 1 @ . / : _ - #）
5. iOS 26 透明底座：默认已启用 alpha 01 透明底座（#D0D3DB01 / #1B1B1D01），自动贴合传统实色底板与 iOS 26 液态玻璃圆角底座

三、按键快捷操作
- 1~9 键：点击输入 T9 编码，上划直出数字 1~9，长按弹出对应标点/字母网格
- ^^ 键：待机点击进入原生颜文字面板，上划打开 Emoji，打字时变为「分隔」输入分词符 '
- ABC 键：点击切换英文 26 键，上划快速中英切换
- 选拼音：打字时点击重输，待机上划切换方案
"""


def generate_skin(target_dir: Path, schema_v: int, copy_assets_from: Path | None = None):
    target_dir.mkdir(parents=True, exist_ok=True)
    (target_dir / "light").mkdir(exist_ok=True)
    (target_dir / "dark").mkdir(exist_ok=True)

    (target_dir / "config.yaml").write_text(build_config_yaml(schema_v), encoding="utf-8")
    (target_dir / "README.md").write_text(build_readme(schema_v), encoding="utf-8")

    builders = {
        "pinyinPortrait.yaml": (build_pinyin_t9, False),
        "pinyinLandscape.yaml": (build_pinyin_t9, True),
        "alphabeticPortrait.yaml": (build_alphabetic, False),
        "alphabeticLandscape.yaml": (build_alphabetic, True),
        "numericPortrait.yaml": (build_numeric, False),
        "numericLandscape.yaml": (build_numeric, True),
        "symbolicPortrait.yaml": (build_symbolic, False),
        "symbolicLandscape.yaml": (build_symbolic, True),
        "kaomojiPortrait.yaml": (build_kaomoji, False),
        "kaomojiLandscape.yaml": (build_kaomoji, True),
    }

    for mode in ("light", "dark"):
        for fname, (fn, is_land) in builders.items():
            content = fn(mode, is_land, schema_v)
            (target_dir / mode / fname).write_text(content, encoding="utf-8")

    if copy_assets_from is not None and copy_assets_from != target_dir:
        for rel in ("demo.png", "light/resources", "dark/resources"):
            src = copy_assets_from / rel
            dst = target_dir / rel
            if src.is_dir():
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
            elif src.is_file():
                shutil.copy2(src, dst)


def package_cskin(skin_dir: Path, out_cskin: Path):
    """
    Package skin_dir into out_cskin following official hamster-skin-skill/scripts/package_skin.sh:
    Every archive entry MUST be nested inside a single top-level directory named after the skin
    (e.g. 'iOS26-T9/config.yaml', 'iOS26-T9/light/pinyinPortrait.yaml', ...).
    """
    skin_name = skin_dir.name
    for req in ("config.yaml", "demo.png", "README.md"):
        if not (skin_dir / req).exists():
            raise FileNotFoundError(f"Missing required skin file: {skin_dir / req}")

    with zipfile.ZipFile(out_cskin, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in sorted(skin_dir.rglob("*")):
            if p.is_file():
                if any(part.startswith(".") for part in p.relative_to(skin_dir).parts):
                    continue
                rel = f"{skin_name}/{p.relative_to(skin_dir).as_posix()}"
                zf.write(p, arcname=rel)
    print(f"Packaged {out_cskin} ({out_cskin.stat().st_size:,} bytes) [root folder: {skin_name}/]")


def main():
    generate_skin(SKIN_V2_DIR, schema_v=2)
    generate_skin(SKIN_V1_DIR, schema_v=1, copy_assets_from=SKIN_V2_DIR)

    # Parse-verify every YAML in both editions
    for d in (SKIN_V2_DIR, SKIN_V1_DIR):
        cfg = yaml.safe_load((d / "config.yaml").read_text(encoding="utf-8"))
        assert "pinyin" in cfg
        for mode in ("light", "dark"):
            for p in sorted((d / mode).glob("*.yaml")):
                yaml.safe_load(p.read_text(encoding="utf-8"))
    print("Generated and YAML-parsed both v2 and v1-compat skin directories cleanly.")

    if "--package" in sys.argv:
        version = ""
        if "--version" in sys.argv:
            idx = sys.argv.index("--version")
            if idx + 1 < len(sys.argv):
                version = sys.argv[idx + 1].strip()
        suffix = f"_{version}" if version else ""

        if ASSETS_DEMO.exists() and not (SKIN_V2_DIR / "demo.png").exists():
            shutil.copy2(ASSETS_DEMO, SKIN_V2_DIR / "demo.png")
        generate_skin(SKIN_V1_DIR, schema_v=1, copy_assets_from=SKIN_V2_DIR)

        RELEASES_DIR.mkdir(parents=True, exist_ok=True)
        package_cskin(SKIN_V2_DIR, RELEASES_DIR / f"{SKIN_V2_NAME}{suffix}.cskin")
        package_cskin(SKIN_V1_DIR, RELEASES_DIR / f"{SKIN_V1_NAME}{suffix}.cskin")

        for yname in ("wanxiang_t9i.custom.yaml", "wanxiang_t9.custom.yaml", "t9.custom.yaml"):
            patch_src = ROOT / "rime" / yname
            if patch_src.exists():
                shutil.copy2(patch_src, RELEASES_DIR / yname)
        lua_src = ROOT / "rime" / "lua" / "ios_t9_punct.lua"
        if lua_src.exists():
            shutil.copy2(lua_src, RELEASES_DIR / "ios_t9_punct.lua")


if __name__ == "__main__":
    main()
