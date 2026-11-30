# PyInstaller one-folder build. Include Playwright's Node driver/browser metadata
# and CustomTkinter assets so the installed EXE does not depend on Python.
# -*- mode: python ; coding: utf-8 -*-
import os
from PyInstaller.utils.hooks import collect_all

ROOT = os.path.abspath(os.path.join(SPECPATH, '..'))
ctk_datas, ctk_bins, ctk_hidden = collect_all('customtkinter')
pw_datas, pw_bins, pw_hidden = collect_all('playwright')

analysis = Analysis(
    [os.path.join(ROOT, 'main.py')],
    pathex=[ROOT],
    binaries=ctk_bins + pw_bins,
    datas=[
        (os.path.join(ROOT, 'assets'), 'assets'),
        (os.path.join(ROOT, 'config'), 'config'),
    ] + ctk_datas + pw_datas,
    hiddenimports=ctk_hidden + pw_hidden + [
        'PIL._tkinter_finder', 'playwright.sync_api', 'bs4',
        'modules.hashtag_generator', 'modules.news_fetcher',
        'modules.pipeline', 'modules.facebook_publisher',
        'modules.photocard_downloader', 'modules.settings',
        'modules.browser_setup', 'database', 'logging_setup',
    ],
    excludes=[],
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz, analysis.scripts, [],
    exclude_binaries=True,
    name='OdhikarNewsAutoPublisher',
    icon=os.path.join(ROOT, 'assets', 'app_icon.ico'),
    console=False,
)
coll = COLLECT(exe, analysis.binaries, analysis.zipfiles, analysis.datas,
               name='OdhikarNewsAutoPublisher')
