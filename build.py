#!/usr/bin/env python3
from __future__ import annotations
"""
Build, validate, and package the 1:1 pixel-accurate iOS 26 Native T9 skin
for Yuanshu / Hamster Input Method (.cskin) using Schema v2.

Declares `schemaVersion: 2` and uses native v2 `states`, `preediting`,
`uppercased`, `capsLocked`, `returnKeyEnabled`, and `disabled` blocks.
Packages a single .cskin archive wrapped in a top-level 'iOS原生九键/' directory
as required by Yuanshu's importer.
"""

import shutil
import sys
import zipfile
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent
SKIN_DIR_NAME = "iOS26-T9"
SKIN_DISPLAY_NAME = "iOS原生九键"
SKIN_DIR = ROOT / SKIN_DIR_NAME
RELEASES_DIR = ROOT / "releases"
ASSETS_DEMO = ROOT / "assets" / "demo.png"

PALETTES = {
    "light": {
        # Alpha 01 lets iOS 26 Liquid Glass rounded keyboard platter show through
        # while showing native #D0D3DB in classic apps like WeChat.
        "keyboardBg": "#D0D3DB01",
        "dividerColor": "#0000000A",
        "charKeyBg": "#FFFFFF",
        "charKeyHighlight": "#E2E4E9",
        "charKeyLowerEdge": "#00000000",
        "funcKeyBg": "#FFFFFF",
        "funcKeyHighlight": "#E2E4E9",
        "funcKeyLowerEdge": "#00000000",
        "accentKeyBg": "#007AFF",
        "accentKeyHighlight": "#0062CC",
        "accentKeyLowerEdge": "#00000000",
        "disabledKeyBg": "#C5C6CA",
        "disabledKeyLowerEdge": "#00000000",
        "textPrimary": "#000000",
        "textAccent": "#FFFFFF",
        "textMuted": "#5A606B",
        "textDisabled": "#7F838C",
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
        "disabledKeyBg": "#FFFFFF14",
        "disabledKeyLowerEdge": "#00000033",
        "textPrimary": "#FFFFFF",
        "textAccent": "#FFFFFF",
        "textMuted": "#AEAEB2",
        "textDisabled": "#8E8E93",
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
    is_t9: bool = False,
    is_landscape: bool = False,
    need_accent: bool = False,
    need_hint_panel: bool = False,
    need_hint_selected: bool = False,
    numeric_top_spacer: bool = False,
) -> str:
    top_strip_h = 24 if is_landscape else 32
    cand_row_h = toolbar_h - top_strip_h
    cand_font = 17.5 if is_landscape else 20
    pinyin_font = 15 if is_landscape else 17
    cand_inset_v = 4 if is_landscape else 7
    cand_inset_b = 5 if is_landscape else 8
    key_inset_v = 2.5 if is_landscape else 3.5
    key_inset_h = 2.5 if is_landscape else 3.0

    optional_styles = []
    if is_t9:
        optional_styles.append(
            """topDividerStripBg:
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
  cornerRadius: 8
  normalColor: *accentKeyBg
  highlightColor: *accentKeyHighlight
  normalLowerEdgeColor: *accentKeyLowerEdge
  highlightLowerEdgeColor: *accentKeyLowerEdge
  lowerEdgeHeight: 1

disabledKeyBg:
  buttonStyleType: geometry
  insets: {{ top: {key_inset_v}, left: {key_inset_h}, bottom: {key_inset_v}, right: {key_inset_h} }}
  cornerRadius: 8
  normalColor: *disabledKeyBg
  highlightColor: *disabledKeyBg
  normalLowerEdgeColor: *disabledKeyLowerEdge
  highlightLowerEdgeColor: *disabledKeyLowerEdge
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
  disabled: true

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
  backgroundStyle: transparentBg
  disabled: true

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
    elif numeric_top_spacer:
        toolbar_block = f"""
toolbarStyle:
  backgroundStyle: areaBg

toolbarLayout:
  - HStack:
      style: topStripRowStyle
      subviews:
        - Cell: toolbarTopSpacer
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

toolbarTopSpacer:
  backgroundStyle: transparentBg
  disabled: true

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
  backgroundStyle: transparentBg
  disabled: true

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
        - Cell: toolbarTopSpacer
  - HStack:
      style: candidateRowStyle
      subviews:
        - Cell: horizontalCandidatesCell
        - Cell: candidateVertDivider
        - Cell: expandFilterBtn
"""
    else:
        toolbar_block = """
toolbarStyle:
  backgroundStyle: areaBg

toolbarLayout:
  - HStack:
      subviews:
        - Cell: toolbarMenuBtn
        - Cell: toolbarSpacer
        - Cell: toolbarDismissBtn

toolbarMenuBtn:
  size: { width: 42 }
  backgroundStyle: transparentBg
  foregroundStyle: toolbarMenuIcon
  action: { shortcut: '#keyboardMenu' }

toolbarMenuIcon:
  buttonStyleType: systemImage
  systemImageName: { ios: line.3.horizontal, android: menu }
  fontSize: 16
  fontWeight: regular
  normalColor: *textMuted
  highlightColor: *textPrimary

toolbarSpacer:
  backgroundStyle: transparentBg
  disabled: true

toolbarDismissBtn:
  size: { width: 42 }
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

    return f"""# iOS 26 Native T9 Skin for Yuanshu / Hamster
preeditHeight: {preedit_h}
toolbarHeight: {toolbar_h}
keyboardHeight: {kb_h}

_palette:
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
  disabledKeyBg: &disabledKeyBg '{p["disabledKeyBg"]}'
  disabledKeyLowerEdge: &disabledKeyLowerEdge '{p["disabledKeyLowerEdge"]}'
  textPrimary: &textPrimary '{p["textPrimary"]}'
  textAccent: &textAccent '{p["textAccent"]}'
  textMuted: &textMuted '{p["textMuted"]}'
  textDisabled: &textDisabled '{p["textDisabled"]}'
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
  cornerRadius: 8
  normalColor: *charKeyBg
  highlightColor: *charKeyHighlight
  normalLowerEdgeColor: *charKeyLowerEdge
  highlightLowerEdgeColor: *charKeyLowerEdge
  lowerEdgeHeight: 1

funcKeyBg:
  buttonStyleType: geometry
  insets: {{ top: {key_inset_v}, left: {key_inset_h}, bottom: {key_inset_v}, right: {key_inset_h} }}
  cornerRadius: 8
  normalColor: *funcKeyBg
  highlightColor: *funcKeyHighlight
  normalLowerEdgeColor: *funcKeyLowerEdge
  highlightLowerEdgeColor: *funcKeyLowerEdge
  lowerEdgeHeight: 1

keyStrikeAnim:
  animationType: transform
  holdUntilRelease: true
  completePressOnTap: true
  duration: 24
  releaseDuration: 55
  timing: easeOut
  releaseTiming: [0.22, 1.12, 0.36, 1]
  positionUnit: point
  endPosition: {{ x: 0, y: 1.8 }}
  endScale: 0.97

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
  backgroundCornerRadius: 8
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
  backgroundStyle: candidateVertDividerBg
  disabled: true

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
  highlightColor: *textMuted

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


def enter_and_backspace_styles(font_size: float, icon_size: float, is_t9_or_cn: bool = True) -> str:
    preedit_block = ""
    confirm_label = ""
    if is_t9_or_cn:
        preedit_block = """  preediting:
    backgroundStyle: funcKeyBg
    foregroundStyle: enterConfirmLabel
    disabled: false
"""
        confirm_label = f"""
enterConfirmLabel:
  buttonStyleType: text
  text: '确认'
  fontSize: {font_size}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
"""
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
  states:
    - when: {{ returnKeyType: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11] }}
      backgroundStyle: accentKeyBg
      foregroundStyle: enterAccentLabel
    - when: {{ returnKeyEnabled: false }}
      backgroundStyle: disabledKeyBg
      foregroundStyle: enterDisabledLabel
      disabled: true
{preedit_block}{confirm_label}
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
  highlightColor: *textDisabled
"""


def build_pinyin_t9(mode: str, is_landscape: bool) -> str:
    p = PALETTES[mode]
    preedit_h = 20 if is_landscape else 24
    toolbar_h = 62 if is_landscape else 84
    kb_h = 162 if is_landscape else 220
    f_func = 15 if is_landscape else 17
    f_t9 = 15.5 if is_landscape else 17.5
    f_punct = 15 if is_landscape else 16.5
    f_icon = 19 if is_landscape else 22
    kaomoji_v = 13 if is_landscape else 20
    kaomoji_h = 36 if is_landscape else 28

    header = shared_header_and_areas(
        p, preedit_h, toolbar_h, kb_h,
        is_t9=True, is_landscape=is_landscape,
        need_accent=True, need_hint_panel=True, need_hint_selected=True,
    )

    t9_specs = [
        ("t9Key1", ",｡?!", "1", f_punct, ["，", "。", "？", "！", "……", "～", "#", "：", "、", "“”", "《》"]),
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

        if kname == "t9Key1":
            xs = (0.428, 0.475, 0.539, 0.584) if is_landscape else (0.37, 0.455, 0.57, 0.653)
            fg_ref = "[t9Key1FgComma, t9Key1FgPeriod, t9Key1FgQuestion, t9Key1FgExclam]"
            label_yaml = f"""t9Key1FgComma:
  buttonStyleType: text
  text: '，'
  fontSize: {fsize}
  fontWeight: regular
  center: {{ x: {xs[0]}, y: 0.5 }}
  normalColor: *textPrimary
  highlightColor: *textPrimary

t9Key1FgPeriod:
  buttonStyleType: text
  text: '。'
  fontSize: {fsize}
  fontWeight: regular
  center: {{ x: {xs[1]}, y: 0.5 }}
  normalColor: *textPrimary
  highlightColor: *textPrimary

t9Key1FgQuestion:
  buttonStyleType: text
  text: '？'
  fontSize: {fsize}
  fontWeight: regular
  center: {{ x: {xs[2]}, y: 0.5 }}
  normalColor: *textPrimary
  highlightColor: *textPrimary

t9Key1FgExclam:
  buttonStyleType: text
  text: '！'
  fontSize: {fsize}
  fontWeight: regular
  center: {{ x: {xs[3]}, y: 0.5 }}
  normalColor: *textPrimary
  highlightColor: *textPrimary"""
        else:
            fg_ref = f"{kname}Label"
            label_yaml = f"""{kname}Label:
  buttonStyleType: text
  text: {yq(label)}
  fontSize: {fsize}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary"""

        t9_blocks.append(
            f"""{kname}:
  size: {{ width: '1/3' }}
  backgroundStyle: charKeyBg
  foregroundStyle: {fg_ref}
  action: {{ character: '{digit}' }}
  swipeUpAction: {{ symbol: '{digit}' }}
  hintSymbolsGridStyle: {kname}Grid

{label_yaml}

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
keySelectPinyin:
  size: {{ width: '1/3' }}
  backgroundStyle: charKeyBg
  foregroundStyle: keySelectPinyinLabel
  action: none
  swipeUpAction: {{ shortcut: '#方案切换' }}
  swipeDownAction: {{ shortcut: '#重输' }}
  preediting:
    action: {{ sendKeys: 'Tab' }}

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
  action: {{ keyboardType: emojis }}
  swipeUpAction: {{ keyboardType: kaomoji }}
  preediting:
    foregroundStyle: splitLabel
    action: {{ character: "'" }}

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
{enter_and_backspace_styles(f_func, f_icon, is_t9_or_cn=True)}"""
    return header + body


def build_alphabetic(mode: str, is_landscape: bool) -> str:
    p = PALETTES[mode]
    preedit_h = 20 if is_landscape else 24
    toolbar_h = 38 if is_landscape else 44
    kb_h = 162 if is_landscape else 220
    f_letter = 20.5 if is_landscape else 23.5
    f_func = 15 if is_landscape else 17
    f_icon = 19 if is_landscape else 22

    header = shared_header_and_areas(
        p, preedit_h, toolbar_h, kb_h,
        is_t9=False, is_landscape=is_landscape,
        need_accent=True, need_hint_panel=True, need_hint_selected=False,
    )

    row1 = list("qwertyuiop")
    row2 = list("asdfghjkl")
    row3 = list("zxcvbnm")

    key_defs = []

    def add_letter(ch: str, width_expr: str, bounds_yaml: str = ""):
        u = ch.upper()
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
        - Cell: alphaSpaceButton
        - Cell: alphaEnterButton

{"".join(key_defs)}
shiftButton:
  size: {{ width: '15/100' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: shiftIcon
  action: shift
  uppercased:
    foregroundStyle: shiftFillIcon
  capsLocked:
    foregroundStyle: capsLockIcon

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
  size: {{ width: '25/100' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: key123Label
  action: {{ keyboardType: abcNumeric }}
  swipeUpAction: {{ keyboardType: pinyin }}

key123Label:
  buttonStyleType: text
  text: '123'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

alphaSpaceButton:
  size: {{ width: '50/100' }}
  backgroundStyle: charKeyBg
  foregroundStyle: alphaSpaceLabel
  action: space

alphaSpaceLabel:
  buttonStyleType: text
  text: ''
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

alphaEnterButton:
  size: {{ width: '25/100' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: enterNormalLabel
  action: enter
  states:
    - when: {{ returnKeyType: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11] }}
      backgroundStyle: accentKeyBg
      foregroundStyle: enterAccentLabel
    - when: {{ returnKeyEnabled: false }}
      backgroundStyle: disabledKeyBg
      foregroundStyle: enterDisabledLabel
      disabled: true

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

enterDisabledLabel:
  buttonStyleType: text
  text: '$returnKeyType'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textDisabled
  highlightColor: *textDisabled
"""
    return header + body


def build_numeric(mode: str, is_landscape: bool) -> str:
    p = PALETTES[mode]
    preedit_h = 20 if is_landscape else 24
    toolbar_h = 62 if is_landscape else 84
    kb_h = 162 if is_landscape else 220
    f_num = 20.5 if is_landscape else 23
    f_func = 15 if is_landscape else 17
    f_punct = 16 if is_landscape else 18
    f_icon = 19 if is_landscape else 22

    header = shared_header_and_areas(
        p, preedit_h, toolbar_h, kb_h,
        is_t9=False, is_landscape=is_landscape,
        need_accent=True, need_hint_panel=True, need_hint_selected=True,
        numeric_top_spacer=True,
    )

    num_defs = []
    for d in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"]:
        num_defs.append(
            f"""numKey{d}:
  size: {{ width: '1/3' }}
  backgroundStyle: charKeyBg
  foregroundStyle: numKey{d}Label
  action: {{ symbol: '{d}' }}
  preediting:
    action:
      combine:
        - space
        - {{ symbol: '{d}' }}

numKey{d}Label:
  buttonStyleType: text
  text: '{d}'
  fontSize: {f_num}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
"""
        )

    # Long-press grid for ., : key matching native iOS 26 numeric punctuation candidates
    punct_rows = [[".", ",", ":", "-", "/"], ["%", "¥", "$", "@", "#", "^"]]
    punct_row_names = []
    punct_item_defs = []
    for r_idx, row in enumerate(punct_rows):
        r_cells = []
        for c_idx, sym in enumerate(row):
            sname = f"numPunctHint_{r_idx}_{c_idx}"
            r_cells.append(sname)
            punct_item_defs.append(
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
        punct_row_names.append("[" + ", ".join(r_cells) + "]")
    punct_rows_yaml = "\n".join(f"    - {rn}" for rn in punct_row_names)
    punct_items_yaml = "\n".join(punct_item_defs)

    body = f"""
keyboardLayout:
  - VStack:
      style: colLeftStyle
      subviews:
        - Cell: keyPinyin
        - Cell: keySymbolic
        - Cell: keyABC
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
              - Cell: keyNumPunct
              - Cell: numKey0
              - Cell: numSpaceButton
  - VStack:
      style: colRightStyle
      subviews:
        - Cell: backspaceButton
        - Cell: keyMore
        - Cell: enterButton

colLeftStyle:
  size: {{ width: '1/5' }}

colCenterStyle:
  size: {{ width: '3/5' }}

colRightStyle:
  size: {{ width: '1/5' }}

centerRowStyle:
  size: {{ height: '1/4' }}

keyPinyin:
  size: {{ height: '1/4' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: keyPinyinLabel
  action: {{ keyboardType: pinyin }}

keyPinyinLabel:
  buttonStyleType: text
  text: '拼音'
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

keyABCLabel:
  buttonStyleType: text
  text: 'ABC'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

{"".join(num_defs)}
keyNumPunct:
  size: {{ width: '1/3' }}
  backgroundStyle: charKeyBg
  foregroundStyle: keyNumPunctLabel
  action: {{ character: '.' }}
  swipeUpAction: {{ symbol: ',' }}
  swipeDownAction: {{ symbol: ':' }}
  hintSymbolsGridStyle: numPunctGrid
  preediting:
    action:
      combine:
        - space
        - {{ character: '.' }}

keyNumPunctLabel:
  buttonStyleType: text
  text: '.,:'
  fontSize: {f_punct}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

numPunctGrid:
  size: {{ width: 38, height: 40 }}
  spacing: {{ horizontal: 2, vertical: 2 }}
  insets: {{ top: 4, left: 4, bottom: 4, right: 4 }}
  selected: {{ row: 0, col: 0 }}
  moveStep: {{ horizontal: 24, vertical: 24 }}
  moveThreshold: 8
  backgroundStyle: hintPanelBg
  selectedBackgroundStyle: hintSelectedBg
  symbolRows:
{punct_rows_yaml}

{punct_items_yaml}
numSpaceButton:
  size: {{ width: '1/3' }}
  backgroundStyle: charKeyBg
  foregroundStyle: numSpaceLabel
  action: space

numSpaceLabel:
  buttonStyleType: text
  text: '空格'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

keyMore:
  size: {{ height: '1/4' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: keyMoreLabel
  action: {{ keyboardType: symbolic }}
  swipeUpAction: {{ symbol: '@' }}

keyMoreLabel:
  buttonStyleType: text
  text: '更多'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary
{enter_and_backspace_styles(f_func, f_icon, is_t9_or_cn=False)}"""
    return header + body


def build_kaomoji(mode: str, is_landscape: bool) -> str:
    p = PALETTES[mode]
    preedit_h = 20 if is_landscape else 24
    toolbar_h = 38 if is_landscape else 44
    kb_h = 162 if is_landscape else 220
    f_func = 15 if is_landscape else 17
    f_icon = 19 if is_landscape else 22

    header = shared_header_and_areas(
        p, preedit_h, toolbar_h, kb_h,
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


def build_abc_symbols_layout(
    mode: str,
    is_landscape: bool,
    row1: list[str],
    row2: list[str],
    row3_puncts: list[str],
    toggle_label: str,
    toggle_target: str,
    back_label: str = "ABC",
    back_target: str = "alphabetic",
    back_swipe_up: str | None = "pinyin",
    row3_side_w: str = "15/100",
    row3_punct_w: str = "14/100",
) -> str:
    """Shared builder for iOS 26 4-row numeric/symbolic layouts (ABC->123, #+=, #@¥)."""
    p = PALETTES[mode]
    preedit_h = 20 if is_landscape else 24
    toolbar_h = 38 if is_landscape else 44
    kb_h = 162 if is_landscape else 220
    f_sym = 19 if is_landscape else 22
    f_punct = 19 if is_landscape else 22
    f_func = 15 if is_landscape else 17
    f_icon = 19 if is_landscape else 22

    header = shared_header_and_areas(
        p, preedit_h, toolbar_h, kb_h,
        is_t9=False, is_landscape=is_landscape,
        need_accent=True, need_hint_panel=True, need_hint_selected=False,
    )

    key_defs = []

    def add_sym_key(name: str, ch: str, width: str, fsize: float):
        key_defs.append(
            f"""{name}:
  size: {{ width: '{width}' }}
  backgroundStyle: charKeyBg
  foregroundStyle: {name}Fg
  action: {{ symbol: {yq(ch)} }}
  hintStyle: {name}Hint

{name}Fg:
  buttonStyleType: text
  text: {yq(ch)}
  fontSize: {fsize}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

{name}Hint:
  size: {{ width: 48, height: 54 }}
  backgroundStyle: hintPanelBg
  foregroundStyle: {name}HintFg

{name}HintFg:
  buttonStyleType: text
  text: {yq(ch)}
  fontSize: 30
  fontWeight: regular
  normalColor: *textPrimary
"""
        )

    r1_names = []
    for i, ch in enumerate(row1):
        nm = f"symR1_{i}"
        r1_names.append(nm)
        add_sym_key(nm, ch, "1/10", f_sym)

    r2_names = []
    for i, ch in enumerate(row2):
        nm = f"symR2_{i}"
        r2_names.append(nm)
        add_sym_key(nm, ch, "1/10", f_sym)

    r3_names = []
    for i, ch in enumerate(row3_puncts):
        nm = f"symR3_{i}"
        r3_names.append(nm)
        add_sym_key(nm, ch, row3_punct_w, f_punct)

    def subviews_yaml(names):
        return "\n".join(f"        - Cell: {n}" for n in names)

    swipe_line = f"\n  swipeUpAction: {{ keyboardType: {back_swipe_up} }}" if back_swipe_up else ""

    body = f"""
keyboardLayout:
  - HStack:
      subviews:
{subviews_yaml(r1_names)}
  - HStack:
      subviews:
{subviews_yaml(r2_names)}
  - HStack:
      subviews:
        - Cell: keyToggleMode
{subviews_yaml(r3_names)}
        - Cell: alphaBackspaceButton
  - HStack:
      subviews:
        - Cell: keyBackMode
        - Cell: alphaSpaceButton
        - Cell: alphaEnterButton

{"".join(key_defs)}
keyToggleMode:
  size: {{ width: '{row3_side_w}' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: keyToggleModeLabel
  action: {{ keyboardType: {toggle_target} }}

keyToggleModeLabel:
  buttonStyleType: text
  text: {yq(toggle_label)}
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

alphaBackspaceButton:
  size: {{ width: '{row3_side_w}' }}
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

keyBackMode:
  size: {{ width: '25/100' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: keyBackModeLabel
  action: {{ keyboardType: {back_target} }}{swipe_line}

keyBackModeLabel:
  buttonStyleType: text
  text: {yq(back_label)}
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

alphaSpaceButton:
  size: {{ width: '50/100' }}
  backgroundStyle: charKeyBg
  foregroundStyle: alphaSpaceLabel
  action: space

alphaSpaceLabel:
  buttonStyleType: text
  text: ''
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textPrimary
  highlightColor: *textPrimary

alphaEnterButton:
  size: {{ width: '25/100' }}
  backgroundStyle: funcKeyBg
  foregroundStyle: enterNormalLabel
  action: enter
  states:
    - when: {{ returnKeyType: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11] }}
      backgroundStyle: accentKeyBg
      foregroundStyle: enterAccentLabel
    - when: {{ returnKeyEnabled: false }}
      backgroundStyle: disabledKeyBg
      foregroundStyle: enterDisabledLabel
      disabled: true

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

enterDisabledLabel:
  buttonStyleType: text
  text: '$returnKeyType'
  fontSize: {f_func}
  fontWeight: regular
  normalColor: *textDisabled
  highlightColor: *textDisabled
"""
    return header + body


def build_symbolic(mode: str, is_landscape: bool) -> str:
    return build_abc_symbols_layout(
        mode,
        is_landscape,
        row1=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
        row2=["-", "/", ":", ";", "(", ")", "$", "@", "“", "”"],
        row3_puncts=["。", "，", "、", "？", "！", "."],
        toggle_label="#+=",
        toggle_target="cnSymbolic",
        back_label="拼音",
        back_target="pinyin",
        back_swipe_up=None,
        row3_side_w="14/100",
        row3_punct_w="12/100",
    )


def build_cn_symbolic(mode: str, is_landscape: bool) -> str:
    return build_abc_symbols_layout(
        mode,
        is_landscape,
        row1=["[", "]", "{", "}", "#", "%", "^", "*", "+", "="],
        row2=["_", "\\", "|", "~", "<", ">", "¥", "€", "£", "•"],
        row3_puncts=["。", "，", "、", "？", "！", "."],
        toggle_label="123",
        toggle_target="symbolic",
        back_label="拼音",
        back_target="pinyin",
        back_swipe_up=None,
        row3_side_w="14/100",
        row3_punct_w="12/100",
    )


def build_abc_numeric(mode: str, is_landscape: bool) -> str:
    return build_abc_symbols_layout(
        mode,
        is_landscape,
        row1=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
        row2=["-", "/", ":", ";", "(", ")", "$", "&", "@", '"'],
        row3_puncts=[".", ",", "?", "!", "'"],
        toggle_label="#+=",
        toggle_target="abcSymbolic",
        back_label="ABC",
        back_target="alphabetic",
        back_swipe_up="pinyin",
        row3_side_w="15/100",
        row3_punct_w="14/100",
    )


def build_abc_symbolic(mode: str, is_landscape: bool) -> str:
    return build_abc_symbols_layout(
        mode,
        is_landscape,
        row1=["[", "]", "{", "}", "#", "%", "^", "*", "+", "="],
        row2=["_", "\\", "|", "~", "<", ">", "¥", "€", "£", "•"],
        row3_puncts=[".", ",", "?", "!", "'"],
        toggle_label="123",
        toggle_target="abcNumeric",
        back_label="ABC",
        back_target="alphabetic",
        back_swipe_up="pinyin",
        row3_side_w="15/100",
        row3_punct_w="14/100",
    )


def build_config_yaml() -> str:
    return """name: iOS原生九键
author: zyu0090
schemaVersion: 2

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

abcNumeric:
  phone:
    portrait: abcNumericPortrait
    landscape: abcNumericLandscape
  pad:
    portrait: abcNumericLandscape
    landscape: abcNumericLandscape
    floating: abcNumericPortrait

abcSymbolic:
  phone:
    portrait: abcSymbolicPortrait
    landscape: abcSymbolicLandscape
  pad:
    portrait: abcSymbolicLandscape
    landscape: abcSymbolicLandscape
    floating: abcSymbolicPortrait

cnSymbolic:
  phone:
    portrait: cnSymbolicPortrait
    landscape: cnSymbolicLandscape
  pad:
    portrait: cnSymbolicLandscape
    landscape: cnSymbolicLandscape
    floating: cnSymbolicPortrait
"""


def build_readme() -> str:
    return """iOS原生九键（T9）皮肤 — 元书输入法 Schema v2 版

一、特点
1. 严格按照 iOS 26 原生中文九宫格（T9）1:1 像素级复刻，原生 Schema v2（schemaVersion: 2）：
   - 5 列等宽布局，iOS 26 液态玻璃 8pt 圆角与浅色纯白键帽 / 深色半透明玻璃键帽
   - 顶部双行候选栏：上行 32pt 横向拼音音节条（t9HorizontalSymbols）+ 分隔线，下行 52pt 横向候选栏与首选圆角白底胶囊
   - 原生 v2 状态覆盖（preediting / states / uppercased / capsLocked / returnKeyEnabled）：
     空格↔选定、^^Emoji↔分隔、发送（空框自动置灰禁用 / 有内容蓝底高亮）↔确认
   - 完整配套浅色 / 深色双主题，涵盖中文九键、数字九宫格、ABC 26 键、ABC→123、123→#+=、九键 #@¥、#@¥→#+=、颜文字全套键盘

二、推荐设置（还原截图效果）
1. 输入方案：在「RIME - 方案列表管理」中启用并置顶万象九键（wanxiang_t9i）或雾凇九宫格（t9）
2. 内嵌输入：在「键盘设置」中开启「内嵌输入模式」，关闭「候选 Comment」，如手动调过高度请点「重置」
3. 符号栏：在「输入行为 - 中文九键符号设置」中清空默认符号并保存，按 1 键时顶部不再显示多余符号
4. 1 键原生标点体验：将配套的 ios_t9_punct.lua 放入 Rime/lua/、对应方案补丁放入 Rime/ 后重新部署

三、按键快捷操作
- 1-9 键：点击输入 T9 编码，上划直出数字 1-9，长按弹出对应标点/字母网格
- ^^ 键：待机点击直接打开 Emoji 面板，上划进入颜文字面板，打字时变为「分隔」输入分词符 '
- ABC 键：点击切换英文 26 键，上划快速中英切换
- 选拼音：打字时点击逐个切换下一个候选拼音（需配 ios_t9_punct.lua），下划重输，上划切换方案
"""


SKIP_ANIM_BUTTONS = {
    "toolbarTopStrip", "toolbarTopSpacer", "toolbarSpacer",
    "toolbarMenuBtn", "toolbarDismissBtn", "expandFilterBtn", "candidateVertDivider",
}


def attach_key_animation(yaml_text: str) -> str:
    """Attach keyStrikeAnim to every interactive keycap button (charKeyBg/funcKeyBg/accentKeyBg)."""
    data = yaml.safe_load(yaml_text)
    target_btns = {
        k for k, v in data.items()
        if isinstance(v, dict)
        and k not in SKIP_ANIM_BUTTONS
        and v.get("backgroundStyle") in ("charKeyBg", "funcKeyBg", "accentKeyBg")
        and v.get("type") is None
        and not v.get("disabled")
    }
    if not target_btns:
        return yaml_text

    out_lines = []
    in_target = False
    for line in yaml_text.splitlines():
        if line and not line.startswith(" ") and not line.startswith("#") and ":" in line:
            key_name = line.split(":", 1)[0].strip()
            in_target = key_name in target_btns
        out_lines.append(line)
        if in_target and line.startswith("  backgroundStyle:"):
            out_lines.append("  animation:")
            out_lines.append("    - keyStrikeAnim")
            in_target = False
    return "\n".join(out_lines) + ("\n" if yaml_text.endswith("\n") else "")


def generate_skin(target_dir: Path):
    target_dir.mkdir(parents=True, exist_ok=True)
    (target_dir / "light").mkdir(exist_ok=True)
    (target_dir / "dark").mkdir(exist_ok=True)

    (target_dir / "config.yaml").write_text(build_config_yaml(), encoding="utf-8")
    (target_dir / "README.md").write_text(build_readme(), encoding="utf-8")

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
        "abcNumericPortrait.yaml": (build_abc_numeric, False),
        "abcNumericLandscape.yaml": (build_abc_numeric, True),
        "abcSymbolicPortrait.yaml": (build_abc_symbolic, False),
        "abcSymbolicLandscape.yaml": (build_abc_symbolic, True),
        "cnSymbolicPortrait.yaml": (build_cn_symbolic, False),
        "cnSymbolicLandscape.yaml": (build_cn_symbolic, True),
    }

    for mode in ("light", "dark"):
        for fname, (fn, is_land) in builders.items():
            content = attach_key_animation(fn(mode, is_land))
            (target_dir / mode / fname).write_text(content, encoding="utf-8")


def package_cskin(skin_dir: Path, out_cskin: Path, archive_root: str = SKIN_DISPLAY_NAME):
    """
    Package skin_dir into out_cskin wrapped in a single top-level directory
    named after the skin display name (e.g. 'iOS原生九键/config.yaml').
    """
    for req in ("config.yaml", "demo.png", "README.md"):
        if not (skin_dir / req).exists():
            raise FileNotFoundError(f"Missing required skin file: {skin_dir / req}")

    with zipfile.ZipFile(out_cskin, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in sorted(skin_dir.rglob("*")):
            if p.is_file():
                if any(part.startswith(".") for part in p.relative_to(skin_dir).parts):
                    continue
                rel = f"{archive_root}/{p.relative_to(skin_dir).as_posix()}"
                zf.write(p, arcname=rel)
    print(f"Packaged {out_cskin} ({out_cskin.stat().st_size:,} bytes) [root folder: {archive_root}/]")


def main():
    generate_skin(SKIN_DIR)

    # Parse-verify every YAML
    cfg = yaml.safe_load((SKIN_DIR / "config.yaml").read_text(encoding="utf-8"))
    assert "pinyin" in cfg and cfg.get("schemaVersion") == 2
    for mode in ("light", "dark"):
        for p in sorted((SKIN_DIR / mode).glob("*.yaml")):
            yaml.safe_load(p.read_text(encoding="utf-8"))
    print("Generated and YAML-parsed Schema v2 iOS26-T9 skin cleanly.")

    if "--package" in sys.argv:
        version = ""
        if "--version" in sys.argv:
            idx = sys.argv.index("--version")
            if idx + 1 < len(sys.argv):
                version = sys.argv[idx + 1].strip()
        suffix = f"_{version}" if version else ""

        if ASSETS_DEMO.exists() and not (SKIN_DIR / "demo.png").exists():
            shutil.copy2(ASSETS_DEMO, SKIN_DIR / "demo.png")

        RELEASES_DIR.mkdir(parents=True, exist_ok=True)
        package_cskin(SKIN_DIR, RELEASES_DIR / f"{SKIN_DIR_NAME}{suffix}.cskin", archive_root=SKIN_DISPLAY_NAME)

        for yname in ("wanxiang_t9i.custom.yaml", "wanxiang_t9.custom.yaml", "t9.custom.yaml"):
            patch_src = ROOT / "rime" / yname
            if patch_src.exists():
                shutil.copy2(patch_src, RELEASES_DIR / yname)
        lua_src = ROOT / "rime" / "lua" / "ios_t9_punct.lua"
        if lua_src.exists():
            shutil.copy2(lua_src, RELEASES_DIR / "ios_t9_punct.lua")


if __name__ == "__main__":
    main()
