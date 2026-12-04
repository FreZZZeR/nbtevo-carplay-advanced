#!/usr/bin/env python3
"""Writes CarPlayMenu_ALL_Texts.zip (the plugin's text database, TextDBFile in CarPlayMenu.manifest): one <language>.txt per HMI
language, lines "id=text"; 100000 is the language name. The ids are the textId of the textIdModels in CarPlayMenu.xml. English in
every language but Chinese (1.5.0, issues #6 / #24: simplified as tangshijiao's car-tested build had it, traditional for zh-TW); a text
missing there is English. Run by build.sh, which gives a second path for CarPlayMenu_ALL_Images.zip
(ImageDBFile: <imageId>.png, see IMAGES)."""
import os, sys, zipfile

TEXTS = {
    1: 'CarPlay Advanced Settings',
    # rows, in menu order (submenus indented)
    2: 'Full-screen CarPlay',
    5: 'CarPlay directions in HUD',
    18: 'HUD effects',
    19: 'Fill toward the turn',
    20: 'Blink near the turn',
    21: 'Effect colour',
    22: 'Orange',
    23: 'Grey',
    24: 'Black',
    34: 'HUD picture size',
    35: 'Auto',
    36: 'Compact HUD (126 x 77)',
    37: 'Large HUD (199 x 129)',
    25: 'HUD debug log',
    26: 'Car and HUD type',
    27: 'Automatic',
    28: 'BMW 6WA cluster',
    29: 'BMW 6WB cluster',
    30: 'BMW 6WB cluster + HUD',
    33: 'BMW 6WB, HUD only',
    31: 'MINI',
    32: 'Restart CarPlay',
    9: 'iDrive control',
    3: 'Enable knob tilts',
    10: 'Touchpad',
    4: 'Enable touchpad',
    11: 'Tap touchpad as click',
    12: 'Touchpad sensitivity',
    13: 'Low',
    14: 'Medium',
    15: 'High',
    7: 'Two fingers tap to back',
    16: 'Enable rotation as zoom',
    6: 'Restart to apply',
}
LANGS = ['de', 'en-UK', 'en-US', 'es-ES', 'es-US', 'fr-CA', 'fr-FR', 'it', 'nl-NL', 'pt', 'ru']
# Chinese head units: simplified (zh-CN, zh: the files tangshijiao's build used, shown in an F35's menu) and traditional (zh-TW)
ZH_HANS = {
    100000: '中文',
    1: 'CarPlay 高级设置',
    2: '全屏 CarPlay',
    5: '在仪表和 HUD 显示 CarPlay 导航',
    18: 'HUD 效果',
    19: '临近转弯填充',
    20: '接近转弯闪烁',
    21: '效果颜色',
    22: '橙色',
    23: '灰色',
    24: '白色',
    25: 'HUD 调试日志',
    26: '车型和 HUD 类型',
    27: '自动',
    28: 'BMW 6WA 仪表',
    29: 'BMW 6WB 仪表',
    30: 'BMW 6WB 仪表 + HUD',
    33: 'BMW 6WB，仅 HUD',
    31: 'MINI',
    32: '重启 CarPlay',
    9: 'iDrive 控制',
    3: '启用旋钮倾斜',
    10: '触控板',
    4: '启用触控板',
    11: '轻点触控板作为点击',
    12: '触控板灵敏度',
    13: '低',
    14: '中',
    15: '高',
    7: '双指轻点返回',
    16: '启用旋转缩放',
    6: '重启以应用',
}
ZH_HANT = {
    100000: '繁體中文',
    1: 'CarPlay 進階設定',
    2: '全螢幕 CarPlay',
    5: '在儀表和 HUD 顯示 CarPlay 導航',
    18: 'HUD 效果',
    19: '接近轉彎時填充',
    20: '接近轉彎時閃爍',
    21: '效果顏色',
    22: '橙色',
    23: '灰色',
    24: '白色',
    25: 'HUD 除錯日誌',
    26: '車型與 HUD 類型',
    27: '自動',
    28: 'BMW 6WA 儀表',
    29: 'BMW 6WB 儀表',
    30: 'BMW 6WB 儀表 + HUD',
    33: 'BMW 6WB，僅 HUD',
    31: 'MINI',
    32: '重新啟動 CarPlay',
    9: 'iDrive 控制',
    3: '啟用旋鈕傾斜',
    10: '觸控板',
    4: '啟用觸控板',
    11: '輕觸觸控板作為點擊',
    12: '觸控板靈敏度',
    13: '低',
    14: '中',
    15: '高',
    7: '雙指輕觸返回',
    16: '啟用旋轉縮放',
    6: '重新啟動以套用',
}
TRANSLATED = {'zh-CN': ZH_HANS, 'zh': ZH_HANS, 'zh-TW': ZH_HANT}


def body_for(lang):
    t = TRANSLATED.get(lang, {})
    return '100000=%s\n' % t.get(100000, 'English') + ''.join('%d=%s\n' % (k, t.get(k, TEXTS[k])) for k in sorted(TEXTS))


IMAGES = {56001: 'menu_icon.png'}     # imageId -> file in src/: the imageIdModels of CarPlayMenu.xml (the entry row's icon)


def write_images(out):
    here = os.path.dirname(os.path.abspath(__file__))
    with zipfile.ZipFile(out, 'w') as z:
        for image_id, name in sorted(IMAGES.items()):
            with open(os.path.join(here, name), 'rb') as f:
                z.writestr(zipfile.ZipInfo('%d.png' % image_id, (2026, 11, 11, 0, 0, 0)), f.read(), zipfile.ZIP_STORED)


def main(out, images_out=None):
    if images_out:
        write_images(images_out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for lang in LANGS + list(TRANSLATED):
            z.writestr(zipfile.ZipInfo('%s.txt' % lang, (2026, 11, 11, 0, 0, 0)), body_for(lang).encode('utf-8'), zipfile.ZIP_DEFLATED)


if __name__ == '__main__':
    main(*sys.argv[1:3])
