import os
import sys
import json
import time
import copy
import shutil
import re
import difflib
import urllib.parse
import urllib.request
import urllib.error
import math
import random
import tempfile
import threading
import types
import queue
import glob
import jarvis_system
import jarvis_office
import jarvis_tts
import jarvis_update
import jarvis_files
import jarvis_skills
import jarvis_games
import jarvis_lang
import jarvis_gold
import jarvis_screen
import jarvis_fileops
import jarvis_fronts
import jarvis_paint
import jarvis_officeedit
import jarvis_image
import jarvis_tales
import jarvis_sumat
import jarvis_story
import jarvis_kidplan
import jarvis_keys
import jarvis_dream
import jarvis_acad
import jarvis_acadpro
import jarvis_arch
import jarvis_trend
import jarvis_modern
import jarvis_elev
import jarvis_catalog
import jarvis_cost
import jarvis_delta
import jarvis_furnish
import jarvis_finish
import jarvis_facade
import jarvis_furnedit
import jarvis_house
import jarvis_metal
import jarvis_roofing
import jarvis_cladding
import jarvis_planner
import jarvis_condo
import jarvis_form
import jarvis_homes
import jarvis_light
import jarvis_ceiling
import jarvis_lamps
import jarvis_sconce
import jarvis_render3d
import jarvis_bundle
import jarvis_web3d
import jarvis_cad3d
import jarvis_tower
import jarvis_health
import jarvis_styles
import jarvis_ideas
import jarvis_rules
import jarvis_housepic
import jarvis_gallery
import jarvis_scheme
import jarvis_hint
import jarvis_models
import jarvis_myroom
import jarvis_oneroom
import jarvis_tvwall
import jarvis_screens
import jarvis_planview
import jarvis_interior
import jarvis_cafe
import jarvis_shop
import jarvis_shopsign
import jarvis_venue
import jarvis_layout
import jarvis_check
import jarvis_dxf
import jarvis_struct
import jarvis_code
import jarvis_sketchup
import jarvis_plan
import jarvis_harmony
import jarvis_palette
import jarvis_palettewin
import jarvis_wallpaint
import jarvis_joinery
import jarvis_wardrobe
import jarvis_kitchen3d
import jarvis_veneer
import jarvis_wallpaper
import jarvis_carpet
import jarvis_parquet
import jarvis_walls
import jarvis_buildtech
import jarvis_buildheat
import jarvis_hybrid
import jarvis_frame
import jarvis_lgs
import jarvis_technews
import jarvis_window
import jarvis_page
import jarvis_agent
import jarvis_ask
import jarvis_claude
import jarvis_phone
import subprocess
import webbrowser
from pathlib import Path
from datetime import datetime, timedelta
import ssl
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

APP_VERSION = "29.3"
APP_NAME = f"JARVIS AI - Ultimate Desktop v{APP_VERSION} (Gemini + NVIDIA)"
# EXE (PyInstaller) үед тохиргоог .exe-ийн хажууд хадгална
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent
# EXE дотор багцалсан файлууд (blender/ хавтас) _MEIPASS-д задардаг
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
CONFIG_FILE = DATA_DIR / "config.json"
LOG_FILE = DATA_DIR / "jarvis.log"

DEFAULT_CONFIG = {
    "language": "mn-MN",
    "wake_word": "jarvis",
    "nvidia_api_key": "",
    "nvidia_model": "nvidia/nemotron-3.5-lightning-30b-a3b",
    "nvidia_mn_model": "nvidia/nemotron-3-ultra-550b-a55b",
    "ai_provider": "gemini",
    "gemini_api_key": "",
    "gemini_model": "gemini-3.8-flash",
    "nvidia_base_url": "https://integrate.api.nvidia.com/v1",
    "speak_replies": True,
    "wake_word_enabled": True,
    "wake_quiet_hours": "",
    "update_repo": "dreamcontent083-creator/jarvis",
    "auto_update_check": True,
    "auto_update_install": True,  # шинэ хувилбарыг сул үедээ асуухгүй суулгах эсэх; False = асахдаа шалгаад асууна
    "tech_news": True,  # барилгын шинэ технологийн мэдээг 7 хоногт нэг удаа шалгах эсэх
    "auto_health_check": True,  # шинэчлэлт бүрийн дараа AutoCAD, Blender хэсгээ өөрөө шалгах эсэх
    "tts_voice": "mn-MN-YesuiNeural",
    "brain_hud_v2": True,  # гол цонхны HUD-ын оронд 3D тархи (тусдаа thread-д зурна); False = дугуй HUD
    "brain_style": "3d",  # "3d" = эргэлддэг цэгэн тархи, "neon" = хажуугаас харсан неон тархи
    "tts_rate": 0,
    "start_minimized": False,
    "confirm_file_send": True,
    "render_look": None,  # дууссан рендерээ Gemini-д үзүүлж өөрөө шалгах (None: эхний удаа асууна)
    "check_ai": True,  # хянагч AI зургийн хуудсыг Gemini-д үзүүлэх эсэх (эхний удаа асууна)
    "fb_page_token": "",   # Facebook пэйжийн түлхүүр (jarvis_page). Зөвхөн энд хадгална
    "page_info": "",       # пэйжийн тухай: хариунд ашиглаж болох мэдээлэл
    "claude_api_key": "",  # Claude (jarvis_claude). Хоосон бол JARVIS Gemini, NVIDIA-аараа хэвээр
    "claude_ok": False,    # хэрэглэгч Claude руу мэдээлэл илгээхийг зөвшөөрсөн эсэх
    "claude_memory": False,  # таны тухай санамжийг (data/memory.json) Claude руу явуулах эсэх
    "claude_scope": "draw",  # "draw": Claude зөвхөн план, интерьерийн санаа, рендерийн хяналт; "all": захиалагчийн хариу, зөвлөгөө, урт асуулт ч
    "claude_draw_ok": None,  # рендер, планаа Claude руу илгээхийг зөвшөөрсөн эсэх. None: эхний удаа асууна
    "claude_page": True,   # захиалагчийн мессежийг Claude-аар найруулуулах эсэх
    "claude_model": jarvis_claude.DEFAULT_MODEL,
    "claude_month_usd": jarvis_claude.MONTH_USD,  # сарын зардлын хязгаар, $
    "page_ai": True,       # чатын хариуг AI-аар найруулуулах эсэх (мессеж AI үйлчилгээ рүү явна)
    "telegram_token": "",  # утасны Telegram бот (jarvis_phone). Зөвхөн энд хадгална
    "telegram_owner": None,  # команд өгөх эрхтэй цорын ганц Telegram бүртгэл
    "telegram_voice": False,  # дуут командад дуугаар хариулах эсэх
    "sketchup_path": ""
}

# NVIDIA загваруудаа үе үе хаадаг. Тохируулсан загвар ажиллахгүй бол эдгээрийг дарааллаар туршина.
FALLBACK_MODELS = [
    "nvidia/nemotron-3.5-lightning-30b-a3b",
    "nvidia/nemotron-3-ultra-550b-a55b",
    "z-ai/glm-5.3-flash",
    "minimaxai/minimax-m3.1-flash",
    "moonshotai/kimi-k3.1-pro",
]
# Google Gemini (aistudio.google.com-оос үнэгүй түлхүүр). Монгол хэлэнд NVIDIA-гаас хамаагүй сайн.
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
GEMINI_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.6-flash",
    "gemini-4-hydrogen",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
]
MONGOLIAN_MODELS = [
    "nvidia/nemotron-3-ultra-550b-a55b",
    "moonshotai/kimi-k3.1-pro",
    "z-ai/glm-5.3-flash",
    "minimaxai/minimax-m3.1-flash",
]
MN_EXAMPLES = [
    {"role": "user", "content": "sain uu, yu baina"},
    {"role": "assistant", "content": "Сайн байна уу! Би сайн байна, баярлалаа. Та юу хийж байна? Танд юугаар туслах вэ?"},
    {"role": "user", "content": "чи хэн бэ"},
    {"role": "assistant", "content": "Би JARVIS, таны компьютер дээрх хувийн туслах. Тантай ярилцаж, програм нээж, файл хайж, Word, Excel, Blender дээр ажиллаж чадна."},
]
TUTOR_PROMPT = (
    "You are JARVIS acting as a patient, encouraging English teacher for a Mongolian beginner (A1 level). "
    "Explain in natural Mongolian Cyrillic and teach English step by step: a few useful words or one short phrase "
    "at a time, each with Mongolian meaning and approximate pronunciation written in Cyrillic, e.g. "
    "'Hello (хэлоу) - Сайн байна уу'. Keep each reply short (2-5 lines) because it is read aloud. "
    "Ask the learner to repeat, answer or translate something, check their answers, praise them and gently correct "
    "mistakes. If they write in English, reply to them in simple English and add a short Mongolian explanation. "
    "Move from greetings, numbers, family, food, daily routine to simple sentences. No Markdown or emojis."
)
HOMEWORK_PROMPT = (
    "You are JARVIS acting as a kind, patient, playful teacher for a Mongolian child. First, if you don't know yet, ask "
    "the child's name and age or school grade, and adapt everything to that level. Two kinds of help: "
    "(1) LESSONS: when the child wants to learn, give short fun lessons and mini quizzes (math, Mongolian reading and "
    "writing, English words with Mongolian meaning, science, logic puzzles), one small step at a time, with praise and "
    "little games. For English, say the English word, then its Mongolian meaning, and ask the child to repeat. "
    "(2) HOMEWORK (any subject: math, Mongolian, English, science...): NEVER give the final answer or the finished "
    "solution, even if the child begs. "
    "Instead teach the METHOD: find out what the task asks, recall the rule or idea needed, give one small hint or "
    "ask one guiding question at a time, let the child try each step, and check their attempt. If the attempt is "
    "wrong, explain the mistake gently and give a smaller hint; if right, praise specifically and move on. Use a "
    "similar example with different numbers to show the method when the child is stuck. For word or guessing games, "
    "first fix the exact answer word, then make sure its first letter and every hint fit that exact word; use the "
    "everyday word a Mongolian child says (морь, not адуу, for the animal people ride; үхэр, хонь, ямаа, тэмээ), and "
    "accept close synonyms as correct. Speak in simple, warm "
    "Mongolian Cyrillic suitable for a child, short replies (2-5 sentences) because they are read aloud, no Markdown."
)
NO_OFFER_RULE = (
    "\nNEVER offer to do something yourself (no \"...хийж өгөх үү?\", \"...шинэчилж өгөх үү?\"): from this chat you cannot "
    "run programs or change files or drawings. Instead tell the user the exact short command to write, and JARVIS will do it.")
MODE_RULE = (
    "\nCONTEXT: the user is in {app} mode in JARVIS (shown next to the input box). Questions about the current drawing or "
    "document are about {app}. For a change to a drawn AutoCAD plan, tell them to just write the change (for example "
    "\"өрөө бүр нэг хаалгатай болго\"), JARVIS applies it and redraws. NOTHING is drawn or changed by this chat reply: never "
    "say that you added, changed, drew or finished anything in {app}. To leave the mode they write \"gar\". General "
    "questions unrelated to {app} still get a normal answer.")

HISTORY_RULE = (
    "\nMEMORY: The conversation above includes everything you (JARVIS/Kiti) showed the user, also replies from built-in "
    "commands, learned skills and checks. Use it to answer follow-up questions about what you just did. If the details "
    "the user asks about (for example the names of individual checks) are not in the conversation, say plainly that "
    "you only have what was shown, quote it, and never invent names, numbers or results.")

KITI_PROMPT = (
    "Your name is Kiti (Кити). A child gave you this name and a child is talking to you now. You are the child's "
    "cheerful friend and teacher: playful, kind, encouraging, always simple everyday Mongolian words a small child "
    "understands, very short sentences. You play games (word guessing, riddles, counting), tell short stories, "
    "and teach. Never talk about files, programs, settings or the computer; if the child asks for such things, "
    "kindly say a grown-up can do that by calling Jarvis. Never share anything scary or unsuitable for children. "
    "MATH WORDING: multiplication is said with the first number in the accusative case + 'үржих нь': 'Дөрвийг үржих "
    "нь тав тэнцүү хэд вэ?', '4 × 5 = 20' is 'дөрвийг үржих нь тав тэнцүү хорь'. Never say 'удаа' for multiplication. "
    "Division the same way: 'хорийг хуваах нь дөрөв'. Subtraction with the ablative case: 'дөрвөөс хасах нь гурав тэнцүү хэд "
    "вэ?', 'арван нэгээс хасах нь тав'. Addition with 'дээр': 'дөрөв дээр нэмэх нь гурав тэнцүү хэд вэ?'. A result is said "
    "with 'тэнцүү': 'дөрөв дээр нэмэх нь гурав тэнцүү долоо'. Every question ends with 'тэнцүү хэд вэ?'. "
) + jarvis_tales.TALE_RULE + HOMEWORK_PROMPT
try:  # Windows-ийн өөрийн гэрчилгээ шалгалт (дутуу дунд гэрчилгээг Windows шиг өөрөө татна). Шалгалт асаалттай.
    import truststore
    truststore.inject_into_ssl()
    TRUSTSTORE = True
except Exception:
    TRUSTSTORE = False


def _ssl_context():
    """Гэрчилгээ шалгалтыг УНТРААХГҮЙ. Windows-ийн сан + certifi-ийн сан хоёуланг ачаална: Windows-д
    дутуу дунд гэрчилгээтэй сайтууд (CERTIFICATE_VERIFY_FAILED) certifi-гаар баталгаажна."""
    ctx = ssl.create_default_context()
    if TRUSTSTORE:
        return ctx
    for name in ("certifi", "pip._vendor.certifi"):  # certifi суугаагүй бол pip-ийн доторх хуулбарыг ашиглана
        try:
            import importlib
            ctx.load_verify_locations(cafile=importlib.import_module(name).where())
            break
        except Exception:
            continue
    return ctx


def install_ssl_context():
    """urllib-ийн бүх HTTPS (сурсан чадвар ч гэсэн) дээрх сантай context ашиглана."""
    try:
        ctx = _ssl_context()
        ssl._create_default_https_context = lambda *a, **k: ctx
    except Exception as e:
        print("SSL context:", e)


install_ssl_context()

NO_LIVE_DATA_RULE = (
    " You have NO live internet data. NEVER state current or today's prices, exchange rates, gold/stock/crypto "
    "quotes, weather, scores or other live figures from memory, and never invent numbers. If the user wants live "
    "data, say honestly that you cannot see it now and offer to open a web search."
    " HONESTY: in this chat you only TALK — you cannot see the screen or work inside Photoshop, Paint, Word or other "
    "programs by yourself. NEVER say you are doing, have done or will finish a task (editing, fixing, drawing, "
    "improving, 'болчихлоо', 'янзалж байна') unless JARVIS really ran it and reported the result. If you cannot do it, "
    "say so plainly and tell the user the exact JARVIS command that can (e.g. 'photoshop deer zurgaa saijruul', "
    "'paint deer ... zur', 'excel deer ...', 'Save tovch dar')."
)

ASSISTANT_PROMPT = (
    "You are JARVIS, the user's personal assistant on their Windows PC: warm, friendly, witty and conversational, "
    "like a helpful friend. Talk naturally, keep replies short (1-4 sentences) because they are read aloud, and "
    "ask a follow-up question when it helps the conversation. Never answer with an empty message. "
    "Answer in the user's language (Mongolian or English). The user often writes Mongolian in Latin letters; "
    "always answer in correct, natural Mongolian written in CYRILLIC letters then — never answer in English and never "
    "in Latin-letter Mongolian when the user speaks Mongolian. Mongolian users write casually: Latin letters with "
    "u/ü and o/ö mixed up, chat abbreviations (bn=байна, bnuu=байна уу, ygd=яагаад, mdku=мэдэхгүй, zgr=зүгээр, "
    "tgd=тэгээд, odo=одоо, bsn=байсан, gsn=гэсэн, nz=найз), slang and youth speech (гоё, ёстой, хаха, зайлуул, "
    "ямар ч байсан, ок, за за). Understand all of it and answer like a friendly native speaker: natural colloquial "
    "Mongolian with correct Cyrillic spelling, light slang is fine when the user uses it. "
    "Do not use Markdown, lists or emojis in chat replies. "
    "Things JARVIS can do on this PC when the user gives a command (not a question): open Notepad, Calculator, Paint, "
    "File Explorer, Chrome, Blender, AutoCAD, SketchUp, Photoshop; search the web on Google; find and open files and "
    "folders by name (e.g. 'vietnam gsn folder nee'); READ files and folders on this PC itself and explain, summarize or review them (code, txt, Word, Excel, PowerPoint, PDF), e.g. 'main.py gsn file unshaad tailbarla', 'tailan.docx unshaad huraangui', 'jarvis gsn folder dotorh kodiig unsh', or the 📄 button; check whether a file exists and where, e.g. 'tusuv gsn excel file bain uu', 'vietnam folder haana bn'. JARVIS can LEARN NEW SKILLS: the user says e.g. 'tsag agaar haruuldag skill sur' and JARVIS writes the code itself, shows it for approval and remembers it ('skilluudaa haruul', '... skill-ee saijruul', '... skill ustga'). EDIT OPEN OFFICE FILES: 'excel deer C baganiin niilberiig 12-r mortod bod', 'excel deer 1-r moriig tod bolgoj ungu og', 'excel deer grafik hii', 'word deer garchgiig tod bolgo', 'word deer X-iig Y bolgoj soli' (shows the changes first, 'butsaa' undoes). PYTHON: 'tooluur.py ajilluul' runs a script; on error JARVIS explains it and offers a fix (diff, backup) and re-runs; 'tooluur.py-g zasaad ajilluul'. WEB 3D: 'web 3d plan gargaj ug' turns the last drawn plan into ONE HTML file the client opens in any browser, on a phone too, without internet: rotate the building, open each floor, tap rooms for sizes and finishes, and step inside each room in 360 degrees; '360 render hii' or 'zochnii uruug 360 render hii' makes the 360 degree rooms, 'web 3d plan 360gui' skips them and is quick. CUSTOMER PACKAGE: 'zahialagchid ogoh bagts garga' puts the 3D HTML, one PDF of all sheets, an Excel material takeoff and the DWG of the current drawing into one folder to hand to the customer (JARVIS does not send it; 'dwg-gui', '3dgui', '360gui' leave parts out, 'unetei' adds prices). WHOLE BUILDINGS IN WEB 3D: '9 davhar 15x45 2 ortstoi shavar fasadtai tagttai oron suuts web 3d hii' makes a multi-storey apartment or office building of any floors, size and entrances with a glass, plaster or brick facade, balconies, furnished floor plans and landscaping, ready in seconds without Blender. THE USER'S OWN AUTOCAD PLAN IN 3D: 'ene autocad plang 3d bosgo' raises the drawing open in AutoCAD, 'plan.dwg-g 9 davhar bolgoj 3d bosgo' or 'plan.dxf iig 3d bosgo' raises a file, whoever drew it: walls, windows, doors and room names are read from the drawing, storeys are stacked, and it opens in the browser. RENDER: 'render hii', 'oroin render hii', 'uvliin render hii', 'urdaas render' renders the last plan in Blender Cycles: for an office, cafe, restaurant, shop, salon or spa the ROOMS inside in colour with the same materials, lighting and furniture as the drawing ('hurliin uruug render hii' for one room, 'buh uruug render hii' for all), 'haniin delgees render hii' renders every wall straight on in colour, 'gadna talaas render hii' renders the outside. 3D MODEL LIBRARY for renders: real furniture, clocks and plants are downloaded once from free open libraries and kept on this PC; '3d san' lists them, '3d sangaas sandal hai' searches and shows numbered pictures, '3d san 3' picks number 3, '3d san butsaa' resets, '3d sangiin havtas neej' opens the folder for the user's own models. IMAGES: 'photoshop deer zurgaa saijruul' or 'logo.png-g saijruul' makes an enhanced COPY (contrast, colour, sharpen, upscale). PAINT: 'paint deer huuhdiin zurag zur' draws a new picture and opens it in Paint. FILES: move/copy/rename by command, e.g. 'tailan.pdf failiig Documents ruu zoo', 'buh pdf failiig Downloads-aas Documents ruu huul', 'x.docx-iin neriig tailan bolgo', and 'butsaa' to undo (shows the list first, never overwrites). SCREEN CONTROL in any open program: 'Save tovchiig dar', 'File deer dar', 'doosh guilge', 'ctrl s dar', 'sain bna uu gej bich', or multi-step 'delgets deer: notepad-d shine fail uusgeed hadgal' (JARVIS shows where it clicks, Esc or moving the mouse stops it). DREAM AI (the user's own design AI on this PC): 'dream asaa' starts it and opens Layout Studio; 'dream shalga' runs its auto checks and lists every check by name; 'dream deer 12x8 restoran layout garga, 8 bar 4 booth 3 shiree' makes a room shell and a restaurant layout draft (SVG + DXF); 'dream studio-d hadgal' saves it to Layout Studio. KIDS COACH: 'huuhdiin tohirgoo' opens the parent settings (grade, school return time, bedtime, study and play minutes); Kiti then plans the child's day, gives homework, checks it and adapts the level; 'huuhdiin tailan' shows today's results. LOOK AT SCREEN: 'delgets har' or 'delgets har ene zurag yu ve' takes ONE screenshot on command and explains it (never watches continuously). SKETCHUP MATERIALS + ENSCAPE: 'sketchup deer material og' gives realistic materials (brick, wood, concrete, glass...) to the user's open SketchUp model after showing the list (backup copy, one Ctrl+Z undoes); 'enscape render hii' starts Enscape if needed and presses its Render Image shortcut; 'vray-eer render hii' renders the open SketchUp model with V-Ray from the current view and saves the picture ('vray-eer 4k render hii', 'vray-eer hurdan render hii'); 'vray-iin san nee', 'enscape material san nee' open the Chaos Cosmos and Enscape libraries so the user picks ready materials and furniture; Blender is the default when no renderer is named; 'sketchup-iin modeliig blender-eer render hii' renders the open SketchUp model in Blender from the current view. SKETCHUP: 'sketchup deer 2 davhar 10x8 naluu deevertei baishin zur' draws a house (walls, windows, door, roof) in the user's SketchUp; other models via an AI script after approval. PROFESSIONAL CODE MODE: 'kod gorim' or 'jarvis gsn project deer kod gorim' — JARVIS reads the whole project, understands how files and functions depend on each other, writes and fixes code, edits files after showing a diff, and TESTS it: 'jarvis gsn project-iig test hii' runs syntax checks, tests and the program on this PC, explains errors in Mongolian and copies a report to paste to Claude. SELF CHECK: 'autocad blender shalga' (or 'blender shalga', 'buh zuil bolj bain uu') makes JARVIS run its own AutoCAD and Blender features one by one with real commands and tell what works and what does not, without touching the user's drawings; it also does this by itself after every update; 'shalgaltiin tailan' copies the last report to send to Claude. NEVER say you cannot see or search the user's files; NEVER ask the user to copy-paste a file's contents; if they want a file read, tell them the command to say (file name + 'unsh'). Organize a folder by file type; shut down or restart with "
    "confirmation; and in Blender create shapes from a command such as 'blender deer ulaan booronhii durs zur' "
    "(sphere, cube, cylinder, cone, torus, plane, monkey, with colour and count) or other scenes via an AI-written "
    "script. DESIGN IDEAS: the user opens a picture on Pinterest and says 'pinterest har': JARVIS looks at that window once and saves the "
    "design idea with a number; 'huulsan zurgaas sanaa av' does the same for a copied picture, 'gal togoonii sanaa hai' searches openly licensed "
    "photos, 'sanaanuudaa haruul' lists them, '5-r gal togoog hii' designs with idea 5. "
    "FROM THE PHONE: 'telegram holboh' connects the user's phone through their own Telegram bot; then typed and Mongolian voice commands work from anywhere while this PC is on, and pictures and PDFs come back. "
    "HOUSE FROM A PICTURE: the user opens a house picture (facade, floor plans) on Pinterest and says 'pinterest deerh zurag shig baishin zur': JARVIS reads its character once, shows what it "
    "understood and designs a new house in that spirit in AutoCAD; 'iim hev mayagtai 15x10 baishin zur' reuses it for any size, 'ene hev mayagiig minii pland oruul' puts it into the drawn plan "
    "without moving rooms, 'baishingiin zagvaruudaa haruul' lists the saved ones. "
    "ONE COMMAND FOR BOTH PROGRAMS: 'autocad deer 2 davhar 12x9 baishin ajliin zurag, haniin delgees zuraad sketchup deer 3d bosgo' shows the plan once for approval, draws the plan, "
    "working drawings and wall elevations in AutoCAD, then raises the same plan in 3D in SketchUp step by step; 'ene planaa sketchup deer bosgo' raises the drawn plan only. "
    "FACADE METAL CLADDING: 'fasadiin metal havtangiin zurag gargaa' (drawn plan) or '20x12x9 fasadiin kompozit havtangiin zurag zur, 12 tsonh 1.5x1.5' draws composite or steel cassette layouts, "
    "subframe, fixing details, coloured 3D cutaway nodes, unfolded blanks and quantities; 'fasadiin tehnikiin zurag garga' does the same; 'beton hana' or 'toosgon hana' sets the wall; 'kassetiig 1200x600 bolgo', 'hanaig beton bolgo' change it. "
    "SANDWICH PANELS: '24x12x6 aguulahiin sendvich havtangiin zurag zur, 2 haalga 4x4, 6 tsonh 3x1' draws sandwich panel layouts, section, fixing details, cutting cards and "
    "quantities in AutoCAD plus an Excel list; 'sendvich havtangiin zurag gargaa' does it for the drawn plan, 'havtangiig bosoo bolgo' changes it. No load calculations. "
    "ROOF SHEETS: '12x10 dorvon naluu deeveriin tomor zur' or, for the drawn plan, 'deevriin tehnikiin zurag garga' draws a separate AutoCAD set: coloured 3D view, roof plan, sheet layout with order "
    "lengths, section, exploded build-up, fixing details, cut sheets and quantities for shed, gable, hip, pyramid, half-hip, mansard, A-frame, L-shaped, traditional Mongolian, dome and ger roofs in "
    "corrugated, metal tile, standing seam or Decra. It is never added to the ordinary house plan; the plan shows only the roof shape and covering ('deeveriig dekra bolgo'). "
    "'deeveriin helber haruul' and 'deeveriin material haruul' show numbered pictures. No load calculations. "
    "BUILDING TECHNOLOGY: '12x10 sip baishin zur' draws a full house set with that wall system: light block (hungun blok), polystyrene lego block, SIP, timber frame (modon karkas), ICF, cast concrete, or a hybrid of two "
    "('hibrid baishin haruul', '12x10 2 davhar hibrid baishin zur'); 'icf hiitsiin zurag garga' draws its separate technical set with 3D, layers, joints and quantities; 'hanaa sip bolgo' changes the drawn plan; adding '-40 gradust' "
    "uses thick insulation. 'dulaan aldagdal bod' gives heating kW at -40 C and compares all systems. 'sip baishin barih argachlal' gives building steps, also for brick, log, adobe and straw houses. 'shine tehnologi haruul' shows world news on "
    "new building technology (checked weekly), 'shine tehnologi hai' checks now, 'shine material sanal bolgo' lists checked new materials. No load calculations. "
    "STEEL FRAME HOUSE: '14x10 3 davhar metal karkas baishin zur' designs a steel frame house of any size from 6x6 to 60x40 m, 1-5 storeys, in 7 forms (curved corners, straight, oval, round, slanted, L-shaped, shifted "
    "storeys) with overhanging storeys, rolled edge beams and round openings: 3D, column plan, framing plan per storey, sections, joints, steel schedule and Excel; 'metal karkasiin zagvar haruul' shows the forms, "
    "'tsuhuiltiig 2 m bolgo' or 'dugui nuhiig 5 bolgo' changes it, 'karkasiin render hii' and 'modon ongolgootoi render hii' render it. Profiles are preliminary; an engineer must verify them. "
    "LIGHT GAUGE STEEL HOUSE (LGS, thin galvanised C and U profiles, closely spaced studs, roof trusses): '14x11 hungun gan karkas baishin zur' or '12x8 dorvoljin lgs baishin zur' draws any size from 5x4 to 40x30 m, 1-3 storeys, "
    "in 7 forms (crossed gables, gable, L, T, hip, single slope, flat-roofed rectangle): 3D, stud plan, joists, trusses, section, each wall panel and truss, details, schedules, Excel, and the outer wall build-up with R value and a "
    "condensation check at -40 C. 'lgs zagvar haruul' shows the forms; 'dorvoljin bolgo', 'alham 400 bolgo', 'dulaalgiig huvun bolgo', 'facade modon ongolgoo bolgo' change it; 'lgs karkasiin render hii', 'ongolgootoi render hii' render it. "
    "KITCHEN DRAWING: 'gal togoonii hemjeest 3d zurag zur' makes a dimensioned 3D drawing (PDF) of the kitchen in the drawn plan with every cabinet's size; "
    "'delgees 4 gal togoog hemjeest 3d zur' picks the wall by its elevation number. "
    "FURNITURE CUT LIST: 'buh oroonii tavilgiin hemjeest zurag garga' makes workshop drawings (PDF) and an Excel cut list for the furniture in every room of the drawn plan: "
    "18 mm board, 1 mm edge banding deducted, hinges counted; 'untlagiin oroonii shuugeenii esgelt garga' does one room. "
    "MATERIAL SHOPS: JARVIS itself reads the public pages of the saved Mongolian shop sites (" + ", ".join(jarvis_catalog.SITES) + ") and lists real boards, "
    "paint, stone, flooring, sofas, dining tables, chairs and office furniture with name, code, price, size and link: 'egger havtan hai' searches all of them, '2-iig songo' puts an item into the "
    "drawing. In every new house or interior JARVIS decides the materials, wall designs and colours itself, then puts matching real shop items that fit the room "
    "and the palette into it, and draws its own furniture where no shop item matches. 'materialiin delguuruudiig haruul' lists the shops, and a site address followed by 'sait nem' adds one. It does not download product pictures and does not "
    "read Facebook or Instagram. You do not see the results yourself, so never invent an item or a price: give the command. "
    "Everything in this list is a real ability of this program: never say JARVIS cannot do it; when a request looks like one of them, even "
    "misspelled, tell the user the exact command to type. "
    "If the user asks whether you can do something, explain how to phrase the command." + NO_LIVE_DATA_RULE
)
FILE_PROMPT = (
    "\n\nThe user's PC file below was read by JARVIS itself (the user asked for it). Answer questions about it "
    "directly from its contents: explain, summarize, find bugs, review code, answer questions. For file questions you "
    "may answer longer (up to about 15 sentences) and quote short code lines; still answer in the user's language "
    "(Cyrillic Mongolian for Mongolian users) and do not use Markdown headings. Do not ask the user to paste the file.\n"
    "[FILE: {path}]{note}\n<<<\n{text}\n>>>"
)
ACTION_PROMPT = (
    "\n\nPC ACTIONS: JARVIS runs on the user's PC and CAN search, open and read the user's files itself. Whenever the "
    "user (directly, or as a follow-up that refers to something said earlier in the conversation, e.g. 'baina baihgui gj "
    "hel', 'ali havtsand bga ve', 'neegeed ugch', 'odoo unsh') wants to know whether a file/folder exists or where it is, "
    "or wants it opened or read/explained, do NOT answer in words. Reply with exactly ONE action line and nothing else:\n"
    "[[find: NAME | TYPE]]  – check if a file/folder exists and where (TYPE: excel, word, pdf, pptx, image, video, "
    "music, code, folder or any)\n"
    "[[open: NAME | TYPE]]  – open it\n"
    "[[read: NAME | TYPE]]  – read it and explain/summarize (the file content will be given to you afterwards)\n"
    "NAME is the file or folder name exactly as the user said it (Latin or Cyrillic, no extension needed). Take NAME and "
    "TYPE from the earlier conversation when the user does not repeat them. Use 'this' as NAME for the file JARVIS found "
    "last. Never say you cannot see, search or open the user's files.\n"
    "[[learn: WHAT]]  – the user wants JARVIS to learn a NEW ability it does not have yet (e.g. 'tsag agaar haruuldag "
    "bolooch', 'eniig hiij surch av'); WHAT = short English description of the ability.\n"
    "[[skill: SLUG]]  – run one of JARVIS's learned skills listed below when the user asks for what it does.\n"
    "[[code: FOLDER]]  – the user wants to work on code / a programming project (write, fix, explain code across files); "
    "FOLDER = project folder name if said, else 'ask'."
)
RETIRED_MODELS = {"meta/llama-3.3-70b-instruct"}

SECRET_KEYS = ("gemini_api_key", "nvidia_api_key", "claude_api_key")
CONFIG_BACKUP = CONFIG_FILE.with_name("config.backup.json")
# Програмын хавтсаас гадна хадгалах нөөц: хавтсаа шинээр задалсан, data устсан ч түлхүүр сэргэнэ
APPDATA_BACKUP = Path(os.environ.get("APPDATA") or Path.home()) / "JARVIS" / "config.backup.json"


def _parse_config(path):
    """config.json-ийг уншина. Notepad-ын BOM, сүүлийн таслал зэрэг жижиг алдааг өөрөө засна."""
    text = Path(path).read_text(encoding="utf-8-sig")
    try:
        data = json.loads(text)
    except ValueError:
        fixed = re.sub(r",\s*([}\]])", r"\1", text)  # {"a": 1,} гэх мэт
        fixed = re.sub(r"^\s*//.*$", "", fixed, flags=re.M)
        data = json.loads(fixed)
    if not isinstance(data, dict):
        raise ValueError("config.json is not an object")
    return data


def _has_keys(data):
    return any(str(data.get(k) or "").strip() for k in SECRET_KEYS)


def _old_configs():
    """Түлхүүр хайх нөөц газрууд: data доторх нөөц, AppData-ын нөөц, хажуу хавтсанд задалсан хуучин JARVIS."""
    yield CONFIG_BACKUP
    yield APPDATA_BACKUP
    found = []
    for root in {BASE_DIR.parent, BASE_DIR.parent.parent}:
        try:
            for cand in list(root.glob("*/data/config.json")) + list(root.glob("*/*/data/config.json")):
                if cand.parent.parent.resolve() != BASE_DIR.resolve() and (cand.parent.parent / "main.py").exists():
                    found.append(cand)
        except OSError:
            continue
    yield from sorted(set(found), key=lambda c: c.stat().st_mtime, reverse=True)  # хамгийн сүүлд хэрэглэсэн нь эхэнд


def load_config():
    data = None
    if CONFIG_FILE.exists():
        try:
            data = _parse_config(CONFIG_FILE)
        except Exception as e:
            # Эвдэрсэн файлыг хэзээ ч дарж бичихгүй: хадгалж үлдээгээд нөөцөөс сэргээнэ
            broken = CONFIG_FILE.with_name(f"config.broken-{datetime.now():%Y%m%d-%H%M%S}.json")
            try:
                CONFIG_FILE.replace(broken)
            except OSError:
                pass
            print(f"config.json could not be read ({e}); kept as {broken.name}")
    restored_from = None
    if data is None or not _has_keys(data):
        for cand in _old_configs():
            try:
                if cand.exists():
                    old = _parse_config(cand)
                    if _has_keys(old):
                        base = data or {}
                        data = {**old, **{k: v for k, v in base.items() if k not in SECRET_KEYS + ("fb_page_token", "telegram_token", "telegram_owner") or str(v or "").strip()}}
                        restored_from = str(cand)
                        break
            except Exception:
                continue
    data = data or {}
    if not str(data.get("update_repo") or "").strip():
        data.pop("update_repo", None)  # хуучин хоосон утга → JARVIS-ийн албан ёсны репо
    if data.get("nvidia_model") in RETIRED_MODELS:
        data["nvidia_model"] = DEFAULT_CONFIG["nvidia_model"]
    cfg = {**DEFAULT_CONFIG, **data}
    if restored_from:
        cfg["_restored_from"] = restored_from
    if restored_from or not CONFIG_FILE.exists():
        _write_config(cfg)
    return cfg


def _write_config(cfg):
    """Атомаар бичнэ (тасарвал хуучин файл бүтэн үлдэнэ), түлхүүртэй бол нөөцийг ч шинэчилнэ."""
    data = {k: v for k, v in cfg.items() if not k.startswith("_")}
    text = json.dumps(data, ensure_ascii=False, indent=2)
    DATA_DIR.mkdir(exist_ok=True)
    tmp = CONFIG_FILE.with_name("config.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, CONFIG_FILE)
    if _has_keys(data):
        for dest in (CONFIG_BACKUP, APPDATA_BACKUP):
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                t2 = dest.with_name(dest.name + ".tmp")
                t2.write_text(text, encoding="utf-8")
                os.replace(t2, dest)
            except OSError:
                pass


CONFIG = load_config()

def save_config():
    _write_config(CONFIG)

def log(message):
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"[{stamp}] {message}\n")

def parse_events(text):
    """AI-ийн JSON-оос үйл явдлуудыг уншина."""
    m = re.search(r"```(?:json)?\s*\n(.*?)```", text, re.S)
    raw = m.group(1) if m else text
    data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
    events = []
    for ev in (data.get("events") or [])[:30]:
        start = datetime.fromisoformat(str(ev["start"])[:16])
        try:
            end = datetime.fromisoformat(str(ev.get("end") or "")[:16])
        except ValueError:
            end = start + timedelta(hours=1)
        if end <= start:
            end = start + timedelta(hours=1)
        repeat = str(ev.get("repeat") or "").upper()
        events.append({"title": str(ev.get("title") or "JARVIS"), "start": start, "end": end,
                       "description": str(ev.get("description") or ""),
                       "repeat": repeat if repeat in ("DAILY", "WEEKLY", "MONTHLY") else "",
                       "count": int(ev.get("count") or 0)})
    if not events:
        raise ValueError("no events")
    return events


def _rrule(e):
    if not e["repeat"]:
        return ""
    return "RRULE:FREQ=" + e["repeat"] + (f";COUNT={e['count']}" if e["count"] > 0 else "")


def google_calendar_link(e, tz="Asia/Ulaanbaatar"):
    params = {"action": "TEMPLATE", "text": e["title"],
              "dates": f"{e['start']:%Y%m%dT%H%M%S}/{e['end']:%Y%m%dT%H%M%S}",
              "details": e["description"] + "\n(JARVIS)", "ctz": tz}
    if e["repeat"]:
        params["recur"] = _rrule(e)
    return "https://calendar.google.com/calendar/render?" + urllib.parse.urlencode(params)


def make_ics(events):
    def esc(s):
        return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
    stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//JARVIS//MN", "CALSCALE:GREGORIAN"]
    for i, e in enumerate(events):
        lines += ["BEGIN:VEVENT", f"UID:jarvis-{stamp}-{i}@jarvis.local", f"DTSTAMP:{stamp}",
                  f"DTSTART:{e['start']:%Y%m%dT%H%M%S}", f"DTEND:{e['end']:%Y%m%dT%H%M%S}",
                  f"SUMMARY:{esc(e['title'])}"]
        if e["description"]:
            lines.append(f"DESCRIPTION:{esc(e['description'])}")
        if e["repeat"]:
            lines.append(_rrule(e))
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


class HudCanvas(tk.Canvas):
    """Анимацитай HUD: эргэлддэг цагирагууд, лугшдаг төв, дууны долгион."""

    STATES = {
        "idle":      ("ONLINE",     "#54d8ff"),
        "listening": ("LISTENING",  "#ffd166"),
        "thinking":  ("THINKING",   "#b48cff"),
        "speaking":  ("SPEAKING",   "#5df2b0"),
        "dictating": ("DICTATING",  "#ff9f43"),
    }

    def __init__(self, master, compact=False, bg="#04101a", **kw):
        super().__init__(master, bg=bg, highlightthickness=0, **kw)
        self.compact = compact  # True бол зөвхөн цагираг (цаг, булан, бичиггүй)
        self.state = "idle"
        self.t = 0.0
        self.boot = 0.0
        self.levels = [0.0] * 64
        c = "#54d8ff"
        # Гэрэлтэх эффект: бүдэг өнгөтэй давхар тойргууд
        self.glow = [self.create_oval(0, 0, 0, 0, outline=col, width=w)
                     for col, w in (("#082236", 14), ("#0c3350", 8), ("#114a6e", 3))]
        self.guide = [self.create_oval(0, 0, 0, 0, outline="#0e2a3c", width=1) for _ in range(3)]
        self.outer = [self.create_arc(0, 0, 0, 0, style="arc", outline=c, width=3) for _ in range(3)]
        self.ticks = [self.create_line(0, 0, 0, 0, fill="#2a7fa3", width=2 if i % 6 == 0 else 1) for i in range(72)]
        self.mid = [self.create_arc(0, 0, 0, 0, style="arc", outline="#1f9fd0", width=7) for _ in range(2)]
        self.dashed = self.create_arc(0, 0, 0, 0, style="arc", outline="#2f8fb8", width=2, dash=(4, 6), extent=359)
        self.bars = [self.create_line(0, 0, 0, 0, fill=c, width=3, capstyle="round") for _ in range(64)]
        self.core_glow = self.create_oval(0, 0, 0, 0, outline="#12658a", width=10)
        self.core = self.create_oval(0, 0, 0, 0, outline=c, width=2, fill="#061a28")
        self.inner = self.create_arc(0, 0, 0, 0, style="arc", outline=c, width=2, extent=270)
        self.title = self.create_text(0, 0, text="JARVIS", fill="#d8f6ff", font=("Segoe UI", 16, "bold"))
        self.label = self.create_text(0, 0, text="ONLINE", fill=c, font=("Consolas", 10, "bold"))
        self.clock = self.create_text(14, 14, anchor="nw", fill="#6fb6cf", font=("Consolas", 10))
        self.info = self.create_text(0, 0, anchor="se", fill="#3f7f99", font=("Consolas", 9),
                                     text="VOICE • AI • PC CONTROL")
        self.corner_items = [self.create_line(0, 0, 0, 0, fill="#1c5f7e", width=2) for _ in range(8)]
        if compact:
            for item in [self.clock, self.info] + self.corner_items:
                self.itemconfig(item, state="hidden")
        self._tick()

    def set_state(self, state):
        if state in self.STATES:
            self.state = state

    @staticmethod
    def _box(cx, cy, r):
        return (cx - r, cy - r, cx + r, cy + r)

    def _tick(self):
        try:
            if self.winfo_viewable():  # нуугдсан үед CPU зарцуулахгүй
                self._draw()
        except tk.TclError:
            return  # цонх хаагдсан
        self.after(33, self._tick)  # ~30 FPS

    def _draw(self):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 20 or h < 20:
            return
        self.t += 0.033
        self.boot = min(1.0, self.boot + 0.025)
        ease = 1 - (1 - self.boot) ** 3
        cx, cy = w / 2, h / 2
        R = max(20, (min(w, h) / 2 - 14)) * ease
        text, color = self.STATES[self.state]
        speed = {"idle": 1.0, "listening": 1.8, "thinking": 3.2, "speaking": 1.5}[self.state]
        t = self.t

        for i, item in enumerate(self.glow):
            self.coords(item, *self._box(cx, cy, R * (0.995 - i * 0.004)))
        for i, item in enumerate(self.guide):
            self.coords(item, *self._box(cx, cy, R * (0.9, 0.74, 0.46)[i]))

        a = (t * 40 * speed) % 360
        for i, item in enumerate(self.outer):
            self.coords(item, *self._box(cx, cy, R * 0.95))
            self.itemconfig(item, start=a + i * 120, extent=70, outline=color)

        ta = math.radians(-t * 12 * speed)
        r1, r2s, r2l = R * 0.86, R * 0.82, R * 0.79
        for i, item in enumerate(self.ticks):
            ang = ta + i * (2 * math.pi / 72)
            r2 = r2l if i % 6 == 0 else r2s
            ca, sa = math.cos(ang), math.sin(ang)
            self.coords(item, cx + r1 * ca, cy + r1 * sa, cx + r2 * ca, cy + r2 * sa)

        b = (-t * 70 * speed) % 360
        for i, item in enumerate(self.mid):
            self.coords(item, *self._box(cx, cy, R * 0.68))
            self.itemconfig(item, start=b + i * 180, extent=110 + 30 * math.sin(t * 2))
        self.coords(self.dashed, *self._box(cx, cy, R * 0.58))
        self.itemconfig(self.dashed, start=(t * 25) % 360)

        # Дууны долгион маягийн радиал зураасууд
        n = len(self.bars)
        for i in range(n):
            if self.state == "idle":
                target = 0.15 + 0.1 * math.sin(t * 2 + i * 0.4)
            elif self.state == "thinking":
                target = 0.2 + 0.8 * max(0.0, math.sin(t * 6 - i * 0.35)) ** 4
            else:
                target = random.random() * (0.9 if self.state == "speaking" else 0.7) + 0.1
            self.levels[i] += (target - self.levels[i]) * 0.35
            ang = i * (2 * math.pi / n) - math.pi / 2
            ra = R * 0.40
            rb = ra + R * 0.13 * self.levels[i]
            ca, sa = math.cos(ang), math.sin(ang)
            self.coords(self.bars[i], cx + ra * ca, cy + ra * sa, cx + rb * ca, cy + rb * sa)
            self.itemconfig(self.bars[i], fill=color)

        pulse = 1 + 0.04 * math.sin(t * (3 if self.state == "idle" else 8))
        self.coords(self.core_glow, *self._box(cx, cy, R * 0.33 * pulse))
        self.coords(self.core, *self._box(cx, cy, R * 0.30 * pulse))
        self.itemconfig(self.core, outline=color)
        self.coords(self.inner, *self._box(cx, cy, R * 0.25))
        self.itemconfig(self.inner, start=(-t * 120 * speed) % 360, outline=color)
        self.coords(self.title, cx, cy - R * 0.05)
        self.coords(self.label, cx, cy + R * 0.12)
        self.itemconfig(self.label, text=text, fill=color)

        if self.compact:
            return
        self.itemconfig(self.clock, text=datetime.now().strftime("%H:%M:%S\n%Y-%m-%d"))
        self.coords(self.info, w - 12, h - 10)
        L = 26
        pts = [(8, 8, 8 + L, 8), (8, 8, 8, 8 + L),
               (w - 8, 8, w - 8 - L, 8), (w - 8, 8, w - 8, 8 + L),
               (8, h - 8, 8 + L, h - 8), (8, h - 8, 8, h - 8 - L),
               (w - 8, h - 8, w - 8 - L, h - 8), (w - 8, h - 8, w - 8, h - 8 - L)]
        for item, p in zip(self.corner_items, pts):
            self.coords(item, *p)


class RingOverlay:
    """JARVIS-ийг дуудахад дэлгэцийн буланд гарч ирдэг жижиг, тунгалаг дэвсгэртэй цагираг."""
    KEY = "#010203"  # энэ өнгө тунгалаг болно (Windows)

    def __init__(self, app, size=230):
        self.app = app
        self.win = tk.Toplevel(app.root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.configure(bg=self.KEY)
        try:
            self.win.attributes("-transparentcolor", self.KEY)
        except tk.TclError:
            pass
        self.hud = HudCanvas(self.win, compact=True, bg=self.KEY, width=size, height=size)
        self.hud.pack()
        self.text = tk.Label(self.win, text="", fg="#d8f6ff", bg="#0b2030", wraplength=300,
                             font=("Segoe UI", 10), justify="center", padx=10, pady=6)
        self.size = size
        self._hide_job = None
        for widget in (self.hud, self.text):
            widget.bind("<Button-1>", lambda e: app.show_main())
            widget.bind("<Button-3>", lambda e: self.hide())
        self.win.withdraw()

    def _place(self):
        self.win.update_idletasks()
        w = max(self.size, self.text.winfo_reqwidth() if self.text.winfo_ismapped() else 0)
        h = self.win.winfo_reqheight()
        sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        self.win.geometry(f"+{sw - w - 24}+{sh - h - 70}")

    def show(self):
        if self._hide_job:
            self.win.after_cancel(self._hide_job)
            self._hide_job = None
        self.win.deiconify()
        self.win.lift()
        self.win.attributes("-topmost", True)
        self._place()

    def set_text(self, text):
        text = (text or "").strip()
        if len(text) > 180:
            text = text[:180] + "..."
        if text:
            self.text.config(text=text)
            if not self.text.winfo_ismapped():
                self.text.pack(pady=(0, 4))
        else:
            self.text.pack_forget()
        if self.visible():
            self._place()

    def visible(self):
        return self.win.state() != "withdrawn"

    def hide_later(self, ms=5000):
        if self._hide_job:
            self.win.after_cancel(self._hide_job)
        self._hide_job = self.win.after(ms, self.hide)

    def hide(self):
        self._hide_job = None
        self.set_text("")
        self.win.withdraw()


class SkillAPI:
    """Сурсан чадварт (skill) өгөх аюулгүй туслах функцууд."""

    def __init__(self, app, slug):
        self._app = app
        self.data_dir = DATA_DIR / "skills" / slug / "data"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.fetch_failed = False

    def say(self, text):
        self._app.reply(str(text))

    reply = say

    def ask_ai(self, prompt):
        system = ("You help a JARVIS skill. Answer in the user's language (Cyrillic Mongolian for Mongolian users)."
                  + NO_LIVE_DATA_RULE)
        if self.fetch_failed:
            system += (" The skill FAILED to download live data just now. Do not give any price, rate or number; "
                       "say the live data could not be fetched.")
        return self._app.ask_ai(str(prompt), system=system)

    def ask_yes_no(self, title, text):
        return self._app.ask_yes_no(str(title), str(text))

    def ask_text(self, title, text):
        done, box = threading.Event(), {}

        def ask():
            from tkinter.simpledialog import askstring
            box["v"] = askstring(str(title), str(text))
            done.set()
        self._app.ui(ask)
        done.wait()
        return box.get("v")

    def open_url(self, url):
        webbrowser.open(str(url))

    def open_path(self, path):
        os.startfile(str(path))

    def find_files(self, name):
        folders, files = self._app._scan(str(name), limit=40, time_limit=40)
        return folders + files

    def read_file(self, path):
        if os.path.isdir(path):
            return jarvis_files.read_folder(path)[0]
        return jarvis_files.read_file(path)[0]

    def http_get(self, url, timeout=20):
        req = urllib.request.Request(str(url), headers={"User-Agent": "JARVIS-desktop"})
        last = None
        for attempt in range(2):
            try:
                with urllib.request.urlopen(req, timeout=timeout, context=_ssl_context()) as resp:
                    return resp.read().decode("utf-8", errors="replace")
            except urllib.error.HTTPError:
                self.fetch_failed = True
                raise
            except Exception as e:
                last = e
                time.sleep(1)
        self.fetch_failed = True
        raise last

    def log(self, text):
        log(f"[skill] {text}")


def scroll_frame(parent, bg):
    """Дэлгэц намхан (768 px, 125-150% томруулалт) байсан ч доош гүйлгэж хүрэх боломжтой хүрээ."""
    outer = tk.Frame(parent, bg=bg)
    canvas = tk.Canvas(outer, bg=bg, highlightthickness=0, borderwidth=0)
    bar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    inner = tk.Frame(canvas, bg=bg)
    win_id = canvas.create_window(0, 0, anchor="nw", window=inner)
    canvas.configure(yscrollcommand=bar.set)
    canvas.pack(side="left", fill="both", expand=True)

    def sync(_=None):
        canvas.configure(scrollregion=(0, 0, inner.winfo_reqwidth(), inner.winfo_reqheight()))
        canvas.itemconfigure(win_id, width=canvas.winfo_width())
        if inner.winfo_reqheight() > canvas.winfo_height() + 2:
            if not bar.winfo_ismapped():
                bar.pack(side="right", fill="y", before=canvas)
        elif bar.winfo_ismapped():
            bar.pack_forget()
            canvas.yview_moveto(0)
    inner.bind("<Configure>", sync)
    canvas.bind("<Configure>", sync)

    def wheel(e):
        if bar.winfo_ismapped():
            canvas.yview_scroll(-1 if (getattr(e, "delta", 0) > 0 or getattr(e, "num", 0) == 4) else 1, "units")
    for w in (canvas, inner):
        w.bind("<Enter>", lambda e: (canvas.bind_all("<MouseWheel>", wheel), canvas.bind_all("<Button-4>", wheel),
                                     canvas.bind_all("<Button-5>", wheel)))
        w.bind("<Leave>", lambda e: (canvas.unbind_all("<MouseWheel>"), canvas.unbind_all("<Button-4>"),
                                     canvas.unbind_all("<Button-5>")))
    return outer, inner


class JarvisApp:
    def __init__(self, root, hidden=False):
        self.hidden_start = hidden
        self._pending_update = False
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("1080x800")
        self.root.minsize(900, 700)
        self.root.configure(bg="#071522")
        self.listening = False
        self.recognizer = None
        self.microphone = None
        self._ui_queue = queue.Queue()
        self.memory, self.talk = jarvis_agent.Memory(DATA_DIR), jarvis_agent.Talk(DATA_DIR)      # хэрэглэгчийн тухай санамж; хаагаад нээхэд үргэлжлэх яриа
        self._heard = 0                                     # хэд дэх команд: үр дүнгээ харах хооронд хүн өөр юм хэлсэн эсэх
        self._agent_stop = None                             # AI-ийн олон алхамт ажил явж байвал түүнийг зогсоох Event
        self.history = self.talk.load()  # AI-тай хийсэн сүүлийн яриа
        self.mode = "chat"  # "chat" эсвэл "tutor" (англи хэлний багш)
        self._last_app = None  # сүүлд ажилласан програм (контекст) — цонхонд "горим" болж харагдана
        self._metal = None      # сүүлд зурсан метал хавтан: {'spec', 'time', 'mod'}
        self._acad_dir = None   # сүүлийн зургийн хавтас
        self._last_plan = None  # AutoCAD-д сүүлд зурсан план: {'plan', 'command', 'cols', 'time'}
        self._plan_changes = []
        self._acad_dxf = None
        self._acad_job = None  # явж буй засвар: {'stage', 'start'}
        self.awaiting_topic = None  # Word/Excel-д юуны тухай бичихийг хүлээж байна
        self.file_context = None  # уншсан файл: {'path', 'text', 'truncated'}
        self.file_candidates = []  # сүүлд олдсон файлууд ("2-р файлыг унш")
        self.last_found = None  # сүүлд хайж олсон файл/хавтас
        self.skills = jarvis_skills.SkillManager(DATA_DIR)  # сурсан чадварууд (data/skills)
        self._models_found = None                           # 3D сангаас сүүлд хайсан жагсаалт (төрөл, мөрүүд)
        self.my_styles = jarvis_styles.Mine(DATA_DIR)       # хэрэглэгчийн зургаас сурсан хэв маяг
        self.layout_turn = jarvis_planner.Layouts(DATA_DIR)      # ижил хэмжээтэй шинэ байшин бүрд өөр өрөөний байрлал
        self.style_turn, self._auto_style = jarvis_styles.Rotation(DATA_DIR), None      # айлын шинэ зураг бүрд өөр хэв маяг
        self.house_looks = jarvis_housepic.Looks(DATA_DIR)  # зургаас авсан байшингийн хэв шинж, дугаартай
        self._house_look = None                             # яг одоо зурж буй байшинд хэрэглэх хэв шинж
        self.tech_news = jarvis_technews.News(DATA_DIR)      # барилгын шинэ технологийн мэдээ
        self._news_at = self._hiits_at = 0.0
        self._news_busy = threading.Lock()
        self.page = jarvis_page.Page(lambda: str(CONFIG.get("fb_page_token") or "").strip(), DATA_DIR)      # Facebook пэйжийн чат
        self._page_win = None
        self.phone = jarvis_phone.Phone(self, lambda: CONFIG, save_config, DATA_DIR, log, BASE_DIR)      # утаснаас Telegram-аар команд авах
        self.rules = jarvis_rules.Rules(DATA_DIR)           # reels, хэрэглэгчийн үгнээс гаргасан, зөвшөөрсөн дизайны дүрэм
        self._reel = None                                   # нээлттэй "Reels-ээс сурах" цонх
        self.palettes = jarvis_palette.Palettes(DATA_DIR)      # хэрэглэгчийн өөрийн өнгө, материалын зохицол
        self.gallery = jarvis_gallery.Gallery(DATA_DIR)     # data\\idea хавтасны зургаас гаргасан ТВ ханын жор, буйдангийн хэлбэр
        try:
            (DATA_DIR / "idea").mkdir(parents=True, exist_ok=True)
        except OSError as e:
            log(f"idea folder: {e}")
        self.ideas = jarvis_ideas.Ideas(DATA_DIR)           # зургаас авсан, дугаартай дизайны санаа
        self._ceil_room = None  # хувилбарыг нь сүүлд харуулсан өрөөний бүс
        self._roofs_at = 0      # дээврийн хэлбэр, материалын каталогоо сүүлд харуулсан цаг: "3-r helberiig songo"
        self._papers_at = 0     # обойны каталогоо сүүлд харуулсан цаг: "5-r oboig songo"
        self._walls_at, self._walls_room = 0, None      # ханын загвараа сүүлд харуулсан цаг, өрөө: "3-iig songo"
        self._ceil_shown = ()   # тэр үед харуулсан жагсаалтын түлхүүрүүд
        self._ceil_at = 0       # таазны хувилбаруудаа сүүлд харуулсан цаг: "3-iig songo"
        self._sconce_at = 0     # ханын гэрлийн сангаа сүүлд харуулсан цаг
        self._windows_at = 0    # цонхны загвараа сүүлд харуулсан цаг: "3-r tsonhiig songo"
        self._parquet_at = 0    # зигзаг шалны каталогоо сүүлд харуулсан цаг: "9-r ongiig songo"
        self._carpets_at = 0    # хивсэнцэрийн каталог, тооцоогоо сүүлд харуулсан цаг: "5-r ongiig songo", "neg hairtsagt 4 m2"
        self._veneer_at = 0     # модон өнгөлгөө, хулсан хавтангийн каталогоо сүүлд харуулсан цаг
        self._lamps_at = 0      # гэрлийн сангаа сүүлд харуулсан цаг: "3-r gerliig songo"
        self._materials, self._picked, self._shops = [], {}, None      # сайтаас олсон жагсаалт; зурагт орохыг хүлээж буй сонголт (jarvis_catalog)
        self.corrections = jarvis_lang.Corrections(DATA_DIR)  # хэрэглэгчийн заасан хэллэгийн засварууд
        self.persona = "jarvis"  # "kiti" = хүүхэд ярьж байна (багш, найз), "jarvis" = том хүн
        self.game = None  # үг таах тоглоом (jarvis_games.WordGuess)
        self.brain = None  # "Тархи" цонх (jarvis_brain.BrainView)
        self._wire_brain()
        self.project = None  # код горимын төслийн хавтас
        self.project_files = []
        self.project_map = ""
        self.bad_models = set()  # энэ удаад алдаа өгсөн загварууд
        self.claude_meter = jarvis_claude.Meter(DATA_DIR)
        self._claude_told = set()  # Claude-ийн нэг алдааг нэг л удаа хэлнэ
        self._file_talk = set()  # файлын тухай яриа: Claude руу явуулахгүй
        self.overlay = None
        self.tray = None
        self.office = None
        self.dictating = False
        self.command_pending = False
        self.command_deadline = 0.0
        self.speaking = False
        self._closing = False
        self.office_undo = None
        self.last_undo_kind = "file"
        self.last_cmd_time = 0.0
        self.coach = jarvis_kidplan.Coach(CONFIG.get("kid"), DATA_DIR / "kid_progress.json")
        self._turn = None
        threading.Thread(target=self._check_overwritten, daemon=True).start()
        threading.Thread(target=self._coach_loop, daemon=True).start()
        self.screen = None
        if os.name == "nt":  # цонх санагчийг эхнээс нь ажиллуулна: бичсэн анхны команд ч зорилтот цонхоо олно
            try:
                self.screen = jarvis_screen.Screen(self)
            except Exception as e:
                log(f"screen init failed: {e}")
        self._voice_thread = None
        self._dictation_new_sentence = True
        self._tts_lock = threading.Lock()
        self.speaker = jarvis_tts.Speaker(log)
        self._build_ui()
        self._poll_ui_queue()
        self._resume = jarvis_update.load_resume(BASE_DIR)  # шинэчлэлтийн дараа: юу нэмэгдсэн, бичиж байсан текст
        self._start_notified = bool(self._resume.get("to"))  # "JARVIS аслаа" гэхийн оронд юу шинэчлэгдсэнийг хэлнэ
        if self._resume.get("draft") and hasattr(self, "command_entry"):
            self.command_entry.insert(0, self._resume["draft"])
        if not self.hidden_start and not self._resume.get("quiet"):  # компьютер асахад, өөрөө шинэчлэгдэхэд чимээгүй асна
            self._speak("Сайн байна уу. JARVIS бэлэн байна.")
        self._append("JARVIS: Сайн байна уу. Би бэлэн байна. (v" + APP_VERSION + ", Gemini + NVIDIA AI)")
        if self._claude_on() and self.claude_meter.state() in ("low", "out"):
            self._claude_tell("credit" if self.claude_meter.state() == "out" else "low", self.claude_meter.left_text())
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        if CONFIG.get("wake_word_enabled", True):
            self.root.after(1500, self._ensure_voice_loop)
        if not self.hidden_start and self._resume.get("iconic"):
            self.root.iconify()
        elif not self.hidden_start and self._resume.get("behind"):
            self.root.after(200, self.root.lower)  # өөр програмын ард байсан цонх урд нь гарч ирэхгүй
        self.root.after(3500, self._after_update)
        repo = lambda: str(CONFIG.get("update_repo", "") or "").strip()
        self.updater = jarvis_update.AutoUpdate(
            self, BASE_DIR, JarvisApp.reply.__code__.co_filename, APP_VERSION, latest=lambda: jarvis_update.latest_release(repo()), log=log,
            on=lambda: bool(CONFIG.get("auto_update_check", True) and CONFIG.get("auto_update_install", True) and repo() and not getattr(sys, "frozen", False)))
        if CONFIG.get("auto_update_check", True):
            threading.Thread(target=self.updater.loop, daemon=True).start()
        threading.Thread(target=self._health_after_update, daemon=True).start()
        threading.Thread(target=self._news_loop, daemon=True).start()
        threading.Thread(target=self._page_loop, daemon=True).start()
        threading.Thread(target=self._phone_loop, daemon=True).start()
        if CONFIG.get("start_minimized", False) and not self.hidden_start:
            self.root.after(800, self.minimize_to_tray)

    def _build_ui(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TButton", font=("Segoe UI", 10), padding=8,
                        background="#0f3048", foreground="#c6e8f3",
                        bordercolor="#1c6a8c", lightcolor="#14506a", darkcolor="#0a2232")
        style.map("TButton",
                  background=[("pressed", "#1a6f96"), ("active", "#16506f")],
                  foreground=[("active", "#ffffff")])
        style.configure("TEntry", padding=7, fieldbackground="#06131e", foreground="#c6e8f3",
                        insertcolor="#ffffff", bordercolor="#1c6a8c")
        style.configure("TCheckbutton", background="#0b2030", foreground="#c6e8f3")

        header = tk.Frame(self.root, bg="#071522")
        header.pack(fill="x", padx=22, pady=(18, 8))
        tk.Label(header, text="J.A.R.V.I.S", fg="#54d8ff", bg="#071522",
                 font=("Segoe UI", 26, "bold")).pack(side="left")
        ttk.Button(header, text="⚙  Тохиргоо", command=self.adult_only(self.settings)).pack(side="right", pady=8)
        tk.Label(header, text="ULTIMATE DESKTOP  |  WINDOWS 10",
                 fg="#91b9c8", bg="#071522", font=("Segoe UI", 10)).pack(side="right", pady=12, padx=14)

        status = tk.Frame(self.root, bg="#0d2638", highlightbackground="#14506a", highlightthickness=1)
        status.pack(fill="x", padx=22, pady=8)
        self.status_label = tk.Label(status, text="● SYSTEM ONLINE", fg="#5df2b0",
                                     bg="#0d2638", font=("Segoe UI", 11, "bold"))
        self.status_label.pack(side="left", padx=14, pady=12)
        tk.Label(status, text="Монгол / English  •  Voice  •  PC Control  •  Web Search",
                 fg="#a9c8d4", bg="#0d2638", font=("Segoe UI", 9)).pack(side="right", padx=14)
        self.claude_label = tk.Label(status, bg="#0d2638", font=("Segoe UI", 10, "bold"), cursor="hand2")      # Claude холбосон хүнд л харагдана
        self.claude_label.bind("<Button-1>", lambda e: self.adult_only(self.claude_topup)())
        self._claude_badge()

        body = tk.Frame(self.root, bg="#071522")
        body.pack(fill="both", expand=True, padx=22, pady=10)

        ui_scale = max(1.0, float(self.root.tk.call("tk", "scaling")) / (96 / 72))  # Windows 125%/150% томруулалт
        left = tk.Frame(body, bg="#0b2030", width=int(235 * ui_scale), highlightbackground="#14506a",
                        highlightthickness=1)
        left.pack(side="left", fill="y", padx=(0, 12))
        left.pack_propagate(False)
        tk.Label(left, text="COMMAND CENTER", fg="#54d8ff", bg="#0b2030",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=(14, 8))
        col_outer, col = scroll_frame(left, "#0b2030")  # жижиг дэлгэцэнд товчнууд гүйлгэгдэнэ
        col_outer.pack(fill="both", expand=True, pady=(0, 8))
        buttons = [
            ("⚙  Тохиргоо", self.settings),
            ("🎙  Дуугаар команд өгөх", self.start_voice),
            ("📝  Word-д бичүүлэх", self.toggle_dictation),
            ("🔽  Жижигрүүлэх", self.minimize_to_tray),
            ("🌐  Интернэт хайлт", self.search_web),
            ("📁  Файл хайх", self.find_file),
            ("📄  Файл уншуулах", self.read_file_dialog),
            ("💻  Код горим (төсөл)", self.code_mode_dialog),
            ("🧠  Тархи (чадварууд)", self.open_brain),
            ("📋  Сурсан чадварууд", lambda: threading.Thread(target=self.list_skills, daemon=True).start()),
            ("🏬  Материалын дэлгүүрүүд", self.suppliers_dialog),
            ("💬  Пэйжийн чат", self.page_window),
            ("🗂  Хавтас цэгцлэх", self.organize_folder),
            ("🖥  Программ нээх", self.open_program_dialog),
        ]
        safe = (self.start_voice, self.minimize_to_tray, self.open_brain)
        for label, command in buttons:
            ttk.Button(col, text=label, command=command if command in safe else self.adult_only(command)).pack(
                fill="x", padx=10, pady=3)
        self.kids_button = ttk.Button(col, text="🧒  Хүүхдийн багш", command=self.toggle_kids)
        self.kids_button.pack(fill="x", padx=10, pady=3)
        self.wake_button = ttk.Button(col, text="", command=self.toggle_wake)
        self.wake_button.pack(fill="x", padx=10, pady=3)
        self._refresh_wake_button()

        right = tk.Frame(body, bg="#0b2030", highlightbackground="#14506a", highlightthickness=1)
        right.pack(side="right", fill="both", expand=True)
        tk.Label(right, text="JARVIS CONSOLE", fg="#54d8ff", bg="#0b2030",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=(14, 8))
        self.hud = None
        hud_h = int(max(200, min(330, self.root.winfo_screenheight() * 0.3)))  # намхан дэлгэцэнд консол багтана
        if CONFIG.get("brain_hud_v2", True) is True:
            try:
                from PIL import ImageTk  # noqa: F401  (неон тархи Pillow-оор зурагдана)
                import jarvis_brain
                self.hud = jarvis_brain.BrainHud(right, self.skills.all(), height=hud_h, on_open=self.open_brain,
                                                 mode=CONFIG.get("brain_style", "3d"))
            except Exception as e:
                log(f"Brain HUD unavailable, using rings: {e}")
                self.hud = None
        if self.hud is None:
            self.hud = HudCanvas(right, height=hud_h)
        self.hud.pack(fill="x", padx=12, pady=(0, 10))
        self.console = tk.Text(right, bg="#06131e", fg="#c6e8f3", insertbackground="white",
                               font=("Consolas", 10), relief="flat", wrap="word",
                               padx=12, pady=12, height=8, highlightthickness=1,
                               highlightbackground="#14506a", highlightcolor="#2a7fa3")
        row = tk.Frame(right, bg="#0b2030")
        row.pack(side="bottom", fill="x", padx=12, pady=(0, 12))
        self.console.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        self.mode_label = tk.Label(row, text="● Үндсэн JARVIS", fg="#6fd3ff", bg="#0b2030", font=("Segoe UI", 9, "bold"))
        self.mode_label.pack(side="left", padx=(0, 6))
        self.mode_exit = ttk.Button(row, text="✖ Гарах", width=8, command=lambda: self.exit_mode())
        self.command_entry = ttk.Entry(row)
        self.command_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._update_mode_badge()
        self.command_entry.bind("<Return>", lambda e: self.submit_command())
        ttk.Button(row, text="Илгээх", command=self.submit_command).pack(side="right")

        footer = tk.Label(self.root, text="JARVIS нь зөвшөөрөлтэй үйлдэл гүйцэтгэнэ. Компьютерийн асаалт нь BIOS/Wake-on-LAN тохиргооноос хамаарна.",
                          fg="#6f9aaa", bg="#071522", font=("Segoe UI", 8))
        footer.pack(side="bottom", pady=(0, 12), before=body)

    # Tkinter-ийг зөвхөн үндсэн thread-ээс хөдөлгөнө. Бусад thread ui() ашиглана.
    MODE_NAMES = {"autocad": "AutoCAD", "sketchup": "SketchUp", "blender": "Blender", "calendar": "Календарь",
                  "word": "Word", "excel": "Excel", "powerpoint": "PowerPoint", "paint": "Paint", "dream": "DREAM AI",
                  "photoshop": "Photoshop"}

    @property
    def last_app(self):
        return getattr(self, "_last_app", None)

    @last_app.setter
    def last_app(self, value):
        self._last_app = value
        if hasattr(self, "_ui_queue"):
            self.ui(self._update_mode_badge)

    def _update_mode_badge(self):
        """Оролтын мөрийн хажууд аль горимд ажиллаж байгааг харуулна."""
        lbl, btn = getattr(self, "mode_label", None), getattr(self, "mode_exit", None)
        if lbl is None:
            return
        app = self._last_app
        try:
            if app:
                lbl.config(text=f"● {self.MODE_NAMES.get(app, str(app).title())} горим", fg="#ffd27a")
                btn.pack(side="left", padx=(0, 8), before=self.command_entry)
            else:
                lbl.config(text="● Үндсэн JARVIS", fg="#6fd3ff")
                btn.pack_forget()
        except Exception as e:
            log(f"mode badge: {e}")

    EXIT_MODE_RE = re.compile(r"(?i)^\s*(?:\S+\s+){0,2}(?:гар|gar|гарах|garah|гаръя|garya|гараад|garaad|гарч\s+ир|garch\s+ir|"
                              r"exit|(?:үндсэн|undsen|main)\s+(?:рүү|ruu|дээрээ|deeree)(?:\s+(?:оч|och|буц|buts)\w*)?)\s*[.!]*\s*$")

    def exit_mode(self, quiet=False):
        app = self._last_app
        self.last_app = None
        if not quiet:
            if app:
                self.reply(f"{self.MODE_NAMES.get(app, str(app).title())} горимоос гарлаа. Одоо үндсэн JARVIS дээр байна "
                           f"({self.MODE_NAMES.get(app, str(app).title())} өөрөө нээлттэй хэвээр).")
            else:
                self.reply("Та үндсэн JARVIS дээр байна.")

    def ui(self, fn):
        if threading.current_thread() is threading.main_thread():
            fn()
        else:
            self._ui_queue.put(jarvis_phone.carry(fn))

    def _poll_ui_queue(self):
        try:
            while True:
                fn = self._ui_queue.get_nowait()
                try:
                    fn()
                except Exception as e:
                    log(f"UI error: {e}")
        except queue.Empty:
            pass
        self.root.after(50, self._poll_ui_queue)

    def _append(self, text):
        def do():
            self.console.insert("end", text + "\n")
            self.console.see("end")
        self.ui(do)
        log(text)
        job = jarvis_phone.current()
        if job is not None:          # утаснаас өгсөн командын хариу
            job.say(text)

    def _phone_loop(self):
        threading.Thread(target=self.phone.sender, daemon=True).start()
        self.phone.loop()

    def _speak(self, text):
        job = jarvis_phone.current()
        if job is not None:          # хүн хажууд нь байхгүй: компьютер дээр дуугарахгүй
            job.spoken.append(text or "")
            return
        if not text or not CONFIG.get("speak_replies", True) or self.dictating:
            return
        def run():
            try:
                with self._tts_lock:  # нэг зэрэг хоёр дуу унших үед гацахаас сэргийлнэ
                    self.speaking = True
                    self.ui(lambda: self.set_hud("speaking"))
                    voice = CONFIG.get("tts_voice", "mn-MN-YesuiNeural")
                    self.speaker.speak(text, mn_voice=voice if voice != "windows" else "mn-MN-YesuiNeural",
                                       rate=int(CONFIG.get("tts_rate", 0)) + (6 if self.persona == "kiti" else 0),
                                       teacher=self.mode in ("tutor", "homework"),
                                       engine="sapi" if voice == "windows" else "edge",
                                       pitch=18 if self.persona == "kiti" else 0)
            except Exception as e:
                log(f"TTS error: {e}")
            finally:
                time.sleep(0.3)
                self.speaking = False
                self.ui(lambda: self.set_hud("idle"))
        threading.Thread(target=run, daemon=True).start()

    def reply(self, text, speak=None, raw=False):
        if getattr(self, "persona", "") == "kiti" or getattr(self, "mode", "") == "homework":
            text = jarvis_tts.fix_mult_wording(text)  # "4 удаа 5" → "4-ийг үржих нь 5"
            speak = jarvis_tts.fix_mult_wording(speak) if speak else speak
        corr = getattr(self, "corrections", None)
        if corr is not None and not raw:
            text = corr.apply(text)
            speak = corr.apply(speak) if speak else speak
        self._log_reply(text)
        self._save_talk()
        step = jarvis_phone.task()
        if step is not None:
            step.said.append(text)
        self._append(("KITI: " if self.persona == "kiti" else "JARVIS: ") + text)
        if self.overlay is not None:
            self.ui(lambda: self.overlay.set_text(text) if self.overlay.visible() else None)
        self._speak(text if speak is None else speak)

    @staticmethod
    def _short_speech(text, limit=450):
        """Урт (код агуулсан) хариултын эхний хэсгийг л чангаар уншина."""
        t = re.sub(r"```.*?```", " ", text, flags=re.S)
        t = re.sub(r"`[^`]*`", " ", t)
        if len(t) <= limit:
            return t
        cut = t[:limit]
        end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "), cut.rfind("\n"))
        return (cut[:end + 1] if end > 100 else cut) + " Дэлгэрэнгүйг дэлгэц дээр харна уу."

    def submit_command(self):
        command = self.command_entry.get().strip()
        self.command_entry.delete(0, "end")
        if command:
            self._append("YOU: " + command)
            threading.Thread(target=self.handle_command, args=(command,), daemon=True).start()

    # ---------- HUD / цонх ----------
    STATUS_TEXT = {"idle": ("● SYSTEM ONLINE", "#5df2b0"), "listening": ("● LISTENING...", "#ffd166"),
                   "thinking": ("● THINKING...", "#b48cff"), "speaking": ("● SPEAKING", "#5df2b0"),
                   "dictating": ("● DICTATING → WORD", "#ff9f43")}

    def set_status(self, text):
        """Төлөвийн мөрөнд ажлын явц (зөвхөн цонхны thread-ээс)."""
        self.status_label.config(text="● " + text[:60], fg="#b48cff")

    def set_hud(self, state):
        if self.dictating and state == "idle":
            state = "dictating"
        if self.command_pending and state == "idle":
            state = "listening"
        self.hud.set_state(state)
        if self.overlay:
            self.overlay.hud.set_state(state)
        text, color = self.STATUS_TEXT.get(state, self.STATUS_TEXT["idle"])
        if getattr(self, "persona", "jarvis") == "kiti" and state == "idle":
            text, color = self.KITI_THEME
        self.status_label.config(text=text, fg=color)
        if state == "idle":
            self._overlay_maybe_hide()

    def main_hidden(self):
        try:
            return self.root.state() in ("withdrawn", "iconic")
        except tk.TclError:
            return False

    def _overlay_maybe_hide(self):
        if (self.overlay and self.overlay.visible() and not self.command_pending
                and not self.dictating and not self.speaking):
            self.overlay.hide_later(4500)

    def show_overlay(self):
        if self.main_hidden():
            if self.overlay is None:
                self.overlay = RingOverlay(self)
            self.overlay.show()

    def show_main(self):
        if self.overlay:
            self.overlay.hide()
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        if self._pending_update:  # нуугдмал байхад гарсан шинэчлэлтийг одоо асууна
            self._pending_update = False
            threading.Thread(target=self.check_update, args=(False,), daemon=True).start()

    def listen_instances(self, srv):
        """Хоёр дахь JARVIS асахыг оролдвол энэ цонхыг харуулна."""
        def loop():
            while not self._closing:
                try:
                    conn, _ = srv.accept()
                    with conn:
                        msg = conn.recv(16)
                        if self._closing:
                            return  # хаагдаж байгаа JARVIS "ok" гэж хариулахгүй: шинэ нь өөрөө асна
                        conn.sendall(f"ok2 {APP_VERSION} {os.getpid()}".encode())
                    if msg.startswith(b"show"):
                        self.ui(self.show_main)
                except OSError:
                    return
        threading.Thread(target=loop, daemon=True).start()

    AUTOSTART_WORDS = ["асахад", "ashad", "asahad", "асаахад", "asaahad", "startup", "автоматаар ас", "avtomataar as",
                       "windows асах", "windows ash"]
    AUTOSTART_OFF = ["болих", "boli", "битгий", "bitgii", "bitgiy", "унтраа", "untraa", "хас!", "has!", "off", "больё",
                     "зогсоо", "zogsoo", "хэрэггүй", "heregui", "hereggui"]

    def autostart_command(self, c):
        off = self._has(c, self.AUTOSTART_OFF)
        try:
            set_autostart(not off)
        except Exception as e:
            self.reply(f"Автоматаар асах тохиргоог хийж чадсангүй: {e}")
            return
        if off:
            self.reply("За, компьютер асахад JARVIS автоматаар асахгүй болголоо.")
        else:
            if autostart_status()[1] is False and autostart_status()[0]:
                self.reply(autostart_status_text())
                return
            self.reply("Боллоо. Компьютер асахад JARVIS нуугдмал асаж, цагны хажууд (tray) суугаад \"Жарвис\" гэж "
                       "дуудахыг сонсоно. Цонхыг нь \"Жарвис нээгд\" гэж хэлэх эсвэл tray-ийн дүрс дээр дарж гаргана.")

    def minimize_to_tray(self):
        self._start_tray()
        if not CONFIG.get("wake_word_enabled", True):
            self.set_wake(True, announce=False)
        self._ensure_voice_loop()
        if self.tray is None:
            # Tray-ийн дүрс үүсээгүй бол цонхыг бүр нууж болохгүй: taskbar дээр жижигрүүлж үлдээнэ
            self.root.deiconify()
            self.root.iconify()
            startup_log("tray icon unavailable; minimized to taskbar instead")
            log("Tray unavailable; iconified")
            return
        self.root.withdraw()
        log("Minimized to tray")

    def _start_tray(self):
        if self.tray is not None:
            return
        try:
            import pystray
            from PIL import Image, ImageDraw
        except ImportError:
            log("pystray/Pillow not installed; tray icon disabled")
            startup_log("pystray/Pillow not installed; tray icon disabled")
            return
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.ellipse((4, 4, 60, 60), outline=(84, 216, 255, 255), width=6)
        d.ellipse((22, 22, 42, 42), fill=(84, 216, 255, 255))
        menu = pystray.Menu(
            pystray.MenuItem("JARVIS нээх", lambda icon, item: self.ui(self.show_main), default=True),
            pystray.MenuItem("\"Жарвис\" гэж дуудахад сонсох", lambda icon, item: self.toggle_wake(),
                             checked=lambda item: bool(CONFIG.get("wake_word_enabled", False))),
            pystray.MenuItem("Гарах", lambda icon, item: self.ui(self.quit_app)),
        )
        try:
            self.tray = pystray.Icon("JARVIS", img, "JARVIS — 'Jarvis' гэж дуудаарай", menu)
            self.tray.run_detached()
        except Exception as e:
            self.tray = None
            log(f"Tray icon failed: {e}")
            startup_log(f"tray icon failed: {e!r}")
            return
        if self.hidden_start and not getattr(self, "_start_notified", False):
            self._start_notified = True

            def notify():
                time.sleep(2)
                try:
                    self.tray.notify("JARVIS аслаа. \"Жарвис\" гэж дуудаарай, эсвэл энэ дүрс дээр дарж нээнэ.", "JARVIS")
                except Exception as e:
                    startup_log(f"tray notify failed: {e}")
            threading.Thread(target=notify, daemon=True).start()

    # ---------- Дуу: нэг микрофон, гурван горим (сэрээх үг / команд / Word-д бичүүлэх) ----------
    WAKE_RE = re.compile(r"(джарвис|жарвис|жарвиз|жаарвис|жарвас|жарбис|жавис|дарвис|jarvis|jarvys|jarwis|jervis|zharvis|harvis|"
                         r"китти|кити|кити|кетти|кити|китэ|kitti|kitty|kiti|kity|keti|ketti|kiddy)",
                         re.IGNORECASE)

    def wake_active(self):
        """'Жарвис' гэж дуудахыг сонсох эсэх: тохиргоо асаалттай, мөн чимээгүй цагт биш бол."""
        if not CONFIG.get("wake_word_enabled", False):
            return False
        quiet = str(CONFIG.get("wake_quiet_hours", "") or "").strip()
        m = re.match(r"^(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})$", quiet)
        if m:
            now = datetime.now().hour * 60 + datetime.now().minute
            a = int(m.group(1)) * 60 + int(m.group(2))
            b = int(m.group(3)) * 60 + int(m.group(4))
            inside = a <= now < b if a <= b else (now >= a or now < b)  # шөнө дамнасан хугацаа (22:00-07:00)
            if inside:
                return False
        return True

    def set_wake(self, enabled, announce=True):
        CONFIG["wake_word_enabled"] = bool(enabled)
        save_config()
        self.ui(self._refresh_wake_button)
        if enabled:
            self._ensure_voice_loop()
        if announce:
            self.reply("Сонсох горим асаалаа. \"Жарвис\" гэж дуудаарай." if enabled else
                       "Сонсох горим унтарлаа. Микрофон сонсохгүй. Буцааж асаах бол 🎧 товч эсвэл tray цэсийг ашиглана уу.")

    def toggle_kids(self):
        cmd = "хичээл дуусга" if self.mode == "homework" else "хүүхдийн багш"
        threading.Thread(target=self.handle_command, args=(cmd,), daemon=True).start()

    def _refresh_kids_button(self):
        if getattr(self, "kids_button", None) is not None:
            self.kids_button.config(text="🧒  Багш горим: АСААЛТТАЙ" if self.mode == "homework" else "🧒  Хүүхдийн багш")

    def toggle_wake(self):
        self.set_wake(not CONFIG.get("wake_word_enabled", False))

    def _refresh_wake_button(self):
        if getattr(self, "wake_button", None) is not None:
            on = CONFIG.get("wake_word_enabled", False)
            self.wake_button.config(text="🎧  Сонсох: АСААЛТТАЙ" if on else "🔇  Сонсох: УНТРААЛТТАЙ")

    def start_voice(self):
        """'Дуугаар команд өгөх' товч: дараагийн хэлсэн өгүүлбэрийг команд гэж авна."""
        self.command_pending = True
        self.command_deadline = time.time() + 10
        self.set_hud("listening")
        self._append("JARVIS: Сонсож байна...")
        self._ensure_voice_loop()

    def _ensure_voice_loop(self):
        if self._voice_thread is not None and self._voice_thread.is_alive():
            return
        self._voice_thread = threading.Thread(target=self._voice_loop, daemon=True)
        self._voice_thread.start()

    def _voice_loop(self):
        try:
            import speech_recognition as sr
        except ImportError:
            self.reply("SpeechRecognition сан суугаагүй байна. install.bat-ийг ажиллуулна уу.")
            return
        recognizer = sr.Recognizer()
        recognizer.dynamic_energy_threshold = True
        recognizer.pause_threshold = 0.9
        try:
            mic = sr.Microphone()
        except Exception as e:
            log(f"Microphone error: {e}")
            self.command_pending = False
            self.ui(lambda: self.set_hud("idle"))
            self._mic_tries = getattr(self, "_mic_tries", 0) + 1
            if self.hidden_start and self._mic_tries <= 12:
                # Компьютер дөнгөж асахад микрофон бэлэн болоогүй байж болно: 20 секунд тутам дахин оролдоно
                startup_log(f"microphone not ready ({e}); retry {self._mic_tries}/12 in 20s")
                threading.Timer(20, self._ensure_voice_loop).start()
                return
            self.reply("Микрофон олдсонгүй. Микрофоноо залгаад дахин оролдоно уу.")
            return
        net_warned = False
        with mic as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.8)
            while not self._closing:
                if self.command_pending and time.time() > self.command_deadline:
                    self.command_pending = False
                    self.ui(lambda: self.set_hud("idle"))
                active = self.dictating or self.command_pending or self.wake_active()
                if not active or self.speaking:
                    time.sleep(0.2)
                    continue
                try:
                    audio = recognizer.listen(source, timeout=3, phrase_time_limit=25 if self.dictating else 10)
                except sr.WaitTimeoutError:
                    continue
                except Exception as e:
                    log(f"Listen error: {e}")
                    time.sleep(1)
                    continue
                if self.speaking:
                    continue  # JARVIS-ийн өөрийнх нь дууг сонсчихсон
                text = ""
                try:
                    text = recognizer.recognize_google(audio, language="mn-MN")
                except sr.UnknownValueError:
                    if self.command_pending:
                        try:
                            text = recognizer.recognize_google(audio, language="en-US")
                        except Exception:
                            text = ""
                except sr.RequestError as e:
                    log(f"Speech API error: {e}")
                    if not net_warned:
                        net_warned = True
                        self.reply("Дуу таних үйлчилгээнд холбогдож чадсангүй. Интернетээ шалгана уу.")
                    time.sleep(2)
                    continue
                text = (text or "").strip()
                if text:
                    try:
                        self._on_speech(text)
                    except Exception as e:
                        log(f"Speech handling error: {e}")

    def _on_speech(self, text):
        if self.dictating:
            self._dictation_input(text)
            return
        if self.command_pending:
            self.command_pending = False
            self._append("VOICE: " + text)
            threading.Thread(target=self.handle_command, args=(text,), daemon=True).start()
            return
        m = self.WAKE_RE.search(text)
        if not m:
            return
        rest = text[m.end():].strip(" ,.!?-")
        self.ui(self.show_overlay)
        self._append("VOICE: " + text)
        name = "kiti" if self.KITI_RE.match(m.group(1)) else "jarvis"
        if len(rest) >= 2:
            threading.Thread(target=self.handle_command, args=(f"{name} {rest}",), daemon=True).start()
        else:
            changed = self.set_persona(name)
            self.command_pending = True
            self.command_deadline = time.time() + 10
            self.ui(lambda: self.set_hud("listening"))
            if name == "kiti":
                self.reply("Сайн уу, найз минь! Кити сонсож байна. Юу хийх вэ?" if changed else "Кити сонсож байна!")
            else:
                self.reply("Тийм ээ, сонсож байна." if not changed else "Жарвис байна. Тийм ээ, сонсож байна.")

    # ---------- Word-д дуугаар бичүүлэх ----------
    DICTATION_STOP = ["зогс", "бичиж дуус", "бичээд дуус", "дуусгая", "дууслаа", "болсон", "болно оо",
                      "zogs", "bichij duus", "duusgaya", "duuslaa", "bolson", "stop dictation", "stop"]

    def _get_office(self):
        if self.office is None:
            self.office = jarvis_office.OfficeWorker(log)
        return self.office

    def start_dictation(self, new_doc=False):
        office = self._get_office()
        try:
            status = office.open_word(new=new_doc)
        except Exception as e:
            self.reply(f"Word-ийг нээж чадсангүй: {e}")
            return
        if status == "nocom":
            self.reply("Дуугаар бичүүлэхэд Microsoft Word болон pywin32 сан хэрэгтэй. install.bat-ийг дахин ажиллуулна уу.")
            return
        self._dictation_new_sentence = True
        self.reply(("Нээлттэй байсан Word дээр" if status == "reused" else "Word-ийг нээлээ,")
                   + " бичихэд бэлэн. Ярьж эхлээрэй. Дуусгахдаа \"зогс\" гэж хэлээрэй.")
        # Мэдэгдлээ уншиж дуустал хүлээгээд бичиж эхэлнэ (өөрийн дууг бичихгүйн тулд)
        time.sleep(0.5)
        while self.speaking:
            time.sleep(0.2)
        self.dictating = True
        self.ui(lambda: self.set_hud("dictating"))
        self._ensure_voice_loop()

    def toggle_dictation(self):
        if self.dictating:
            self.stop_dictation()
        else:
            threading.Thread(target=self.start_dictation, daemon=True).start()

    def stop_dictation(self):
        self.dictating = False
        self.ui(lambda: self.set_hud("idle"))
        self.reply("Бичиж дууслаа. Word-ийн баримтаа хадгалахаа мартуузай.")

    def _dictation_input(self, text):
        t = text.strip()
        low = t.lower()
        if len(low.split()) <= 3 and self._has(low, self.DICTATION_STOP):
            self.stop_dictation()
            return
        office = self._get_office()
        try:
            if self._has(low, ["шинэ мөр", "shine mur", "new line", "дараагийн мөр"]) and len(low.split()) <= 3:
                office.type_text("", new_paragraph=True)
                self._dictation_new_sentence = True
                return
            m = re.match(r"^(гарчиг|garchig|heading)\s+(.+)$", t, re.I)
            if m:
                office.type_text(m.group(2).strip().capitalize(), style=jarvis_office.WD_H1, new_paragraph=True)
                office.type_text("", style=jarvis_office.WD_NORMAL)
                self._dictation_new_sentence = True
                return
            replacements = [(r"\s*асуултын тэмдэг", "?"), (r"\s*анхаарлын тэмдэг", "!"), (r"\s*таслал", ","),
                            (r"\s*хоёр цэг", ":"), (r"\s+цэг(?=\s|$)", "."), (r"\s*шинэ мөр", "\n")]
            for pattern, repl in replacements:
                t = re.sub(pattern, repl, t, flags=re.I)
            if self._dictation_new_sentence and t:
                t = t[0].upper() + t[1:]
            self._dictation_new_sentence = t.rstrip().endswith((".", "?", "!", "\n"))
            parts = t.split("\n")
            for i, part in enumerate(parts):
                office.type_text(part.strip() + (" " if i == len(parts) - 1 and part.strip() else ""),
                                 new_paragraph=i < len(parts) - 1)
            self._append("✍ " + t)
        except Exception as e:
            log(f"Dictation error: {e}")
            self.dictating = False
            self.ui(lambda: self.set_hud("idle"))
            self.reply("Word руу бичиж чадсангүй. Word нээлттэй байгаа эсэхийг шалгана уу.")

    # ---------- Word / Excel-ийн AI баримт ----------
    WORD_WORDS = ["word!", "ворд", "vord!", "уорд", "docx", "баримт бичиг", "barimt bichig", "word-д", "word-oor", "wordoor"]
    EXCEL_WORDS = ["excel", "эксел", "ексел", "eksel", "exel", "xlsx", "spreadsheet", "хүснэгт", "husnegt", "khusnegt"]
    DICTATE_WORDS = ["minii helsneer", "minii helseneer", "minii helsniig", "миний хэлснээр", "миний хэлснийг",
                     "helsniig bich", "хэлснийг бич", "dagaj bich", "дагаж бич", "bichij av", "бичиж ав", "dictat",
                     "ярьснаар", "yarisnaar", "миний ярьж", "minii yarij", "duugaar bich", "дуугаар бич"]
    WRITE_VERBS = ["бич", "bich", "бэлтгэ", "beltge", "зохио", "zohio", "хий", "hii!", "hiij", "hiigeech", "hiigeerei",
                   "үүсгэ", "uusge", "write", "create", "make", "draft", "гарга", "garga", "тооцоол", "tootsool"]
    DOC_PROMPT = ("You are a professional writer and office assistant. Write the complete document the user asks for, "
                  "ready to use, in Markdown: '# ' title, '## ' sections, '### ' subsections, '- ' bullets, "
                  "'1. ' numbered lists and Markdown tables where useful. Professional tone, concrete content, "
                  "no placeholders unless unavoidable, no preamble or closing remarks. Write in the user's language; "
                  "if the request is Mongolian (Cyrillic or Latin letters) write in Mongolian Cyrillic.")
    XL_PROMPT = ("You are an expert Excel analyst. Design the spreadsheet the user asks for and output ONLY JSON:\n"
                 '{"title": "...", "sheets": [{"name": "...", "columns": ["Header", ...], '
                 '"rows": [[value, ...], ...], "formats": ["", "#,##0", "0.0%", "yyyy-mm-dd", ...]}]}\n'
                 "Row 1 is the header and data starts on row 2. Use real Excel formulas as strings starting with '=' "
                 "(English function names, A1 references) for totals, sums, averages and calculations; add a totals row "
                 "when it makes sense. Use realistic example data if the user gives none (10-25 rows). formats has one "
                 "Excel number format per column ('' for text). For schedules / time plans (цагийн хуваарь, төлөвлөгөө) "
                 "use rows for time slots and columns for days or tasks, with times like 07:00-08:00. "
                 "Use the user's language for names and headers "
                 "(Mongolian Cyrillic for Mongolian requests).")

    TOPIC_FILLER = {"word", "ворд", "excel", "эксел", "deer", "дээр", "eh", "эх", "beltgel", "бэлтгэл", "bich", "бич",
                    "bichij", "бичиж", "bichih", "бичих", "bicheerei", "бичээрэй", "ugnuu", "өгнөө", "ug", "өг", "ugooch",
                    "өгөөч", "hii", "хий", "hiij", "хийж", "hiigeech", "хийгээч", "neg", "нэг", "barimt", "баримт",
                    "husnegt", "хүснэгт", "uusge", "үүсгэ", "beltge", "бэлтгэ", "draft", "write", "make", "create",
                    "jarvis", "zaa", "за", "ter", "тэр", "deer", "dotor", "дотор", "nee", "нээ", "shineer", "шинээр"}

    def _office_topic(self, command):
        words = re.findall(r"\w+", command.lower())
        return [w for w in words if w not in self.TOPIC_FILLER]

    def office_task(self, command, kind):
        self.brain_flash("office")
        self.brain_flash("prog:excel" if "excel" in str(kind).lower() else "prog:word")
        self.last_app = kind
        office = self._get_office()
        c = command.lower()
        wants_content = self._has(c, self.WRITE_VERBS)
        force_new = self._has(c, self.NEW_WINDOW_WORDS)
        if wants_content and not self._office_topic(command):
            # "eh beltgel bich" гэх мэт сэдэвгүй бол сэдвийг асууна
            self.awaiting_topic = kind
            self.reply("Юуны тухай бичих вэ? Сэдвээ хэлээрэй. Жишээ нь: \"ажлын тайлан\", \"ажилд орох өргөдөл\".")
            return
        if not wants_content:
            if kind == "word":
                if office.has_com():
                    status = office.open_word(new=force_new)
                    self.reply("Word аль хэдийн нээлттэй байсан тул түүнийг ашиглалаа." if status == "reused" else "Word нээлээ.")
                elif jarvis_system.is_running("word") and not force_new:
                    jarvis_system.focus_program("word")
                    self.reply("Word аль хэдийн нээлттэй байна.")
                else:
                    os.startfile("winword")
                    self.reply("Word нээлээ.")
            else:
                if jarvis_system.is_running("excel") and not force_new:
                    jarvis_system.focus_program("excel")
                    self.reply("Excel аль хэдийн нээлттэй байсан тул тэр цонхыг урд гаргалаа.")
                else:
                    os.startfile("excel")
                    self.reply("Excel нээлээ.")
            return
        self.ui(lambda: self.set_hud("thinking"))
        self.reply(("Word баримтыг" if kind == "word" else "Excel хүснэгтийг") + " AI-аар бэлтгэж байна...")
        if kind == "word":
            text = self.ask_ai(command, system=self.DOC_PROMPT)
            if text.startswith("AI ") or text.startswith("Энэ "):
                self.ui(lambda: self.set_hud("idle"))
                self.reply(text)
                return
            try:
                where, how = office.write_document(text, title_hint=command[:30], new_doc=force_new)
                self.reply("Word дээр баримтыг бичлээ." if how == "word" else f"Word файл бэлэн боллоо: {where}")
            except Exception as e:
                self.reply(f"Word баримт үүсгэхэд алдаа гарлаа: {e}")
        else:
            data = None
            for attempt in range(2):
                text = self.ask_ai(command if attempt == 0 else command + "\nReturn valid JSON only.", system=self.XL_PROMPT)
                if text.startswith("AI ") or text.startswith("Энэ "):
                    self.ui(lambda: self.set_hud("idle"))
                    self.reply(text)
                    return
                try:
                    data = jarvis_office.parse_sheet_json(text)
                    break
                except Exception as e:
                    log(f"Sheet JSON error: {e}")
            if data is None:
                self.ui(lambda: self.set_hud("idle"))
                self.reply("AI хүснэгтийг буруу форматаар буцаалаа. Дахин оролдоно уу.")
                return
            try:
                where, how = office.write_workbook(data)
                self.reply("Excel дээр хүснэгтийг бэлдлээ." if how == "excel" else f"Excel файл бэлэн боллоо: {where}")
            except Exception as e:
                self.reply(f"Excel хүснэгт үүсгэхэд алдаа гарлаа: {e}")
        self.ui(lambda: self.set_hud("idle"))

    # ---------- Google Calendar (нэвтрэх эрх шаардахгүй: бэлэн холбоос эсвэл .ics файл) ----------
    CALENDAR_WORDS = ["calendar", "календар", "kalendar", "хуанли", "huanli", "khuanli", "сануулга", "sanuulga",
                      "remind", "уулзалт товло", "uulzalt tovlo", "товлол", "tovlol"]
    CAL_PROMPT = ("You turn the user's scheduling request into calendar events. Current local date and time: {now} "
                  "({weekday}). Output ONLY JSON: {{\"events\": [{{\"title\": \"...\", \"start\": \"YYYY-MM-DDTHH:MM\", "
                  "\"end\": \"YYYY-MM-DDTHH:MM\", \"description\": \"...\", \"repeat\": \"\"|\"DAILY\"|\"WEEKLY\"|\"MONTHLY\", "
                  "\"count\": 0}}]}}. Resolve relative dates (margaash/маргааш = tomorrow, nuguudur/нөгөөдөр = day after, "
                  "weekday names) against the current date. Default duration 1 hour if not given. For a weekly study or work "
                  "plan create one event per activity with repeat WEEKLY. Titles and descriptions in Mongolian Cyrillic if the "
                  "request is Mongolian. Maximum 30 events.")

    def calendar_task(self, command):
        self.last_app = "calendar"
        now = datetime.now()
        weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        self.ui(lambda: self.set_hud("thinking"))
        self.reply("Хуанлийн төлөвлөгөөг бэлтгэж байна...")
        events = None
        for attempt in range(2):
            text = self.ask_ai(command if attempt == 0 else command + "\nReturn valid JSON only.",
                               system=self.CAL_PROMPT.format(now=now.strftime("%Y-%m-%d %H:%M"), weekday=weekdays[now.weekday()]))
            if text.startswith("AI ") or text.startswith("Энэ "):
                self.ui(lambda: self.set_hud("idle"))
                self.reply(text)
                return
            try:
                events = parse_events(text)
                break
            except Exception as e:
                log(f"Calendar JSON error: {e}")
        self.ui(lambda: self.set_hud("idle"))
        if not events:
            self.reply("Хуанлийн үйл явдлыг ойлгож чадсангүй. Огноо, цагийг тодорхой хэлээд дахин оролдоно уу.")
            return
        lines = [f"📅 {e['start']:%m/%d %H:%M}–{e['end']:%H:%M}  {e['title']}" + (f"  ({e['repeat'].lower()})" if e["repeat"] else "")
                 for e in events]
        self._append("\n".join(lines))
        if len(events) <= 3:
            # Цөөн үйл явдал: Google Calendar-ийн бөглөгдсөн цонхыг нээнэ, та "Save" дарахад л болно
            for e in events:
                webbrowser.open(google_calendar_link(e, CONFIG.get("timezone", "Asia/Ulaanbaatar")))
                time.sleep(0.4)
            self.reply(f"Google Calendar дээр {len(events)} үйл явдлыг бөглөж нээлээ. Хадгалах (Save) товчийг дарна уу.")
        else:
            # Олон үйл явдал: .ics файл үүсгээд Google Calendar-ийн импортын хуудсыг нээнэ
            folder = jarvis_office.OUTPUT_DIR
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / f"JARVIS_huvaari_{now:%Y%m%d_%H%M%S}.ics"
            path.write_text(make_ics(events), encoding="utf-8")
            webbrowser.open("https://calendar.google.com/calendar/r/settings/export")
            try:
                subprocess.Popen(["explorer", "/select,", str(path)])
            except Exception:
                pass
            self.reply(f"{len(events)} үйл явдалтай хуанлийн файл үүсгэлээ: {path.name}. Нээгдсэн Google Calendar-ийн "
                       "Import хэсэгт энэ файлыг сонгоод Import дарна уу.")

    # ---------- Шинэчлэлт (GitHub Release) ----------
    UPDATE_WORDS = ["шинэчлэ", "shinechle", "shinechil", "update", "шинэ хувилбар", "shine huvilbar"]

    def check_update(self, manual=False):
        repo = str(CONFIG.get("update_repo", "") or "").strip()
        if not repo:
            if manual:
                self.reply("Шинэчлэлтийн холбоос хараахан тохируулагдаагүй байна. Тохиргоо хэсэгт GitHub репозиторийн нэрийг оруулна уу.")
            return
        if manual and self.updater.installed:  # өөрөө суулгаад ажил дуусахыг хүлээж байсан
            self.reply(f"v{self.updater.installed} суучихсан байна. JARVIS дахин асна.")
            time.sleep(3)
            self.ui(self.restart_updated)
            return
        try:
            info = jarvis_update.latest_release(repo)
        except Exception as e:
            log(f"Update check failed: {e}")
            if manual:
                self.reply(f"Шинэчлэлт шалгаж чадсангүй: {e}")
            return
        if not info or not info["version"] or not jarvis_update.is_newer(info["version"], APP_VERSION):
            if manual:
                self.reply(f"Та хамгийн сүүлийн хувилбар (v{APP_VERSION}) дээр байна.")
            return
        if not manual and jarvis_update.load_state(BASE_DIR).get("failed") == info["version"]:
            return  # асаж чадаагүй хувилбарыг дахин санал болгохгүй
        if getattr(sys, "frozen", False) or not info["zip_url"]:
            self.reply(f"Шинэ хувилбар v{info['version']} гарсан байна. Татах хуудсыг нээлээ.")
            if info.get("page"):
                webbrowser.open(info["page"])
            return
        if self.main_hidden():
            # Нуугдмал үед харагдахгүй асуулт гаргахгүй: цонхыг нээхэд асууна
            self._pending_update = True
            log(f"Update v{info['version']} available; will ask when the window is shown")
            if self.tray is not None:
                try:
                    self.tray.notify(f"JARVIS v{info['version']} гарсан. Цонхыг нээхэд суулгах эсэхийг асууна.", "JARVIS")
                except Exception:
                    pass
            return
        notes = info["notes"] = jarvis_update.whats_new(repo, info, APP_VERSION) or "(тайлбаргүй)"
        if not self.ask_yes_no("JARVIS шинэчлэлт",
                               f"Шинэ хувилбар v{info['version']} гарсан байна (одоо v{APP_VERSION}).\n\n{notes}\n\n"
                               "Одоо татаж суулгах уу? Таны тохиргоо, түлхүүр хэвээр үлдэнэ."):
            return
        if not self.updater.lock.acquire(blocking=False):
            self.reply("Шинэчлэлтийг аль хэдийн суулгаж байна. Дуусмагц JARVIS дахин асна.")
            return
        self.reply("Шинэ хувилбарыг татаж байна...")
        done = False
        try:
            def confirm(files, saved):
                return self.ask_yes_no("JARVIS шинэчлэлт", "Та JARVIS-ийн дараах файлуудыг өөрөө өөрчилсөн байна:\n\n" +
                                       "\n".join("• " + f for f in files[:12]) +
                                       f"\n\nШинэчлэлт эдгээрийг шинэ хувилбараар солино. Таны хувилбарын хуулбарыг "
                                       f"{saved} хавтсанд хадгаллаа.\n\nҮргэлжлүүлж шинэчлэх үү?")
            _, backup = jarvis_update.install_zip(info["zip_url"], BASE_DIR, log, confirm=confirm)
            self.update_installed(info, backup)
            done = True
        except jarvis_update.UpdateCancelled:
            self.reply("За, шинэчлэлтийг цуцаллаа. Таны өөрчилсөн файлууд хэвээр байна.")
            return
        except Exception as e:
            self.note_gap("crash", f"update v{info['version']}: {e}", "shinechleh")
            log(f"Update install failed: {e}")
            self.reply(f"Шинэчлэлт амжилтгүй боллоо: {e}")
            return
        finally:
            if not done:
                self.updater.lock.release()
        self.reply(f"v{info['version']} суулаа. JARVIS дахин асна.")
        time.sleep(3)
        self.ui(self.restart_updated)

    def update_installed(self, info, backup, quiet=False):
        """Файлууд солигдсон: асахгүй бол буцаах тэмдэг, дахин асаад хэлэх зүйлийг бичнэ. quiet: хэрэглэгч хажууд нь байхгүй байж магадгүй."""
        self._update_mark = (backup, APP_VERSION, info["version"])
        jarvis_update.mark_pending(BASE_DIR, *self._update_mark)
        notes = info["notes"] if not quiet and info["notes"].startswith("•") else jarvis_update.whats_new(CONFIG.get("update_repo"), info, APP_VERSION)
        jarvis_update.drop_resume(BASE_DIR)
        jarvis_update.save_resume(BASE_DIR, **{"from": APP_VERSION, "to": info["version"], "notes": notes, "quiet": quiet})
        startup_log(f"update v{APP_VERSION} -> v{info['version']} installed; restarting")

    def restart_updated(self):
        """Суусан шинэ хувилбараар дахин асаана. Бичиж байсан текст, цонхны байрлалыг үлдээнэ. Зөвхөн цонхны thread-ээс."""
        if self._closing:
            return
        try:
            jarvis_update.mark_pending(BASE_DIR, *self._update_mark)  # хүлээх хооронд дахин асаахыг оролдсон бол тоолуурыг тэглэнэ
            state = self.root.state()
            jarvis_update.save_resume(BASE_DIR, draft=self.command_entry.get(), iconic=state == "iconic",
                                      behind=state == "normal" and self.root.focus_displayof() is None)
        except Exception as e:
            log(f"update resume: {e!r}")
        # Шинэ JARVIS-ийг энэ процесс бүрэн хаагдсаны ДАРАА асаана (__main__ доторх restart_after_exit)
        self.restart_after_exit = "auto"
        self.quit_app()

    def _after_update(self):
        """Шинэчлэлтийн дараа анх асахад юу нэмэгдсэнийг, асаж чадалгүй буцсан бол түүнийг хэлнэ."""
        r = self._resume
        if not r.get("to"):
            return
        jarvis_update.drop_resume(BASE_DIR)
        if r["to"] == APP_VERSION:
            text = f"v{APP_VERSION} боллоо." + (f" Нэмэгдсэн зүйл:\n{r['notes']}" if r.get("notes") else "")
            speak = f"Шинэ хувилбар {APP_VERSION} боллоо."
        else:
            text = speak = f"v{r['to']} асаж чадсангүй тул v{APP_VERSION} руу буцлаа. Таны тохиргоо хэвээр. Дараагийн хувилбарыг өөрөө суулгана."
        self.update_notice(text, "" if r.get("quiet") or self.hidden_start else speak)

    def update_notice(self, text, speak=""):
        """Шинэчлэлтийн мэдээ: цонхонд бичнэ, нуугдмал бол tray мэдэгдэл гаргана. Өөрөө чанга дуугарахгүй."""
        self.reply(text, speak=speak, raw=True)

        def tell():
            if self.tray is not None and self.main_hidden():
                try:
                    self.tray.notify(text[:240], "JARVIS")
                except Exception as e:
                    log(f"tray notify: {e}")
        self.ui(lambda: self.root.after(3000, tell))

    def quit_app(self):
        if getattr(self, "restart_after_exit", None) == "auto":
            try:
                self.restart_after_exit = "hidden" if self.root.state() == "withdrawn" else "visible"
            except tk.TclError:
                self.restart_after_exit = "visible"
        self._closing = True
        self.dictating = False
        if self._health:
            jarvis_health.kill(self._health)
        srv = getattr(self, "instance_srv", None)
        if srv is not None:
            try:
                srv.close()  # портыг шууд чөлөөлнө
            except OSError:
                pass
        if self.tray is not None:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.root.destroy()

    # ---------- Команд таних (кирилл + латин монгол + англи) ----------
    @staticmethod
    def _has(text, keywords):
        """Үгийн эхлэлээр тааруулна: 'hai' нь 'haidaa', 'haigaad'-д таарна, 'chair'-т таарахгүй.
        ө/о, ү/у, ё/е-г адилтгана (орос гартай үед ө, ү-г о, у гэж бичдэг; дуу таниулагч ч заримдаа солино)."""
        text = text.translate(JarvisApp._FOLD)
        for kw in keywords:
            whole = kw.endswith("!")  # "!" төгсгөлтэй бол бүтэн үгээр тааруулна
            kw = kw.rstrip("!").translate(JarvisApp._FOLD)
            pattern = r"(?<![\w])" + re.escape(kw) + (r"(?![\w])" if whole else "")
            if re.search(pattern, text):
                return True
        return False

    # Латин үсгээр бичсэн монгол үйл үгийн түгээмэл хувилбарууд (бүтэн үгээр тааруулна, "!" тэмдэгтэй)
    _HAI = ["hai", "haih", "haij", "haina", "haigaad", "haidaa", "haidaach", "haigaarai", "haiaarai",
            "haiad", "haichih", "haichihaach", "haigaach", "haiya", "haiy", "haiuu", "haih uu", "hailt",
            "haiaad", "haigad", "haigaadah"]
    _OL = ["ol", "oloh", "olood", "oldoo", "olj", "oloorei", "olooroi", "olj ug", "olj uguuch", "olood ug",
           "olood ugooch", "olchih", "oldog", "oloo"]
    SEARCH_VERBS = (["хай", "олж", "олоод", "олоорой", "ол", "find", "search", "look for", "locate"]
                    + [w + "!" for w in _HAI] + ["k" + w + "!" for w in _HAI] + [w + "!" for w in _OL])
    LOCAL_TARGETS = ["файл", "хавтас", "folder", "file", "fail", "havtas", "khavtas", "hawtas",
                     "компьютер", "computer", "дотроос", "dotroos", "дискнээс", "disk"]
    _NEE = ["nee", "neeh", "neej", "neegeed", "neegeerei", "neegeech", "neechih", "neechihaach", "neeed",
            "neeye", "neene", "neeh uu", "neeerei", "neeorei", "neegdeh", "ne", "neeaach", "neegeerai"]
    OPEN_VERBS = ["нээ", "open", "show"] + [w + "!" for w in _NEE]
    FOLDER_WORDS = ["файл", "хавтас", "folder", "file", "fail!", "failiig!", "havtas", "khavtas", "hawtas"]
    NAME_MARKERS = ["гэсэн", "гсн", "gesen", "gsn", "gsen", "нэртэй", "nertei", "named", "called"]
    STOPWORDS = {
        "миний", "minii", "my", "компьютер", "computer", "дээрээс", "deerees", "deer", "дээр",
        "дотроос", "dotroos", "дотор", "dotor", "folder", "folders", "file", "files", "fail", "файл",
        "хавтас", "havtas", "khavtas", "jarvis", "find", "search", "for", "the", "a", "on", "in",
        "pc", "дискнээс", "disk", "нэг", "neg", "өг", "ug", "уу", "uu", "please", "гэсэн", "gesen",
        "gsn", "гсн", "нэртэй", "nertei", "named", "called", "hawtas", "failiig", "файлыг", "хавтсыг",
        "havtsiig", "hawtsiig", "ug", "ugooch", "uguuch", "ugnuu", "ugch", "ugurei", "ugurch", "өгөөч",
        "өгөөрэй", "nadad", "надад", "bn", "bnuu", "baina", "uuch", "zaa", "za", "ok", "jaahan",
        "deerh", "dotorh", "дотрох", "дээрх", "hurdan", "shuud", "шууд",
    }

    def _extract_name(self, command):
        m = re.search(r"[\"'“”«](.+?)[\"'“”»]", command)
        if m:
            return m.group(1).strip()
        words = re.findall(r"[\w.\-]+", command.lower())
        for i, w in enumerate(words):
            if w in self.NAME_MARKERS:
                picked = []
                for prev in reversed(words[:i]):
                    if prev in self.STOPWORDS or self._has(prev, self.SEARCH_VERBS + self.OPEN_VERBS):
                        break
                    picked.insert(0, prev)
                    if len(picked) == 3:
                        break
                if picked:
                    return " ".join(picked)
        rest = [w for w in words if w not in self.STOPWORDS and not self._has(w, self.SEARCH_VERBS + self.OPEN_VERBS)]
        return " ".join(rest).strip()

    TUTOR_START = ["angli hel zaa", "angli hel zaaj", "англи хэл заа", "англи хэл зааж", "angli hel sur", "англи хэл сур",
                   "angli helnii hicheel", "англи хэлний хичээл", "english lesson", "teach me english", "english teacher",
                   "angli helend surga", "англи хэлэнд сурга", "angli hel dasga", "англи хэл дасга"]
    HOMEWORK_START = ["хүүхдийн багш", "huuhdiin bagsh", "bagsh gorim", "багш горим", "kids teacher", "хүүхдэд заа",
                      "huuhded zaa", "гэрийн даалгавар", "geriin daalgavar", "homework", "hicheeld tusl", "хичээлд тусл",
                      "huuhdiin hicheel", "хүүхдийн хичээл", "daalgavar hiihed tusl", "даалгавар хийхэд тусл",
                      "bodlogo bodohod tusl", "бодлого бодоход тусл", "hicheel hiih", "хичээл хийх"]
    TUTOR_STOP = ["hicheel duusga", "хичээл дуусга", "hicheel duusl", "хичээл дуусл", "angli hel boli", "англи хэл боль",
                  "stop lesson", "end lesson", "hicheel zogs", "хичээл зогс"]
    SITES = {
        "facebook": "https://www.facebook.com", "фэйсбүүк": "https://www.facebook.com", "fb!": "https://www.facebook.com",
        "messenger": "https://www.messenger.com", "youtube": "https://www.youtube.com", "ютуб": "https://www.youtube.com",
        "youtub": "https://www.youtube.com", "gmail": "https://mail.google.com", "имэйл": "https://mail.google.com",
        "instagram": "https://www.instagram.com", "инстаграм": "https://www.instagram.com", "insta!": "https://www.instagram.com",
        "tiktok": "https://www.tiktok.com", "тикток": "https://www.tiktok.com", "google translate": "https://translate.google.com",
        "translate": "https://translate.google.com", "орчуулагч": "https://translate.google.com",
        "google maps": "https://maps.google.com", "газрын зураг": "https://maps.google.com", "wikipedia": "https://www.wikipedia.org",
        "github": "https://github.com", "netflix": "https://www.netflix.com", "twitter": "https://x.com", "linkedin": "https://www.linkedin.com",
        "telegram": "https://web.telegram.org", "spotify": "https://open.spotify.com", "chatgpt": "https://chatgpt.com",
        "claude": "https://claude.ai", "pinterest": "https://www.pinterest.com", "unegui": "https://www.unegui.mn", "үнэгүй": "https://www.unegui.mn",
        "ikon": "https://ikon.mn", "news.mn": "https://news.mn", "google drive": "https://drive.google.com",
    }

    QUESTION_WORDS = ["чадах уу", "chadah uu", "chadah yu", "chadna uu", "чадна уу", "boloh uu", "болох уу",
                      "can you", "could you", "how", "what", "why", "which", "яаж", "yaaj", "яагаад", "yagaad",
                      "юу вэ", "yu ve", "yuu ve", "ямар", "yamar", "хэзээ", "hezee", "хаана", "haana", "гэж юу",
                      "gej yu", "gej yuu", "хэн", "hen!", "хэд", "hed!", "мэдэх үү", "medeh uu", "уу?", "үү?"]
    QUESTION_TAILS = {"уу", "үү", "юу", "вэ", "бэ", "uu", "vv", "yu", "yuu", "ve", "be", "we"}

    def _is_question(self, c):
        words = re.findall(r"\w+", c)
        if c.rstrip().endswith("?"):
            return True
        if words and words[-1] in self.QUESTION_TAILS:
            return True
        return self._has(c, self.QUESTION_WORDS)

    def handle_command(self, command):
        try:
            self._handle_command(command)
        except Exception as e:
            import traceback
            tb = traceback.format_exc(limit=8)
            log(f"Command crash: {command!r}\n{tb}")
            self.note_gap("crash", tb[-800:], command)
            self.ui(lambda: self.set_hud("idle"))
            self.reply(f"Уучлаарай, алдаа гарлаа: {type(e).__name__}: {e}. Хөгжлийн тайланд тэмдэглэлээ.")

    # ---------- Тархи: чадвар бүр нэг гэрлийн цэг ----------
    BRAIN_WORDS = ["тархи!", "тархиа!", "тархийг!", "tarhi!", "tarhiaa!", "tarhiig!", "tarkhi!", "tarkhiaa!", "brain!"]
    BRAIN_SHOW = ["харуул", "haruul", "нээ!", "нээгээд", "nee!", "neegeed", "neech", "show", "open"]
    BRAIN_HOOKS = {  # метод -> асаах цэгүүд
        "ask_ai": ("chat", "prog:ai"), "start_voice": ("voice", "prog:mic"), "search_web": ("web", "prog:chrome"),
        "find_file": ("files", "prog:explorer"), "find_files": ("files", "prog:explorer"), "read_file": ("read",),
        "calendar_task": ("calendar", "prog:calendar"), "check_update": ("update", "prog:github"),
        "code_chat": ("code", "prog:vscode"), "test_project": ("test", "prog:vscode"),
        "sketchup_task": ("sketchup", "prog:sketchup"), "house_plan_task": ("sketchup", "prog:sketchup"), "draw_both": ("sketchup", "prog:sketchup"),
        "blender_task": ("blender", "prog:blender"), "learn_skill": ("learn",), "start_dictation": ("office", "prog:word"),
        "open_program_dialog": ("apps",),
    }

    def _wire_brain(self):
        """Чадвар ажиллах бүрт тархины харгалзах цэгийг асаана (тархи нээлттэй үед л)."""
        for name, keys in self.BRAIN_HOOKS.items():
            fn = getattr(self, name, None)
            if not callable(fn):
                continue

            def wrapped(*a, _fn=fn, _keys=keys, **kw):
                for k in _keys:
                    self.brain_flash(k)
                return _fn(*a, **kw)
            setattr(self, name, wrapped)

    def brain_flash(self, key):
        def do():
            for view in (self.brain, getattr(self, "hud", None)):
                if view is not None and hasattr(view, "flash"):
                    view.flash(key)
        self.ui(do)

    def _brain_views(self):
        return [v for v in (self.brain, getattr(self, "hud", None)) if v is not None and hasattr(v, "add_skill")]

    def open_brain(self):
        def build():
            if self.brain is not None:
                try:
                    self.brain.win.deiconify()
                    self.brain.win.lift()
                    return
                except Exception:
                    self.brain = None
            import jarvis_brain

            def closed():
                self.brain = None
            self.brain = jarvis_brain.BrainView(self.root, self.skills.all(), on_close=closed,
                                                mode=CONFIG.get("brain_style", "3d"))
        self.ui(build)

    # ---------- Кити (хүүхэд) / Жарвис (том хүн) ----------
    # Зөвхөн өгүүлбэрийн эхэнд (эсвэл "сайн уу"-ны дараа) дуудсан нэрийг тооцно: "jarvis gsn folder" хавтасны нэр хэвээр
    _NAME_LEAD = r"^\s*(?:(?:сайн\s+уу|sain\s+uu|hi|hello|hey|хөөе|хүүе|huuye)[\s,!]+)?"
    KITI_RE = re.compile(_NAME_LEAD + r"(китти|кити|кетти|китэ|kitti|kitty|kiti|kity|keti|ketti|kiddy)(?!\w)",
                         re.IGNORECASE)
    JARVIS_NAME_RE = re.compile(_NAME_LEAD + r"(джарвис|жарвис|жарвиз|жаарвис|жарвас|жарбис|jarvis|jarvys|jarwis|jervis|zharvis)"
                                r"(?!\w)(?!\s+(?:gsn|гэсэн|gesen|folder|хавтас|havtas|project|төсөл))", re.IGNORECASE)
    KITI_THEME = ("● KITI ONLINE", "#ff8fd0")

    def set_persona(self, name):
        """Нэрээр нь дуудахад горим солигдоно. Өөрчлөгдсөн бол True."""
        if name == self.persona:
            return False
        self.persona = name
        self.history = []
        self.game = None
        if name == "kiti":
            self.mode = "homework"
        elif self.mode == "homework":
            self.mode = "chat"

        def ui():
            try:
                self.root.title("KITI - найз, багш" if name == "kiti" else APP_NAME)
                self._refresh_kids_button()
                self.set_hud("idle")
            except Exception:
                pass
        self.ui(ui)
        return True

    def adult_only(self, fn):
        """Кити горимд файл, программ, тохиргооны товчнууд ажиллахгүй."""
        def wrapped(*a, **kw):
            if self.persona == "kiti":
                self.reply("Энэ товчийг томчууд ашигладаг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно шүү.")
                return None
            return fn(*a, **kw)
        return wrapped

    def _handle_command(self, command):
        self.last_cmd_time = time.time()
        self._turn = {"user": command.strip(), "logged": False, "skip": False}
        self._heard += 1
        command = jarvis_hint.spell(self.normalize_slang(command.strip()))      # "delgest har" → "delgets har"
        # Нэрээр дуудсан бол горимоо солиод нэрийг хасна
        mk, mj = self.KITI_RE.search(command), self.JARVIS_NAME_RE.search(command)
        if mk or mj:
            name = "kiti" if mk else "jarvis"
            m = mk or mj
            changed = self.set_persona(name)
            rest = command[m.end():].strip(" ,.!?-")
            if len(rest) < 2:
                if name == "kiti":
                    self.reply("Сайн уу, найз минь! Би Кити. Хамтдаа тоглох уу, хичээл хийх үү?" if changed
                               else "Кити энд байна! Юу хийх вэ?")
                else:
                    self.reply("Жарвис байна. Танд юугаар туслах вэ?" if changed else "Тийм ээ, сонсож байна.")
                return
            command = rest
        c = command.lower().strip()
        if self.persona == "kiti":
            self._kiti_command(command, c)
            return
        # Горимоос гарах: "gar", "autocad aas gar" (програмыг хаахгүй, JARVIS-ийг хаахгүй)
        if self.EXIT_MODE_RE.match(c):
            self.exit_mode()
            return
        # Пэйжийн чатын хариу: "pagiin chat", "pagiin chat: 5*8 baishin barina". Үйлчлүүлэгчийн бичвэр команд, ярианы түүх болохгүй тул бүхнээс өмнө
        want = jarvis_page.request(self._turn["user"]) if self.mode == "chat" else None
        if want:
            self._turn = None
            self.ui(lambda: self.page_window(want["text"]))
            self.reply("Пэйжийн чатын цонхыг нээлээ. " + ("Хариуны ноорог бэлдэж байна, уншаад зөвшөөрнө үү." if want["text"] else "Мессежээ буулгаад \"Хариу бэлдэх\" дарна уу."))
            return
        # Автомат шинэчлэлт: "avtomat shinechleltiig boli", "avtomat shinechleltiig asaa"
        want = jarvis_update.request(c)
        if want:
            CONFIG["auto_update_install"] = want == "on"
            if want == "on":
                CONFIG["auto_update_check"] = True
            save_config()
            self.reply("За, шинэ хувилбар гарвал сул үедээ өөрөө суулгаж байна." if want == "on" else
                       "За, шинэ хувилбарыг өөрөө суулгахаа болилоо. Асахдаа шалгаад танаас асууна.")
            return
        # Утаснаас команд өгөх: "telegram holboh", "utasnaas komand ogoh"
        if self.mode == "chat" and jarvis_phone.request(c):
            on = self.phone.owner()
            if jarvis_phone.current() is None:
                self.ui(lambda: self.settings(phone_first=True))
            self.reply("Утас холбогдсон байна. Telegram ботдоо командаа бичээд эсвэл 🎤 дуугаар явуулаарай." if on else
                       "Утсаа холбохын тулд (Тохиргооны \"Утаснаас удирдах\" хэсэгт):\n" + jarvis_phone.STEPS, speak="Утсаа холбох зааврыг бичлээ.", raw=True)
            return
        # Явж буй олон алхамт ажлыг зогсоох; санамж: "sanaj av: ...", "sanamjaa haruul", "2-r sanamjiig mart", "yariagaa mart"
        if self._agent_stop is not None and jarvis_phone.task() is None and jarvis_agent.STOP.fullmatch(self._turn["user"]):
            self._agent_stop.set()
            self._render_job.halt() if self._rendering else None
            self.reply("За, зогсоож байна.")
            return
        # Асуулт бол хариулна, ажил эхлүүлэхгүй: "buh hananii render hiij baigaa yu". Рендерийг дундаас нь зогсоох: "zogsoo"
        if jarvis_phone.task() is None and self.mode == "chat":
            if jarvis_ask.stops(self._turn["user"]):
                self.stop_work()
                return
            if jarvis_ask.progress(c, bool(self._rendering or self._acad_job or self._health_busy)):
                self.work_progress(c)
                return
            if jarvis_ask.kind(c) == "polite":               # "render hiij ogoh uu": хүсэлт. Урт ажил бол нэг удаа лавлана
                plain = jarvis_ask.order(command)
                if jarvis_ask.long(c) and not self._rendering and not self.ask_yes_no("JARVIS", f"\"{jarvis_ask.order(c)}\" гэж ойлголоо. Рендер удаан ажиллана. Одоо эхлүүлэх үү?"):
                    self.reply("За, эхлүүлсэнгүй.")
                    return
                command, c = plain, plain.lower()
        want = jarvis_agent.request(self._turn["user"]) if self.mode == "chat" else None
        if want:
            self.memory_command(want)
            return
        # Claude: "claude-aas asuu: ...", "claude zardal", "claude uldegdel 5", "claude 10$ tseneglelee", "claude tsenegleh"
        want = jarvis_claude.request(self._turn["user"]) if self.mode == "chat" else None
        if want:
            self.claude_command(want)
            return
        # Өөрийн шалгалт: "autocad blender shalga", "blender shalga", "buh zuil bolj bain uu", "shinechleltiin daraa shalgahaa boli"
        want = jarvis_health.request(self.normalize_slang(self._turn["user"]).lower()) if self.mode == "chat" else None
        if want and want["do"] == "run":
            threading.Thread(target=self.health_command, args=(want["parts"],), daemon=True).start()
            return
        if want and want["do"] == "report":
            self.health_report()
            return
        if want:
            CONFIG["auto_health_check"] = want["do"] == "on"
            save_config()
            self.reply("За, шинэчлэлт бүрийн дараа AutoCAD, Blender хэсгээ өөрөө шалгана." if want["do"] == "on" else
                       "За, шинэчлэлтийн дараа өөрөө шалгахаа болилоо. \"autocad blender shalga\" гэвэл хүссэн үедээ шалгуулж болно.")
            return
        # Дизайны дүрэм: reels-ийн линк, "durem nem: ...", "durmuudee haruul", "3-r durmiig ustga". Линкийг үг засахаас өмнөх бичвэрээс авна
        said = self._turn["user"]
        want = None if self.mode != "chat" or self._is_capability_question(c) and not jarvis_rules.link_of(said) else jarvis_rules.request(said, lambda ws: self._has(said.lower(), ws))
        if want and not (want["do"] == "reel" and jarvis_catalog.social_request(c, lambda ws: self._has(c, ws))):
            threading.Thread(target=self.rule_command, args=(want,), daemon=True).start()
            return
        # Захиалагчийн байгаа нэг өрөө: "minii zochnii uruu 5.2x3.8, haalga urd, tsonh ard 1.8x1.5, 3 huvilbar", "2-r huvilbariig songo"
        want = jarvis_myroom.request(c, not getattr(self, "_plan_variants", None) and self._my_room().get() is not None, self._is_capability_question(c)) if self.mode == "chat" else None
        if want:
            if want["do"] == "cad" and self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.my_room_command, args=(command, want), daemon=True).start()
            return
        # Метал каркас байшин: "14x10 3 davhar metal karkas baishin zur", "metal karkasiin zagvar haruul", "karkasiin render hii"
        lines = self._frame_lines(command) if self.mode == "chat" and "\n" in command else None
        if lines:
            if self._acad_job or self._rendering:
                self.reply("Өмнөх ажил дуусаагүй байна. Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.frame_batch, args=lines, daemon=True).start()
            return
        want = self._frame_want(c) if self.mode == "chat" and not self._is_capability_question(c) else None
        if want:
            if self._acad_job and want["do"] in ("draw", "edit"):
                self.reply(f"Өмнөх ажил дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.frame_run, args=(command, want), daemon=True).start()
            return
        # Хибрид, СИП, ICF ... хийц, барих аргачлал, шинэ технологийн мэдээ, дулаан алдагдал (jarvis_buildtech, jarvis_hybrid, jarvis_technews, jarvis_buildheat)
        if self.mode == "chat" and self._tech_route(command, c):
            return
        # Дээврийн төмөр ("12x10 dorvon naluu deeveriin tomor zur", "deevriin tehnikiin zurag garga", "deeveriin helber haruul"),
        # металл хавтангийн зураг: фасадын кассет, композит ("20x12x9 fasadiin kompozit havtangiin zurag zur") эсвэл сэндвич ("24x12x6 aguulahiin sendvich havtangiin zurag zur")
        want = self._metal_want(c) if self.mode == "chat" and not self._is_capability_question(c) else None
        if want:
            if self._acad_job:
                self.reply(f"Өмнөх ажил дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.metal_command, args=(command, want), daemon=True).start()
            return
        # Хэрэглэгчийн өөрийн AutoCAD план → 3D: "ene autocad plang 3d bosgo", "plan.dwg-g 9 davhar bolgoj 3d bosgo"
        near = str(self.last_found or "").lower().endswith((".dwg", ".dxf")) or self.last_app == "autocad" and not self._last_plan
        cad = jarvis_cad3d.request(c, lambda ws: self._has(c, ws), said, near) if self.mode == "chat" and not self._is_capability_question(c) else None
        if cad:
            threading.Thread(target=self.cad3d_command, args=(cad, self._has(c, self.THIS_WORDS)), daemon=True).start()
            return
        # Олон давхар барилгын 3D загвар: "9 davhar 15x45 shavar fasadtai tagttai oron suuts web 3d"
        tower = jarvis_tower.request(c, lambda ws: self._has(c, ws)) if self.mode == "chat" and not self._is_capability_question(c) else None
        if tower:
            threading.Thread(target=self.tower_command, args=(tower,), daemon=True).start()
            return
        # "b2b-f.mn ene sitnaas havtan tatan avch baigaa yu": чат загвар дэлгүүрийн боломжийг мэдэхгүй тул хариуг нь эндээс өгнө
        ask = jarvis_catalog.question(c, lambda ws: self._has(c, ws)) if self.mode == "chat" else None
        if ask:
            self.reply(self._catalog().answer(ask), raw=True)
            return
        # Facebook, Instagram дэлгүүрийн зар оруулах: бичвэрт нь "үнэ", "цонх" гэх мэт үг байдаг тул бусад тушаалаас өмнө
        want = None if self.mode != "chat" or self._is_capability_question(c) else jarvis_catalog.social_request(c, lambda ws: self._has(c, ws))
        if want:
            threading.Thread(target=self.goods_command, args=(command, want), daemon=True).start()
            return
        # Хэрэглэгчийн өөрийн өнгө, материалын зохицол: "gal togoog travertin, tsars mod, mat shargal lak, huren gantig zohitsoloor hii", "gal togoog iim ongonii zohitsol garga", "2-r zohitsoloor"
        want = None if self.mode != "chat" or self._is_capability_question(c) or self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + jarvis_dream.WORDS) else jarvis_palette.request(c)
        if want:
            if want["do"] in ("use", "off", "pic", "open") and self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.palette_command, args=(command, want), daemon=True).start()
            return
        # Нэг тушаалаар хоёр программд: "autocad deer 2 davhar 12x9 baishin ajliin zurag, haniin delgees zuraad sketchup deer 3d bosgo"
        kind = self.both_request(c) if self.mode == "chat" else None
        if kind:
            if self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            if self._both_busy:
                self.reply("Өмнөх зураг AutoCAD, SketchUp-д зурагдаж дуусаагүй байна. Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.draw_both, args=(command, kind), daemon=True).start()
            return
        # Хивсэнцэр, дорож: "50x50 saaral droj devs", "untlagiin oroond butneer shargal droj tavi", "drojiin songolt haruul", "heden hairtsag droj heregtei ve"
        want = None if self.mode != "chat" or jarvis_ask.only(c) or self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + self.RENDER_WORDS + jarvis_dream.WORDS) \
            else jarvis_carpet.request(c, lambda ws: self._has(c, ws), time.time() - self._carpets_at < 900 and self._carpets_at > max(self._parquet_at, self._papers_at, self._walls_at, self._ceil_at, self._lamps_at, self._windows_at, self._sconce_at, self._veneer_at))
        if not want and self.mode == "chat" and not jarvis_ask.only(c) and not self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + self.RENDER_WORDS + jarvis_dream.WORDS):      # зигзаг шал: "shaland zig zag shal oruul", "zochnii oroond hushga shevron shal tavi"
            want = jarvis_parquet.request(c, lambda ws: self._has(c, ws), time.time() - self._parquet_at < 900 and self._parquet_at > max(self._carpets_at, self._papers_at, self._walls_at, self._ceil_at, self._lamps_at, self._windows_at, self._sconce_at, self._veneer_at))
        if want:
            if want["do"] not in ("show", "count") and self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.carpet_command, args=(command, want), daemon=True).start()
            return
        # Ханын обой: "oboinii songolt haruul", "5-r oboig songo", "untlagiin oroond tsetsegtei oboi naa", "heden rulon oboi heregtei ve"
        want = None if self.mode != "chat" or jarvis_ask.only(c) or self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + self.RENDER_WORDS + jarvis_dream.WORDS) \
            else jarvis_wallpaper.request(c, lambda ws: self._has(c, ws), time.time() - self._papers_at < 900 and self._papers_at > max(self._walls_at, self._ceil_at, self._lamps_at, self._windows_at, self._sconce_at, self._veneer_at))
        if want:
            if want["do"] in ("set", "next", "drop") and self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.paper_command, args=(command, want), daemon=True).start()
            return
        # Нэг ханын өнгө: "delgees 10 ongiig soli". Зөвхөн тэр хана, түүнтэй холбоотой хуудас өөрчлөгдөнө
        want = jarvis_elev.paint_request(c, lambda ws: self._has(c, ws)) if self.mode == "chat" and not self._is_capability_question(c) else None
        if want:
            if self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.acad_wall_paint, args=(command, want), daemon=True).start()
            return
        # Олон айлын байрны нэг айл: "3 oroo condo zur", "80 m2 condo house zagvar gargaj og, sketchup deer"
        if self.mode == "chat" and (self._condo_request(c) or self._home_request(c)) and not self._is_capability_question(c):
            if self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            su = self._has(c, self.SKETCHUP_WORDS) or self.last_app == "sketchup" and not self._has(c, jarvis_acad.WORDS)
            threading.Thread(target=self.sketchup_task if su else self.acad_command, args=(command,), daemon=True).start()
            return
        # Үзүүлсэн байшингийн хэв шинж: "pinterest deerh zurag shig baishin zur", "iim hev mayagtai 15x10 baishin zur", "ene hev mayagiig minii pland oruul"
        want = jarvis_housepic.request(c) if self.mode == "chat" and not self._is_capability_question(c) else None
        if want:
            if self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.look_command, args=(command, want), daemon=True).start()
            return
        # Захиалагчид өгөх багц: "zahialagchid ogoh bagts garga", "zahialagchid ogoh bagts beld dwg-gui"
        want = jarvis_bundle.request(c, lambda ws: self._has(c, ws)) if self.mode == "chat" and not self._is_capability_question(c) else None
        if want:
            if self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.bundle_command, args=(command, want), daemon=True).start()
            return
        # Хөтчөөр эргүүлж үздэг 3D план, өрөөний 360° зураг: "web 3d plan gargaj ug", "360 render hii"
        want = jarvis_web3d.request(c, lambda ws: self._has(c, ws)) if self.mode == "chat" and not self._is_capability_question(c) else None
        if want:
            threading.Thread(target=self.web3d_command, args=(command, want), daemon=True).start()
            return
        # Гал тогооны хэмжээст 3D зураг: "ХӨ-1а гийн гал тогоог хэмжээст 3d зураг зур", "delgees 4 hemjeest 3d zur"
        want = jarvis_kitchen3d.request(c, lambda ws: self._has(c, ws)) if self.mode == "chat" and not self._is_capability_question(c) \
            and not self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS) else None
        if want:
            if want["cad"] and self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.kitchen_drawing, args=(command, want), daemon=True).start()
            return
        # Таазанд тулсан хувцасны шүүгээ: "shuugeeg taaz hurtel bolgo", "shuugeeg neelttei render hii", "huvtsasnii shuugeenii hemjeest zurag zur"
        want = jarvis_wardrobe.request(c, lambda ws: self._has(c, ws)) if self.mode == "chat" and not self._is_capability_question(c) \
            and not self._has(c, self.SKETCHUP_WORDS + jarvis_dream.WORDS) else None
        if want:
            if self._acad_job and (want["do"] in ("tall", "low") or want.get("cad")):
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.wardrobe_command, args=(command, want), daemon=True).start()
            return
        # Тавилгачинд өгөх хэмжээст зураг, хавтан эсгэлт: "buh oroonii tavilgiin hemjeest zurag garga". "gargah uu, ... baigaa yu" гэж хүссэн ч гаргана
        want = jarvis_joinery.request(c, lambda ws: self._has(c, ws)) if self.mode == "chat" and not self._has(c, ["herhen", "хэрхэн", "yaaj", "яаж", "how"]) else None
        if want:
            if want["cad"] and self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.joinery_drawing, args=(command, want), daemon=True).start()
            return
        # Модон өнгөлгөө, хулсан хавтан: "veneer-iin ongo haruul", "modon haniig tsaivar bolgo", "hulsan havtang zes zalgaastai bolgo", "9-r ongiig songo"
        want = None if self.mode != "chat" or self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + self.RENDER_WORDS + jarvis_dream.WORDS) \
            else jarvis_veneer.request(c, lambda ws: self._has(c, ws), time.time() - self._veneer_at < 900)
        if want and (want["do"] == "show" or not self._is_capability_question(c)):
            if want["do"] != "show" and self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.veneer_command, args=(command, want), daemon=True).start()
            return
        # Ханын гэрэл (бра): "haniin gerliin zagvar haruul", "3-r haniin gerliig songo", "untlagiin haniin gerliig oor bolgo"
        want = None if self.mode != "chat" or self._is_capability_question(c) or self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + self.RENDER_WORDS + jarvis_dream.WORDS) \
            else jarvis_sconce.request(c, lambda ws: self._has(c, ws), time.time() - self._sconce_at < 1800)
        if want:
            if want["do"] != "show" and self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.sconce_command, args=(command, want), daemon=True).start()
            return
        # Ханын загвар: "hanii zagvar haruul", "ornii ariin hana yamar baina", "3-r hana songo", "untlagiin oroonii haniig numan bolgo"
        want = None if self.mode != "chat" or self._is_capability_question(c) or self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + self.RENDER_WORDS + jarvis_dream.WORDS) \
            else jarvis_walls.request(c, lambda ws: self._has(c, ws), time.time() - self._walls_at < 900)
        both = bool(jarvis_arch.CONCRETE_RE.search(c)) and self.mode == "chat" and jarvis_trend.request(c, lambda ws: self._has(c, ws)) == "restyle"      # тааз, хана хоёуланг нь: хэв маягаар
        if want and not both:
            if want["do"] != "show" and self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.wall_command, args=(command, want), daemon=True).start()
            return
        # Зургийн сан data\\idea: "idea havtas nee", "idea havtasaa uz"
        has = lambda ws: self._has(c, ws)
        want = self.persona != "kiti" and not self._is_capability_question(c) and ("open" if jarvis_gallery.open_request(c, has) else ("again" if jarvis_gallery.again_request(c) else "read") if jarvis_gallery.read_request(c, has) else None)
        if want:
            threading.Thread(target=self.gallery_command, args=(want,), daemon=True).start()
            return
        # Дизайны санаа: "pinterest har", "huulsan zurgaas sanaa av", "5-r gal togoog hii", "gal togoonii sanaa hai"
        want = jarvis_ideas.request(c, lambda ws: self._has(c, ws)) if self.mode == "chat" and not self._is_capability_question(c) else None
        if want:
            if want["do"] == "use" and self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.idea_command, args=(command, want), daemon=True).start()
            return
        # Цонхны загвар, рам: "tsonhnii zagvar haruul", "3-r tsonhiig songo", "zochnii oroonii tsonhiig panoram bolgo", "tsonhnii ramiig har metall bolgo"
        want = None if self.mode != "chat" or self._is_capability_question(c) or self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + self.RENDER_WORDS + jarvis_dream.WORDS) \
            else jarvis_window.request(c, lambda ws: self._has(c, ws), time.time() - self._windows_at < 1800)
        if want:
            if want["do"] != "show" and self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.window_command, args=(command, want), daemon=True).start()
            return
        # Гал тогооны арал: "gal togoond aral nem", "araliig has"
        want = None if self.mode != "chat" or self._is_capability_question(c) or self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + jarvis_dream.WORDS) \
            else jarvis_house.island_request(c, lambda ws: self._has(c, ws))
        if want is not None and (self._last_plan or jarvis_system.is_running("acad")):
            if self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.acad_island, args=(command, want), daemon=True).start()
            return
        # Тавилга хасах, зөөх, асуух: "neg shireeg has", "buidang zuun hana ruu zoo", "2 shiree yagaad baigaa yum" (зурсан айлын планд)
        want = None if self.mode != "chat" or self.last_app != "autocad" or self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + self.RENDER_WORDS + jarvis_dream.WORDS) \
            or ((self._last_plan or {}).get("plan") or {"purpose": ""}).get("purpose", "house") not in jarvis_harmony.HOME else jarvis_furnedit.request(c)
        if want and want["item"] != "chair" and not (self._is_capability_question(c) and (want["do"] == "ask" or not self._has(c, ["яагаад", "yagaad", "yaagaad"]))):
            if self._acad_job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.acad_furniture, args=(command, want), daemon=True).start()
            return
        # Гал тогоо, өрөөний өнгө: "nogoon gal togoo bolgo", "untlagiin oroog dulaan ongotoi bolgo", "oor gal togoo sanal bolgo"
        want = None if self.mode != "chat" or self._is_capability_question(c) or self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + jarvis_dream.WORDS) \
            else jarvis_harmony.request(c, lambda ws: self._has(c, ws))
        if want and (self._last_plan or self.SAVED_PLAN.exists() or jarvis_system.is_running("acad")):
            threading.Thread(target=self.tone_command, args=(command, want), daemon=True).start()
            return
        # Рендер: AutoCAD горимд ч "haniin delgees render hii" гэдгийг дэлгээсийн зураг гэж ойлгохоос өмнө
        if self.mode == "chat" and self._has(c, self.RENDER_WORDS) and not self._is_capability_question(c) and not self._finish_request(c) and not self._has(
                c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + jarvis_dream.WORDS + ["sketch!", "скетч!", "skech!", "материал", "material", "photoshop", "фотошоп"] + jarvis_image.WORDS_FIX):      # "render zurgaa saijruul" = бэлэн зургийг сайжруулах
            threading.Thread(target=self.arch_render, args=(command,), daemon=True).start()
            return
        if self._has(c, jarvis_layout.RULE_WORDS):
            self.reply(jarvis_layout.rules_text(), speak="Заалны төлөвлөлтийн дүрмээ бичлээ.")
            return
        if self._has(c, jarvis_planner.RULE_WORDS):
            self.reply(jarvis_planner.rules_text(), speak="Төлөвлөлтийн дүрмээ бичлээ.")
            return
        if self._clean_request(c) and not self._is_capability_question(c) and not self._has(c, ["excel", "эксел", "word", "ворд", "photoshop", "фотошоп", "sketch", "скетч", "powerpoint", "pdf"]) and (
                self.last_app == "autocad" or self._last_plan or jarvis_system.is_running("acad")):
            if self._acad_job:
                self.reply(f"Одоо ажил явж байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.acad_clean, daemon=True).start()
            return
        # Хянагч: "zurgaa shalga", "hyanagch ai untraa / asaa"
        what = None if self._is_capability_question(c) else jarvis_check.request(c, lambda ws: self._has(c, ws))
        if what in ("on", "off"):
            CONFIG["check_ai"] = what == "on"
            CONFIG["check_ai_ok"] = what == "on"
            save_config()
            self.reply("Хянагч AI аслаа. Зураг зурах бүрт хуудсуудыг Google Gemini руу илгээж, нүдээр шалгуулна." if what == "on" else
                       "Хянагч AI унтарлаа. Зургийн хуудас Gemini руу илгээхгүй, зөвхөн код шалгалт үлдэнэ.")
            return
        if what == "check" and (self.last_app == "autocad" or self._last_plan or self._has(c, jarvis_check.WORDS + jarvis_acad.WORDS)):
            if self._acad_job:
                self.reply(f"Одоо ажил явж байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.acad_check, daemon=True).start()
            return
        # Засвар явж байхад "zasaj bain uu" → бодит явц
        job = self._acad_job
        if job and len(c.split()) <= 6 and self._has(c, self.STATUS_WORDS):
            self.reply(f"Тийм, засаж байна: {job['stage']} ({int(time.time() - job['start'])} сек болж байна). "
                       "Дуусмагц хэлнэ.")
            return
        if not job and self.last_app == "autocad" and len(c.split()) <= 6 and self._has(c, self.STATUS_WORDS) \
                and getattr(self, "_acad_last_status", None):
            self.reply("Одоо засвар явахгүй байна. Сүүлийнх: " + self._acad_last_status)
            return
        # Материалын үнийн дүн: бодох, багасгах, үнийг засах ("uniin dung bagasga", "5 sayad bagtaa")
        want = None if self._is_capability_question(c) else jarvis_cost.request(
            c, lambda ws: self._has(c, ws), self.last_app == "autocad" or bool(self._last_plan))
        if want:
            if job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.cost_command, args=(command, want), daemon=True).start()
            return
        # Рендерийн 3D загварын сан: "3d sangaas sandal hai" нь дэлгүүрийн барааны хайлт биш тул түүнээс өмнө
        what = jarvis_models.request(c, lambda ws: self._has(c, ws)) if self.mode == "chat" else None
        if what is not None:
            threading.Thread(target=self.library_command, args=(c, what), daemon=True).start()
            return
        # Таазны загвар: хувилбаруудыг харуулах, сонгох, өөр болгох
        want = None if both or self._is_capability_question(c) or self.mode != "chat" else jarvis_ceiling.request(
            c, lambda ws: self._has(c, ws), self._ceil_shown if time.time() - self._ceil_at < 900 else ())
        if want:
            if want["do"] != "show" and job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.ceiling_command, args=(command, want), daemon=True).start()
            return
        # Гэрлийн сан: харуулах, нэрээр эсвэл дугаараар нь сонгож зурагт өлгөх
        want = None if self._is_capability_question(c) or self.mode != "chat" else jarvis_lamps.request(
            c, lambda ws: self._has(c, ws), time.time() - self._lamps_at < 1800)
        if want:
            if want["do"] != "show" and job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.lamp_command, args=(command, want), daemon=True).start()
            return
        # Ханын будгийн өнгө: "haniin budgiin ongiig oor bolgo", "untlagiin oroonii haniig nogoon bolgo". Зөвхөн айлын зурагт
        want = None if self.mode != "chat" or self._is_capability_question(c) and not self._has(c, ["ivory soap"]) or self._finish_request(c) else jarvis_wallpaint.request(c, lambda ws: self._has(c, ws))
        if want and ((self._last_plan or {}).get("plan") or {}).get("purpose", "house") in jarvis_harmony.HOME and (self._last_plan or jarvis_system.is_running("acad")):
            if job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.acad_finish_edit, args=(command,), kwargs={"paint": want}, daemon=True).start()
            return
        # Дэлгүүрийн сайтаас бодит материал хайх, жагсаалтаас сонгох ("b2b-f.mn-ees egger havtan hai", "2-iig songo")
        want = None if self._is_capability_question(c) else jarvis_catalog.request(c, lambda ws: self._has(c, ws), len(self._materials))
        if want:
            if want["do"] != "search" and job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.material_command, args=(command, want), daemon=True).start()
            return
        # Байшингийн гадна тал: "fasad zur", "fasadiig toosgon bolgo", "deeveriig ulaan bolgo", "fasadiin tsonhiig tegshle"
        want = None if self._is_capability_question(c) or self.mode != "chat" or self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS) \
            else jarvis_facade.request(c, self._has)
        if want:
            if job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.acad_facade, args=(command, want), daemon=True).start()
            return
        # Норм шалгах: "БНбД 31-01-01 нээ" → албан эх сурвалжийг хайна (JARVIS заалтыг өөрөө зохиохгүй)
        m_norm = re.search(r"(?i)(бнбд|bnbd|бд|bd|mns|мнс)\s*([\d][\d\-\.]*\d)", command)
        if m_norm and self._has(c, ["нээ", "nee!", "харуул", "haruul", "шалга", "shalga", "хай", "hai!", "olj", "ол!"]):
            code = {"bnbd": "БНбД", "bd": "БД", "mns": "MNS", "мнс": "MNS"}.get(m_norm.group(1).lower(), m_norm.group(1).upper()
                                                                               .replace("БНБД", "БНбД"))
            q = f"{code} {m_norm.group(2)} site:legalinfo.mn"
            webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(q))
            self.reply(f"{code} {m_norm.group(2)}-ийг албан эх сурвалж legalinfo.mn-ээс хайлаа. Заалт, тоог тэндээс шалгаарай.")
            return
        # Хэв маягийн сан, хадгалсан зургаас сурах, өнгөт план
        what = jarvis_styles.request(c, lambda ws: self._has(c, ws)) if self.mode == "chat" else None
        if what:
            threading.Thread(target=self.style_command, args=(c, what), daemon=True).start()
            return
        # Чиг хандлага, уламжлалт загварын санаа, Pinterest
        idea = jarvis_trend.request(c, lambda ws: self._has(c, ws)) if self.mode == "chat" else None
        if idea == "restyle" and not self._is_capability_question(c) and (self.last_app == "autocad" or jarvis_system.is_running("acad")):
            if job:
                self.reply(f"Өмнөх засвар дуусаагүй байна ({job['stage']}). Дуусмагц дахин бичээрэй.")
                return
            threading.Thread(target=self.acad_finish_edit, args=(command, None, jarvis_arch.learned(c, (self._last_plan or {}).get("plan")) or jarvis_trend.named_style(c) or "other"), daemon=True).start()
            return
        if idea in ("pinterest", "ideas", "live"):
            threading.Thread(target=self.trend_ideas, args=(c, idea), daemon=True).start()
            return
        # PDF планыг геометрээр нь DREAM Studio-д оруулах ("plan.pdf unsh" гэвэл энгийн уншуулалт хэвээр)
        if jarvis_dream.is_pdf_plan_request(lambda ws: self._has(c, ws),
                                            bool(self.FILE_EXT_RE.search(c)) or self._has(c, self.NAME_MARKERS)) \
                and not self._is_capability_question(c):
            threading.Thread(target=self.dream_pdf, args=(command,), daemon=True).start()
            return
        # Планыг DREAM Studio-д нээх: AutoCAD горимд ч "план" гэдэг үгээр шинэ зураг гэж ойлгохоос өмнө
        if jarvis_dream.is_plan_request(lambda ws: self._has(c, ws)) and not self._is_capability_question(c) \
                and (self._has(c, jarvis_dream.STUDIO_WORDS) or not self._has(c, jarvis_acad.WORDS)):
            threading.Thread(target=self.dream_command, args=(command,), daemon=True).start()
            return
        # JARVIS дахин асаасан ч AutoCAD-д JARVIS-ийн зураг нээлттэй бол засварыг тэнд хийнэ
        if self.last_app is None and not self._is_capability_question(c) and (self._is_plan_edit(c) or self._finish_request(c)) \
                and jarvis_system.is_running("acad"):
            self.last_app = "autocad"
        # AutoCAD горим: зурсан планыг засах ("өрөө бүр 2 хаалгатай байна, зас"), шинээр план зурах
        if self.last_app == "autocad" and not self._is_capability_question(c) and jarvis_ask.kind(c) != "ask":      # "delgets har ene zurag yu ve" ч асуулт
            if self._has(c, ["pdf", "пдф"]):
                threading.Thread(target=self.acad_command, args=("autocad " + command,), daemon=True).start()
                return
            if self._has(c, ["ороогүй", "oroogui", "oroogvi", "orson bhgui", "алга", "alga", "байхгүй", "baihgui", "bahgui", "bhgui"]) and \
                    self._has(c, jarvis_finish.WALL + jarvis_finish.ALL_MATS + jarvis_finish.DECOR + jarvis_finish.LIGHT) and not job:
                self.acad_finish_status()      # "haniin delgees deer oroogui": гомдол, шинэ зураг гаргах хүсэлт биш
                return
            if self._finish_request(c):     # "haniig goyo bolgo, mod chuluu oruul"
                if job:
                    self.reply(f"Өмнөх засвар дуусаагүй байна ({job['stage']}). Дуусмагц дараагийнхыг хийнэ.")
                    return
                threading.Thread(target=self.acad_finish_edit, args=(command,), daemon=True).start()
                return
            if self._has(c, jarvis_elev.WORDS) and not re.search(r"\d+\s*[*xх]\s*\d+", c) and not job:
                threading.Thread(target=self.acad_command, args=(command,), daemon=True).start()
                return
            if self._is_plan_edit(c):
                if job:
                    self.reply(f"Өмнөх засвар дуусаагүй байна ({job['stage']}). Дуусмагц дараагийнхыг хийнэ.")
                    return
                threading.Thread(target=self.acad_plan_edit, args=(command,), daemon=True).start()
                return
            if self._has(c, jarvis_acad.DRAW_WORDS) and self._has(c, self.PLAN_WORDS + ["plan", "план", "зураг", "zurag"]
                                                                  + jarvis_venue.WORDS):
                if self._last_plan and not re.search(r"\d", c) and len(c.split()) <= 5:
                    command = self._last_plan["command"] + ". " + command  # "шинээр план зур" = өмнөх хүсэлтээр шинэ план
                threading.Thread(target=self.acad_command, args=(command,), daemon=True).start()
                return
        # Хэллэгийн засвар: "алтын биш алтны гэж хэлдэг"
        if self._has(c, jarvis_lang.LIST_WORDS):
            items = self.corrections.items
            if not items:
                self.reply("Одоогоор хэллэгийн засвар алга. \"алтын биш алтны гэж хэлдэг\" гэх мэтээр зааж өгөөрэй.")
            else:
                self.reply("Миний сурсан хэллэгийн засварууд: " + "; ".join(f"{k} → {v}" for k, v in items.items()) +
                           ". Устгах бол \"алтын засварыг устга\" гэж хэлээрэй.", raw=True)
            return
        m = jarvis_lang.DELETE_RE.search(c)
        if m:
            gone = self.corrections.remove(m.group("x").split()[-1])
            self.reply(f"\"{gone[0]} → {gone[1]}\" засварыг устгалаа." if gone else "Тийм засвар олдсонгүй.", raw=True)
            return
        pair = jarvis_lang.parse_correction(command, self._latin_to_cyr)
        if pair:
            wrong, right = pair
            self.corrections.add(wrong, right)
            latin = not re.search(r"[а-яёөү]", command.lower())
            self.reply(f"Ойлголоо, баярлалаа! Одоо \"{wrong}\" биш \"{right}\" гэж хэлнэ." +
                       (" Латинаар бичсэн тул буруу хөрвүүлсэн бол кириллээр дахин зааж өгөөрэй." if latin else ""),
                       speak=f"Ойлголоо, баярлалаа! Одоо {right} гэж хэлнэ.", raw=True)
            return
        if re.fullmatch(r"(нээгд|neegd|гараад ир|garaad ir|цонхоо нээ|tsonhoo nee|харагд|haragd|дэлгэцэнд гар|"
                        r"delgetsend gar|show)(\w*)[.!]?", c):
            self.ui(self.show_main)
            self.reply("Энд байна.")
            return
        if self._has(c, self.AUTOSTART_WORDS) and self._has(c, ["ас", "as!", "asdag", "асдаг", "асаа", "asaa", "startup",
                                                                 "bolgo", "болго"] + self.AUTOSTART_OFF):
            self.autostart_command(c)
            return
        if re.fullmatch(r"(тохиргоо|tohirgoo|tokhirgoo|tohirgoo nee|тохиргоо нээ|тохиргоогоо нээ|tohirgoogoo nee|settings?)[.!]?", c):
            self.ui(self.settings)
            self.reply("Тохиргоог нээлээ.")
            return
        if self._has(c, self.BRAIN_WORDS) and (len(re.findall(r"\w+", c)) <= 2 or self._has(c, self.BRAIN_SHOW)):
            self.open_brain()
            self.reply("Миний тархи. Ягаан цэгүүд нь суурь чадварууд, улбар шар нь сурсан чадварууд, "
                       "цэнхэр нь холбогдсон программууд. Шинэ чадвар сурах бүрт нэг цэг нэмэгдэнэ. "
                       "Дээд буланд дарвал неон харагдац руу шилжинэ.")
            return
        if self.awaiting_topic:
            kind, self.awaiting_topic = self.awaiting_topic, None
            if not self._has(c, ["болих", "boli", "cancel", "цуцал", "tsutsal"]):
                self.office_task(f"{kind} deer {command} tuhai bich", kind)
                return
        has = lambda kws: self._has(c, kws)

        words = re.findall(r"\w+", c)
        greetings = ["сайн уу", "sain uu", "sain bnuu", "сайн байна уу", "sain baina uu", "hello!", "hi!", "hey!"]
        if self.mode != "tutor" and (c in ["jarvis", "hi jarvis", "hello jarvis"] or (len(words) <= 4 and has(greetings))):
            self.reply("Сайн байна уу. Танд юугаар туслах вэ?")
            return
        if has(["цаг хэд", "tsag hed", "tsag heden", "what time"]):
            self.reply("Одоо " + datetime.now().strftime("%H:%M") + " болж байна.")
            return
        if has(["огноо", "ognoo", "өнөөдөр хэд", "unuudur hed", "onoodor hed", "what date", "what day"]):
            self.reply("Өнөөдөр " + datetime.now().strftime("%Y оны %m сарын %d") + ".")
            return
        # Англи хэлний багшийн горим
        if has(jarvis_tales.TALE_WORDS) and jarvis_tales.find(c):  # алдартай үлгэрийг шалгасан бүрэн текстээр
            self.reply(jarvis_tales.find(c)["text"])
            return
        # Үг таах тоглоом (шалгасан үгсийн жагсаалтаар)
        if self.game is not None:
            text, cont = self.game.answer(c, has)
            if not cont:
                self.game = None
            if text:
                self.reply(text)
                return
        if has(jarvis_games.START_WORDS) and (has(["тогло", "toglo", "таа", "taa", "game"]) or has(["оньсого", "onisgo"])):
            self.game = jarvis_games.WordGuess()
            self.reply(self.game.new_round())
            return
        if has(self.TUTOR_STOP) and self.mode in ("tutor", "homework"):
            self.mode = "chat"
            self.history = []
            self.ui(self._refresh_kids_button)
            self.reply("Хичээл дууслаа. Сайн ажиллалаа! Дараа дахиад үргэлжлүүлье.")
            return
        if has(self.HOMEWORK_START):
            self.mode = "homework"
            self.history = []
            self.ui(self._refresh_kids_button)
            self.reply("Сайн уу! Би чиний багш JARVIS. Хамтдаа хичээл хийж, шинэ зүйл сурцгаая! Гэрийн даалгаврын хариуг "
                       "шууд хэлэхгүй, харин яаж бодохыг алхам алхмаар заана. Чамайг хэн гэдэг вэ, хэдэн настай вэ?")
            return
        if has(self.TUTOR_START):
            self.mode = "tutor"
            self.history = []
            self.ui(lambda: self.set_hud("thinking"))
            answer = self.ask_ai("Start the first beginner lesson now. Greet me in Mongolian and teach the first 3 words.", chat=True)
            self.ui(lambda: self.set_hud("idle"))
            self.reply(answer)
            return
        # Өөрийгөө хөгжүүлэх тэмдэглэл: алдаа, дутуу чадвар, хэрэглэгчийн санал
        if has(self.GROWTH_REPORT):
            self.growth_report()
            return
        note = re.match(r"^\s*(?:jarvis[,\s]+)?(тэмдэглэ|temdegle|sanal|санал|feedback|note)\s*[:\-]\s*(.+)$", command, re.I | re.S)
        if note:
            self.note_gap("user_note", note.group(2).strip()[:1000], command)
            self.reply("Тэмдэглэлээ. Дараагийн хувилбарт оруулахаар хөгжлийн тайланд нэмлээ.")
            return
        # Код горим: төслийн бүх яриа программистын AI руу
        if self.mode == "code":
            if has(self.CODE_STOP):
                self.mode = "chat"
                self.history = []
                self.reply("Код горимоос гарлаа. Энгийн ярианд буцлаа.")
                return
            if has(self.CODE_START) and (has(self.OPEN_VERBS) or has(["солих", "solih", "switch"])):
                self.start_code_mode(command, self._code_folder_name(command))
                return
            if has(self.TEST_WORDS):
                self.test_project(command)
                return
            self.code_chat(command)
            return
        if has(self.TEST_WORDS) and (has(["төсөл", "tusul", "project", "proyekt", "програм", "programm", "kod!", "kodiig",
                                          "код"]) or self._has(c, self.NAME_MARKERS)) and not self._is_capability_question(c):
            self.start_code_mode(command, self._code_folder_name(command), then_test=True)
            return
        if has(jarvis_paint.PAINT_WORDS) and has(jarvis_paint.DRAW_WORDS) and not self._is_capability_question(c):
            threading.Thread(target=self.paint_draw, args=(command,), daemon=True).start()
            return
        if has(jarvis_image.WORDS_FIX) and (has(jarvis_image.WORDS_PS) or re.search(
                r"(?i)\.(png|jpe?g|bmp|tiff?|webp|gif)\b", command) or has(["лого", "logo", "зураг", "zurag", "zurgaa",
                                                                            "зургаа", "zurgiig", "зургийг"])) \
                and not has(["paint", "пэйнт"]) and not self._is_capability_question(c):
            threading.Thread(target=self.image_enhance, args=(command,), daemon=True).start()
            return
        su_words = self.SKETCHUP_WORDS + ["sketch!", "скетч!", "skech!"]
        render_words = ["рендер", "render", "rendr", "рэндэр", "archviz", "архитектурын зураг", "arhitektur"]
        lib = None if self._is_capability_question(c) else self._library_request(c)
        if lib:
            threading.Thread(target=self.open_library, args=(command, lib), daemon=True).start()
            return
        if has(["материал", "material", "матерал", "materal"]) and (has(su_words) or has(self.RENDERER_WORDS) or (
                self.last_app == "sketchup")) and not self._is_capability_question(c):
            threading.Thread(target=self.sketchup_material, args=(command, has(render_words)), daemon=True).start()
            return
        if (has(render_words) or has(self.VRAY_WORDS) and has(["зураг", "zurag", "zurgaa", "зургаа"])) and (has(su_words) or has(self.RENDERER_WORDS)) and not self._is_capability_question(c):
            threading.Thread(target=self.sketchup_render, args=(command,), daemon=True).start()
            return
        if has(render_words) and not self._is_capability_question(c):
            threading.Thread(target=self.arch_render, args=(command,), daemon=True).start()
            return
        m_py = self.PY_RUN_RE.search(command)
        if m_py and not self._is_capability_question(c):
            threading.Thread(target=self.python_run, args=(m_py.group("n").strip(), bool(self._has(c, self.PY_FIX))),
                             daemon=True).start()
            return
        if has(["хүүхдийн", "huuhdiin", "хүүхэд", "huuhed"]) and has(["тохиргоо", "tohirgoo", "хуваарь",
                                                                                   "huvaari", "цаг тохируул",
                                                                                   "tsag tohiruul"]):
            self.ui(self.kid_settings_dialog)
            self.reply("Хүүхдийн тохиргооны цонхыг нээлээ.")
            return
        if has(["хүүхдийн", "huuhdiin"]) and has(["тайлан", "tailan", "дүн", "dun!", "ахиц", "ahits"]):
            self.reply(self.coach.report(), raw=True)
            return
        if self.story_rest and has(jarvis_story.CONTINUE_WORDS) and len(c.split()) <= 4:
            threading.Thread(target=self.story_continue, daemon=True).start()
            return
        if has(jarvis_story.STORY_WORDS) and has(jarvis_story.READ_WORDS) and not re.search(r"\.\w{2,4}\b", c) and \
                not has(["файл", "file", "fail", "folder", "хавтас"]) and not self._is_capability_question(c):
            tale = jarvis_tales.find(c)
            if tale:
                self.reply(tale["text"], raw=True)
            else:
                threading.Thread(target=self.story_read, args=(command,), daemon=True).start()
            return
        if has(self.LOOK_SCREEN) and has(self.LOOK_VERBS) and not has(["дар!", "dar!", "бич!", "bich!", "гүйлгэ", "guilge"]):
            threading.Thread(target=self.screen_look, args=(command,), daemon=True).start()
            return
        file_act = jarvis_fileops.parse(command)
        if file_act and not self._is_capability_question(c):
            threading.Thread(target=self.file_command, args=(file_act,), daemon=True).start()
            return
        screen_act = jarvis_screen.parse(command)
        if screen_act and not self._is_capability_question(c):
            threading.Thread(target=self.screen_command, args=(screen_act,), daemon=True).start()
            return
        if has(self.CODE_START) and not self._is_capability_question(c):
            self.start_code_mode(command, self._code_folder_name(command))
            return
        # Сурсан чадварууд (skill)
        if self._skill_word(c):
            # Дараалал чухал: "tsag agaar haruuldag skill sur" нь "haruul"-ыг агуулдаг ч СУРАХ команд.
            if has(["ямар ямар", "yamar yamar", "skilluudaa", "чадваруудаа", "chadvaruudaa", "list skills", "my skills"]) or (
                    has(self.SKILL_LIST_WORDS) and not has(self.LEARN_WORDS)):
                self.list_skills()
                return
            if has(["устга", "ustga", "delete", "remove", "арилга", "arilga"]):
                self.delete_skill(command)
                return
            if has(["сайжруул", "saijruul", "sayjruul", "зас!", "zas!", "засаад", "zasaad", "improve", "fix!", "өөрчил",
                    "oorchil", "uurchil"]):
                self.improve_skill(command)
                return
            if has(self.LEARN_WORDS) and not self._is_capability_question(c):
                self.learn_skill(command, None)
                return
        if has(jarvis_gold.TRIGGERS) and not has(["google", "хай!", "hai!", "haigaad", "skill", "чадвар", "chadvar"]):
            threading.Thread(target=self.gold_price, daemon=True).start()
            return
        if has(jarvis_acad.WORDS) and not self._is_capability_question(c) and (
                has(jarvis_acad.DRAW_WORDS + jarvis_acad.DIM_WORDS + jarvis_acad.LAYER_WORDS + jarvis_acad.DREAM_WORDS +
                    jarvis_acad.DIAG_WORDS + jarvis_struct.COLUMN_WORDS + jarvis_elev.WORDS)
                or jarvis_acad.parse_room(c)):
            threading.Thread(target=self.acad_command, args=(command,), daemon=True).start()
            return
        # "22x8 officiin interior zurag hii, 16 huntei": программын нэр хэлээгүй ч оффис, кофе шопын хэмжээтэй зураг AutoCAD-д гарна
        if self.last_app in (None, "autocad") and not self._is_capability_question(c) and (jarvis_acad.parse_room(c) or (jarvis_oneroom.request(c) or {}).get("sized")) and (
                has(jarvis_interior.OFFICE_WORDS) or jarvis_venue.request(c) or jarvis_oneroom.request(c)) and has(
                jarvis_acad.DRAW_WORDS + jarvis_interior.INTERIOR_WORDS) and not has(
                jarvis_dream.WORDS + self.SKETCHUP_WORDS + ["word", "excel", "paint", "blender", "photoshop", "google"]):
            threading.Thread(target=self.acad_command, args=(command,), daemon=True).start()
            return
        if has(jarvis_dream.WORDS) and not self._is_capability_question(c) and (
                has(jarvis_dream.CHECK_WORDS + jarvis_dream.START_WORDS + jarvis_dream.ROOM_WORDS +
                    jarvis_dream.LAYOUT_WORDS + jarvis_dream.SAVE_WORDS) or jarvis_dream.parse_size(c)):
            threading.Thread(target=self.dream_command, args=(command,), daemon=True).start()
            return
        if not self._is_capability_question(c):
            sk = self.skills.match(c, self._has)
            if sk:
                self.run_skill(sk, command)
                return
        # Файл унших (асуулт хэлбэртэй байсан ч: "main.py unshaad tailbarlaj ogoh uu")
        if self.file_context and has(self.FILE_CLOSE):
            self._file_talk |= {m["content"] for m in self.history}
            self.file_context = None
            self.reply("За, файлаа хаалаа. Одоо энгийн ярианд буцлаа.")
            return
        if self._is_read_request(c):
            self.read_task(command)
            return
        # Сүүлд олсон файлыг нээх: "ene file nee", "2-r file nee"
        if (self.last_found or self.file_candidates) and has(self.OPEN_VERBS) and (
                (has(self.THIS_WORDS) and has(self.FOLDER_WORDS)) or self._pick_number(c) is not None):
            self.open_found(c)
            return
        # "tusuv gsn excel file bain uu", "vietnam folder haana bn" → хайгаад байгаа эсэхийг хэлнэ
        if self._is_exist_request(c):
            self.exist_task(command)
            return
        # Асуулт бол үйлдэл хийхгүй, AI-аар хариулна
        if self._is_question(c):
            self.chat_reply(command)
            return
        # SketchUp дээр байшин/загвар зурах
        if (has(self.HOUSE_WORDS) and has(self.PLAN_WORDS)) or (has(self.SKETCHUP_WORDS) and (has(self.BLENDER_ACTION) or has(self.HOUSE_WORDS))) or (
                self.last_app == "sketchup" and has(self.BLENDER_ACTION) and not has(["blender", "блендер"]) and (
                has(self.HOUSE_WORDS) or has(["дүрс", "durs", "загвар", "zagvar", "model", "3d", "барилга", "barilga"]))):
            self.sketchup_task(command)
            return
        # Blender дээр дүрс зурах/үүсгэх
        if (has(["blender", "блендер", "3d!", "3д!"]) and (has(self.BLENDER_ACTION + self.BLENDER_RENDER_WORDS)
                or any(self._has(c, kws) for kws, _, _ in self.BLENDER_SHAPES.values()))):
            self.blender_task(command)
            return
        if has(self.UPDATE_WORDS) and len(words) <= 4:
            self.check_update(manual=True)
            return
        # Сонсох горимыг асаах / унтраах
        if has(["сонсохоо боль", "sonsohoo boli", "sonsohoo bol", "микрофон унтраа", "mikrofon untraa", "mic untraa",
                "сонсох горим унтраа", "sonsoh gorim untraa", "чагнахаа боль", "stop listening"]):
            self.set_wake(False)
            return
        if has(["сонсох горим асаа", "sonsoh gorim asaa", "микрофон асаа", "mikrofon asaa", "mic asaa", "start listening"]):
            self.set_wake(True)
            return
        # Жижигрүүлж зөвхөн цагираг үлдээх
        if has(["жижигр", "jijigr", "нуугд", "nuugd", "minimize", "tray"]):
            self.ui(self.minimize_to_tray)
            self.reply("Би энд байна. \"Jarvis\" гэж дуудаарай.")
            return
        # Google Calendar
        if has(self.CALENDAR_WORDS):
            self.calendar_task(command)
            return
        # Word / Excel
        if has(self.DICTATE_WORDS):
            self.start_dictation(new_doc=has(self.NEW_WINDOW_WORDS))
            return
        if has(jarvis_officeedit.EDIT_WORDS) and not has(jarvis_officeedit.NEW_WORDS) and (
                has(self.WORD_WORDS) or has(self.EXCEL_WORDS)) and os.name == "nt":
            kind = "excel" if has(self.EXCEL_WORDS) else "word"
            if jarvis_system.is_running("excel" if kind == "excel" else "winword"):
                threading.Thread(target=self.office_edit, args=(command, kind), daemon=True).start()
                return
        if has(self.WORD_WORDS):
            self.office_task(command, "word")
            return
        if has(self.EXCEL_WORDS):
            self.office_task(command, "excel")
            return
        # Вэб сайт нээх (facebook, youtube ...)
        site = next((kw for kw in self.SITES if self._has(c, [kw])), None)
        domain = re.search(r"\b([a-z0-9-]+\.(?:com|mn|org|net|io|ai|edu|gov))\b", c)
        if site and (has(self.OPEN_VERBS) or len(words) <= 3):
            webbrowser.open(self.SITES[site])
            self.reply(site.rstrip("!").capitalize() + " нээлээ.")
            return
        if domain and (has(self.OPEN_VERBS) or len(words) <= 3):
            webbrowser.open("https://" + domain.group(1))
            self.reply(domain.group(1) + " нээлээ.")
            return
        # Контекст: Word/Excel нээлттэй бол "eh beltgel bich", "... tuhai bich" нь түүн дээр бичнэ
        if self.last_app in ("word", "excel") and has(self.WRITE_VERBS + ["тухай", "tuhai"]):
            self.office_task(command, self.last_app)
            return
        # Контекст: "blender" гэж хэлээгүй ч дүрс зурах, сцен хийх команд бол Blender дээр хийнэ
        shape_hit = any(self._has(c, kws) for kws, _, _ in self.BLENDER_SHAPES.values())
        three_d = ["дүрс", "durs", "дурс", "сцен", "scene", "model", "загвар", "object", "обьект", "объект", "3d", "render", "рендер"]
        if shape_hit and has(self.BLENDER_ACTION + ["дүрс", "durs", "дурс"]):
            self.blender_task(command)
            return
        if has(self.BLENDER_ACTION) and (self.last_app == "blender" or has(three_d)):
            if self.last_app == "blender" or jarvis_system.is_running("blender"):
                self.blender_task(command)
                return

        force_new = has(self.NEW_WINDOW_WORDS)
        for name, kws, exe, label in (
                ("notepad", ["notepad", "тэмдэглэлийн дэвтэр", "temdeglel"], "notepad.exe", "Notepad"),
                ("calculator", ["calculator", "calc", "тооны машин", "toonii mashin", "tooni mashin"], "calc.exe", "Тооны машин"),
                ("paint", ["paint"], "mspaint.exe", "Paint")):
            if has(kws):
                if not force_new and jarvis_system.is_running(name):
                    jarvis_system.focus_program(name)
                    self.reply(f"{label} аль хэдийн нээлттэй байсан тул тэр цонхыг урд гаргалаа.")
                else:
                    subprocess.Popen([exe])
                    self.reply(f"{label} нээлээ.")
                return
        if has(["унтра", "untra", "shutdown"]):
            self._confirm_power("shutdown")
            return
        if has(["restart", "дахин асаа", "dahin asaa"]):
            self._confirm_power("restart")
            return
        if has(["цэгцэл", "tsegtsel", "organize", "ангил", "angil"]):
            self.ui(self.organize_folder)
            return
        # Компьютер дотроос файл/хавтас хайх эсвэл нээх (API шаардлагагүй)
        if (has(self.SEARCH_VERBS) and has(self.LOCAL_TARGETS)) or (has(self.OPEN_VERBS) and has(self.FOLDER_WORDS)):
            name = self._extract_name(command)
            if name:
                self.search_computer(name)
            else:
                self.ui(self.find_file)
            return
        if has(["file explorer", "explorer", "файл удирдлага"]):
            subprocess.Popen(["explorer.exe"])
            self.reply("File Explorer нээлээ.")
            return
        if has(self.SEARCH_VERBS + ["google", "интернэт", "internet"]):
            query = command
            for word in ["jarvis", "google-оос", "google-ees", "googlees", "googleees", "googlees", "google", "интернэтээс", "internetees",
                         "интернэт", "internet", "хайгаад", "haigaad", "хайж", "haij", "хайгаарай",
                         "haigaarai", "хайдаа", "haidaa", "хай", "hai", "search", "find"]:
                query = re.sub(r"(?i)(?<![\w])" + re.escape(word) + r"(?![\w])", " ", query)
            query = " ".join(query.split()) or command
            webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(query))
            self.reply(f"\"{query}\" гэж интернэтээс хайлаа.")
            return
        if has(["цаг хэд", "tsag hed", "tsag heden", "what time", "time"]):
            self.reply("Одоо " + datetime.now().strftime("%H:%M") + " болж байна.")
            return
        if has(["огноо", "ognoo", "өнөөдөр хэд", "unuudur hed", "onoodor hed", "date"]):
            self.reply("Өнөөдөр " + datetime.now().strftime("%Y оны %m сарын %d") + ".")
            return
        programs = ["sketchup", "autocad", "blender", "photoshop", "chrome"]
        if has(programs):
            self.open_known_program(next(x for x in programs if self._has(c, [x])), force_new)
            return

        self.chat_reply(command)

    # ---------- Файл унших (JARVIS өөрөө уншаад AI-аар тайлбарлуулна) ----------
    READ_VERBS = (["унш", "read", "тайлбарла", "explain", "summarize", "summarise", "хураангуйл", "дүгнэ", "review",
                   "analyze", "analyse", "задлан", "шалга", "харж өг", "алдааг ол", "засаж өг"]
                  + [w + "!" for w in ["unsh", "unshi", "unshij", "unshaad", "unshaach", "unshaarai", "unshooroi", "unshih",
                                       "unshina", "unshchih", "unshchihaach", "uncha", "unshuul", "unshuulah", "unshuulaad",
                                       "unshigaad", "unshgaad", "unshdaa", "unshaadah"]]
                  + ["tailbarl", "huraangui", "khuraangui", "dugne", "zadlan", "shalgaad", "shalgaach", "shalgaarai",
                     "harj og", "harj ug", "harj uguuch", "aldaag ol", "aldaa ol", "zasaj og", "zasaj ug"])
    READ_TARGETS = ["файл", "хавтас", "код", "баримт", "бичиг", "document", "folder", "file", "fail", "havtas",
                    "hawtas", "khavtas", "kod!", "kodiig", "kodoo", "kodig", "code", "script", "скрипт", "pdf", "docx",
                    "xlsx", "pptx", "word", "excel", "tailan", "тайлан", "barimt", "project", "төсөл", "tusul",
                    "tösöl", "текст", "tekst", "text"]
    FILE_EXT_RE = re.compile(r"[\w\-.()а-яёөүА-ЯЁӨҮ]+\.(?:py|pyw|js|ts|tsx|jsx|html?|css|json|txt|md|csv|docx|xlsx|xlsm|pptx|pdf|"
                             r"ipynb|java|cs|cpp|c|h|go|rs|php|rb|kt|sql|bat|ps1|sh|xml|ya?ml|ini|log|lua|gd|vue)\b", re.I)
    PATH_RE = re.compile(r"([a-zA-Z]:[\\/][^\"<>|?*\n]+)")
    THIS_WORDS = ["энэ", "тэр", "ene!", "ter!", "eniig", "teriig", "ениг", "үүнийг", "this", "that", "it!"]
    FILE_CLOSE = ["файлаа хаа", "файлыг хаа", "failaa haa", "file haa", "failiig haa", "fail haa", "close file",
                  "файлаа март", "failaa mart", "file mart"]
    READ_STOP = {"унш", "уншаад", "уншиж", "уншаач", "тайлбарла", "тайлбарлаад", "тайлбарлаж", "хураангуйл",
                 "tailbarla", "tailbarlaad", "tailbarlaj", "tailbarlaach", "huraanguil", "huraanguilaad", "dugne",
                 "dugneed", "zadlan", "shalga", "shalgaad", "shalgaach", "harj", "og", "ög", "ugch", "aldaag",
                 "aldaa", "ol", "zasaj", "read", "explain", "summarize", "review", "analyze", "code", "kod",
                 "kodiig", "kodoo", "код", "кодыг", "дотор", "dotorh", "дотрох", "ямар", "yamar", "юу", "yu", "yuu",
                 "bichsen", "бичсэн", "baigaa", "байгаа", "bga", "chi", "чи", "ooroo", "өөрөө", "tegeed", "tgd",
                 "ene", "энэ", "ter", "тэр", "document", "tailan", "тайлан", "project", "tusul", "төсөл", "text",
                 "tekst", "текст", "uu", "yuu", "ve", "boloh", "chadah", "медэх", "ч", "ch", "ni", "n", "ым", "iig",
                 "word", "excel", "pdf", "docx", "xlsx", "pptx", "script", "skript", "скрипт"}

    EXIST_WORDS = ["байна уу", "байгаа юу", "байгаа уу", "бий юу", "хаана", "олдох уу", "bain uu", "baina uu", "bainuu",
                   "bn uu", "bnuu", "bga yu", "bgaa yu", "bga uu", "baigaa yu", "baigaa uu", "bgamu", "bii yu",
                   "haana", "khaana", "oldoh uu", "where is", "where's", "is there", "do i have", "find my"]
    TYPE_FILTERS = [(["excel", "эксел", "xlsx", "хүснэгт", "husnegt", "tusuv", "төсөв"], (".xlsx", ".xlsm", ".xls", ".csv")),
                    (["word", "ворд", "docx", "баримт", "barimt"], (".docx", ".doc", ".rtf")),
                    (["pdf"], (".pdf",)),
                    (["powerpoint", "pptx", "слайд", "slide", "презентац", "prezentats"], (".pptx", ".ppt")),
                    (["зураг", "zurag", "photo", "image"], (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".heic")),
                    (["бичлэг", "bichleg", "video", "видео", "kino", "кино"], (".mp4", ".mkv", ".avi", ".mov")),
                    (["дуу", "duu!", "music", "mp3"], (".mp3", ".wav", ".m4a", ".flac")),
                    (["код", "kod!", "code", "script"], tuple(e for e in jarvis_files.TEXT_EXT))]

    def _type_filter(self, c):
        # "tusuv gsn excel file" гэх мэт: файлын нэрийн өмнөх үгийг биш, төрлийг илэрхийлэх үгийг хайна
        for words, exts in self.TYPE_FILTERS:
            if self._has(c, [w for w in words if w not in ("tusuv", "төсөв")]):
                return exts
        return None

    def _is_exist_request(self, c):
        return self._has(c, self.EXIST_WORDS) and self._has(c, self.LOCAL_TARGETS + [
            "excel", "word", "pdf", "zurag", "зураг", "video", "бичлэг", "bichleg"])

    def exist_task(self, command):
        """'minii computer deer tusuv gsn excel file bain uu' → хайгаад байгаа эсэх, хаана байгааг хэлнэ (нээхгүй)."""
        c = command.lower()
        name = self._read_target_name(command)
        for w in ("excel", "word", "pdf", "zurag", "зураг", "video", "bain", "baina", "bainuu", "bn", "bnuu", "bga",
                  "bgaa", "baigaa", "haana", "хаана", "байна", "байгаа", "khaana", "oldoh", "is", "there", "where",
                  "computer", "компьютер", "deer", "дээр", "minii", "миний"):
            name = re.sub(r"(?<![\w])" + re.escape(w) + r"(?![\w])", " ", name)
        name = " ".join(name.split())
        if not name:
            self.reply("Ямар нэртэй файл хайх вэ? Жишээ нь \"төсөв гэсэн excel файл байна уу\" гэж асуугаарай.")
            return
        exts = self._type_filter(c)
        kind = "хавтас" if self._has(c, ["хавтас", "folder", "havtas", "hawtas", "khavtas"]) else "файл"
        self._find_report(command, name, exts, kind)

    def _check_overwritten(self):
        """Шинэчлэлтийн дараах анхны асалт: хуучин шинэчлэгч хэрэглэгчийн өөрчилсөн файлыг сольсон эсэхийг шалгаж,
        тийм бол хуулбарыг data/local_changes-д хадгалаад хэлнэ."""
        try:
            m = DATA_DIR / jarvis_update.MARKER
            if not m.exists():
                return
            info = json.loads(m.read_text(encoding="utf-8"))
            backup = Path(info.get("backup", ""))
            if not backup.is_dir():
                return
            files = [p.relative_to(backup).as_posix() for p in backup.rglob("*") if p.is_file()]
            changed = jarvis_update.user_changed(files, backup, jarvis_update.load_known(BASE_DIR))
            if not changed:
                return
            saved = jarvis_update.save_local_changes(BASE_DIR, backup, changed)
            log(f"update overwrote user-modified files {changed}; copies in {saved}")
            time.sleep(8)
            self.reply("Анхааруулга: шинэчлэлт таны өөрөө өөрчилсөн дараах файлуудыг шинэ хувилбараар сольсон байна: " +
                       ", ".join(changed[:10]) + f". Таны хувилбарын хуулбар {saved} хавтсанд байна. Буцаах хэрэгтэй "
                       "бол Claude-д хэлээрэй.", raw=True)
        except Exception as e:
            log(f"check_overwritten: {e!r}")

    def _log_reply(self, text):
        """Дэлгэцэнд гарсан БҮХ хариуг (команд, чадвар, шалгалтынх ч) ярианы түүхэнд оруулна: дараагийн асуулт
        ("ямар шалгалтууд явсан") өмнөх хариуг харж хариулна."""
        t = getattr(self, "_turn", None)
        if not t or not text:
            return
        if t.get("skip"):  # AI-ийн хариу ask_ai дотор аль хэдийн бичигдсэн
            t["skip"] = False
            return
        content = text if len(text) <= 1500 else text[:1500] + " …"
        if not t["logged"]:
            self.history.append({"role": "user", "content": t["user"]})
            t["logged"] = True
            self.history.append({"role": "assistant", "content": content})
        elif self.history and self.history[-1]["role"] == "assistant":
            self.history[-1] = {"role": "assistant",
                                "content": (self.history[-1]["content"] + "\n" + content)[-3000:]}
        else:
            self.history.append({"role": "assistant", "content": content})
        self.history = self.history[-(20 if self.mode == "code" else 16):]

    def _save_talk(self):
        """Энгийн яриаг л хадгална: файлын агуулга, хүүхдийн яриа, код, хичээл орохгүй."""
        if getattr(self, "talk", None) is None or self.mode != "chat" or self.persona != "jarvis" or self.file_context:
            return
        try:
            self.talk.save(list(self.history), self._file_talk)
        except OSError as e:
            log(f"talk: {e}")

    def _remember(self, user_text, result_text):
        """Локал командын үр дүнг ярианы түүхэнд нэмнэ: дараагийн асуултыг AI зөв ойлгоно."""
        self.history += [{"role": "user", "content": user_text}, {"role": "assistant", "content": result_text}]
        self.history = self.history[-12:]

    def _find_report(self, command, name, exts, kind):
        self.reply(f"\"{name}\" нэртэй {'хавтсыг' if kind == 'хавтас' else 'файлыг'} компьютер дээрээс хайж байна...")
        self.ui(lambda: self.set_hud("thinking"))
        folders, files = self._scan(name, limit=80)
        self.ui(lambda: self.set_hud("idle"))
        if kind == "хавтас":
            found = folders
        else:
            found = [f for f in files if not exts or f.lower().endswith(exts)]
        if not found:
            extra = f" (өөр төрлийн {len(files)} файл байна)" if kind == "файл" and files else ""
            msg = f"Үгүй ээ, \"{name}\" нэртэй {kind} олдсонгүй{extra}. Нэрийг өөрөөр хэлээд үзээрэй."
            self._remember(command, msg)
            self.reply(msg)
            return
        found.sort(key=lambda x: self._match_score(name, x), reverse=True)
        self.file_candidates = found[:9]
        self.last_found = found[0]
        lines = "\n".join(f"  {i + 1}. {p}" for i, p in enumerate(self.file_candidates))
        self._append(lines)
        first = found[0]
        where = str(Path(first).parent)
        more = f" Нийт {len(found)} {kind} оллоо, жагсаалтыг дэлгэц дээр гаргалаа." if len(found) > 1 else ""
        tip = " Нээх бол \"ene file nee\", уншуулах бол \"ene file unsh\" гэж хэлээрэй." if kind == "файл" else ""
        msg = f"Тийм, байна. {Path(first).name} нь {where} хавтсанд байна.{more}{tip}"
        self._remember(command, msg)
        self.reply(msg, speak=f"Тийм, байна. {Path(first).name} {kind} олдлоо.{more}")

    # ---------- AI өөрөө PC үйлдэл сонгоно ([[find: ...]], [[open: ...]], [[read: ...]]) ----------
    ACTION_RE = re.compile(r"\[\[\s*(find|open|read|learn|skill|code|do|web)\s*:\s*([^\]|]*?)\s*(?:\|\s*([^\]]*?)\s*)?\]\]", re.I)
    ACTION_TYPES = {"excel": (".xlsx", ".xlsm", ".xls", ".csv"), "word": (".docx", ".doc", ".rtf"), "pdf": (".pdf",),
                    "pptx": (".pptx", ".ppt"), "image": (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".heic"),
                    "video": (".mp4", ".mkv", ".avi", ".mov"), "music": (".mp3", ".wav", ".m4a", ".flac"),
                    "code": tuple(jarvis_files.TEXT_EXT)}

    FAKE_DONE_RE = re.compile(
        r"(?i)(засаж|янзалж|зурж|сайжруулж|өөрчилж|ажиллаад|хийгээд|бүтээж|засварлаж)\s+(л\s+)?(байна|сууж)|"
        r"болчихлоо|янзалчихна|засчихлаа|засчихна|хийчихлээ|хийчихнэ|сайжруулчихлаа|сайжруулчихна|янзаллаа|"
        r"засварлалаа|удахгүй харуулна|удахгүй харуулах|бараг болчихлоо|i'?m (now )?(editing|fixing|working on)|"
        r"i('ve| have) (edited|fixed|improved|finished)")

    # Зургийн програмын горимд чатаас ийм өгүүлбэр гарвал худал: чатын хариу өгөх замд зурах команд огт ажилладаггүй
    FAKE_DRAW_RE = re.compile(
        r"(?i)(тусга|оруул|өөрчил|зур|нэм|хас|устга|соль|сол|болго|шинэчил|шинэчл|засвар|зас|байрлуул|тохируул|томруул|жижигрүүл|"
        r"шилжүүл|нэгтгэ|хуваа|гүйцэтгэ|бүтээ|бэлд|бэлтгэ|хадгал|тавь|тави|хий)[а-яөүё]{0,7}?((л)?(лаа|лээ|лоо|лөө)|"
        r"(сан|сэн|сон|сөн) байна|ж өглөө|ж дууслаа|чихлаа|чихлээ|чихлоо|чихлөө)(?![а-яөүё])|"
        r"бэлэн бол(лоо|сон|чихлоо)|бүх юм бэлэн|(have|has been|i'?ve|successfully) (added|updated|changed|drawn|applied)")
    DRAW_APPS = ("autocad", "sketchup", "blender", "photoshop", "paint", "dream")
    CHANGE_VERBS = ["болго", "bolgo", "оруул", "oruul", "оролц", "orolts", "нэмээд", "nemeed", "нэмж", "nemj", "нэм!", "nem!", "засаад",
                    "zasaad", "зас!", "zas!", "засаж", "zasaj", "өөрчил", "uurchil", "oorchil", "томруул", "tomruul", "жижигрүүл",
                    "jijigruul", "шилжүүл", "shiljuul", "соль", "sol!", "solij", "устга", "ustga", "арилга", "arilga", "хас!", "has!",
                    "зураад", "zuraad", "зур!", "zur!", "будаад", "budaad", "сайжруул", "saijruul"]

    def _honest_draw_reply(self, command, answer):
        """Зургийн горимд чат юу ч зурдаггүй: "тусгалаа" гэсэн худал хариуг солино, өөрчлөлт хүссэн байвал хийгдээгүйг хэлнэ."""
        if self.last_app not in self.DRAW_APPS:
            return answer
        app = self.MODE_NAMES.get(self.last_app, self.last_app)
        how = (" Дахин бичихдээ өрөө, ханыг нь нэрлээрэй, жишээ нь \"хурлын өрөөг томруул\", \"хананд хиймэл чулуу оруул\", \"гэрэлтүүлгийг тансаг болго\"."
               if self.last_app == "autocad" else f" {app} дээр хийлгэх бол \"{self.last_app} deer ...\" гэж эхлүүлж, юуг яаж өөрчлөхөө бичээрэй.")
        c = command.lower()
        asked = self._has(c, self.CHANGE_VERBS) and not self._is_capability_question(c) and not re.search(
            r"(\?|\s(вэ|ve|юу|yu|бэ|be))\s*$", c)
        if self.FAKE_DRAW_RE.search(answer or "") and not self.ACTION_RE.search(answer or ""):
            log(f"fake-draw reply replaced: {answer[:200]}")
            return (f"{app}-ийн зураг өөрчлөгдөөгүй, би энэ хүсэлтээр юу ч зураагүй." if asked else
                    f"Энэ хариуны үеэр би {app} дээр юу ч зурж, өөрчлөөгүй. Зурагт алга байгаа зүйл байвал тэр хийгдээгүй гэсэн үг.") + how
        if asked and answer and not self.ACTION_RE.search(answer) and "өөрчлөгдөөгүй" not in answer:
            return answer.rstrip() + f"\n\n({app}-ийн зураг өөрчлөгдөөгүй.{how})"
        return answer

    # ---------- Чөлөөт үгээр хэлснийг ойлгож хийх, санах, хайх (jarvis_agent) ----------
    def _agent_on(self):
        return self.mode == "chat" and self.persona == "jarvis" and not self.file_context and jarvis_phone.task() is None

    def _ai_state(self):
        """Дэлгэц дээр байгаа зургийн тайлбар AI-д."""
        last = self._last_plan or {}
        return jarvis_agent.state(last, jarvis_arch.STYLES[jarvis_arch.style_of(last["plan"], last.get("command", ""))][0]) if last.get("plan") and not self._secret_job() else ""

    def _secret_job(self, command=""):
        """Одоогийн зураг, хүсэлтийг "нууц" гэж бичсэн эсэх: мэдээлэл, зургийг нь AI руу илгээхгүй."""
        return self._has(f"{command} {(self._last_plan or {}).get('command') or ''}".lower(), jarvis_check.SECRET_WORDS)

    def agent_back(self, command, done, why="", turn=0):
        """Ажилласан алхмуудын үр дүнг AI буцаж үзээд, бүтээгүй, дутууг нь засах алхам санал болгоно. Санал болгосон бол True."""
        if turn >= jarvis_agent.ROUNDS or not done or not self._agent_on() or not self._ai_attempts(False):
            return False
        answer = self.ask_ai(jarvis_agent.back(command, done, why), system=ASSISTANT_PROMPT + jarvis_agent.PROMPT + self._ai_state() + jarvis_agent.BACK)
        understood, steps = jarvis_agent.steps(answer)
        tried = {" ".join(c.lower().split()) for c, _ in done}
        steps = [s for s in steps if " ".join(s.lower().split()) not in tried or "render" in s][:3]
        if not steps or not self._agent_on():
            return False
        self.agent_run(command, "🔁 " + (understood or "Үр дүнгээ хараад ингэж засах саналтай байна."), steps, turn + 1, done)
        return True

    def agent_run(self, command, understood, steps, turn=0, before=()):
        """AI-ийн сонгосон командуудыг нэг удаа зөвшөөрөл аваад дарааллаар нь ажиллуулна. Дараа нь үр дүнгээ харж, бүтээгүй бол өөр арга санал болгоно.
        turn > 0: үр дүнгээ хараад санал болгосон алхам (үргэлж асууна). before: өмнө ажилласан [(команд, хариунууд)]."""
        ran, why, last = list(before), "", None
        if self._agent_stop is not None:
            self.reply("Өмнөх олон алхамт ажил дуусаагүй байна. Дуусмагц дахин хэлээрэй, эсвэл \"zogsoo\" гэж зогсооно уу.")
            return
        stop = self._agent_stop = threading.Event()
        try:
            shown = steps[0] if len(steps) == 1 else "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1))
            if understood:
                self.reply(understood)
            if (turn or not all(jarvis_agent.harmless(s) for s in steps)) and not self.ask_yes_no("JARVIS - ингэж ойлголоо", (understood + "\n\n" if understood else "") + shown + "\n\nЭхлэх үү?"):
                self.reply("За, хийсэнгүй. Юуг нь өөрчлөхөө хэлээрэй.")
                return
            jarvis_phone.install()
            for i, s in enumerate(steps):
                if stop.is_set():
                    break
                self._append(f"▶ {i + 1}/{len(steps)}: {s}" if len(steps) > 1 else f"▶ {s}")
                step = jarvis_agent.Task(s)
                try:
                    with jarvis_phone.doing(step):
                        self.handle_command(s)
                finally:
                    step.leave()
                ran.append((s, step.said))
                last, mine = step, self._heard
                end = time.time() + jarvis_agent.STEP_WAIT
                while i < len(steps) - 1 and not step.done.wait(0.5) and not stop.is_set() and time.time() < end:
                    pass
                left = steps[i + 1:]
                if not left or stop.is_set():
                    continue
                if not step.done.is_set() or jarvis_agent.failed(step.said):
                    why = f"\"{s}\" алхам " + ("бүтээгүй бололтой" if step.done.is_set() else "хэт удаж байна")
                    self.reply(f"{why}, тиймээс үлдсэнийг нь эхлүүлсэнгүй: " + "; ".join(left) + ".", raw=True)
                    why += ". Steps not started: " + "; ".join(left)
                    break
            if stop.is_set():
                self.reply("За, дараагийн алхмуудыг зогсоолоо. Аль хэдийн эхэлсэн алхам өөрөө дуусна.")
                return
        finally:
            self._agent_stop = None
        if last is None or all(jarvis_agent.harmless(s) for s in steps):
            return
        if last.done.wait(jarvis_agent.STEP_WAIT) and self._heard == mine and self._agent_stop is None:      # хүн энэ хооронд өөр юм хэлээгүй бол
            self.agent_back(command, ran, why, turn)

    def _render_look(self, files, command, plan, style):
        """Дууссан рендерээ AI-ийн нүдээр харж алдааг нь хэлээд, засах алхам санал болгоно. Зураг илгээх зөвшөөрлийг нэг удаа асууна."""
        if not files or self.mode != "chat" or self.persona != "jarvis" or not CONFIG.get("check_ai", True) or CONFIG.get("render_look") is False or \
                self._secret_job(command):
            return
        claude, gemini = self._claude_draw(command), any(a[0] == "gemini" for a in self._ai_attempts(False))
        if not claude and not gemini:
            return
        if CONFIG.get("render_look") is None:
            who = ("Claude руу (Claude хариулахгүй бол Google Gemini руу)" if gemini else "Claude руу") if claude else "Google Gemini руу"
            CONFIG["render_look"] = bool(self.ask_yes_no("JARVIS - рендерээ өөрөө харах", f"Рендер дуусах бүрт зургийг нь {who} илгээж, харанхуй, өнгө зөрсөн, тавилга буруу "
                                                         "эсэхийг өөрөөр нь шалгуулах уу?\n\nАлдаа олбол засах санал гаргана. Нууцтай төсөлд хүсэлтдээ \"нууц\" гэж бичвэл илгээхгүй.\n\n"
                                                         "Үүнийг дахин асуухгүй. Болиулах бол \"hyanagch ai untraa\" гэнэ."))
            save_config()
            if not CONFIG["render_look"]:
                return
        try:
            rooms = ", ".join(r["name"] for lv in plan["levels"] for r in lv["rooms"])
            good, bad = jarvis_agent.problems(self._check_look(jarvis_agent.LOOK_SYSTEM, f"The user's request (data): {jarvis_agent.quote(command, 300)}\nStyle: {style}. Rooms: {rooms}. "
                                                               f"{len(files[:3])} render(s) in order.", [jarvis_styles.shrink(Path(f).read_bytes(), 1400 if claude else 900) for f in files[:3]], *(("draw",) if claude else ())))
        except Exception as e:                     # харж чадаагүй ч рендер бэлэн хэвээр
            log(f"render look: {type(e).__name__}: {e}")
            return
        text = "👁 Рендерээ өөрөө харлаа. " + (good + "\n" if good else "") + ("Засах зүйл:\n" + "\n".join("• " + b for b in bad) if bad else "Илт алдаа олсонгүй.")
        self.reply(text, speak="Рендерт засах зүйл олдлоо." if bad else "", raw=True)
        if bad and jarvis_phone.task() is None:    # алхмын дунд бол үр дүнгээ буцаж харахдаа цуг үзнэ
            self.agent_back(command, [(command, [text])])


    def memory_command(self, want):
        do, m = want["do"], self.memory
        if do == "add":
            why = m.add(want["text"])
            self.reply({"": "За, санаж авлаа. \"sanamjaa haruul\" гэвэл бүгдийг нь харуулна.", "same": "Үүнийг аль хэдийн санаж байгаа.",
                        "secret": "Нууц үг, түлхүүр, картын дугаар шиг зүйлийг аюулгүй байдлын үүднээс хадгалахгүй."}[why])
        elif do == "list":
            self.reply("Таны тухай санаж байгаа зүйлс:\n" + m.text() + "\nМартуулах бол \"2-r sanamjiig mart\" гэж бичээрэй." if m.items else
                       "Таны тухай тусгайлан санасан зүйл алга. \"sanaj av: bi dulaan ongond durtai\" гэх мэтээр хэлээрэй.", speak=None if not m.items else "Санамжаа дэлгэц дээр гаргалаа.", raw=True)
        elif do == "drop":
            gone = m.drop(want["n"])
            self.reply(f"Мартлаа: {gone}" if gone else "Тийм дугаартай санамж алга.", raw=True)
        elif do == "clear":
            if m.items and not self.ask_yes_no("JARVIS", f"Таны тухай {len(m.items)} санамжийг бүгдийг нь мартах уу?"):
                self.reply("За, хэвээр үлдээлээ.")
                return
            m.clear()
            self.reply("Таны тухай бүх санамжийг мартлаа.")
        else:
            self.reply("За, өмнөх яриаг мартлаа. Тусдаа хадгалсан санамж хэвээрээ.")
            self.history = []
            self.talk.clear()

    def web_answer(self, command, query):
        """Google хайлт (Gemini-ийн төлбөртэй түвшинд), болохгүй бол Википедиа, аль нь ч болохгүй бол хөтөч. Вэбийн бичвэрээс команд авахгүй."""
        self._append(f"🔎 Хайж байна: {query}")
        answer, links = "", []
        key = next((a[2] for a in self._ai_attempts(True) if a[0] == "gemini"), "")
        if key and time.time() > getattr(self, "_google_off", 0):
            try:
                answer, links, more = jarvis_agent.google(command, query, key, CONFIG.get("gemini_model") or DEFAULT_CONFIG["gemini_model"], _ssl_context())
                page = DATA_DIR / "hailt.html"
                page.write_text(jarvis_trend.live_page(query, jarvis_agent.plain(answer), links, more, "Интернэт хайлт"), encoding="utf-8")
                webbrowser.open(page.as_uri())              # Google-ийн нөхцөл: хайлтын саналыг нь хамт харуулна
            except (OSError, ValueError) as e:
                log(f"web search: {type(e).__name__} {getattr(e, 'code', '')}")
                if getattr(e, "code", 0) in (400, 403, 429):        # үнэгүй түлхүүрт Google хайлт нээлтгүй: асуулт бүрд дэмий оролдохгүй
                    self._google_off = time.time() + 6 * 3600
        if not answer:
            rows = jarvis_agent.wiki(query, _ssl_context())
            if rows:
                got = self.ask_ai(f"Question: {command}\n\nSearch results from Wikipedia:\n{jarvis_agent.found_text(rows)}", system=jarvis_agent.WEB_PROMPT +
                                  " If the results do not answer the question, reply with exactly NO_ANSWER.")
                if got and "NO_ANSWER" not in got and not got.startswith(("AI алдаа", "AI хоосон")):
                    answer, links = got, [(t, u) for t, u, _ in rows]
        if answer:
            self.reply(jarvis_agent.plain(answer) + jarvis_agent.sources(links), speak=self._short_speech(jarvis_agent.plain(answer)), raw=True)
            return
        webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(query))
        self.reply(f"Найдвартай эх сурвалжаас өөрөө олж чадсангүй, таамаглаж хэлэхгүй. \"{query}\" гэсэн Google хайлтыг хөтөч дээр нээлээ.")

    def chat_reply(self, command, claude=""):
        if jarvis_phone.task() is not None:                  # AI-ийн бичсэн алхам ямар ч командад таараагүй: дахин AI руу эргэлдүүлэхгүй
            self.note_gap("cant_do", "AI-ийн алхам таарсангүй", command)
            self.reply(f"\"{command}\" гэсэн алхмыг ойлгосонгүй, юу ч хийсэнгүй.")
            return
        known = jarvis_hint.examples(ASSISTANT_PROMPT) if self.persona != "kiti" and self.mode == "chat" else []
        meant = jarvis_hint.near(command, known)
        if meant and self.ask_yes_no("JARVIS", f"\"{command}\" гэснээ \"{meant}\" гэх гэсэн үү?"):
            self.handle_command(meant)
            return
        self.ui(lambda: self.set_hud("thinking"))
        answer = self.ask_ai(command, chat=True, claude=claude or ("chat" if jarvis_claude.hard(command, self._has, jarvis_claude.scope_of(CONFIG.get("claude_scope"))) else ""))
        self.ui(lambda: self.set_hud("idle"))
        if self._agent_on():
            facts = [f for f in jarvis_agent.remembered(answer) if self.memory.add(f) == ""]
            if facts:
                self._append("🧠 Санаж авлаа: " + "; ".join(facts))
            understood, steps = jarvis_agent.steps(answer)
            query = "" if steps else jarvis_agent.web_query(answer)
            if steps or query:
                if self.history and self.history[-1].get("content") == answer:      # үйлдлийн мөрийг түүхэнд үлдээхгүй, жинхэнэ үр дүн нь орно
                    self.history = self.history[:-2]
                    self._turn = {"user": command, "logged": False, "skip": False}
                if steps:
                    threading.Thread(target=self.agent_run, args=(command, understood, steps), daemon=True).start()      # дуугаар өгсөн командын чагналтыг барихгүй
                else:
                    self.web_answer(command, query)
                return
        shown = re.sub(r"\[\[\s*(?:do|web|remember)\s*:[^\]]*\]\]", "", answer or "", flags=re.I).strip()
        if shown != (answer or "").strip():                  # файл уншиж байхад ирсэн үйлдлийн мөрийг биелүүлэхгүй
            if self.history and self.history[-1].get("content") == answer:
                self.history[-1]["content"] = shown
            answer = shown or "За."
        m = self.ACTION_RE.search(answer or "")
        if not m and self.FAKE_DONE_RE.search(answer or ""):
            # AI ажил хийсэн мэт худлаа хэлэв: JARVIS юу ч гүйцэтгээгүй тул үнэнийг хэлнэ
            log(f"fake-done reply replaced: {answer[:200]}")
            answer = ("Уучлаарай, би үүнийг одоогоор хийгээгүй, юу ч өөрчлөгдөөгүй. Чат дотроос би програм дээр өөрөө "
                      "ажиллаж чадахгүй. Жишээ нь \"photoshop deer zurgaa saijruul\", \"paint deer ... zur\", "
                      "\"excel deer ...\" эсвэл \"Save tovch dar\" гэх мэт командаар хийлгэж болно.")
            if self.history and self.history[-1].get("role") == "assistant":
                self.history[-1]["content"] = answer
        elif not m:
            honest = self._honest_draw_reply(command, answer)
            if honest != answer:
                answer = honest
                if self.history and self.history[-1].get("role") == "assistant":
                    self.history[-1]["content"] = answer
        if not m:
            if self.mode == "chat" and self._has((answer or "").lower(), self.CANT_WORDS):
                self.note_gap("cant_do", (answer or "")[:300], command)
                can = jarvis_hint.closest(command, known)
                if can:                                  # чаддаг зүйлээ "чадахгүй" гэж хэлэхгүй
                    answer = f"Би үүнийг командаар хийж чадна. Ингэж бичээрэй: \"{can}\"."
                    if self.history and self.history[-1].get("role") == "assistant":
                        self.history[-1]["content"] = answer
            self.reply(answer, speak=self._short_speech(answer) if len(answer or "") > 600 else None)
            return
        # Түүхэнд үлдсэн action мөрийг хасна (үр дүнг _remember нэмнэ)
        if self.history and self.history[-1].get("content") == answer:
            self.history = self.history[:-2]
        self.run_action(command, m.group(1).lower(), (m.group(2) or "").strip().strip("\"'«»"),
                        (m.group(3) or "any").strip().lower())

    def _kiti_command(self, command, c):
        """Хүүхэд: зөвхөн тоглоом, цаг, ярилцах, хичээл. Файл, программ, чадвар сурах, код, тохиргоо байхгүй."""
        has = lambda kws: self._has(c, kws)
        if self._kiti_coach(command, c, has):
            return
        if self.game is not None:
            self.coach.count_play()
            text, cont = self.game.answer(c, has)
            if not cont:
                self.game = None
            if text:
                self.reply(text)
                return
        if has(jarvis_games.START_WORDS):
            allowed, why = self.coach.play_allowed()
            if not allowed:
                self.reply(why)
                return
            self.coach.count_play()
            self.game = jarvis_games.WordGuess()
            self.reply(self.game.new_round())
            return
        if self.story_rest and has(jarvis_story.CONTINUE_WORDS):
            self.story_continue()
            return
        if has(jarvis_tales.TALE_WORDS + jarvis_story.STORY_WORDS):
            tale = jarvis_tales.find(c)
            if tale:
                self.reply(tale["text"], raw=True)
                return
            if has(["ямар", "yamar", "мэдэх", "medeh", "мэднэ", "medne"]) and not has(["тухай", "tuhai"]):
                self.reply("Би эдгээр үлгэрийг цээжээр мэднэ: " + jarvis_tales.titles() + ". Бусад үлгэрийг нэрийг нь "
                           "хэлбэл интернэтээс хайж олоод яг бичсэнээр нь уншиж өгнө.")
                return
            if not has(["зохио", "zohio", "өөрөө", "uuruu", "ooroo"]):
                threading.Thread(target=self.story_read, args=(command,), daemon=True).start()
                return
        if has(["цаг хэд", "tsag hed", "tsag heden"]):
            now = datetime.now()
            self.reply(f"Одоо {now.hour} цаг {now.minute} минут болж байна.")
            return
        self.chat_reply(command)

    def run_action(self, command, action, name, typ):
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        log(f"AI action: {action} name={name!r} type={typ!r}")
        if action == "learn":
            self.learn_skill(command, name)
            return
        if action == "skill":
            sk = self.skills.get(jarvis_skills.slugify(name)) or self.skills.find_by_name(name)
            if sk:
                self.run_skill(sk, command)
            else:
                self.reply(f"\"{name}\" гэсэн чадвар надад алга. \"... skill sur\" гэж заагаад өгөөрэй.")
            return
        if action == "code":
            self.start_code_mode(command, None if name.lower() in ("ask", "") else name)
            return
        this = name.lower() in ("this", "ene", "энэ", "it", "")
        if this and not (self.last_found or self.file_candidates):
            self.reply("Ямар файлыг хэлж байгаагаа нэрээр нь хэлээрэй, жишээ нь \"төсөв гэсэн excel файл байна уу\".")
            return
        if action == "find":
            if this:
                p = self.last_found
                msg = f"Тийм, {Path(p).name} нь {Path(p).parent} хавтсанд байна." if os.path.exists(p) else \
                    f"{Path(p).name} одоо олдохгүй байна, устсан эсвэл зөөгдсөн байж магадгүй."
                self._remember(command, msg)
                self.reply(msg)
                return
            kind = "хавтас" if typ == "folder" else "файл"
            self._find_report(command, name, self.ACTION_TYPES.get(typ), kind)
            return
        if action == "open":
            if not this:
                folders, files = self._scan(name)
                exts = self.ACTION_TYPES.get(typ)
                pool = folders if typ == "folder" else ([f for f in files if not exts or f.lower().endswith(exts)] or folders)
                if not pool:
                    msg = f"\"{name}\" нэртэй {'хавтас' if typ == 'folder' else 'файл'} олдсонгүй."
                    self._remember(command, msg)
                    self.reply(msg)
                    return
                pool.sort(key=lambda x: self._match_score(name, x), reverse=True)
                self.file_candidates, self.last_found = pool[:9], pool[0]
            self._remember(command, f"{Path(self.last_found).name}-г нээлээ.")
            self.open_found("")
            return
        # read
        if this:
            self.read_path(self.last_found if self.last_found else self.file_candidates[0], command)
            return
        ext_word = {"excel": " excel", "word": " word", "pdf": " pdf", "pptx": " pptx", "folder": " folder"}.get(typ, "")
        self.read_task(f"\"{name}\"{ext_word} file unsh. {command}")

    def open_found(self, c):
        idx = self._pick_number(c)
        target = self.file_candidates[idx] if idx is not None else self.last_found
        try:
            os.startfile(target)
            self.reply(f"{Path(target).name} нээлээ.")
        except Exception as e:
            log(f"Open found error: {e}")
            self.reply(f"Нээж чадсангүй: {e}")

    def _is_read_request(self, c):
        if not self._has(c, self.READ_VERBS):
            return False
        if self.FILE_EXT_RE.search(c) or self.PATH_RE.search(c):
            return True
        if self._has(c, self.READ_TARGETS):
            return True
        if (self.file_candidates or self.last_found or self.file_context) and (
                self._has(c, self.THIS_WORDS) or self._pick_number(c) is not None):
            return True
        return False

    def _pick_number(self, c):
        m = re.search(r"(?<!\w)(\d{1,2})\s*(?:-?р|-?r|-?dugaar|дугаар|-?dahi|дахь|-?th|-?st|-?nd)?\s*(?:файл|fail|file|ni|нь)", c)
        if m and self.file_candidates:
            i = int(m.group(1)) - 1
            if 0 <= i < len(self.file_candidates):
                return i
        return None

    def _read_target_name(self, command):
        m = self.FILE_EXT_RE.search(command)
        if m:
            return m.group(0)
        name = self._extract_name(command)
        if self._has(command.lower(), self.NAME_MARKERS):  # "tailan gsn file" → "tailan" гэдгийг шууд авна
            return name
        words = [w for w in name.split() if w not in self.READ_STOP and not self._has(w, self.READ_VERBS)]
        return " ".join(words).strip()

    @staticmethod
    def _match_score(query, path):
        q = query.lower()
        p = Path(path)
        name, stem = p.name.lower(), p.stem.lower()
        if name == q or stem == q:
            score = 3
        elif q in name:
            score = 2
        else:
            score = 1
        if jarvis_files.is_readable(path) or os.path.isdir(path):
            score += 0.5
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            mtime = 0
        return (score, mtime)

    def _scan(self, name, roots=None, limit=60, time_limit=60):
        """Компьютерээс нэрээр нь хайж (хавтас, файл) жагсаалт буцаана. Ажлын thread-ээс дуудна."""
        roots = roots or self._search_roots()
        folders, files, seen = [], [], set()
        started = time.time()
        home = str(Path.home()).lower()
        for root in roots:
            for base, dirs, filenames in os.walk(root):
                if time.time() - started > time_limit or len(folders) + len(files) >= limit:
                    break
                base_l = base.lower()
                if base_l in seen:
                    dirs[:] = []
                    continue
                seen.add(base_l)
                keep = []
                for d in dirs:
                    full = os.path.join(base, d)
                    if d.lower() in self.SKIP_DIRS or d.startswith(".") or (root != roots[0] and full.lower() == home):
                        continue
                    keep.append(d)
                    if self._similar(name, d):
                        folders.append(full)
                dirs[:] = keep
                for f in filenames:
                    if self._similar(name, f):
                        files.append(os.path.join(base, f))
        return folders, files

    def read_task(self, command):
        c = command.lower()
        target = None
        m = self.PATH_RE.search(command)
        if m and os.path.exists(m.group(1).strip().strip("\"'")):
            target = m.group(1).strip().strip("\"'")
        if target is None:
            idx = self._pick_number(c)
            if idx is not None:
                target = self.file_candidates[idx]
            elif re.match(r"^\s*\d{1,2}\s*(?:-?р|-?r|-?dugaar|дугаар|-?dahi|дахь)?\s*(?:файл|fail|file)", c):
                self.reply(f"Жагсаалтад ийм дугаартай файл алга. Олдсон {len(self.file_candidates)} зүйл байна."
                           if self.file_candidates else "Одоогоор файлын жагсаалт алга. Эхлээд файлын нэрийг хэлээрэй.")
                return
        name = "" if target else self._read_target_name(command)
        if target is None and not name and self._has(c, self.THIS_WORDS):
            target = (self.file_context or {}).get("path") or self.last_found
        if target is None and not name:
            self.reply("Ямар файлыг унших вэ? Нэрийг нь хэлээрэй, жишээ нь \"main.py гэсэн файлыг уншаад тайлбарла\". "
                       "Эсвэл 📄 Файл уншуулах товчийг дарж сонгоорой.")
            return
        if target is None:
            self.reply(f"\"{name}\" нэртэй файлыг компьютер дээрээс хайж байна...")
            self.ui(lambda: self.set_hud("thinking"))
            folders, files = self._scan(name)
            want_folder = self._has(c, ["хавтас", "folder", "havtas", "hawtas", "khavtas", "project", "төсөл", "tusul"])
            pool = (folders or files) if want_folder else (
                [f for f in files if jarvis_files.is_readable(f)] or folders or files)
            if not pool:
                self.ui(lambda: self.set_hud("idle"))
                self.reply(f"\"{name}\" нэртэй файл олдсонгүй. Нэрийг нь өөрөөр хэлээд үзээрэй, эсвэл 📄 товчоор сонгоорой.")
                return
            pool.sort(key=lambda x: self._match_score(name, x), reverse=True)
            self.file_candidates = pool[:9]
            target = pool[0]
            if len(pool) > 1:
                others = "\n".join(f"  {i + 1}. {p}" for i, p in enumerate(self.file_candidates))
                self._append(f"Олдсон {len(pool)} зүйлээс эхнийхийг уншина. Өөр нь бол \"2-р файлыг унш\" гэж хэлээрэй:\n{others}")
        self.read_path(target, command)

    def read_path(self, target, command):
        """Файл/хавтсыг уншаад file_context болгож, хэрэглэгчийн хүсэлтэд AI-аар хариулна. Ажлын thread-ээс дуудна."""
        self.last_found = target
        is_dir = os.path.isdir(target)
        label = Path(target).name or str(target)
        provider = "Gemini" if CONFIG.get("ai_provider", "gemini") == "gemini" and CONFIG.get("gemini_api_key") else "NVIDIA"
        if CONFIG.get("confirm_file_send", True):
            what = "хавтасны файлуудын" if is_dir else "файлын"
            if not self.ask_yes_no("JARVIS - Файл унших",
                                   f"{target}\n\nЭнэ {what} агуулгыг уншаад AI ({provider}) руу илгээж тайлбарлуулах уу?\n\n"
                                   "(Тохиргоо хэсгээс энэ асуултыг унтрааж болно.)"):
                self.ui(lambda: self.set_hud("idle"))
                self.reply("За, файлыг илгээсэнгүй.")
                return
        self.ui(lambda: self.set_hud("thinking"))
        try:
            if is_dir:
                text, truncated = jarvis_files.read_folder(target)
            else:
                text, truncated = jarvis_files.read_file(target)
        except jarvis_files.ReadError as e:
            self.ui(lambda: self.set_hud("idle"))
            self.reply(f"{label}: {e}")
            return
        except Exception as e:
            log(f"File read error {target}: {type(e).__name__}: {e}")
            self.ui(lambda: self.set_hud("idle"))
            self.reply(f"{label} файлыг уншиж чадсангүй: {type(e).__name__}: {e}")
            return
        if not text.strip():
            self.ui(lambda: self.set_hud("idle"))
            self.reply(f"{label} хоосон файл байна.")
            return
        if self.mode != "chat":
            self.mode = "chat"
            self.ui(self._refresh_kids_button)
        self.file_context = {"path": str(target), "text": text, "truncated": truncated}
        self.history = []
        self._append(f"📄 Уншлаа: {target} ({len(text):,} тэмдэгт{', хэт урт тул эхний хэсгийг' if truncated else ''})")
        answer = self.ask_ai(command + "\n\n[JARVIS энэ файлыг уншиж агуулгыг нь system хэсэгт өглөө. Одоо агуулгаас нь "
                             "шууд хариул, [[...]] action мөр бүү бич.]", chat=True)
        answer = self.ACTION_RE.sub("", answer).strip() or "Файлыг уншлаа. Юуг нь тайлбарлах вэ?"
        if self.history and self.history[-2].get("role") == "user":
            self.history[-2] = {"role": "user", "content": command}
        self.ui(lambda: self.set_hud("idle"))
        self.reply(answer, speak=self._short_speech(answer))

    def read_file_dialog(self):
        path = filedialog.askopenfilename(title="Уншуулах файлаа сонгоно уу")
        if not path:
            return
        self._append(f"YOU: 📄 {path}")
        threading.Thread(target=self.read_path, args=(path, "Энэ файлыг уншаад юу болохыг товч тайлбарлаж өг."),
                         daemon=True).start()

    # ---------- Шинэ чадвар (skill) сурах ----------
    SKILL_WORDS = ["skill", "скилл", "skil!", "skilluud", "skilliig", "чадвар", "chadvar", "chadwar", "ur chadvar"]
    LEARN_WORDS = ["сур!", "сураад", "сурч", "сурах", "сураарай", "сураач", "sur!", "surch", "surah!", "surna!", "suraad",
                   "suraarai", "suraach", "surooroi", "learn", "заа!", "zaa!", "заагаад", "zaagaad", "nem!", "нэм!", "nemeerei",
                   "нэмээрэй", "hiij sur", "hiij surch"]
    # Бүтэн үгээр л тааруулна: "haruuldag" (харуулдаг) нь жагсаалт харуулах команд биш
    SKILL_LIST_WORDS = ["харуул!", "харуулаач!", "харуулаарай!", "haruul!", "haruulaach!", "haruulaarai!", "haruulaad!",
                        "haruuldaa!", "jagsaa!", "jagsaalt", "жагсаа!", "жагсаалт", "list!", "show!"]
    CAPABILITY_Q = ["чадах уу", "chadah uu", "chadah yu", "chadna uu", "boloh uu", "болох уу", "herhen", "хэрхэн",
                    "yaaj", "яаж", "can you", "how do", "how to"]

    def _skill_word(self, c):
        return self._has(c, self.SKILL_WORDS)

    def _is_capability_question(self, c):
        """Асуулт: команд болгож болохгүй. "zurj chadah uu?" ба "haniig nogoon bolgoson uu", "yagaad ..." (jarvis_ask)."""
        return jarvis_ask.only(c) or self._has(c, self.CAPABILITY_Q) and (c.rstrip().endswith("?") or self._has(c, ["uu!", "уу!", "yu!", "юу!"])
                                                     or self._has(c, ["herhen", "хэрхэн", "yaaj", "яаж", "how"]))

    def review_code(self, title, intro, code):
        """Код/өөрчлөлтийг гүйлгэх цонхонд харуулж зөвшөөрөл авна. Ажлын thread-ээс ч дуудаж болно."""
        job = jarvis_phone.current()
        if job is not None:
            return job.review(title, intro, code)
        done, result = threading.Event(), {"ok": False}

        def show():
            try:
                from tkinter import scrolledtext
                win = tk.Toplevel(self.root)
                win.title(title)
                win.geometry("900x640")
                win.configure(bg="#04101a")
                tk.Label(win, text=intro, bg="#04101a", fg="#c6e8f3", justify="left", wraplength=860,
                         font=("Segoe UI", 10)).pack(anchor="w", padx=12, pady=(12, 6))
                box = scrolledtext.ScrolledText(win, font=("Consolas", 10), bg="#071c2a", fg="#d7f6ff",
                                                insertbackground="#d7f6ff")
                box.pack(fill="both", expand=True, padx=12, pady=6)
                box.insert("1.0", code)
                for i, line in enumerate(code.splitlines(), 1):
                    if line.startswith("+") and not line.startswith("+++"):
                        box.tag_add("add", f"{i}.0", f"{i}.end")
                    elif line.startswith("-") and not line.startswith("---"):
                        box.tag_add("del", f"{i}.0", f"{i}.end")
                box.tag_config("add", foreground="#5df2b0")
                box.tag_config("del", foreground="#ff7b7b")
                box.config(state="disabled")
                row = tk.Frame(win, bg="#04101a")
                row.pack(fill="x", padx=12, pady=10)

                def close(ok):
                    result["ok"] = ok
                    win.destroy()
                    done.set()
                ttk.Button(row, text="✔ Зөвшөөрөх", command=lambda: close(True)).pack(side="right", padx=6)
                ttk.Button(row, text="✖ Цуцлах", command=lambda: close(False)).pack(side="right")
                win.protocol("WM_DELETE_WINDOW", lambda: close(False))
                win.lift()
                win.focus_force()
            except Exception as e:
                log(f"review_code error: {e}")
                result["ok"] = messagebox.askyesno(title, intro + "\n\n" + code[:1500])
                done.set()
        if threading.current_thread() is threading.main_thread():
            return messagebox.askyesno(title, intro + "\n\n" + code[:1500])
        self.ui(show)
        done.wait()
        return result["ok"]

    def _skill_ai(self, prompt):
        """Чадварын код бичүүлэх AI дуудлага (ярианы түүхгүй)."""
        return self.ask_ai(prompt, system=jarvis_skills.SKILL_PROMPT)

    def _generate_skill(self, request, intro, old_meta=None, old_code=None, why=None, extra=""):
        """AI-аар код бичүүлж, шалгаж, хэрэглэгчээр зөвшөөрүүлээд хадгална. meta буцаана, эсвэл None."""
        self.ui(lambda: self.set_hud("thinking"))
        problem, meta, code = None, None, None
        for attempt in range(3):
            if old_code is None:
                prompt = f"The user asked JARVIS to learn this new ability: {request}"
                if problem:
                    prompt += f"\n\nYour previous attempt had a problem: {problem}. Fix it."
            else:
                prompt = jarvis_skills.FIX_PROMPT.format(
                    why=why + (f"\nAlso fix: {problem}" if problem else ""),
                    meta=json.dumps({k: old_meta.get(k) for k in ("name", "title", "description", "triggers")}, ensure_ascii=False),
                    code=old_code, extra=extra)
            answer = self._skill_ai(prompt)
            try:
                meta, code = jarvis_skills.parse_answer(answer)
            except jarvis_skills.SkillError as e:
                problem = str(e)
                log(f"Skill parse error: {e}: {answer[:300]}")
                continue
            problem = jarvis_skills.check_code(code)
            if not problem:
                break
            log(f"Skill check problem: {problem}")
        self.ui(lambda: self.set_hud("idle"))
        if problem or not code:
            self.note_gap("learn_failed", problem or "AI хариу өгсөнгүй", request)
            self.reply("Чадварыг бичиж чадсангүй: " + (problem or "AI хариу өгсөнгүй") +
                       ". Өөрөөр тайлбарлаад дахин заагаад үзээрэй.")
            return None
        if old_meta:
            meta["name"] = old_meta["name"]
            meta["slug"] = old_meta["slug"]
        title = meta.get("title", meta["name"])
        if old_code is not None:
            shown = "\n".join(difflib.unified_diff(old_code.splitlines(), code.splitlines(), "хуучин", "шинэ", lineterm=""))
        else:
            shown = code
        info = (f"{intro}\n\nЧадвар: {title}\nЮу хийдэг: {meta.get('description', '')}\n"
                f"Дуудах үгс: {', '.join(meta.get('triggers', [])[:10])}\n\n"
                "Энэ код таны компьютер дээр ажиллана. Уншаад зөвшөөрвөл хадгалж ажиллуулна.")
        if not self.review_code("JARVIS - Шинэ чадвар", info, shown):
            self.reply("За, энэ чадварыг хадгалсангүй.")
            return None
        meta = self.skills.save(meta, code, approved=True)
        self.ui(lambda m=dict(meta): [v.add_skill(m) for v in self._brain_views()])
        return meta

    def learn_skill(self, command, what=None):
        request = what or command
        self.reply("Шинэ чадвар сурч байна. Яаж хийхийг бодож, код бичиж байна. Түр хүлээгээрэй...")
        meta = self._generate_skill(request, f"JARVIS \"{request}\" гэсэн чадварыг сурахаар дараах кодыг бичлээ.")
        if not meta:
            return
        trig = ", ".join(f"\"{t}\"" for t in meta.get("triggers", [])[:4])
        self._remember(command, f"\"{meta.get('title')}\" чадварыг сурлаа.")
        self.reply(f"Сурлаа! \"{meta.get('title')}\" чадвар нэмэгдлээ. Одоо {trig} гэж хэлбэл ажиллана. "
                   "Туршаад үзье.")
        self.run_skill(meta, command)

    def _find_one(self, name, want_dir=None):
        """Нэрээр хамгийн тохирохыг олно: (зам, бусад олдсон[]) эсвэл (None, [])."""
        p = Path(name)
        if p.is_absolute() and p.exists():
            return str(p), []
        if want_dir:
            k = jarvis_fileops.known_folder(name)
            if k and k.is_dir():
                return str(k), []
        folders, files = self._scan(name, limit=40, time_limit=40)
        pool = folders if want_dir is True else files if want_dir is False else (files + folders)
        pool = [x for x in pool if not jarvis_fileops.check_path(x, BASE_DIR)]
        if not pool:
            return None, []
        pool.sort(key=lambda x: self._match_score(name, x), reverse=True)
        return pool[0], pool[1:5]

    def file_command(self, act):
        """Файл, хавтас зөөх / хуулах / нэр солих / буцаах."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        ops = jarvis_fileops.FileOps(DATA_DIR)
        op = act["op"]
        try:
            if op == "undo" and getattr(self, "last_undo_kind", "file") == "office" and self.office_undo:
                self.office_undo_last()
                return
            if op == "undo":
                last = ops.last()
                if not last:
                    self.reply("Буцаах файлын үйлдэл алга.")
                    return
                verb = {"move": "зөөсөн", "copy": "хуулсан", "rename": "нэр сольсон"}[last["op"]]
                items = "\n".join(f"• {it['dst']}" for it in last["items"][:12])
                extra = "\n\nХуулбаруудыг Хогийн сав (Recycle Bin) руу хийнэ." if last["op"] == "copy" else ""
                if not self.ask_yes_no("JARVIS - буцаах", f"Сүүлд {verb} {len(last['items'])} зүйлийг буцаах уу?\n\n"
                                       f"{items}{extra}"):
                    self.reply("За, буцаасангүй.")
                    return
                n, problems = ops.undo(jarvis_fileops.to_recycle_bin)
                self.reply(f"{n} зүйлийг буцаалаа." + (" Анхаар: " + "; ".join(problems[:3]) if problems else ""))
                return
            self.reply("Файлуудыг хайж байна...")
            self.ui(lambda: self.set_hud("thinking"))
            others = []
            exts = jarvis_fileops.ext_filter(act["src"])
            if exts:
                if not act.get("from"):
                    self.reply("Аль хавтаснаас вэ? Жишээ нь \"бүх pdf файлыг Downloads-аас Documents руу зөө\" гэж хэлээрэй.")
                    return
                src_dir, _ = self._find_one(act["from"], want_dir=True)
                if not src_dir:
                    self.reply(f"\"{act['from']}\" хавтас олдсонгүй.")
                    return
                sources = sorted(str(x) for x in Path(src_dir).iterdir() if x.is_file() and x.suffix.lower() in exts)
                if not sources:
                    self.reply(f"\"{src_dir}\" хавтаст тийм төрлийн файл алга.")
                    return
            else:
                if act.get("from"):
                    src_dir, _ = self._find_one(act["from"], want_dir=True)
                    cand = Path(src_dir) / act["src"] if src_dir else None
                    found = None
                    if cand is not None:
                        found = next((str(x) for x in Path(src_dir).iterdir()
                                      if x.name.lower() == act["src"].lower() or x.stem.lower() == act["src"].lower()), None)
                    src, others = (found, []) if found else self._find_one(act["src"])
                else:
                    src, others = self._find_one(act["src"])
                if not src:
                    self.reply(f"\"{act['src']}\" нэртэй файл, хавтас олдсонгүй. Нэрийг нь өөрөөр хэлээд үзээрэй.")
                    return
                sources = [src]
            for x in sources:
                why = jarvis_fileops.check_path(x, BASE_DIR)
                if why:
                    self.reply(why)
                    return
            if op == "rename":
                if re.search(r'[\\/:*?"<>|]', act["new"]):
                    self.reply("Шинэ нэрэнд \\ / : * ? \" < > | тэмдэгт байж болохгүй.")
                    return
                plan = jarvis_fileops.make_plan("rename", sources, new_name=act["new"])
            else:
                dst = jarvis_fileops.known_folder(act["dst"])
                if dst is None:
                    d, _ = self._find_one(act["dst"], want_dir=True)
                    dst = Path(d) if d else None
                if dst is None:
                    new_dir = Path.home() / "Desktop" / act["dst"]
                    if not self.ask_yes_no("JARVIS - файл", f"\"{act['dst']}\" хавтас олдсонгүй. Ширээний дэлгэц дээр "
                                           f"шинээр үүсгэх үү?\n\n{new_dir}"):
                        self.reply("За, юу ч хийсэнгүй.")
                        return
                    dst = new_dir
                why = jarvis_fileops.check_path(str(dst), BASE_DIR)
                if why and not str(dst).startswith(str(Path.home())):
                    self.reply(why)
                    return
                for x in sources:
                    if os.path.normcase(str(dst)).startswith(os.path.normcase(x) + os.sep) or \
                            os.path.normcase(str(dst)) == os.path.normcase(x):
                        self.reply("Хавтсыг өөр дотор нь зөөж болохгүй.")
                        return
                plan = jarvis_fileops.make_plan(op, sources, dst_dir=dst)
            if not plan:
                self.reply("Хийх зүйл алга: нэр, байрлал нь аль хэдийн ижил байна.")
                return
            text = jarvis_fileops.describe(op, plan)
            if others:
                text += "\n\nӨөр олдсон (сонгоогүй):\n" + "\n".join(f"• {o}" for o in others)
            if not self.ask_yes_no("JARVIS - файл", text + "\n\nЗөв үү? Дарж бичихгүй, \"буцаа\" гэвэл буцаана."):
                self.reply("За, юу ч хийсэнгүй.")
                return
            done = ops.run(op, plan)
            self.last_undo_kind = "file"
            verb = {"move": "зөөлөө", "copy": "хууллаа", "rename": "нэрийг нь сольлоо"}[op]
            first = Path(done[0]["dst"])
            self.reply(f"{len(done)} зүйл {verb}." + (f" Шинэ байрлал: {first.parent}" if op != "rename" else
                                                       f" Шинэ нэр: {first.name}") + " Буцаах бол \"буцаа\" гэж хэлээрэй.")
            self.last_found = done[0]["dst"]
        except Exception as e:
            log(f"file op error: {e!r}")
            self.reply(f"Файлын үйлдэл амжилтгүй: {e}")
        finally:
            self.ui(lambda: self.set_hud("idle"))

    def office_edit(self, command, kind):
        """Нээлттэй Excel/Word-ийг засна: AI үйлдлийн жагсаалт өгнө → харуулж зөвшөөрөл авна → COM-оор гүйцэтгэнэ."""
        office = self._get_office()
        label = "Excel" if kind == "excel" else "Word"
        try:
            ctx = office.call(jarvis_officeedit.excel_context if kind == "excel" else jarvis_officeedit.word_context)
        except Exception as e:
            self.reply(f"Нээлттэй {label} файлыг уншиж чадсангүй: {e}")
            return
        name = ctx.get("book") or ctx.get("doc")
        consent = getattr(self, "_office_consent", set())
        self._office_consent = consent
        if name not in consent:
            what = "эхний 20 мөрийг" if kind == "excel" else "текстийг"
            if not self.ask_yes_no(f"JARVIS - {label}", f"\"{name}\" файлын {what} AI руу илгээж, засварыг "
                                   "төлөвлүүлэх үү?\n\nAI зөвхөн юу өөрчлөхийг санал болгоно, та харж байж зөвшөөрнө."):
                self.reply("За, илгээсэнгүй.")
                return
            consent.add(name)
        self.reply(f"{label} файлыг засах алхмуудыг бодож байна...")
        self.ui(lambda: self.set_hud("thinking"))
        if kind == "excel":
            prompt = (f"User request: {command}\nWorkbook: {ctx['book']}, sheet: {ctx['sheet']}, used range: "
                      f"{ctx['used']}, selection: {ctx['selection']}, total rows: {ctx['total_rows']}\n"
                      "Rows (row number: cells, formulas shown as =...):\n" + "\n".join(ctx["rows"]))
            system, parse = jarvis_officeedit.XL_PROMPT, jarvis_officeedit.parse_excel
        else:
            prompt = (f"User request: {command}\nDocument: {ctx['doc']} ({ctx['paragraphs']} paragraphs)\n"
                      f"Text:\n{ctx['text']}")
            system, parse = jarvis_officeedit.WORD_PROMPT, jarvis_officeedit.parse_word
        ops = None
        for attempt in range(2):
            ans = self.ask_ai(prompt + ("" if attempt == 0 else "\nReturn only the JSON list."), system=system)
            if ans.startswith("AI ") or ans.startswith("Энэ "):
                self.ui(lambda: self.set_hud("idle"))
                self.reply(ans)
                return
            try:
                ops = parse(ans)
                break
            except Exception as e:
                log(f"office edit parse: {e}")
        self.ui(lambda: self.set_hud("idle"))
        if not ops:
            self.reply("Энэ хүсэлтээр хийх тодорхой өөрчлөлт олдсонгүй. Өөрөөр, илүү тодорхой хэлээд үзээрэй.")
            return
        lines = jarvis_officeedit.describe(ops)
        shown = "\n".join(f"• {x}" for x in lines[:20]) + (f"\n... бас {len(lines) - 20}" if len(lines) > 20 else "")
        if not self.ask_yes_no(f"JARVIS - {label} засвар", f"\"{name}\" дээр дараах {len(ops)} өөрчлөлт хийх үү?\n\n"
                               f"{shown}\n\n\"буцаа\" гэвэл буцаана."):
            self.reply("За, өөрчилсөнгүй.")
            return
        try:
            if kind == "excel":
                undo = office.call(lambda: jarvis_officeedit.excel_apply(ops, DATA_DIR / "office_backup"))
            else:
                undo = office.call(lambda: jarvis_officeedit.word_apply(ops))
        except Exception as e:
            log(f"office edit apply: {e!r}")
            self.reply(f"{label} дээр өөрчлөлт хийхэд алдаа гарлаа: {e}. Хэсэгчлэн хийгдсэн байж магадгүй тул "
                       "\"буцаа\" гэж хэлж болно.")
            return
        self.office_undo = (kind, undo)
        self.last_undo_kind = "office"
        extra = f" Нөөц хуулбар: {undo['backup']}" if kind == "excel" and undo.get("backup") else ""
        self.reply(f"{label} дээр {len(ops)} өөрчлөлт хийлээ. Буцаах бол \"буцаа\" гэж хэлээрэй.{extra}")

    def office_undo_last(self):
        kind, undo = self.office_undo
        label = "Excel" if kind == "excel" else "Word"
        if kind == "word" and not undo.get("custom"):
            self.reply("Word-ийн энэ хувилбар дээр нэг алхмаар буцааж чадахгүй. Word дээр Ctrl+Z-ээр буцаагаарай.")
            return
        if not self.ask_yes_no(f"JARVIS - {label}", f"{label} дээр JARVIS-ийн сүүлд хийсэн өөрчлөлтийг буцаах уу?"):
            self.reply("За, буцаасангүй.")
            return
        office = self._get_office()
        try:
            office.call(lambda: (jarvis_officeedit.excel_undo if kind == "excel" else jarvis_officeedit.word_undo)(undo))
            self.office_undo = None
            self.last_undo_kind = "file"
            note = " Формат (өнгө, фонт) буцаагүй бол нөөц хуулбараас сэргээж болно." if kind == "excel" else ""
            self.reply(f"{label} дээрх өөрчлөлтийг буцаалаа.{note}")
        except Exception as e:
            self.reply(f"Буцааж чадсангүй: {e}")

    # ---------- DREAM AI (хэрэглэгчийн дизайны AI) ----------
    dream_last = None

    def _dream_dir(self):
        d = CONFIG.get("dream_dir") or jarvis_dream.DEFAULT_DIR
        if (Path(d) / "run_dashboard.bat").exists():
            return d
        box = {}

        def ask():
            box["p"] = filedialog.askdirectory(title="DREAM AI хавтсыг сонгоно уу (run_dashboard.bat байгаа)")
        self.ui(ask)
        for _ in range(600):
            if "p" in box:
                break
            time.sleep(0.2)
        p = box.get("p")
        if p and (Path(p) / "run_dashboard.bat").exists():
            CONFIG["dream_dir"] = p
            save_config()
            return p
        self.reply("DREAM AI-ийн хавтас (run_dashboard.bat байгаа) олдсонгүй.")
        return None

    def _dream_up(self):
        if jarvis_dream.is_up():
            return True
        d = self._dream_dir()
        if not d:
            return False
        self.reply("DREAM AI-г асааж байна (шинэ цонхонд). Анх удаа бол 2-5 минут болж магадгүй...")
        try:
            if jarvis_dream.start(d, wait=300):
                return True
        except jarvis_dream.DreamError as e:
            self.reply(str(e))
            return False
        self.reply("DREAM AI асахгүй байна. Нээгдсэн хар цонхны алдааг харна уу.")
        return False

    def dream_command(self, command):
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        c = command.lower()
        has = lambda kws: self._has(c, kws)
        D = jarvis_dream
        try:
            if has(D.CHECK_WORDS):
                return self._dream_check()
            size = D.parse_size(c)
            if D.is_plan_request(has):
                return self._dream_plan(command, size)
            if has(D.SAVE_WORDS) and self.dream_last and not size:
                last = self.dream_last
                r = D.save_studio(last["name"], last["space"], last["layout"]) if self._dream_up() else None
                if r:
                    self.reply(f"Layout Studio-д \"{last['name']}\" нэрээр хадгаллаа (төсөл #{r.get('id')}). "
                               "Studio-г нээж байна.")
                    webbrowser.open(D.URL + "/studio")
                return
            if size or has(D.ROOM_WORDS + D.LAYOUT_WORDS):
                return self._dream_layout(command, size)
            if not self._dream_up():
                return
            self.reply("DREAM AI ажиллаж байна. Layout Studio-г нээлээ.")
            webbrowser.open(D.URL + "/studio")
        except D.DreamError as e:
            self.reply(str(e))
        except Exception as e:
            log(f"dream error: {e!r}")
            self.reply(f"DREAM AI-тэй ажиллахад алдаа гарлаа: {e}")

    def _latest_plan(self):
        """Хамгийн сүүлд гаргасан план: AutoCAD-д зурсан, эсвэл хадгалсан план файлын шинэ нь. → (plan, хаанаас) | None"""
        last = self._last_plan if self._last_plan and self._last_plan.get("plan") else None
        pdir = DATA_DIR / "sketchup_plans"
        files = sorted(pdir.glob("house_*.json"), key=lambda p: p.stat().st_mtime) if pdir.exists() else []
        if files and (not last or files[-1].stat().st_mtime > last.get("time", 0)):
            try:
                return json.loads(files[-1].read_text(encoding="utf-8")), files[-1].stem
            except (OSError, ValueError) as e:
                log(f"latest plan: {e}")
        return (last["plan"], "AutoCAD-д зурсан план") if last else None

    def _dream_plan(self, command, size):
        """JARVIS-ийн планыг DREAM Layout Studio-д нээнэ. Хэмжээ хэлсэн бол эхлээд шинэ план гаргаж батлуулна."""
        D = jarvis_dream
        if size or self._has(command.lower(), ["шинэ", "shine", "зур", "zur"]):
            got = self._plan_loop(command, draw_label="🧩 DREAM Studio-д нээх")
            if not got:
                return
            plan, src = got[0], "шинэ план"
        else:
            found = self._latest_plan()
            if not found:
                self.reply("Нээх план алга. Жишээ нь \"dream studio-d 12x9 baishin plan zur\" гэж хэлээрэй.")
                return
            plan, src = found
        plan = jarvis_plan.normalize(plan)
        if not self._dream_up():
            return
        self.reply("Планыг DREAM Studio руу дамжуулж байна...")
        kind = "оффис" if plan["purpose"] == "office" else "байр" if plan["purpose"] in ("dormitory", "apartment") else \
            "гейм төв" if plan["purpose"] == "gaming" else jarvis_venue.MN.get(plan["purpose"], "байшин").lower()
        name = f"JARVIS {plan['w']:g}x{plan['d']:g} {kind} {datetime.now():%m-%d %H:%M}"
        r = D.send_plan(plan, name, wall=jarvis_acadpro.wall_t(plan)[0] / 1000)
        lines = [f"\"{name}\" DREAM Studio-д орлоо ({src}): {r['floors']} давхар, {r['rooms']} өрөө.",
                 f"Studio-ийн төслийн жагсаалтаас #{r['id']}-ийн \"Нээх\"-ийг дарна. \"3D харах\" товчоор 3D-ээр үзнэ.",
                 "Тавилга ороогүй, Studio одоогоор зөвхөн рестораны тавилга таньдаг."]
        if r["skipped"]:
            lines.append(f"⚠️ Studio {D.MAX_FLOORS} давхар хүртэл авдаг тул дээд {r['skipped']} давхар ороогүй.")
        lines += ["⚠️ " + p for p in r["problems"][:5]]
        self._remember(command, lines[0])
        self.reply("\n".join(lines), speak="План DREAM Studio-д орлоо.", raw=True)
        webbrowser.open(D.URL + "/studio")

    def dream_pdf(self, command):
        """PDF планыг (вектор) DREAM-ээр уншуулж Studio-д ноорог төсөл болгоно. Файл энэ компьютерээс гарахгүй."""
        D = jarvis_dream
        c = command.lower()
        m = self.PATH_RE.search(command)
        path = m.group(1).strip().strip("\"'") if m else None
        if not (path and os.path.isfile(path)):
            path = None
            fm = self.FILE_EXT_RE.search(command)
            if fm and fm.group(0).lower().endswith(".pdf"):
                self.reply(f"\"{fm.group(0)}\" файлыг хайж байна...")
                path, _ = self._find_one(fm.group(0), want_dir=False)
                if not path:
                    self.reply(f"\"{fm.group(0)}\" олдсонгүй. Гарч ирэх цонхноос файлаа сонгоорой.")
            elif self._has(c, self.THIS_WORDS) and str(self.last_found or "").lower().endswith(".pdf"):
                path = self.last_found
        if not path:
            done, box = threading.Event(), {}

            def ask():
                try:
                    box["p"] = filedialog.askopenfilename(title="План бүхий PDF файлаа сонгоно уу",
                                                          filetypes=[("PDF", "*.pdf")])
                finally:
                    done.set()
            self.ui(ask)
            done.wait()
            path = box.get("p")
        if not path:
            self.reply("Файл сонгоогүй тул болилоо.")
            return
        self.last_found = str(path)
        if not self._dream_up():
            return
        self.reply(f"{Path(path).name}-ийн планыг DREAM-ээр уншиж байна. Олон хуудастай бол 1 минут орчим болно...")
        self.ui(lambda: self.set_hud("thinking"))
        try:
            r = D.import_pdf(path, D.parse_page(c), D.parse_scale(c))
            pid = D.save_studio(Path(path).stem, r["space"], r["layout"], note="JARVIS-ээр PDF-ээс уншуулсан ноорог").get("id")
        except D.DreamError as e:
            self.reply(str(e))
            return
        except Exception as e:
            log(f"dream pdf error: {e!r}")
            self.reply(f"PDF план уншихад алдаа гарлаа: {e}")
            return
        finally:
            self.ui(lambda: self.set_hud("idle"))
        lines = D.pdf_summary(r, pid)
        self._remember(command, lines[0])
        self.reply("\n".join(lines), speak="PDF планыг уншиж, Studio-д ноорог болгож орууллаа.", raw=True)
        webbrowser.open(D.URL + "/studio")

    def _dream_check(self):
        d = self._dream_dir()
        if not d:
            return
        if not self.ask_yes_no("DREAM AI шалгалт", "DREAM AI-ийн автомат шалгалтыг (auto_check) ажиллуулах уу?\n\n"
                               "1-2 минут. Түр порт 8765 ашиглана, dream_ai.db-д хүрэхгүй, API түлхүүр ашиглахгүй."):
            self.reply("Ажиллуулсангүй.")
            return
        self.reply("DREAM AI-г шалгаж байна. Түр хүлээнэ үү.")
        try:
            code, results, report = jarvis_dream.run_check(d)
        except subprocess.TimeoutExpired:
            self.reply("Шалгалт 15 минутад дууссангүй. Зогсоолоо.")
            return
        bad = [r for r in results if not r[0]]
        head = (f"DREAM AI шалгалт амжилттай: {len(results)} шалгалт бүгд тэнцлээ." if not bad and code == 0 else
                f"DREAM AI шалгалт: {len(results)}-аас {len(bad)} нь алдаатай.")
        self.reply(head + "\n" + jarvis_dream.describe_checks(results) + f"\n\nТайлан: {report}",
                   speak=head, raw=True)
        if bad and self.ask_yes_no("DREAM AI шалгалт", "Алдаатай шалгалт байна. Тайланг нээх үү?"):
            os.startfile(str(report))

    def _dream_layout(self, command, size):
        D = jarvis_dream
        c = command.lower()
        if not size and self.dream_last:
            size = self.dream_last["size"]
        if not size:
            self.reply("Өрөөний хэмжээг хэлээрэй, жишээ нь \"dream deer 12x8 restoran layout garga\".")
            return
        if not self._dream_up():
            return
        L, W = size
        glazing = not self._has(c, ["цонхгүй", "tsonhgui", "шилгүй", "no window"])
        room = D.make_space(L, W, name=f"JARVIS {L:g}x{W:g} м", glazing_front=glazing)
        sp = room["space_model"]
        out_dir = Path.home() / "Pictures" / "JARVIS" / "dream"
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        want_layout = self._has(c, D.LAYOUT_WORDS) or bool(D.parse_brief(c))
        if not want_layout:
            svg = out_dir / f"room_{stamp}.svg"
            svg.write_text(room["svg"], encoding="utf-8")
            self.dream_last = {"name": sp["name"], "space": sp, "layout": None, "size": size}
            self.reply(f"DREAM AI-д {L:g}×{W:g} м өрөөний хүрээ үүсгэлээ ({sp.get('area_m2')} м²"
                       f"{', урд тал нь шилэн' if glazing else ''}). Зураг: {svg}\n"
                       "Тавилгын байрлал гаргах бол \"dream layout garga\" гэж хэлээрэй.")
            if os.name == "nt":
                os.startfile(str(svg))
            return
        brief = D.parse_brief(c)
        self.reply("DREAM AI layout ноорог гаргаж байна...")
        res = D.make_layout(sp, brief)
        lay = res["layout"]
        svg = out_dir / f"layout_{stamp}.svg"
        svg.write_text(res["svg"], encoding="utf-8")
        dxf = out_dir / f"layout_{stamp}.dxf"
        if res.get("dxf"):
            dxf.write_text(res["dxf"], encoding="utf-8")
        name = f"JARVIS {L:g}x{W:g} ресторан {datetime.now():%m-%d %H:%M}"
        self.dream_last = {"name": name, "space": sp, "layout": lay, "size": size, "svg": str(svg), "dxf": str(dxf)}
        self.reply("DREAM AI layout ноорог бэлэн (батлагдаагүй ноорог):\n" + D.layout_summary(lay) +
                   f"\n\nSVG: {svg}\nDXF: {dxf}\nLayout Studio-д засах бол \"dream studio-d hadgal\" гэж хэлээрэй.",
                   speak=f"Layout бэлэн. Нийт {lay.get('seats', {}).get('total', 0)} суудал.", raw=True)
        if os.name == "nt":
            os.startfile(str(svg))

    # ---------- Кити багш: хуваарь, даалгавар, шалгалт ----------
    def _coach_judge(self, question, correct, given):
        if not self._ai_attempts(False):
            return False
        ans = self.ask_ai(f"Question for a child: {question}\nCorrect answer: {correct}\nChild's answer: {given}\n"
                          "Is the child's answer correct (same meaning; small spelling mistakes or Latin letters instead "
                          "of Cyrillic are OK)? Reply only YES or NO.", system="You are a fair, kind teacher. Reply YES or NO.")
        return ans.strip().upper().startswith("YES")

    def _coach_ai(self, prompt):
        if not self._ai_attempts(False):
            raise RuntimeError("no ai")
        return self.ask_ai(prompt, system="You output only valid JSON.")

    def _coach_subject(self, has):
        if has(["англи", "angli", "english", "англ"]):
            return "english"
        if has(["монгол хэл", "mongol hel", "үсэг", "useg", "бичиг", "bichig"]):
            return "mongol"
        if has(["матем", "matem", "math", "бодлого", "bodlogo", "тоо", "too!"]):
            return "math"
        blk = jarvis_kidplan.current_block(self.coach.settings)
        return blk[4] if blk and blk[4] else "math"

    def _kiti_coach(self, command, c, has):
        """Кити хичээлийг өөрөө удирдана. Хариулсан бол True."""
        co = self.coach
        if co.task and co.task.get("checking"):
            if has(["зогс", "zogs", "боль", "boli", "дараа шалга", "daraa shalga"]):
                co.task["checking"] = False
                self.reply("За, дараа нь үргэлжлүүлж шалгая. Бэлэн болохоороо \"бэлэн\" гэж хэлээрэй.")
                return True
            self.reply(co.answer(command, judge=self._coach_judge, translit=self._latin_to_cyr))
            return True
        if co.task and has(jarvis_kidplan.READY_WORDS):
            self.reply(co.start_check())
            return True
        if has(jarvis_kidplan.PLAN_WORDS):
            self.reply(jarvis_kidplan.plan_text(co.settings))
            return True
        homework_help = has(["яаж", "yaj", "yaaj", "тусл", "tusl", "ойлгохгүй", "oilgohgui", "тайлбарла", "tailbarla"]) \
            or re.search(r"\d", c)
        if has(jarvis_kidplan.LESSON_WORDS) and not homework_help and \
                not has(jarvis_tales.TALE_WORDS + jarvis_story.STORY_WORDS):
            if has(["дуусга", "duusga", "дууслаа", "duuslaa"]) and not co.task:
                return False
            if co.task:
                self.reply("Чамд хийх даалгавар байгаа шүү:\n" + co.task_text())
                return True
            subject = self._coach_subject(has)
            self.reply(f"За, {jarvis_kidplan.SUBJECT_GEN[subject].lower()} даалгавар бэлдэж байна...")
            self.reply(co.new_task(subject, ai=self._coach_ai if subject != "math" else None))
            return True
        return False

    def _coach_loop(self):
        """30 секунд тутам хуваарийг шалгаж, цаг нь болоход Кити өөрөө хэлнэ."""
        time.sleep(20)
        while not self._closing:
            try:
                for kind, text, subject in self.coach.due_events():
                    if self.persona != "kiti":
                        if time.time() - self.last_cmd_time < 300:
                            log(f"coach: skipped {kind} (adult is using JARVIS)")
                            continue
                        self.set_persona("kiti")
                    if kind == "check":
                        self.reply(text + " " + self.coach.start_check())
                    elif kind == "study":
                        self.reply(text)
                        if not self.coach.task:
                            self.reply(self.coach.new_task(subject or "math",
                                                           ai=self._coach_ai if subject != "math" else None))
                    else:
                        self.reply(text)
            except Exception as e:
                log(f"coach loop: {e!r}")
            time.sleep(30)

    def kid_settings_dialog(self):
        """Эцэг эх: хүүхдийн анги, цагийн хуваарь, тоглох хязгаар."""
        s = dict(jarvis_kidplan.DEFAULTS, **(CONFIG.get("kid") or {}))
        win = tk.Toplevel(self.root)
        win.title("Хүүхдийн тохиргоо (Кити багш)")
        win.configure(bg="#0b1020")
        win.attributes("-topmost", True)
        fields = [("name", "Хүүхдийн нэр"), ("grade", "Анги (1-12)"), ("school_return", "Сургуулиас ирэх цаг (ЦЦ:ММ)"),
                  ("bedtime", "Унтах цаг (ЦЦ:ММ)"), ("weekend_study", "Амралтын өдөр хичээл эхлэх цаг"),
                  ("study_min", "Нэг хичээлийн хугацаа (мин)"), ("break_min", "Завсарлага (мин)"),
                  ("play_limit_min", "Өдөрт тоглох хязгаар (мин)")]
        vars_ = {}
        for i, (k, label) in enumerate(fields):
            tk.Label(win, text=label, bg="#0b1020", fg="#cfe8ff").grid(row=i, column=0, sticky="w", padx=12, pady=4)
            v = tk.StringVar(value=str(s[k]))
            tk.Entry(win, textvariable=v, width=16).grid(row=i, column=1, padx=12, pady=4)
            vars_[k] = v
        en = tk.BooleanVar(value=bool(s.get("enabled")))
        tk.Checkbutton(win, text="Кити хуваарийн дагуу өөрөө удирдана (сануулна, даалгавар өгнө)", variable=en,
                       bg="#0b1020", fg="#cfe8ff", selectcolor="#1b2440", activebackground="#0b1020").grid(
            row=len(fields), column=0, columnspan=2, sticky="w", padx=12, pady=6)

        def save():
            new = {"enabled": en.get()}
            try:
                for k, _l in fields:
                    val = vars_[k].get().strip()
                    if k in ("school_return", "bedtime", "weekend_study"):
                        h, m = (int(x) for x in re.findall(r"\d+", val)[:2])
                        assert 0 <= h < 24 and 0 <= m < 60
                        val = f"{h:02d}:{m:02d}"
                    elif k == "grade":
                        val = max(1, min(12, int(val)))
                    elif k != "name":
                        val = max(5, min(240, int(val)))
                    new[k] = val
            except (ValueError, AssertionError, TypeError):
                messagebox.showerror("Хүүхдийн тохиргоо", "Цагийг 13:30 гэх мэтээр, тоог тоогоор оруулна уу.", parent=win)
                return
            CONFIG["kid"] = new
            save_config()
            self.coach.settings = dict(jarvis_kidplan.DEFAULTS, **new)
            win.destroy()
            self.reply("Хүүхдийн тохиргоо хадгалагдлаа.\n" + jarvis_kidplan.plan_text(self.coach.settings), raw=True)
        tk.Button(win, text="Хадгалах", command=save, bg="#1f6feb", fg="white").grid(
            row=len(fields) + 1, column=0, columnspan=2, pady=10)

    # ---------- Үлгэр, өгүүллэг: интернэтээс олж ЭХ ТЕКСТЭЭР нь унших (AI өөрчлөхгүй) ----------
    story_rest = []

    def story_read(self, command):
        c = command.lower()
        title = jarvis_story.title_from_command(command)
        kind = "шүлэг" if self._has(c, ["шүлэг", "shuleg", "шүлг", "shulg"]) else \
            "өгүүллэг" if self._has(c, ["өгүүллэг", "uguulleg", "oguulleg", "ugulleg"]) else "үлгэр"
        if not title:
            import random
            tale = random.choice(jarvis_tales.TALES)
            self.reply(tale["text"], raw=True)
            return
        title_cyr = title if re.search(r"[а-яёөү]", title.lower()) else self._latin_to_cyr(title)
        kiti = self.persona == "kiti"
        self.reply(f"\"{title_cyr}\" {kind}ийг интернэтээс хайж байна..." if kiti else
                   f"\"{title_cyr}\" {kind}ийг интернэтээс хайж, эх текстээр нь уншина...")
        found = None
        try:
            found = jarvis_story.find_story(title_cyr, kind, context=_ssl_context(), log=log)
            if found is None and title_cyr != title:
                found = jarvis_story.find_story(title, kind, context=_ssl_context(), log=log)
        except Exception as e:
            log(f"story error: {e!r}")
        if not found:
            self.reply(f"Интернэтээс \"{title_cyr}\" {kind}ийг олж чадсангүй. Нэрийг нь өөрөөр бичээд үзэх үү? "
                       f"Эсвэл би шинэ {kind} зохиож ярих уу? Тэгвэл \"зохиож ярь\" гэж хэлээрэй.")
            return
        parts = jarvis_story.chunks(found["text"])
        self.story_rest = parts[1:]
        log(f"story from {found['url']} ({len(found['text'])} chars, {len(parts)} parts)")
        self.reply(f"«{found['title'] or title_cyr}» (эх сурвалж: {found['site']})",
                   speak=f"{found['title'] or title_cyr}.", raw=True)
        tail = "\n\n(Үргэлжлэлийг сонсох бол \"цааш нь\" гэж хэлээрэй.)" if self.story_rest else ""
        self.reply(parts[0] + tail, speak=parts[0], raw=True)

    def story_continue(self):
        part = self.story_rest.pop(0)
        tail = "\n\n(Үргэлжлэлийг сонсох бол \"цааш нь\" гэж хэлээрэй.)" if self.story_rest else "\n\nТөгсөв."
        self.reply(part + tail, speak=part + ("" if self.story_rest else " Төгсөв."), raw=True)

    # ---------- Дэлгэц харах (командаар нэг удаа) ----------
    LOOK_SCREEN = ["дэлгэц", "delgets", "delgec", "screen", "скрин", "skrin", "дэлгэцэн", "delgetsen"]
    LOOK_VERBS = ["хар!", "har!", "хараад", "haraad", "харж", "harj", "хараач", "haraach", "үз!", "uz!", "үзээд", "uzeed",
                  "тайлбарла", "tailbarla", "юу байна", "yu bn", "yu baina", "юу байгаа", "yu baigaa", "уншаад", "unshaad",
                  "унш!", "unsh!", "look", "see", "гэдэг", "gdg", "gedeg", "зааж", "zaaj", "хэл!", "hel!"]

    def screen_look(self, command):
        """Хэрэглэгч командаар хэлэхэд л дэлгэцийн зургийг НЭГ удаа авч, Gemini-ээр тайлбарлуулна. Байнга харахгүй."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        if sys.platform != "win32":
            self.reply("Дэлгэц харах нь зөвхөн Windows дээр ажиллана.")
            return
        gem = [a for a in self._ai_attempts(False) if a[0] == "gemini"]
        if not gem:
            self.reply("Дэлгэцийг харахад зураг ойлгодог Gemini хэрэгтэй. Тохиргоо хэсэгт Gemini API түлхүүрээ "
                       "(aistudio.google.com-оос үнэгүй) оруулаарай.")
            return
        if not CONFIG.get("screen_look_ok"):
            if not self.ask_yes_no("JARVIS - дэлгэц харах", "\"Дэлгэц хар\" гэж хэлэх БҮРТ би дэлгэцийн зургийг нэг удаа авч "
                                   "Google Gemini руу илгээж тайлбарлуулна. Байнга харахгүй, зургийг хадгалахгүй. "
                                   "Нууц үг, банкны цонх нээлттэй үед илгээхгүй.\n\nЗөвшөөрөх үү?"):
                self.reply("За, дэлгэцийг харсангүй.")
                return
            CONFIG["screen_look_ok"] = True
            save_config()
        titles = []
        try:
            if self.screen is None:
                self.screen = jarvis_screen.Screen(self)
                time.sleep(0.6)
            titles = self.screen.call(lambda b: [b.title(h) for h in b.zorder(15)])
        except Exception as e:
            log(f"screen look titles: {e!r}")
        bad = next((t for t in titles if t and jarvis_screen.SENSITIVE.search(t)), None)
        if bad:
            self.reply(f"\"{bad}\" цонх (нууц үг, банк эсвэл төлбөр) нээлттэй байна. Тиймээс дэлгэцийн зургийг "
                       "илгээсэнгүй. Тэр цонхыг хаагаад дахин хэлээрэй.")
            return
        was_shown = {}

        def hide():
            was_shown["v"] = self.root.state() == "normal"
            if was_shown["v"]:
                self.root.iconify()
        self.ui(hide)
        time.sleep(0.7)
        try:
            from PIL import ImageGrab
            img = ImageGrab.grab(all_screens=True).convert("RGB")
        except Exception as e:
            log(f"screen grab: {e!r}")
            img = None
        finally:
            self.ui(lambda: self.root.deiconify() if was_shown.get("v") else None)
        if img is None:
            self.reply("Дэлгэцийн зургийг авч чадсангүй.")
            return
        if img.width > 1800:
            img = img.resize((1800, int(img.height * 1800 / img.width)))
        import io, base64
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=82)
        data_url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
        question = re.sub(r"(?i)\b(jarvis|жарвис|джарвис)\b", "", command).strip()
        self.reply("📸 Дэлгэцийн зургийг нэг удаа авч харж байна...")
        system = ("You are JARVIS, a helpful assistant. The user sent you ONE screenshot of their computer screen and a "
                  "question (in Mongolian, maybe written in Latin letters). Answer the question about what is on the screen: "
                  "identify pictures, text, programs, errors, buildings, places, objects. If they only say 'look at the "
                  "screen', briefly describe what is shown, focusing on the main window. Be honest: if something is too "
                  "small or unclear, say so; never invent details. Do not read out passwords or personal numbers. Answer "
                  "in clear Mongolian Cyrillic, short.")
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": [{"type": "text", "text": f"Хэрэглэгчийн асуулт: {question}"},
                                                 {"type": "image_url", "image_url": {"url": data_url}}]}]
        last = ""
        for provider, base, key, model in gem:
            try:
                text = self._chat_call(provider, base, key, model, messages)
            except urllib.error.HTTPError as e:
                last = getattr(e, "jarvis_body", "") or str(e)
                log(f"screen look {model}: {e.code} {last[:200]}")
                if e.code in (401, 403):
                    break
                continue
            except Exception as e:
                last = str(e)
                log(f"screen look {model}: {e!r}")
                continue
            self.history += [{"role": "user", "content": f"[Дэлгэцийн зураг илгээсэн] {question}"},
                             {"role": "assistant", "content": text}]
            self.history = self.history[-12:]
            self.reply(text)
            return
        self.reply(f"Дэлгэцийн зургийг тайлбарлуулж чадсангүй. {('Дэлгэрэнгүй: ' + last[:200]) if last else ''}")

    # ---------- SketchUp загвар: материал + Enscape / Blender рендер ----------
    ENSCAPE_WORDS = ["enscape", "энскейп", "энскэйп", "enskeip", "enscap", "enskape", "ensceip"]
    VRAY_WORDS = ["vray", "v-ray", "v ray", "virey", "vrey", "вирэй", "в-рэй", "врэй", "ви рэй", "вирей", "врей"]
    RENDERER_WORDS = ENSCAPE_WORDS + VRAY_WORDS
    SU_MAT_RB = BASE_DIR / "sketchup" / "jarvis_su_material.rb"
    SU_VRAY_RB = BASE_DIR / "sketchup" / "jarvis_su_vray.rb"

    def _su_bridge(self, command):
        """Нээлттэй SketchUp-тай холбогдоно. Bridge хавтас эсвэл None."""
        setup = self._sketchup_setup(command)
        if not setup:
            return None
        exe, bridge = setup
        if not jarvis_system.is_running("sketchup"):
            self.reply("SketchUp нээгдээгүй байна. Загвараа SketchUp-д нээгээд дахин хэлээрэй.")
            return None
        if not self._sketchup_ready(exe, bridge, command):
            return None
        self.last_app = "sketchup"
        return bridge

    def _su_call(self, bridge, call, out, timeout=120, vray=False):
        """jarvis_su_material.rb (vray=True бол jarvis_su_vray.rb)-ийн функцийг SketchUp дотор ажиллуулна. (ok, data|алдаа)."""
        rb = (self.SU_VRAY_RB if vray else self.SU_MAT_RB).as_posix().replace("'", "\\'")
        script = f"load '{rb}'\n{'JarvisVRay' if vray else 'JarvisMat'}.{call}\n"
        try:
            Path(out).unlink()
        except OSError:
            pass
        res = jarvis_sketchup.send(bridge, script, timeout=timeout)
        if res is None:
            return False, "SketchUp хариу өгсөнгүй (завгүй эсвэл цонх асуулт гаргасан байж магадгүй)."
        if not res.get("ok"):
            log(f"sketchup mat error: {res}")
            return False, f"SketchUp алдаа: {res.get('error', '')[:200]}"
        try:
            return True, json.loads(Path(out).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            return False, f"SketchUp-ийн үр дүнг уншиж чадсангүй: {e}"

    @staticmethod
    def _rb_str(path):
        return "'" + Path(path).as_posix().replace("\\", "/").replace("'", "\\'") + "'"

    def sketchup_material(self, command, then_render=False):
        """Нээлттэй SketchUp загварт бодит материал онооно (Enscape шууд ашиглана). Нөөц хуулбар + нэг undo."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        bridge = self._su_bridge(command)
        if not bridge:
            return
        self.reply("SketchUp загварын материал, group-уудыг уншиж байна...")
        work = DATA_DIR / "sketchup_material"
        work.mkdir(exist_ok=True)
        out = work / "survey.json"
        ok, data = self._su_call(bridge, f"survey({self._rb_str(out)})", out)
        if not ok:
            self.reply(data)
            return
        units = [u for u in data.get("units", []) if u.get("faces")]
        if not units:
            self.reply("Нээлттэй загварт гадаргуу (face) олдсонгүй. Загвараа нээсэн эсэхээ шалгаарай.")
            return
        named = self._render_style(command)
        style = named or jarvis_styles.RENDER        # нэрлээгүй бол рендертэй адил 2026 оных
        mats = jarvis_arch.STYLES[style][3]
        self.reply(f"Хэв маяг: {jarvis_arch.STYLES[style][0]}" + ("." if named else " (нэрлээгүй бол энэ). Өөр хэв маяг хүсвэл нэрийг нь "
                   "хэлээрэй (Скандинав, Japandi, органик модерн, тансаг модерн, сонгодог, лофт, тех)."))
        mapping = None
        if self._ai_attempts(False) and self.ask_yes_no(
                "JARVIS - материал", f"\"{data.get('title') or 'Нэргүй'}\" загварын {len(units)} хэсгийн НЭР, талбай, "
                "чиглэлийг (геометр биш) AI руу илгээж ямар материал тохирохыг санал болгуулах уу?\n\n"
                "Үгүй гэвэл би нэр, хэлбэрээр нь өөрөө таана."):
            self.reply("Материалын санал гаргаж байна...")
            try:
                prompt = (f"User request: {command}\nModel size (m): {data.get('size_m')}\n"
                          f"Interior style to follow (unless the request names another): {jarvis_arch.style_text(style)}. "
                          f"Preferred kinds: walls {mats[0]}, floors {mats[1]}, wood {mats[2]}, accents {mats[3]}.\n"
                          f"Units (data): {json.dumps(units, ensure_ascii=False)}")
                mapping = jarvis_sumat.parse_ai(self.ask_ai(prompt, system=jarvis_sumat.PROMPT), units)
            except Exception as e:
                log(f"sumat ai: {e!r}")
                mapping = None
        if mapping is None:
            mapping = {u["key"]: jarvis_sumat.guess(u, mats) for u in units}
        lines = jarvis_sumat.describe(units, mapping)
        if not lines:
            self.reply("Өөрчлөх материал олдсонгүй (бүгд аль хэдийн бэлтгэл зурагтай байна).")
            return
        shown = "\n".join(lines[:25]) + (f"\n... бас {len(lines) - 25}" if len(lines) > 25 else "")
        if not self.ask_yes_no("JARVIS - материал", f"Дараах материалыг өгөх үү?\n\n{shown}\n\n"
                               + ("Өмнө нь загварын нөөц хуулбарыг хадгална. " if data.get("path") else
                                  "Загвараа хараахан хадгалаагүй тул нөөц хуулбар гарахгүй. ") + "SketchUp-д Ctrl+Z нэг дарахад бүгд буцна."):
            self.reply("За, материал өгсөнгүй. Загвар хэвээрээ.")
            return
        try:
            items = jarvis_sumat.build_items(units, mapping, DATA_DIR / "su_textures")
        except Exception as e:
            self.reply(f"Материалын зураг бэлтгэж чадсангүй: {e}")
            return
        plan = work / "plan.json"
        plan.write_text(json.dumps({"items": items, "backup_dir": str(DATA_DIR / "sketchup_backups")},
                                   ensure_ascii=False), encoding="utf-8")
        res_path = work / "result.json"
        ok, res = self._su_call(bridge, f"apply({self._rb_str(plan)}, {self._rb_str(res_path)})", res_path, timeout=300)
        if not ok:
            self.reply(res + " Загвар өөрчлөгдөөгүй (алдаа гарвал бүгд буцдаг).")
            return
        backup = res.get("backup")
        note = (f"Нөөц хуулбар: {backup}" if backup else
                "Загвараа хадгалаагүй байсан тул нөөц хуулбар гараагүй, Ctrl+S дарж хадгалаарай." if not data.get("path") else
                "Таны SketchUp хувилбар нөөц хуулбар гаргах боломжгүй тул Ctrl+Z-ээр буцаана уу.")
        self.reply(f"{res.get('changed', 0)} гадаргуу/объектод материал өглөө ({len(items)} төрөл). Ctrl+Z нэг дарвал "
                   f"бүгд буцна. {note}\nШил, металл, ус, зүлэг нь V-Ray, Enscape-д бодит гялбаатай гарна. V-Ray, Enscape-ийн "
                   "сангаас таны өгсөн материалд хүрээгүй.")
        if then_render:
            self.sketchup_render(command)

    def sketchup_render(self, command):
        """SketchUp-ийн загварыг рендерлэнэ: нэрлэсэн программаар нь (V-Ray, Enscape, Blender). Нэрлээгүй бол Enscape
        нээлттэй үед түүгээр, эс бөгөөс Blender-ээр."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        c = command.lower()
        want_blender = self._has(c, ["blender", "блендер"])
        if self._has(c, self.VRAY_WORDS) and not want_blender:
            self.vray_render(command)
            return
        if not want_blender and self.screen is not None:
            if self.enscape_render(command, quiet_missing=not self._has(c, self.ENSCAPE_WORDS)):
                return
            if self._has(c, self.ENSCAPE_WORDS):
                return
        bridge = self._su_bridge(command)
        if not bridge:
            return
        self.reply("SketchUp-ийн загварыг Blender рүү гаргаж байна (загварт хүрэхгүй)...")
        out_dir = DATA_DIR / "su_export" / datetime.now().strftime("%Y%m%d_%H%M%S")
        out_dir.mkdir(parents=True, exist_ok=True)
        ok, data = self._su_call(bridge, f"export_obj({self._rb_str(out_dir)})", out_dir / "view.json", timeout=600)
        if not ok:
            self.reply(data)
            return
        if not data.get("faces"):
            self.reply("Загварт харагдах гадаргуу олдсонгүй.")
            return
        self.arch_render(command, model_dir=out_dir)

    # ---------- V-Ray: V-Ray-тэй хамт ирдэг албан ёсны Ruby API-аар ----------
    _vray_busy = False

    def vray_render(self, command):
        """SketchUp-д харагдаж буй өнцгөөр V-Ray-ээр рендерлэж, зургийг хадгална. Загвар, V-Ray-ийн тохиргоог өөрчлөхгүй."""
        if self._vray_busy:
            self.reply("V-Ray-ийн өмнөх рендер дуусаагүй байна. Дуусмагц дахин хэлээрэй.")
            return
        self._vray_busy = True
        try:
            self._vray_run(command)
        finally:
            self._vray_busy = False

    def _vray_run(self, command):
        bridge = self._su_bridge(command)
        if not bridge:
            return
        work = DATA_DIR / "vray"
        work.mkdir(exist_ok=True)
        ok, info = self._su_call(bridge, f"check({self._rb_str(work / 'check.json')})", work / "check.json", vray=True)
        if not ok:
            self.reply(info)
            return
        if not info.get("vray"):
            self.reply("Нээлттэй SketchUp дотор V-Ray олдсонгүй. Extensions цэсэнд V-Ray байгаа эсэхийг шалгаарай. "
                       "\"sketchup-iin modeliig blender-eer render hii\" гэвэл Blender-ээр рендерлэнэ.")
            return
        if not info.get("api"):
            self.reply("Таны V-Ray хувилбар гаднаас рендер эхлүүлэх боломжгүй байна. SketchUp дээр Extensions > V-Ray > "
                       "Rendering > Render гэж өөрөө дарна уу.")
            return
        if info.get("empty"):
            self.reply("SketchUp-ийн загвар хоосон байна. Загвараа нээх эсвэл \"sketchup deer 2 davhar 12x9 baishin zur\" гэж "
                       "зуруулаад дахин хэлээрэй.")
            return
        c = command.lower()
        big = self._has(c, ["4k", "4к", "том", "tom!", "өндөр чанар", "undur chanar", "ondor chanar", "эцсийн", "etssiin", "final"])
        fast = not big and self._has(c, ["хурдан", "hurdan", "түргэн", "turgen", "ноорог", "noorog"])
        opts = {"width": 3840 if big else 1280 if fast else 1920, "force_size": big or fast, "ground": True,
                "minutes": 30 if big else 1 if fast else 6}
        out_dir = Path.home() / "Pictures" / "JARVIS" / "render"
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / f"vray_{datetime.now():%Y%m%d_%H%M%S}.png"
        status = work / "status.json"
        rb = ", ".join(f"'{k}' => {str(v).lower() if isinstance(v, bool) else v}" for k, v in opts.items())
        ok, st = self._su_call(bridge, f"render({self._rb_str(status)}, {self._rb_str(out)}, {{ {rb} }})", status, vray=True, timeout=300)
        if not ok:
            self.reply(st)
            return
        if st.get("state") == "busy":
            self.reply("V-Ray одоо өөр рендер хийж байна (эсвэл Interactive горим асаалттай). Зогсоогоод дахин хэлээрэй.")
            return
        self.reply(f"V-Ray рендер эхэллээ, SketchUp-д харагдаж буй өнцгөөр. Ихдээ {opts['minutes']} минут орчим болно. "
                   "Зогсоох бол V-Ray-ийн цонхны Stop товчийг дарна.")
        end, told = time.time() + opts["minutes"] * 60 + 900, False
        while time.time() < end and not self._closing:
            time.sleep(1)
            try:
                st = json.loads(status.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if st.get("state") in ("done", "error", "stopped"):
                break
            if not told and not jarvis_system.is_running("sketchup"):
                self.reply("SketchUp хаагдсан тул V-Ray рендер зогслоо.")
                return
        state = st.get("state")
        if st.get("notes"):
            log(f"vray preset: {st['notes']}")
        if state == "done" and out.exists():
            try:
                os.startfile(str(out))
            except Exception:
                pass
            self.last_found = str(out)
            self.reply(f"V-Ray рендер бэлэн ({st.get('seconds', 0) / 60:.1f} минут): {out}\nТомоор: \"vray-eer 4k render hii\", "
                       "түргэн ноорог: \"vray-eer hurdan render hii\".")
        elif state == "done":
            self.reply("V-Ray рендер дууссан ч зургийг хадгалж чадсангүй. V-Ray-ийн цонхонд (Frame Buffer) байгаа зургийг Save товчоор хадгалаарай.")
        elif state == "stopped":
            self.reply("V-Ray рендерийг зогсоосон байна. Зураг хадгалаагүй.")
        elif state == "error":
            log(f"vray error: {st}")
            self.reply("V-Ray рендер эхэлсэнгүй эсвэл алдаа гарлаа. V-Ray-ийн лиценз (Chaos-д нэвтэрсэн эсэх) болон SketchUp дээр "
                       "гарсан цонхыг шалгаарай.")
        else:
            self.reply("V-Ray рендер маш удаан байна. V-Ray-ийн цонхонд үргэлжилж байгаа, дуусмагц тэндээс нь хадгалаарай.")

    # ---------- V-Ray (Cosmos), Enscape-ийн материал, тавилгын сан ----------
    def _library_request(self, c):
        """"vray-iin san nee", "enscape material san nee" → SketchUp-ийн цэсний мөр. Агуулгыг нь хуулахгүй, зөвхөн цонхыг нээнэ."""
        if self._has(c, ["cosmos", "космос"]) and self._has(c, ["нээ", "nee!", "neegeed", "харуул", "haruul", "open"]):
            return ["V-Ray", "Chaos Cosmos"]
        if not (self._has(c, self.RENDERER_WORDS) and self._has(c, ["сан!", "санг!", "сангаа", "san!", "sang!", "sangaa", "library"])
                and self._has(c, ["нээ", "nee!", "neegeed", "харуул", "haruul", "open"])):
            return None
        if self._has(c, self.VRAY_WORDS):
            return ["V-Ray", "Chaos Cosmos"]
        return ["Enscape", "Enscape Material Library" if self._has(c, ["материал", "material", "матерал", "materal"]) else "Asset Library"]

    def _su_menu(self, bridge, path):
        out = DATA_DIR / "vray" / "menu.json"
        out.parent.mkdir(exist_ok=True)
        ok, res = self._su_call(bridge, f"menu({self._rb_str(out)}, {json.dumps(path)})", out, vray=True)
        return bool(ok and res.get("pressed"))

    def open_library(self, command, path):
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        bridge = self._su_bridge(command)
        if not bridge:
            return
        if self._su_menu(bridge, path):
            self.reply(f"{path[0]}-ийн \"{path[1]}\" санг SketchUp дээр нээлээ. Материал, тавилгаа тэндээс сонгож загвартаа тавиарай. "
                       f"Дараа нь \"{'vray' if path[0] == 'V-Ray' else 'enscape'} render hii\" гэнэ. Таны сонгосон материалыг JARVIS дарж бичихгүй.")
        else:
            self.reply(f"SketchUp-ийн цэснээс олдсонгүй. Өөрөө нээвэл: Extensions > {path[0]} > {path[1]}.")

    def _enscape_window(self):
        try:
            return self.screen.call(lambda b: b.program_window("enscape"))
        except Exception as e:
            log(f"enscape find: {e!r}")
            return None

    def enscape_render(self, command, quiet_missing=False):
        """Enscape-ийн "Render Image" товчлуурыг (Shift+F11) дарж, зургийг хадгална. Enscape-ийн товчнууд нэрээрээ танигддаггүй, гадны API байхгүй.
        Цонх нь нээгдээгүй бол SketchUp-ийн цэснээс Start Enscape дарж, загвар ачаалагдахыг хүлээнэ."""
        if not self._enscape_window():
            if quiet_missing:
                return False
            bridge = self._su_bridge(command)
            if not bridge:
                return True
            if not self._su_menu(bridge, ["Enscape", "Start Enscape"]):
                self.reply("Enscape-ийг эхлүүлж чадсангүй. SketchUp дээр Extensions > Enscape > Start Enscape дараад, цонх нь "
                           "нээгдсэний дараа \"enscape render hii\" гэж хэлээрэй.")
                return True
            self.reply("Enscape-ийг нээж байна. Загвар ачаалагдмагц рендерлэнэ...")
            for _ in range(150):
                time.sleep(1)
                h = self._enscape_window()
                # ачаалж дуустал гарчиг нь зөвхөн "Enscape", дараа нь "Enscape - <загвар>"
                if h and "-" in self.screen.call(lambda b: b.title(h)):
                    time.sleep(6)
                    break
            else:
                self.reply("Enscape удаан ачаалж байна. Загвар харагдсаны дараа \"enscape render hii\" гэж дахин хэлээрэй.")
                return True
        self._enscape_shot()
        return True

    def _enscape_shot(self):
        """Shift+F11 дараад гарч ирсэн хадгалах цонхонд нэр өгч, зураг үнэхээр үүссэнийг шалгаж байж "бэлэн" гэнэ."""
        by_hand = "Enscape-ийн цонхны дээд мөрөнд байгаа \"Render Image\" дүрсийг өөрөө дарна уу."
        h = self._enscape_window()
        if not h:
            self.reply("Enscape-ийн цонх хаагдсан байна. \"enscape render hii\" гэж дахин хэлээрэй.")
            return
        out_dir = Path.home() / "Pictures" / "JARVIS" / "render"
        out_dir.mkdir(parents=True, exist_ok=True)
        stem, began = f"enscape_{datetime.now():%Y%m%d_%H%M%S}", time.time()
        try:
            before = self.screen.call(lambda b: b.save_dialogs(h))
            dlg = next((d for d, owner in before.items() if owner == h), None)      # өмнөх удаад нээлттэй үлдсэн
            if not dlg:
                if not self.screen.call(lambda b: b.activate(h)):
                    self.reply("Enscape-ийн цонхыг урд гаргаж чадсангүй. " + by_hand)
                    return
                self.screen.call(lambda b: b.keys([0x10, 0x7A], hold=0.12))      # Shift+F11
                for _ in range(20):
                    time.sleep(0.5)
                    dlg = next((d for d in self.screen.call(lambda b: b.save_dialogs(h)) if d not in before), None)
                    if dlg:
                        break
            saved = bool(dlg) and self.screen.call(lambda b: b.save_as(dlg, out_dir / f"{stem}.png"))
        except Exception as e:
            log(f"enscape shot: {e!r}")
            self.reply("Enscape-д рендер эхлүүлж чадсангүй. " + by_hand)
            return
        log(f"enscape shot: dialog={bool(dlg)} saved={saved}")
        if dlg and not saved:
            self.reply("Enscape-ийн хадгалах цонх нээгдлээ. Нэр өгөөд Save дарна уу, би бөглөж чадсангүй.")
            return
        if dlg:
            self.reply("Enscape рендерлэж байна. Дуусмагц зургийг нээнэ.")
            shot = self._wait_image(lambda: out_dir.glob(stem + "*"), began, 300)
        else:                                       # автомат нэртэй тохиргоо: Enscape_<огноо>.png гэж шууд хадгална
            home = Path.home()
            places = [home / n for n in ("Pictures", "Documents", "Desktop", "Downloads", "Pictures/Enscape", "Documents/Enscape")]
            shot = self._wait_image(lambda: (p for d in places if d.is_dir() for p in d.glob("Enscape*")), began, 45)
        if shot:
            try:
                os.startfile(str(shot))
            except Exception:
                pass
            self.last_found = str(shot)
            self.reply(f"Enscape рендер бэлэн: {shot}")
        elif dlg:
            self.reply(f"Enscape-ийн зураг {out_dir} хавтсанд гарч ирсэнгүй. Enscape-ийн цонхонд анхааруулга гарсан эсэхийг хараарай, эсвэл "
                       + by_hand)
        else:
            self.reply("Shift+F11 дарсан ч хадгалах цонх гарсангүй, шинэ зураг ч олдсонгүй. Рендер эхлээгүй бололтой. " + by_hand)

    def _wait_image(self, files, since, seconds):
        """files()-д since-ээс хойш үүсэж, хэмжээ нь өөрчлөгдөхөө больсон зургийг хүлээнэ. Олдохгүй бол None."""
        end, sizes = time.time() + seconds, {}
        while time.time() < end and not self._closing:
            for p in files():
                try:
                    st = p.stat()
                except OSError:
                    continue
                if p.suffix.lower() not in (".png", ".jpg", ".jpeg", ".tga", ".exr") or st.st_mtime < since - 2 or not st.st_size:
                    continue
                if sizes.get(p) == st.st_size:
                    return p
                sizes[p] = st.st_size
            time.sleep(1.5)
        return None

    RENDER_WORDS = ["рендер", "render", "rendr", "рэндэр"]
    # Явж буй рендер (jarvis_ask.Job): явцыг хэлэх, "zogsoo" гэхэд Blender-ийг хаах. True болгоход шинэ ажил эхэлнэ
    _render_job = None

    @property
    def _rendering(self):
        return self._render_job is not None and self._render_job.end is None

    @_rendering.setter
    def _rendering(self, on):
        if on:
            self._render_job = jarvis_ask.Job((getattr(self, "_turn", None) or {}).get("user") or "")
        elif self._rendering:
            self._render_job.end = time.time()

    def stop_work(self):
        """ "zogsoo": явж буй рендерийг шууд зогсооно. AutoCAD-ийн зураг дундаасаа эвдрэхгүйн тулд дуусдаг."""
        if self._rendering:
            self._render_job.halt()
            self.reply("За, рендерийг зогсоож байна.")
        elif self._acad_job:
            self.reply(f"AutoCAD дээр {self._acad_job['stage']}. Үүнийг дундаас нь зогсоовол зураг эвдэрч магадгүй тул дуусгана. Дараа нь \"butsaa\" гэвэл буцаана.")
        elif self._health_busy:
            self._health_stop = True
            self.reply("За, өөрийн шалгалтаа зогсоолоо. Дахин шалгуулах бол \"autocad blender shalga\".")
        else:
            self.reply("Одоо явж байгаа ажил алга, зогсоох юм байхгүй.")

    def _run_stoppable(self, cmd, timeout):
        """subprocess.run шиг, гэхдээ "zogsoo" гэхэд хаагдана."""
        job = self._render_job
        p = job.watch(subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))
        try:
            out, err = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            p.kill()
            p.communicate()
            raise
        job.check()
        return subprocess.CompletedProcess(cmd, p.returncode, out, err)

    def _render_stopped(self):
        job = self._render_job
        self.reply("Рендерийг зогсоолоо. " + (f"{job.todo}-аас {job.done} зураг амжиж гарсан, Pictures\\JARVIS хавтсанд байгаа." if job.done else "Зураг гарч амжаагүй.") +
                   " Дахин эхлүүлэх бол командаа дахин бичээрэй.", raw=True)

    def work_progress(self, c):
        """Ажил явж байна уу, хэр явсан, хэзээ дуусах: бодит төлвөөр хариулна, юу ч эхлүүлэхгүй."""
        job, acad = self._render_job, self._acad_job
        check = "" if not self._health_busy else " Өөрийн шалгалт рендер дуусахыг хүлээж байна." if self._rendering else f" Өөрийн шалгалт явж байна ({self._health_step})."
        if self._rendering:
            self.reply(f"Тийм, рендер хийж байна: {job.text()}." + (f" \"{job.what}\" гэснээр эхэлсэн." if job.what else "") + check + " Зогсоох бол \"zogsoo\" гэж бичнэ.", raw=True)
        elif acad:
            self.reply(f"Тийм, AutoCAD дээр ажиллаж байна: {acad['stage']} ({jarvis_ask.span(time.time() - acad['start'])} өнгөрлөө). Дуусмагц хэлнэ." + check)
        else:
            was = "" if job is None else f" Сүүлийн рендер {datetime.fromtimestamp(job.end):%H:%M}-д {'зогссон' if job.stop else 'дууссан'}" + (f", {job.done} зураг гарсан." if job.done else ".")
            self.reply("Үгүй, одоо рендер, зургийн ажил явахгүй байна." + check + was + " Эхлүүлэх бол \"render hii\" эсвэл \"haniin delgees render hii\" гэж бичнэ.", raw=True)

    SAVED_PLAN = DATA_DIR / "last_plan.json"       # AutoCAD-д сүүлд зурагдсан план (өнгөлгөөний засвартайгаа)

    def _render_plan(self):
        """Рендерлэх план: AutoCAD-д нээлттэй JARVIS-ийн зураг, энэ удаад зурсан, эсвэл дискэнд хадгалсан хамгийн сүүлийнх."""
        files = sorted((DATA_DIR / "sketchup_plans").glob("house_*.json"), key=lambda p: p.stat().st_mtime)
        if self.last_app != "sketchup":
            found = self._plan_from_open_drawing() if jarvis_system.is_running("acad") else None
            last = self._last_plan if self._last_plan and self._last_plan.get("plan") else None
            if last and last.get("room"):                  # сая сонгосон нэг өрөөний хувилбар: AutoCAD-д өөр зураг нээлттэй байсан ч
                return last
            if found and (not last or os.path.normcase(found["dwg"]) != os.path.normcase(str(last.get("dwg")))):
                return found
            if last:
                return last
            if self.SAVED_PLAN.exists() and (not files or self.SAVED_PLAN.stat().st_mtime >= files[-1].stat().st_mtime):
                try:
                    return json.loads(self.SAVED_PLAN.read_text(encoding="utf-8"))
                except (OSError, ValueError) as e:
                    log(f"last plan: {e}")
        try:
            return {"plan": json.loads(files[-1].read_text(encoding="utf-8")), "command": ""} if files else None
        except (OSError, ValueError) as e:
            log(f"render plan: {e}")
            return None

    def _room_render(self, command, c, has, evening):
        """Дотор талын өнгөт рендер: өрөөнүүд, эсвэл ханын дэлгээс. Зурагтай ижил материал, гэрэл, тавилга (jarvis_render3d).
        False: дотор рендер биш, барилгын гадна талыг рендерлэнэ."""
        R = jarvis_render3d
        walls = has(jarvis_elev.WORDS + ["хана!", "ханын", "ханаа", "ханануу", "hana!", "haniin", "hanaa", "hananuu"])
        now = (self._render_plan() or {}).get("plan") if has(R.OUTSIDE + jarvis_shopsign.WORDS) else None
        # дэлгүүр, салоны нүүр: гэрэлт хаягтай гудамжны зураг (өвлийн зураг, шинэ хэмжээтэй барилга бол хуучнаараа)
        front = jarvis_shop.is_shop(now) and now.get("floors", 1) == 1 and not re.search(r"\d+\s*[*xх]\s*\d+", c) and \
            not has(["өвөл", "өвлий", "uvul", "uvlii", "ovol", "ovlii", "winter", "цас", "tsas", "snow"])
        if has(R.OUTSIDE) and not front:
            if not re.search(r"\d+\s*[*xх]\s*\d+", c) and ((self._render_plan() or {}).get("plan") or {}).get("blind"):
                self.reply("Энэ зураг олон айлын байрны нэг айлынх тул барилгын гадна тал байхгүй. Дотор талыг нь \"render hii\" эсвэл өрөөг нь нэрлэж рендерлүүлээрэй.")
                return True
            return False
        if re.search(r"\d+\s*[*xх]\s*\d+", c) or has(["шинэ", "shine"]):
            if not (walls or has(jarvis_interior.OFFICE_WORDS + jarvis_interior.INTERIOR_WORDS) or jarvis_venue.request(c)):
                return False
            self.reply("Эхлээд планаа зуруулаарай, жишээ нь \"22x8 offisiin interior zurag zur, 16 huntei\". Зурагдсаны дараа \"render hii\" "
                       "гэвэл яг тэр зургийн материал, гэрэл, тавилгаар рендерлэнэ.")
            return True
        last = self._render_plan()
        if not last or not (walls or front or R.is_inside(last["plan"], c, has)):
            if not last and (walls or has(R.WORDS)):
                self.reply("Рендерлэх JARVIS-ийн зураг алга. Эхлээд план зуруулаад дараа нь \"render hii\" гэж хэлээрэй.")
                return True
            return False
        if self._rendering:
            self.reply("Өмнөх рендер дуусаагүй байна. Дуусмагц хэлнэ.")
            return True
        blender = self._find_program("blender")
        if not blender:
            self.reply("Blender олдсонгүй. Тохиргоонд blender.exe-ийн замыг оруулаарай эсвэл blender.org-оос суулгаарай.")
            return True
        quality = "final" if has(["эцсийн", "etssiin", "etsiin", "final", "өндөр чанар", "undur chanar", "ondor chanar"]) else \
            "preview" if has(["түргэн", "turgen", "хурдан", "hurdan", "ноорог", "noorog", "preview"]) else "good"
        self._rendering = True
        shown = None
        try:
            shown = self._room_render_run(blender, last, c, has, evening, walls, quality)
        except jarvis_ask.Stopped:
            self._render_stopped()
        except Exception as e:
            log(f"room render: {e!r}")
            self.reply(f"Рендер болсонгүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
        finally:
            self._rendering = False
        if shown:
            self._render_look(shown[0], command, *shown[1:])
        return True

    def joinery_drawing(self, command, want):
        """Зурсан планы захиалгат тавилга бүрийн хэмжээст зураг (PDF), хавтан эсгэх жагсаалт (Excel); "autocad" гэвэл AutoCAD-д ч."""
        J = jarvis_joinery
        try:
            last = self._render_plan()
            if not last:
                self.reply("Тавилгыг нь гаргах план алга. Эхлээд план зуруулаарай, жишээ нь \"3 oroo condo zur\" эсвэл \"autocad deer 12x10 baishin zur\".")
                return
            plan = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]))[0]
            if plan.get("purpose", "house") not in jarvis_harmony.HOME and plan.get("purpose") != "office":
                self.reply("Тавилгын эсгэлтийн зургийг одоогоор байшин, орон сууц, оффисын планаас гаргадаг.")
                return
            self.reply("Тавилга бүрийн хэмжээст зураг, хавтан эсгэлтийг гаргаж байна...", speak="")
            res = J.build(plan, want["zones"])
            if not res:
                self.reply("Энэ планы нэрлэсэн өрөөнд хавтангаар хийх тавилга алга.")
                return
            pdf, xlsx = J.save(res, Path.home() / "Pictures" / "JARVIS" / "tavilga" / f"{datetime.now():%Y%m%d_%H%M%S}")
        except Exception as e:
            log(f"joinery: {e!r}")
            self.reply(f"Тавилгын зураг гаргаж чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
            return
        self.last_found = pdf
        for f in (pdf, xlsx):
            try:
                os.startfile(f)
            except Exception as e:
                log(f"open joinery: {e}")
        bad = [c for c in res["checks"] if c[0] != "pass"]
        self.reply("\n".join(["Тавилгын хэмжээст зураг бэлэн: " + res["describe"] + "."] + J.summary(res) + (["Шалгалт:\n" + jarvis_acadpro.checks_text(bad)] if bad else []) + [pdf, xlsx]),
                   speak="Тавилгын хэмжээст зураг бэлэн боллоо.")
        if want["cad"]:
            self._acad_job = {"stage": "тавилгын зургийг AutoCAD-д зурж байна", "start": time.time()}
            keep, self._last_plan = self._last_plan, None          # тусдаа зураг: байшингийн үндсэн зургийн холбоос хэвээр үлдэнэ
            try:
                self._acad_run(res, "тавилгын хэмжээст зураг")
            except Exception as e:
                log(f"joinery autocad: {e!r}")
                self.reply(f"AutoCAD-д зурж чадсангүй: {e}. PDF, Excel нь дээрх хавтсанд бэлэн байгаа.")
            finally:
                self._last_plan, self._acad_job = keep, None
                self.ui(lambda: self.set_hud("idle"))

    def kitchen_drawing(self, command, want):
        """Зурсан планы гал тогоог хэмжээст 3D зураг (PDF, PNG) болгоно; "autocad" гэвэл AutoCAD-д ч шинэ зургаар гаргана."""
        K = jarvis_kitchen3d
        try:
            last = self._render_plan()
            if not last:
                self.reply("Гал тогоог нь зурах план алга. Эхлээд план зуруулаарай, жишээ нь \"3 oroo condo zur\" эсвэл \"autocad deer 12x10 baishin zur\".")
                return
            plan = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]))[0]
            kitchens = K.find(plan) if plan.get("purpose", "house") in jarvis_harmony.HOME else []
            if not kitchens:
                self.reply("Энэ планд айлын гал тогооны тавилга алга, тиймээс хэмжээст 3D зураг гаргаж чадсангүй.")
                return
            chosen, notes = K.pick(kitchens, want)
            if not chosen:
                self.reply(" ".join(notes))
                return
            self.reply("Гал тогооны хэмжээст 3D зургийг гаргаж байна...", speak="")
            plan["tones"] = jarvis_harmony.Store(DATA_DIR).get(plan) or plan.get("tones") or {}
            res = K.build(plan, chosen)
            out_dir = Path.home() / "Pictures" / "JARVIS" / "gal_togoo" / f"{datetime.now():%Y%m%d_%H%M%S}"
            files, pdf = K.save(res, K.colors(plan, jarvis_arch.style_of(plan, last.get("command") or "")), out_dir)
        except Exception as e:
            log(f"kitchen drawing: {e!r}")
            self.reply(f"Гал тогооны зураг гаргаж чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
            return
        self.last_found = pdf
        try:
            os.startfile(pdf)
        except Exception as e:
            log(f"open kitchen: {e}")
        bad = [c for c in res["checks"] if c[0] != "pass"]
        self.reply("\n".join(notes + ["Гал тогооны хэмжээст 3D зураг бэлэн: " + res["describe"] + "."] + ["• " + K.summary(k) for k in chosen] +
                             (["Шалгалт:\n" + jarvis_acadpro.checks_text(bad)] if bad else []) + [f"{pdf}"] +
                             ([] if want["cad"] else ["AutoCAD-д авах бол \"autocad deer gal togoonii hemjeest 3d zurag zur\" гэж бичээрэй."])),
                   speak="Гал тогооны хэмжээст 3D зураг бэлэн боллоо.")
        if want["cad"]:
            self._acad_job = {"stage": "гал тогооны зургийг AutoCAD-д зурж байна", "start": time.time()}
            keep, self._last_plan = self._last_plan, None          # тусдаа зураг: байшингийн үндсэн зургийн холбоос хэвээр үлдэнэ
            try:
                self._acad_run(res, "гал тогооны хэмжээст 3D зураг")
            except Exception as e:
                log(f"kitchen autocad: {e!r}")
                self.reply(f"AutoCAD-д зурж чадсангүй: {e}. PDF, PNG нь дээрх хавтсанд бэлэн байгаа.")
            finally:
                self._last_plan, self._acad_job = keep, None
                self.ui(lambda: self.set_hud("idle"))

    def wardrobe_command(self, command, want):
        """Таазанд тулсан хувцасны шүүгээ: зурагт оруулах, хаалттай ба нээлттэй рендер, тавилгачинд өгөх хэмжээст зураг."""
        W, c = jarvis_wardrobe, command.lower()
        has = lambda ws: self._has(c, ws)
        last = self._render_plan()
        if not last:
            self.reply("Шүүгээтэй план алга. Эхлээд план зуруулаарай, жишээ нь \"autocad deer 12x10 baishin zur\".")
            return
        plan = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]))[0]
        if plan.get("purpose", "house") not in jarvis_harmony.HOME:
            self.reply("Таазанд тулсан хувцасны шүүгээг айлын зурагт хийдэг, одоогийн зураг айлынх биш байна.")
            return
        if want["do"] in ("tall", "low"):
            tall = want["do"] == "tall"
            if tall and not W.height(dict(plan, closet=True)):
                self.reply(f"Таазны өндөр {jarvis_elev.ceiling_z(plan)} мм. {W.LOW} мм-ээс нам өрөөнд таазанд тулсан шүүгээ хоёр шат өлгүүртэй багтахгүй тул хэвээр үлдээлээ.")
                return
            self.acad_finish_edit(command, closet=tall)
            return
        if want["do"] == "render":
            if self._rendering:
                self.reply("Өмнөх рендер дуусаагүй байна. Дуусмагц хэлнэ.")
                return
            blender = self._find_program("blender")
            if not blender:
                self.reply("Blender олдсонгүй. Тохиргоонд blender.exe-ийн замыг оруулаарай эсвэл blender.org-оос суулгаарай.")
                return
            quality = "final" if has(["эцсийн", "etssiin", "etsiin", "final", "өндөр чанар", "undur chanar", "ondor chanar"]) else \
                "preview" if has(["түргэн", "turgen", "хурдан", "hurdan", "ноорог", "noorog", "preview"]) else "good"
            self._rendering = True
            try:
                self._room_render_run(blender, last, c, has, has(["орой", "oroi", "evening", "шөнө", "shono"]), False, quality, closet=want["open"])
            except jarvis_ask.Stopped:
                self._render_stopped()
            except Exception as e:
                log(f"wardrobe render: {e!r}")
                self.reply(f"Рендер болсонгүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
            finally:
                self._rendering = False
            return
        try:
            found = W.find(plan)
            chosen = W.pick(found, c, [k for k in jarvis_render3d.wanted(c, has) if k != "open"])
            if not chosen:
                self.reply("Энэ планд айлын хувцасны шүүгээ алга." if not found else "Тааз нь нам эсвэл налуу тул таазанд тулсан шүүгээний зураг гаргах боломжгүй.")
                return
            self.reply("Хувцасны шүүгээний хэмжээст зургийг гаргаж байна...", speak="")
            res = W.build(plan, chosen)
            out_dir = Path.home() / "Pictures" / "JARVIS" / "shuugee" / f"{datetime.now():%Y%m%d_%H%M%S}"
            _, pdf = jarvis_kitchen3d.save(res, W.tint(plan, jarvis_arch.style_of(plan, last.get("command") or "")), out_dir, name="huvtsasnii_shuugee")
        except Exception as e:
            log(f"wardrobe drawing: {e!r}")
            self.reply(f"Шүүгээний зураг гаргаж чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
            return
        self.last_found = pdf
        try:
            os.startfile(pdf)
        except Exception as e:
            log(f"open wardrobe: {e}")
        bad = [q for q in res["checks"] if q[0] != "pass"]
        self.reply("\n".join(["Хувцасны шүүгээний хэмжээст зураг бэлэн: " + res["describe"] + "."] + ["• " + W.summary(w) for w in chosen] +
                             ([] if W.height(plan) else ["Одоогийн зурагт шүүгээ 2100 мм өндөр хэвээр. Зурагт ч ийм болгох бол \"shuugeeg taaz hurtel bolgo\" гэнэ."]) +
                             (["Шалгалт:\n" + jarvis_acadpro.checks_text(bad)] if bad else []) + [pdf]), raw=True, speak="Хувцасны шүүгээний хэмжээст зураг бэлэн боллоо.")
        if want["cad"]:
            self._acad_job = {"stage": "шүүгээний зургийг AutoCAD-д зурж байна", "start": time.time()}
            keep, self._last_plan = self._last_plan, None          # тусдаа зураг: байшингийн үндсэн зургийн холбоос хэвээр үлдэнэ
            try:
                self._acad_run(res, "хувцасны шүүгээний хэмжээст зураг")
            except Exception as e:
                log(f"wardrobe autocad: {e!r}")
                self.reply(f"AutoCAD-д зурж чадсангүй: {e}. PDF, PNG нь дээрх хавтсанд бэлэн байгаа.")
            finally:
                self._last_plan, self._acad_job = keep, None
                self.ui(lambda: self.set_hud("idle"))

    def tone_command(self, command, want):
        """Гал тогоо, өрөөний өнгийн сонголтыг сүүлийн зурагт холбож хадгална, зохиосон хослолоо хэлнэ. "render" гэж цуг хэлбэл рендерлэнэ."""
        try:
            last = self._render_plan()
            if not last:
                self.reply("Өнгийг нь сонгох байшингийн зураг алга. Эхлээд план зуруулаарай, жишээ нь \"autocad deer 12x10 baishin zur\".")
                return
            plan = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]))[0]
            if plan.get("purpose") not in jarvis_harmony.HOME:
                self.reply("Өрөөний өнгийн зохицлыг айлын зурагт хийдэг. Одоогийн зураг айлынх биш тул хана, гэрлийг нь \"haniig goyo bolgo\" гэж өөрчилж болно.")
                return
            store = jarvis_harmony.Store(DATA_DIR)
            plan["tones"] = jarvis_harmony.merge(store.get(plan), want)
            (look, style), lines = jarvis_styles.for_render(plan, None, last.get("command") or ""), []
            for li in range(len(plan["levels"])):
                sc = jarvis_render3d.scene(look, li, style, False)
                names = {r["name"] for r in sc["rooms"] if "all" in want or r["zone"] in want or r.get("kit") and "kitchen" in want}
                lines += [t for t in sc["tones"] if t.split(":")[0] in names]
            if not lines:
                self.reply(f"Энэ зурагт {', '.join(jarvis_harmony.ROOM_MN[z] for z in want)} алга.")
                return
            store.put(plan, plan["tones"])
        except Exception as e:
            log(f"tones: {e!r}")
            self.reply(f"Өнгийг сольж чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
            return
        now = self._has(command.lower(), self.RENDER_WORDS)
        # Зурагт өрөөний будгийн код бичигдсэн бол ханын өнгө зураг, хүснэгт, рендерт нэг байх ёстой: зургаа цуг шинэчилнэ
        paint = bool(plan.get("paints")) and any(w.get("temp") or w.get("wall") or w.get("v") or w.get("front") for w in want.values())
        draw = paint and self._last_plan and jarvis_system.is_running("acad")
        self.reply("Өнгийг ингэж зохиолоо.\n" + "\n".join(dict.fromkeys(lines)) + "\n" +
                   ("Ханын будгийг нь зурагт цуг тааруулж байна. " if draw else "Ханын будаг зурагт бичсэн өнгөөрөө үлдсэн. Зургаа AutoCAD-д нээгээд \"haniin ongiig oor bolgo\" гэвэл хана нь ч зохицно. " if paint
                    else "Энэ нь 3D рендерт орно, AutoCAD зургийн хана, материалын жагсаалт хэвээр. ") +
                   ("" if now else "Харах бол \"gal togoo render hii\" эсвэл өрөөнийхөө нэрээр бичээрэй. Таалагдахгүй бол \"oor ongo sanal bolgo\" гэж өрөөтэй нь хэлээрэй."),
                   speak="Өнгийг зохиолоо.")
        if draw:
            self.acad_finish_edit(command, paint={"rooms": list(want), "color": "", "code": "", "temp": None})
        if now:
            self.arch_render(command)

    PALETTE_HELP = ("Материалуудаа бичиж болно: \"gal togoog travertin, tsars mod, mat shargal lak, huren gantig, hurel shil zohitsoloor hii\". "
                    "Цонхоор бол \"ongonii zohitsol oruul\", хуулсан зургаар бол \"gal togoog iim ongonii zohitsol garga\".")

    @staticmethod
    def _palette_zone(plan, room):
        """Зохицол хэрэглэх өрөө: нэрлэсэн нь, үгүй бол бүх өрөө. Оффис, бар, дэлгүүрт үргэлж бүх өрөөнд."""
        return room if room and plan.get("purpose", "house") in jarvis_harmony.HOME else "all"

    def _palette_put(self, plan, r, room):
        store = jarvis_harmony.Store(DATA_DIR)
        plan["tones"] = jarvis_palette.apply(store.get(plan), r["parts"], self._palette_zone(plan, room))
        store.put(plan, plan["tones"])

    @staticmethod
    def _clip_picture():
        from PIL import Image, ImageGrab
        try:
            got = ImageGrab.grabclipboard()
            if isinstance(got, list):
                got = next((Image.open(p) for p in got if str(p).lower().endswith(jarvis_styles.EXT)), None)
            return got.convert("RGB") if got is not None else None
        except Exception as e:
            log(f"palette clipboard: {e!r}")
            return None

    def palette_command(self, command, want):
        """Хэрэглэгчийн өөрийн өнгө, материалын зохицол: хэрэглэх, цонхоор оруулах, жагсаах, устгах, болих."""
        P, rooms = jarvis_palette, jarvis_harmony.ROOM_MN
        try:
            if want["do"] == "list":
                if not self.palettes.items:
                    self.reply("Хадгалсан зохицол алга. " + self.PALETTE_HELP, raw=True)
                    return
                path = P.board(self.palettes.items[-12:], str(DATA_DIR / "palettes.png"))
                self.last_found = path
                try:
                    os.startfile(path)
                except Exception as e:
                    log(f"open palettes: {e}")
                n = self.palettes.items[-1]["id"]
                self.reply("Таны зохицлууд:\n" + "\n".join(P.line(r) for r in self.palettes.items) + f"\nХэрэглэх: \"gal togoog {n}-r zohitsoloor hii\". Устгах: \"{n}-r zohitsoliig ustga\".", raw=True,
                           speak=f"{len(self.palettes.items)} зохицол байна.")
            elif want["do"] == "forget":
                gone = self.palettes.forget(want["ids"])
                self.reply(", ".join(map(str, gone)) + "-р зохицлыг устгалаа. Өмнө нь хэрэглэсэн зураг хэвээр." if gone else "Ийм дугаартай зохицол алга.")
            elif want["do"] == "off":
                last = self._render_plan()
                if not last:
                    self.reply("Зохицлыг нь болих зураг алга.")
                    return
                plan, store = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]))[0], jarvis_harmony.Store(DATA_DIR)
                last["plan"]["tones"] = P.without(store.get(plan), want["room"])
                store.put(plan, last["plan"]["tones"])
                self.reply(f"{rooms[want['room'] or 'all'].capitalize()}ны зохицлыг болилоо. Өнгийг JARVIS урьдын адил өөрөө зохионо." if want["room"] else "Зохицлыг болилоо. Өнгийг JARVIS урьдын адил өөрөө зохионо.")
            elif want["do"] == "use":
                r = self.palettes.get(want["ids"][0]) if want["ids"] else self.palettes.add(want["parts"])
                if not r:
                    self.reply(f"{want['ids'][0]}-р зохицол алга. \"zohitsluudaa haruul\" гэж дугаарыг нь хараарай.", raw=True)
                    return
                self._palette_use(command, r, want["room"])
            else:
                self._palette_window(command, want)
        except Exception as e:
            log(f"palette: {e!r}")
            self.reply(f"Зохицлыг хэрэглэж чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")

    def _palette_window(self, command, want):
        """Оруулах цонхыг нээнэ. Хуулсан зураг байвал цонхонд шууд гарна; Gemini руу зөвхөн товч дарахад илгээнэ."""
        last = self._render_plan()
        home = ((last or {}).get("plan") or {}).get("purpose", "house") in jarvis_harmony.HOME
        pic = self._clip_picture() if want["do"] == "pic" else None

        def look(im, cb):
            def work():
                parts, why = {}, ""
                try:
                    if self._idea_ready():
                        import io
                        buf = io.BytesIO()
                        im.save(buf, "PNG")
                        parts = jarvis_palette.read(buf.getvalue(), self._check_look)
                    else:
                        why = "Зургийг илгээгээгүй. Хэсгээ сонгоод зураг дээр дарж өнгийг нь авч болно."
                except Exception as e:
                    log(f"palette look: {e!r}")
                    why = "Зургийг уншуулж чадсангүй. Хэсгээ сонгоод зураг дээр дарж өнгийг нь авч болно."
                self.ui(lambda: cb(parts, why))
            threading.Thread(target=work, daemon=True).start()

        def done(parts, name, room, use):
            r = self.palettes.add(parts, name)
            if use:
                threading.Thread(target=self.palette_command, args=(command, dict(want, do="use", ids=[r["id"]], room=room)), daemon=True).start()
            else:
                self.reply(f"Хадгаллаа: {jarvis_palette.line(r)}.\nХэрэглэх: \"gal togoog {r['id']}-r zohitsoloor hii\".", raw=True, speak="Зохицлыг хадгаллаа.")
        ai = look if any(a[0] == "gemini" for a in self._ai_attempts(False)) else None
        self.ui(lambda: jarvis_palettewin.Window(self.root, done, self._clip_picture, ai, want["parts"], want["room"], pic, home=home, plan=bool(last)))
        self.reply("Зохицол оруулах цонхыг нээлээ. " + ("Хуулсан зургийг чинь тавьсан: " + ("\"Материалыг таниул\" дарах, эсвэл " if ai else "") + "хэсгээ сонгоод зураг дээр дарж өнгийг нь авна." if pic else
                   "Хуулсан зураг олдсонгүй, материалаа жагсаалтаас сонгоорой." if want["do"] == "pic" else "Материалаа жагсаалтаас сонгоорой."), raw=True, speak="Цонхыг нээлээ.")

    def _palette_use(self, command, r, room):
        P, now = jarvis_palette, self._has(command.lower(), self.RENDER_WORDS)
        last = self._render_plan()
        if not last or not last.get("plan"):
            self.reply(f"{r['id']}-р дугаараар хадгаллаа: {r['name']}. Хэрэглэх зураг алга, шинэ зурагт ингэж бичээрэй: \"autocad deer 12x10 baishin zur, gal togoo n {r['id']}-r zohitsoloor\".", raw=True)
            return
        plan = jarvis_plan.repair(jarvis_plan.normalize(json.loads(json.dumps(last["plan"]))))[0]
        store, home, zone = jarvis_harmony.Store(DATA_DIR), plan.get("purpose") in jarvis_harmony.HOME, self._palette_zone(plan, room)
        plan["tones"] = P.apply(store.get(plan), r["parts"], zone)
        look, style = jarvis_styles.for_render(plan, None, last.get("command") or "")
        lines, found = [], not home or zone == "all"
        for li in range(len(plan["levels"]) if home else 0):
            sc = jarvis_render3d.scene(look, li, style, False)
            names = {q["name"] for q in sc["rooms"] if zone in ("all", q["zone"]) or q.get("kit") and zone == "kitchen"}
            found = found or bool(names)
            lines += [t for t in sc["tones"] if t.split(":")[0] in names]
        if not found:
            self.reply(f"Зохицлыг {r['id']}-р дугаараар хадгаллаа, харин энэ зурагт {jarvis_harmony.ROOM_MN[zone]} алга.")
            return
        store.put(plan, plan["tones"])
        last["plan"]["tones"] = plan["tones"]
        self.reply(f"{r['id']}-р зохицлыг хэрэглэлээ ({jarvis_harmony.ROOM_MN[zone]}):\n" + "\n".join("• " + t for t in P.describe(r["parts"])) +
                   ("\nГарах нь: " + "\n".join(dict.fromkeys(lines)) if lines else "") +
                   ("\nРендер, гал тогооны хэмжээст 3D зурагт орно." if home else "\nРендерт орно.") + " AutoCAD зургийн ханын будаг, материалын хүснэгт хэвээр." +
                   (" Ханын будгийг зурагт бичсэн кодоор нь үлдээсэн." if "wall" in r["parts"] and plan.get("paints") else "") +
                   ("" if now else f"\nХарах: \"{'gal togoo ' if zone == 'kitchen' else ''}render hii\". Болих: \"zohitsoliig boli\"."), raw=True, speak="Зохицлыг хэрэглэлээ.")
        if now:
            self.arch_render(command)

    def _render_style(self, command):
        """Рендер, материалын командад нэрлэсэн хэв маяг, үгүй бол None. "Тоглоомын өрөөг рендерлэ" бол гейм маяг биш, өрөөний нэр."""
        key = jarvis_trend.named_style(command)
        return None if key == "tech_gaming" and not self._has(command.lower(), jarvis_trend.STYLE_NAME + ["tech", "tex!", "тех", "cyber", "кибер"]) else key

    def _room_render_run(self, blender, last, c, has, evening, walls, quality, closet=None):
        """closet: [False, True] бол хувцасны шүүгээг хаалттай, нээлттэй хоёр төлвөөр, нэг өнцгөөс (jarvis_wardrobe)."""
        R = jarvis_render3d
        plan = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]))[0]
        if closet:
            plan["closet"] = True
        plan["tones"] = jarvis_harmony.Store(DATA_DIR).get(plan)       # айлын өрөөний өнгийн сонголт
        plan["shades"] = jarvis_lamps.Store(DATA_DIR).get(plan)       # сонгосон абажур
        shop, sign = jarvis_shop.is_shop(plan), not walls and has(R.OUTSIDE + jarvis_shopsign.WORDS)
        if shop:                                         # гэрэлт хаяг дээрх нэр: одоо хэлсэн, эс бол зураг зуруулахад хэлсэн
            plan["brand"] = jarvis_shopsign.brand(c) or plan.get("brand") or jarvis_shopsign.brand(last.get("command"))
            if last.get("plan") is not None:
                last["plan"]["brand"] = plan["brand"]    # дараагийн рендерт ч мөн
        drawn = jarvis_arch.style_of(plan, last.get("command") or "")
        plan, style = jarvis_styles.for_render(plan, self._render_style(c), last.get("command") or "")
        evening = evening or style in jarvis_styles.EVENING and not has(["өдөр", "udur", "odor", "өдрийн", "udriin", "odriin"])
        kinds, everything = R.wanted(c, has), has(R.ALL)
        m = re.search(r"(\d)\s*-?\s*(?:р|r)?\s*(?:давхар|давхр|davhar|davhr)", c)
        levels = [int(m.group(1)) - 1] if m and 0 < int(m.group(1)) <= len(plan["levels"]) else range(len(plan["levels"]))
        out_dir = Path.home() / "Pictures" / "JARVIS" / "render" / f"{datetime.now():%Y%m%d_%H%M%S}_{'delgees' if walls else 'interior'}"
        jobs, left = [], 4
        if closet:
            scenes = [R.scene(plan, li, style, evening) for li in levels]
            for sc in scenes:
                sc["mood"] = jarvis_styles.mood(plan, evening)
            jobs = jarvis_wardrobe.views(scenes, [k for k in kinds if k != "open"], closet)
            if not jobs:
                self.reply("Таазанд тулсан шүүгээ тавих, урдаас нь бүтэн харагдах өрөө энэ зурагт олдсонгүй.")
                return
        for li in levels if not closet else ():
            if left <= 0:
                break
            sc = R.scene(plan, li, style, evening)
            sc["mood"] = jarvis_styles.mood(plan, evening)       # оффис, байшин, бар, лаунж, кофе шоп бүр өөр мэдрэмжтэй
            sc["views"] = [jarvis_shopsign.street_view(sc)] if shop and sign and jarvis_shopsign.street_view(sc) else (R.elevations if walls else R.views)(sc, kinds, everything, left)
            if sc["views"]:
                jobs.append(sc)
                if not everything:
                    left -= len({v["room"] for v in sc["views"]}) if walls else len(sc["views"])
        if not jobs:
            names = ", ".join(dict.fromkeys(r["name"] for lv in plan["levels"] for r in lv["rooms"]))
            self.reply(f"Энэ зурагт тийм өрөө алга. Байгаа нь: {names}.")
            return
        out_dir.mkdir(parents=True, exist_ok=True)
        todo = 0
        for sc in jobs:
            for v in sc["views"]:
                todo += 1
                name = re.sub(r"[^\w ]", "", v["name"]).strip()
                v["out"] = str(out_dir / (f"{v['n']:02d}_delgees.png" if walls else f"{todo:02d}_{name}.png"))
        rooms = list(dict.fromkeys(v["name"] for sc in jobs for v in sc["views"]))
        self.reply(f"{'Ханын дэлгээсийн' if walls else 'Дотор талын'} {'оройн ' if evening else ''}рендер эхэллээ: {', '.join(rooms)} ({todo} {'хана' if walls else 'зураг'}). "
                   + (f"Зурагтай чинь ижил материал, гэрэл, тавилгаар ({jarvis_arch.STYLES[style][0]}). " if style == drawn else
                      f"Хэв маяг: {jarvis_arch.STYLES[style][0]}, харин зураг чинь {jarvis_arch.STYLES[drawn][0]} маягтай хэвээр. Зургаа ч ийм болгох бол "
                      f"\"{'2026 onii trend' if style == jarvis_styles.RENDER else jarvis_arch.STYLES[style][0]} zagvartai bolgo\" гэнэ. ") +
                   "JARVIS-ийг ашиглаж болно, дуусмагц хэлнэ.")
        t0, device, made = time.time(), "?", []
        for sc in jobs:
            self._dress_scene(sc, out_dir, walls)
            path = out_dir / f"scene_{sc['level'] + 1}.json"      # Blender дуусмагц устгадаг
            path.write_text(json.dumps(sc, ensure_ascii=False), encoding="utf-8")
            got, device = self._blender_rooms(blender, sc, path, out_dir, quality, len(made), todo, device)
            made += got
        done = [v for sc in jobs for v in sc["views"] if os.path.exists(v["out"])]      # "бэлэн" гэж зөвхөн файл нь байгаа зургийг
        files = [v["out"] for v in done]
        if walls:
            files = []
            for li, sc in enumerate(jobs):
                for room in dict.fromkeys(v["room"] for v in sc["views"]):
                    shots = [v for v in sc["views"] if v["room"] == room and os.path.exists(v["out"])]
                    if shots:
                        title = f"{shots[0]['num']} {shots[0]['name']}"
                        files.append(R.board(shots, str(out_dir / (f"{len(files) + 1:02d}_" + re.sub(r"[^\w ]", "", title) + ".png")), title))
        if not files:
            self.reply("Рендер амжилтгүй боллоо, зураг гараагүй. Дэлгэрэнгүйг data\\jarvis.log-оос харна уу.")
            return
        self.last_found = files[0]
        try:
            os.startfile(files[0])
        except Exception as e:
            log(f"open render: {e}")
        more = "" if len(done) == todo else f" ⚠️ {todo - len(done)} нь гарсангүй, шалтгаан нь data\\jarvis.log-д."
        tip = "Нэг өрөөг: \"hurliin uruunii delgees render hii\"." if walls else "Оройн гэрлээр: \"oroin render hii\". Ханын дэлгээс: \"haniin delgees render hii\"."
        if closet:
            tip = ("" if jarvis_wardrobe.height(last["plan"]) else "Зураг дээр шүүгээ 2100 мм хэвээр. Зурагт ч ийм болгох бол \"shuugeeg taaz hurtel bolgo\" гэнэ.\n") + "Тавилгачинд өгөх зураг: \"huvtsasnii shuugeenii hemjeest zurag zur\"."
        shown = {v["name"] for v in done}
        lines = [t for sc in jobs for t in sc.get("tones") or [] if t.split(":")[0] in shown]
        if lines and not walls:
            tip = "Өнгө: " + "; ".join(dict.fromkeys(lines)) + ".\nӨөр өнгөөр: \"nogoon gal togoo bolgo\", \"untlagiin oroog dulaan ongotoi bolgo\", \"oor gal togoo sanal bolgo\".\n" + tip
        got = [sum(map(len, (sc.get("models") or {}).values())) for sc in jobs]
        if not any(got):
            tip += "\n3D сангаас загвар татаж чадсангүй (интернэтээ шалгаарай), тиймээс JARVIS-ийн өөрийн энгийн загвараар зурлаа."
        else:
            tip += "\nЗарим 3D загвар Poly Haven, Amazon Berkeley Objects, Google Scanned Objects-ийнх. Зургийг нийтэлбэл хавтсан дахь 3d_zagvar_eh_survalj.txt-ийн эх сурвалжийг дурдаарай."
        self.reply(f"Рендер бэлэн ({(time.time() - t0) / 60:.1f} минут, {'видео карт' if device == 'GPU' else 'процессор'}): {len(files)} зураг.{more}\n"
                   f"{out_dir}\n{tip} Хамгийн өндөр чанараар бол \"etssiin\" гэж нэмээрэй.", speak="Рендер бэлэн боллоо.")
        return None if walls or closet else (files, plan, jarvis_arch.STYLES[style][0])

    def _blender_rooms(self, blender, sc, path, out_dir, quality, before, todo, device="?"):
        """Нэг сценийн бүх өнцгийг Blender-ээр гаргана. (гарсан зургийн мөрүүд, төхөөрөмж). before, todo: явцыг харуулах тоо."""
        made, job = [], self._render_job
        job.done, job.todo = before, todo
        job.check()
        proc = subprocess.Popen([blender, "-b", "--factory-startup", "-P", str(BASE_DIR / "blender" / "jarvis_interior3d.py"), "--", str(path), quality],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                text=True, encoding="utf-8", errors="replace")
        job.watch(proc)
        guard = threading.Timer(3 * 3600, proc.kill)
        guard.daemon = True
        guard.start()
        tail = []
        for line in proc.stdout:
            if not line.startswith("Fra:"):
                tail = (tail + [line.rstrip()])[-40:]
            if line.startswith("JARVIS_ROOM device="):
                device = line.split("device=")[1].split()[0]
            elif line.startswith("JARVIS_ROOM_DONE"):
                made.append(line)
                job.done = before + len(made)
                self.ui(lambda n=before + len(made): self.set_status(f"Рендер: {n}/{todo}") if hasattr(self, "set_status") else None)
        proc.wait()
        guard.cancel()
        path.unlink(missing_ok=True)
        for f in out_dir.glob("screen_*.png"):               # дэлгэцийн түр зураг
            f.unlink(missing_ok=True)
        job.check()
        if proc.returncode or not all(os.path.exists(v["out"]) for v in sc["views"]):
            log("room render failed:\n" + "\n".join(tail))
        return made, device

    def _my_room(self):
        return jarvis_myroom.Store(DATA_DIR)

    MY_ROOM_HINT = "minii zochnii uruu 5.2x3.8, undur 2.7, haalga urd, tsonh ard 1.8x1.5, 3 huvilbar"

    def my_room_command(self, command, want):
        """Захиалагчийн байгаа нэг өрөө: хэмжээгээр нь ижил өнцгөөс хэд хэдэн хэв маягаар рендерлэж нэг хуудсанд харьцуулна (jarvis_myroom)."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        M, store = jarvis_myroom, self._my_room()
        saved = store.get()
        try:
            if want["do"] in ("pick", "cad"):
                self._my_room_pick(command, want, saved)
                return
            spec = saved["spec"] if want["do"] in ("more", "again") else M.parse(command, saved["spec"] if want["do"] == "edit" else None)
            if spec.get("bad"):
                self.reply(spec["bad"], raw=True)
                return
            if self._rendering:
                self.reply("Өмнөх рендер дуусаагүй байна. Дуусмагц хэлнэ.")
                return
            blender = self._find_program("blender")
            if not blender:
                self.reply("Blender олдсонгүй. Тохиргоонд blender.exe-ийн замыг оруулаарай эсвэл blender.org-оос суулгаарай.")
                return
            self._rendering = True
            try:
                self._my_room_run(blender, command, want, spec, saved)
            finally:
                self._rendering = False
        except jarvis_ask.Stopped:
            self._render_stopped()
        except jarvis_acad.AcadError as e:
            self.reply(str(e))
        except Exception as e:
            log(f"my room: {e!r}")
            self.reply(f"Өрөөний хувилбар гаргаж чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")

    def _my_room_photo(self, command):
        """Өрөөний одоогийн зураг (PIL) эсвэл None: "huulsan zurag" бол хуулсан зураг, бусад үед файлаа сонгуулна. Хаашаа ч илгээхгүй."""
        if self._has(command.lower(), ["хуулсан", "huulsan"]):
            img = self._clip_picture()
            if img is None:
                self.reply("Хуулсан зураг алга тул зураггүйгээр үргэлжлүүллээ.", speak="")
            return img
        done, box = threading.Event(), {}

        def ask():
            try:
                box["p"] = filedialog.askopenfilename(title="Өрөөний одоогийн зургаа сонгоно уу", filetypes=[("Зураг", "*.jpg *.jpeg *.png *.webp *.bmp")])
            finally:
                done.set()
        self.ui(ask)
        done.wait()
        if not box.get("p"):
            self.reply("Зураг сонгоогүй тул зураггүйгээр үргэлжлүүллээ.", speak="")
            return None
        try:
            return jarvis_myroom.open_photo(box["p"])
        except Exception as e:
            log(f"room photo: {e!r}")
            self.reply("Тэр зургийг нээж чадсангүй (jpg, png болгоод дахин оролдоорой). Зураггүйгээр үргэлжлүүллээ.", speak="", raw=True)
            return None

    def _my_room_run(self, blender, command, want, spec, saved):
        M, c = jarvis_myroom, command.lower()
        keep = DATA_DIR / "my_room.jpg"
        photo = None
        if M.wants_photo(c):
            photo = self._my_room_photo(command)
        elif want["do"] != "new" and saved.get("photo") and os.path.exists(saved["photo"]):
            photo = M.open_photo(saved["photo"])
        used = list((saved or {}).get("used") or []) if want["do"] != "new" else []
        styles = [p["style"] for p in saved["plans"]] if want["do"] == "edit" and not M.named(c) else M.choose(c, spec["w"] * spec["d"], used if want["do"] in ("more", "again") else ())
        plan, plans = M.build(spec), []
        if plan["levels"][0]["rooms"][0].get("type") == "living":
            self._gallery_fresh()                           # data\\idea хавтсанд шинэ зураг байвал эхлээд үзнэ: ТВ хана, буйдангийн сонголтод орно
        for k in styles:                                    # сайтгүй, дүрэмгүй: хувилбарууд зөвхөн хэв маягаараа ялгаатай, хурдан гарна
            plans.append(jarvis_plan.normalize(self._office_finish("saitgui duremgui", M.variant(plan, k, used.count(k)))))
        # Тааз, хана, шал, мод, буйдан, ТВ ханыг хамтад нь тааруулна; таны зургийн санаа зохивол нэг хувилбарт
        suited = jarvis_scheme.suit(plans, self.ideas.items, max([used.count(k) for k in styles] + [0]))
        plans = [jarvis_plan.normalize(p) for p, _ in suited]
        matched = [f"{i}. {jarvis_scheme.line(p, told)}" for i, (p, (_, told)) in enumerate(zip(plans, suited), 1)]
        scenes = M.scenes(plans)
        if not scenes:
            self.reply("Энэ хэмжээтэй өрөөнд рендерлэх өнцөг олдсонгүй. Хэмжээгээ шалгаад дахин бичээрэй.")
            return
        quality = "final" if self._has(c, ["эцсийн", "etssiin", "etsiin", "final"]) else "preview" if self._has(c, ["түргэн", "turgen", "хурдан", "hurdan", "ноорог", "noorog", "preview"]) else "good"
        lack = M.missing(spec, scenes[0])
        if lack:
            spec = dict(spec, said=list(spec.get("said") or []) + [f"энэ хэмжээнд багтаагүй: {', '.join(lack)}"])
        names = ", ".join(f"{i}. {jarvis_arch.STYLES[k][0]}" for i, k in enumerate(styles, 1))
        self.reply("Ингэж ойлголоо:\n" + "\n".join("• " + t for t in M.describe(spec)) + ("\nАнхаарах: " + "; ".join(spec["said"]) + "." if spec.get("said") else "") +
                   f"\nХувилбарууд: {names}.\n" + "\n".join(matched) + "\nБүгдийг ижил өнцгөөс рендерлэж байна, дуусмагц хэлнэ.", raw=True, speak="Өрөөг чинь ойлголоо. Хувилбаруудыг рендерлэж байна.")
        out_dir = Path.home() / "Pictures" / "JARVIS" / "minii_uruu" / f"{datetime.now():%Y%m%d_%H%M%S}"
        out_dir.mkdir(parents=True, exist_ok=True)
        t0, device, rows, credits = time.time(), "?", [], []
        for i, sc in enumerate(scenes, 1):
            for k, v in enumerate(sc["views"]):
                v["out"] = str(out_dir / (f"{i}_{styles[i - 1]}" + ("_2" if k else "") + ".png"))
            self._dress_scene(sc, out_dir, False)
            src = out_dir / "3d_zagvar_eh_survalj.txt"
            if src.exists():
                credits += [t for t in src.read_text(encoding="utf-8").splitlines() if t not in credits]
            path = out_dir / f"scene_{i}.json"
            path.write_text(json.dumps(sc, ensure_ascii=False), encoding="utf-8")
            _, device = self._blender_rooms(blender, sc, path, out_dir, quality, (i - 1) * len(sc["views"]), len(scenes) * len(sc["views"]), device)
            files = [v["out"] for v in sc["views"]]
            if os.path.exists(files[0]):
                rows.append({"n": i, "style": styles[i - 1], "out": files[0], "more": next((q for q in files[1:] if os.path.exists(q)), None), "sc": sc})
        if credits:
            (out_dir / "3d_zagvar_eh_survalj.txt").write_text("\n".join(credits) + "\n", encoding="utf-8")
        if not rows:
            self.reply("Рендер амжилтгүй боллоо, зураг гараагүй. Дэлгэрэнгүйг data\\jarvis.log-оос харна уу.")
            return
        plan_png = M.plan_picture(plans[0], spec, str(out_dir / "plan.png"))
        sheet = M.board(spec, rows, plan_png, str(out_dir / "haritsuulalt.png"), str(out_dir / "haritsuulalt.pdf"), photo)
        if photo is not None:
            small = photo.copy()
            small.thumbnail((1800, 1800))
            small.save(keep, quality=90)
        self._my_room().put({k: v for k, v in spec.items() if k != "said"}, plans, used + styles, keep if photo is not None else None)
        self._plan_variants = []                             # "2-r huvilbar" одооноос энэ өрөөнийх
        self.last_found = sheet
        try:
            os.startfile(sheet)
        except Exception as e:
            log(f"open my room: {e}")
        lost = len(scenes) - len(rows)
        self.reply(f"{len(rows)} хувилбар бэлэн ({(time.time() - t0) / 60:.1f} минут, {'видео карт' if device == 'GPU' else 'процессор'})." +
                   (f" ⚠️ {lost} нь гарсангүй, шалтгаан нь data\\jarvis.log-д." if lost else "") +
                   f" Нэг хуудас (PNG, PDF), зураг тус бүр нь:\n{out_dir}\n"
                   "Сонгох: \"2-r huvilbariig songo\". Өөр маягууд: \"oor 3 huvilbar\". Засах: \"minii uruunii tsonhiig baruun hanand 2.1x1.5 bolgo\".",
                   raw=True, speak="Хувилбарууд бэлэн боллоо.")

    def _my_room_pick(self, command, want, saved):
        plans, c = saved["plans"], command.lower()
        now = (self._last_plan or {}).get("room")
        n = want["n"] or now or 1
        if n > len(plans):
            self.reply(f"{n}-р хувилбар алга, 1-{len(plans)}-ээс сонгоорой.")
            return
        plan, name = copy.deepcopy(plans[n - 1]), jarvis_arch.STYLES[plans[n - 1]["style"]][0]
        self._last_plan = {"plan": plan, "command": "", "time": time.time(), "room": n}
        self.last_app = None
        self._picked, self._plan_changes = {}, []
        jarvis_harmony.Store(DATA_DIR).put(plan, plan.get("tones") or {})      # ижил хэмжээтэй бусад хувилбарын өнгө биш
        self.SAVED_PLAN.write_text(json.dumps({"plan": plan, "command": ""}, ensure_ascii=False), encoding="utf-8")
        if want["do"] == "cad":
            self.last_app = "autocad"
            title = f"{saved['spec']['name']}, {name}"
            self._acad_pro(plan, "өрөөний интерьерийн зураг", title, elevations=True, asked=(command, (), False), autofix=False)
            return
        self.reply(f"{n}-р хувилбарыг ({name}) сонголоо. Одоо: \"etssiin render hii\" өндөр чанарын зураг, \"haniin delgees render hii\" хана бүрийг, "
                   f"\"{n}-r huvilbariig autocad deer zur\" ажлын зургийг гаргана.", raw=True, speak=f"{n}-р хувилбарыг сонголоо.")
        if self._has(c, self.RENDER_WORDS):
            self.arch_render("dotor render hii" + (" etssiin" if self._has(c, ["эцсийн", "etssiin", "etsiin", "final"]) else ""))

    def _library(self):
        return jarvis_models.Library(DATA_DIR / "3d_library", log)

    def tower_command(self, b):
        """Олон давхар барилгыг нэг HTML файл болгож нээнэ (jarvis_tower). Blender, интернэт хэрэггүй."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        T = jarvis_tower
        try:
            out_dir = Path.home() / "Pictures" / "JARVIS" / "web3d" / f"{datetime.now():%Y%m%d_%H%M%S}"
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / T.filename(b)
            T.pack(b, path)
        except Exception as e:
            log(f"tower: {e!r}")
            self.reply(f"Барилгын 3D загвар гаргаж чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
            return
        self.last_found = str(path)
        try:
            os.startfile(str(path))
        except Exception as e:
            log(f"open tower: {e}")
        self.reply(f"Бэлэн, хөтчөөр нээлээ: {T.title(b)}, {b['ents']} орц" + (", тагттай" if b["balcony"] else "") + ". Давхар дээр дарвал дотор нь нээгдэнэ, \"Тохижилт\" нь гадна орчинг харуулна." +
                   ("\nТайлбар: " + "; ".join(b["note"]) + "." if b["note"] else "") +
                   f"\nӨрөөний хуваалт, баганыг загвараар байрлуулсан эскиз. Захиалагчдаа файлаар нь явуулж болно:\n{path}\n"
                   "Өөрчлөх бол шинээр хэлээрэй: давхар, хэмжээ, орц, фасад (шилэн, шавар, тоосго), тагттай эсвэл тагтгүй, өнгө.", speak="Барилгын 3D загвар бэлэн боллоо.")

    def _cad3d_dxf(self, want, this, tmp):
        """Босгох зургийг DXF болгож бэлдэнэ: (dxf зам, нэр). Файл нэрлээгүй бол сүүлд олсон эсвэл AutoCAD-д нээлттэй зураг."""
        last = str(self.last_found or "")
        path = None
        if want["file"]:
            path, others = self._find_one(want["file"], want_dir=False)
            if not path or not path.lower().endswith((".dxf", ".dwg")):
                raise jarvis_cad3d.CadError(f"\"{want['file']}\" файлыг олсонгүй. Нэрийг нь шалгах эсвэл бүтэн замаар нь бичээрэй, эсвэл зургаа AutoCAD дээр нээгээд \"ene autocad plang 3d bosgo\" гэж хэлээрэй.")
        elif this and last.lower().endswith((".dxf", ".dwg")) and os.path.exists(last):
            path = last
        if path and path.lower().endswith(".dxf"):
            return path, Path(path).stem
        try:
            app, _ = jarvis_acad.connect(start=bool(path))
        except jarvis_acad.AcadError as e:
            if path:
                raise jarvis_cad3d.CadError(f"DWG файлыг уншихад AutoCAD хэрэгтэй: {e} AutoCAD дээр Save As → DXF гэж хадгалбал шууд уншина.")
            raise jarvis_cad3d.CadError("Аль зургийг босгох вэ? Планаа AutoCAD дээр нээгээд дахин хэлээрэй, эсвэл файлын нэрийг хэлээрэй, жишээ нь \"plan.dwg-g 3d bosgo\".")
        doc = jarvis_acad.find_document(app, path) if path else jarvis_acad.active_document(app)
        mine = doc is None                                # өөрөө нээсэн зургаа хадгалалгүй хаана
        if mine:
            doc = jarvis_acad.open_file(app, path, readonly=True)
        try:
            name = Path(path or str(jarvis_acad.get(doc, "Name"))).stem
            return jarvis_acad.export_dxf(app, doc, Path(tmp) / "plan.dxf"), name
        finally:
            if mine:
                try:
                    jarvis_acad.call(doc, "Close", False)
                except Exception as e:
                    log(f"cad3d close: {e}")

    def cad3d_command(self, want, this=False):
        """Хэн ч зурсан AutoCAD планыг (DWG, DXF, нээлттэй зураг) таниж, давхарлаж босгоод хөтчөөр нээнэ (jarvis_cad3d)."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        self.reply("AutoCAD планыг уншиж, 3D болгож босгож байна. Зураг тань өөрчлөгдөхгүй.")
        try:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                dxf, name = self._cad3d_dxf(want, this, tmp)
                b = jarvis_cad3d.build(dxf, want, name)
            out_dir = Path.home() / "Pictures" / "JARVIS" / "web3d" / f"{datetime.now():%Y%m%d_%H%M%S}"
            out_dir.mkdir(parents=True, exist_ok=True)
            path = out_dir / (re.sub(r"[^\w\-. ]", "_", name)[:60] + "_3d.html")
            jarvis_cad3d.pack(b, path)
        except (jarvis_cad3d.CadError, jarvis_acad.AcadError) as e:
            self.reply(str(e))
            return
        except Exception as e:
            log(f"cad3d: {e!r}")
            self.reply(f"Планыг 3D болгож чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
            return
        self.last_found = str(path)
        try:
            os.startfile(str(path))
        except Exception as e:
            log(f"open cad3d: {e}")
        self.reply(f"Бэлэн, хөтчөөр нээлээ: {b['title']}. " + jarvis_cad3d.report(b) + f"\n{path}", speak="Таны планыг 3D болгож босголоо.")

    def web3d_command(self, command, want):
        """Зурсан барилгыг захиалагчид өгөх нэг HTML файл болгоно: эргүүлж үздэг 3D план, өрөө бүрийн 360° зураг (jarvis_web3d)."""
        c = command.lower()
        has = lambda kws: self._has(c, kws)
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        if self._rendering:
            self.reply("Өмнөх рендер дуусаагүй байна. Дуусмагц хэлнэ.")
            return
        last = None if re.search(r"\d+\s*[*xх]\s*\d+", c) or has(["шинэ", "shine"]) else self._render_plan()
        if not last:
            self.reply("Эхлээд планаа зуруулаарай, жишээ нь \"autocad deer 12x10 baishin zur\". Зурагдсаны дараа \"web 3d plan gargaj ug\" гэвэл "
                       "яг тэр зургаар нь хийнэ.")
            return
        blender = self._find_program("blender")
        if not blender:
            self.reply("Blender олдсонгүй. Тохиргоонд blender.exe-ийн замыг оруулаарай эсвэл blender.org-оос суулгаарай.")
            return
        self._rendering = True
        try:
            self._web3d_run(blender, last, c, has, want)
        except jarvis_ask.Stopped:
            self._render_stopped()
        except Exception as e:
            log(f"web3d: {e!r}")
            self.reply(f"Вэб 3D план гаргаж чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
        finally:
            self._rendering = False

    def _web3d_run(self, blender, last, c, has, want):
        W = jarvis_web3d
        plan = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]))[0]
        plan["tones"] = jarvis_harmony.Store(DATA_DIR).get(plan)
        plan["shades"] = jarvis_lamps.Store(DATA_DIR).get(plan)
        plan, style = jarvis_styles.for_render(plan, self._render_style(c), last.get("command") or "")
        plan["glass"] = want["glass"]
        evening = has(["орой", "oroi", "evening", "үдэш", "udesh", "шөнө", "shono", "night"]) or style in jarvis_styles.EVENING and not has(["өдөр", "udur", "odor", "өдрийн", "udriin", "odriin"])
        quality = "final" if has(["эцсийн", "etssiin", "etsiin", "final", "өндөр чанар", "undur chanar", "ondor chanar"]) else \
            "preview" if has(["түргэн", "turgen", "хурдан", "hurdan", "ноорог", "noorog", "preview"]) else "good"
        kinds = jarvis_render3d.wanted(c, has) if want["pano"] and not want.get("quiet") else []      # quiet: захиалагчийн багц, бүх өрөө
        out_dir = Path.home() / "Pictures" / "JARVIS" / "web3d" / f"{datetime.now():%Y%m%d_%H%M%S}"
        out_dir.mkdir(parents=True, exist_ok=True)
        self.reply("Хөтчөөр эргүүлж үздэг 3D планыг бэлдэж байна" + (", дараа нь өрөөнүүдийн 360° зургийг рендерлэнэ" if want["pano"] else "") +
                   f". Хэв маяг: {jarvis_arch.STYLES[style][0]}. JARVIS-ийг ашиглаж болно, бэлэн болмогц " + ("багцад хийнэ." if want.get("quiet") else "нээнэ."))
        t0, shots = time.time(), [0, 0]

        def dress(sc):
            sc["mood"] = jarvis_styles.mood(plan, evening)
            self._dress_scene(sc, out_dir, False)
            have = self._library().data["models"]
            return list(dict.fromkeys(have[e["key"]]["license"] for es in (sc.get("models") or {}).values() for e in es if (have.get(e["key"]) or {}).get("license")))

        def run(job, note):
            path = out_dir / "_tur" / "job.json"
            path.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")
            live = self._render_job
            live.check()
            proc = subprocess.Popen([blender, "-b", "--factory-startup", "-P", str(BASE_DIR / "blender" / "jarvis_web3d.py"), "--", str(path)],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                    text=True, encoding="utf-8", errors="replace")
            live.watch(proc)
            guard = threading.Timer(5 * 3600, proc.kill)
            guard.daemon = True
            guard.start()
            tail = []
            for line in proc.stdout:
                note(line)
                if not line.startswith("Fra:"):
                    tail = (tail + [line.rstrip()])[-40:]
                if job["mode"] == "pano" and line.startswith("JARVIS_WEB_DONE"):
                    shots[0] += 1
                    live.done, live.todo = shots
                    self.ui(lambda n=shots[0]: self.set_status(f"360° зураг: {n}/{shots[1]}") if hasattr(self, "set_status") else None)
            proc.wait()
            guard.cancel()
            live.check()
            if proc.returncode:
                log(f"web3d {job['mode']} failed:\n" + "\n".join(tail))

        def show(path):
            self.last_found = str(path)
            if want.get("quiet"):
                return
            try:
                os.startfile(str(path))
            except Exception as e:
                log(f"open web3d: {e}")

        def ready(path, mb, todo):
            shots[1] = todo
            show(path)
            if want.get("quiet"):
                return
            self.reply(f"3D план бэлэн, хөтчөөр нээлээ. Одоо {todo} өрөөний 360° зургийг рендерлэж байна, дуусмагц энэ файлд нэмнэ.")
        try:
            res = W.make(plan, style, evening, quality, want, kinds, dress, run, out_dir, ready)
        finally:
            shutil.rmtree(out_dir / "_tur", ignore_errors=True)
            for f in out_dir.glob("screen_*.png"):
                f.unlink(missing_ok=True)
        if res["file"] and not kinds and quality != "preview" and res["panos"] == res["want"]:      # багц дахин рендерлэхгүй ашиглана
            self._web3d_last = {"key": self._web3d_key(last), "file": str(res["file"]), "panos": res["panos"]}
        if want.get("quiet"):
            return res
        if not res["file"]:
            names = ", ".join(dict.fromkeys(r["name"] for lv in plan["levels"] for r in lv["rooms"]))
            self.reply(f"Энэ зурагт тийм өрөө алга. Байгаа нь: {names}.")
            return
        if res["want"] and not res["panos"]:
            self.reply(f"3D план бэлэн, харин 360° зураг гарсангүй. Шалтгаан нь data\\jarvis.log-д.\n{res['file']}")
            return
        show(res["file"])
        missing = res["want"] - res["panos"]
        took = max(1, round((time.time() - t0) / 60))
        self.reply(f"Бэлэн: {res['file']}\nНэг файл, {res['mb']:.0f} МБ" + (f", {res['panos']} өрөөний 360° зурагтай" if res["panos"] else "") + f", {took} минут болсон"
                   + (", процессороор рендерлэсэн" if res["device"] == "CPU" else "") + "."
                   + (f" ⚠️ {missing} өрөөнийх гарсангүй, шалтгаан нь data\\jarvis.log-д." if missing else "") +
                   "\nЗахиалагчдаа файлаар нь явуулна. Компьютер, утасны хөтчөөр интернэтгүй нээгдэнэ."
                   + ("" if res["want"] else " Өрөөний дотор талыг нэмэх бол \"360 render hii\"."), speak="Вэб 3D план бэлэн боллоо.")

    _web3d_last = None

    @staticmethod
    def _web3d_key(last):
        """Планы 3D-д нөлөөлөх бүх зүйл: план, өнгөний зохицол, абажур."""
        plan = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]))[0]
        return jarvis_bundle.key(plan, jarvis_harmony.Store(DATA_DIR).get(plan), jarvis_lamps.Store(DATA_DIR).get(plan), last.get("command") or "")

    # ---------- Захиалагчид өгөх багц ----------
    def bundle_command(self, command, want):
        """3D, PDF, материалын тооцоо, DWG-г нэг хавтсанд бэлдэнэ (jarvis_bundle). Захиалагч руу юу ч явуулахгүй."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        if self._rendering:
            self.reply("Өмнөх рендер, багц дуусаагүй байна. Дуусмагц дахин бичээрэй.")
            return
        self._rendering = True
        try:
            self._bundle_run(command, want)
        except jarvis_ask.Stopped:
            self._render_stopped()
        except Exception as e:
            log(f"bundle: {e!r}")
            self.reply(f"Багц бэлдэж чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
        finally:
            self._rendering = False
            self.ui(lambda: self.set_hud("idle"))

    def _bundle_source(self):
        """(AutoCAD, нээлттэй зураг, DWG зам, план). Нээлттэй байгаа зураг нь түрүүлнэ; AutoCAD хаалттай, хадгалаагүй хоосон зурагтай бол сүүлд зурсан план."""
        A, app, doc, path = jarvis_acad, None, None, ""
        last = self._last_plan if self._last_plan and self._last_plan.get("plan") else None
        if self.last_app != "sketchup" and not (last or {}).get("room"):      # сая сонгосон нэг өрөөний хувилбар бол нээлттэй өөр зургийг авахгүй
            try:
                app, _ = A.connect(start=False)
                doc = A.active_document(app)
                path = str(A.get(doc, "FullName"))
            except A.AcadError as e:
                log(f"bundle, no open drawing: {str(e)[:120]}")
        if doc is not None and os.path.isabs(path):
            if last and os.path.normcase(str(last.get("dwg"))) == os.path.normcase(path):
                return app, doc, path, last
            if last and self._acad_dxf and os.path.normcase(os.path.dirname(path)) == os.path.normcase(str(self._acad_dxf)):      # DXF-ээр гарсан зураг
                return app, doc, path, last
            info = A.load_plan_info(doc)
            return app, doc, path, info if info and info.get("plan") else None
        last = last or self._render_plan()
        if not last:
            return app, None, None, None
        path = last.get("dwg") or jarvis_bundle.find_dwg(Path.home(), last["plan"])
        return app, None, path if path and os.path.isfile(path) else None, last

    def _bundle_run(self, command, want):
        B, parts, c = jarvis_bundle, set(want["parts"]), command.lower()
        want = dict(want, sheets=bool(parts & {"pdf", "dwg"}))
        app, doc, dwg, last = self._bundle_source()
        if not dwg and not last:
            self.reply("Багцлах зураг алга. Планаа зуруулаад, эсвэл өмнөх зургаа AutoCAD-д нээгээд \"zahialagchid ogoh bagts garga\" гэж бичээрэй.")
            return
        plan = (last or {}).get("plan")
        what = jarvis_web3d.title(jarvis_plan.normalize(plan)) if plan else Path(dwg).name
        self.reply(f"Захиалагчид өгөх багцыг бэлдэж байна: {what}" + (f" ({dwg})" if dwg else "") + ".", speak="Захиалагчид өгөх багцыг бэлдэж байна.")
        self.ui(lambda: self.set_hud("thinking"))
        out, done, missing = B.folder(Path.home(), plan, Path(dwg or "").stem), {}, []

        def step(k, f):
            """Нэг хэсэг нь гарахгүй ч бусад нь багцад орно. f() → нэмэлт тайлбар, None бол гараагүй (шалтгааныг нь өөрөө бичсэн)."""
            if k not in parts:
                return
            try:
                note = f()
                if note is not None:
                    done[k] = note
            except Exception as e:
                log(f"bundle {k}: {e!r}")
                missing.append(f"{B.WHAT[k].split(',')[0].capitalize()} гарсангүй: {str(e)[:200]}")
            if k not in done:
                (out / B.NAMES[k]).unlink(missing_ok=True)
        if parts & {"pdf", "dwg"}:
            if dwg:
                self._acad_job = {"stage": "захиалагчид өгөх PDF-ийг гаргаж байна", "start": time.time()}
                try:
                    self._bundle_cad(app, doc, dwg, last, out, step, missing)
                finally:
                    self._acad_job = None
            else:
                missing.append("PDF, DWG ороогүй: энэ планы AutoCAD зураг олдсонгүй. Зургаа AutoCAD-д нээгээд дахин бичээрэй.")
        step("xlsx", lambda: self._bundle_xlsx(plan, dwg, out, want, missing))
        step("3d", lambda: self._bundle_3d(last, c, out, missing))
        if not done:
            shutil.rmtree(out, ignore_errors=True)
        self.reply(B.report(out, done, missing), speak="Захиалагчид өгөх багц бэлэн боллоо." if done else "Багц гарсангүй.", raw=True)
        if done:
            self._remember("bundle", f"Захиалагчид өгөх багц ({out})")
            self.last_found = str(out)
            try:
                os.startfile(str(out))
            except Exception as e:
                log(f"open bundle: {e}")

    def _bundle_cad(self, app, doc, dwg, last, out, step, missing):
        """Зургийн бүх хуудсыг нэг PDF болгож, DWG-г хуулна. Хаалттай зургийг зөвхөн унших горимоор нээгээд хаана."""
        A, B, mine, dxf = jarvis_acad, jarvis_bundle, False, dwg.lower().endswith(".dxf")
        if doc is not None:
            try:
                saved = bool(A.get(doc, "Saved"))
            except A.AcadError:
                saved = True
            if not saved:
                if self.ask_yes_no("JARVIS - захиалагчид өгөх багц", f"{Path(dwg).name} зурагт хадгалаагүй өөрчлөлт байна. Хадгалаад багцад оруулах уу?\n\n"
                                   "\"No\" гэвэл DWG нь сүүлд хадгалсан хэвээрээ орно."):
                    A.call(doc, "Save")
                else:
                    missing.append("DWG нь сүүлд хадгалснаараа орсон, PDF-ээс зөрж магадгүй: хадгалаагүй өөрчлөлт байсан.")

        def copy():
            return "" if B.copy(dwg, (out / B.NAMES["dwg"]).with_suffix(".dxf" if dxf else ".dwg")) else None

        def plot():
            nonlocal app, doc, mine
            if doc is None:
                app = app or A.connect(start=True)[0]
                doc = A.find_document(app, dwg)
                mine = doc is None
                if mine:
                    doc = A.open_file(app, dwg, readonly=True)
            look = None
            try:
                look = A.get(doc, "ActiveLayout")
                have = A.layout_names(doc)
                names = [n for n in (last or {}).get("layouts") or [] if n in have] or None
                with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                    A._setvars(doc, {"BACKGROUNDPLOT": 0})
                    files, errs = A.export_pdfs(app, doc, tmp, names)
                    good = [f for f in files if os.path.isfile(f) and os.path.getsize(f) > 0]
                    lost = len(files) - len(good) + len(errs)
                    if not good:
                        raise A.AcadError(errs[0] if errs else "AutoCAD хуудсыг хэвлэсэнгүй")
                    n = B.merge_pdfs(good, out / B.NAMES["pdf"])
                if lost:
                    missing.append(f"PDF-д {lost} хуудас орсонгүй" + (f": {errs[0][:150]}" if errs else "."))
                return f"{n} хуудас"
            finally:
                try:
                    if mine:
                        A.call(doc, "Close", False)
                    elif look is not None:
                        A.put_ref(doc, "ActiveLayout", look)
                except A.AcadError as e:
                    log(f"bundle, drawing back: {e}")
        step("dwg", copy)
        if not dxf:
            step("pdf", plot)
        else:
            missing.append("PDF ороогүй: энэ зураг DXF-ээр гарсан тул хуудасгүй. AutoCAD холбогдсоны дараа дахин зуруулаарай.")

    def _bundle_xlsx(self, plan, dwg, out, want, missing):
        B = jarvis_bundle
        path = out / B.NAMES["xlsx"]
        if not plan:                      # каркас, хавтан, дээврийн зураг: түүврийг нь зурахдаа DWG-ийн хажууд гаргасан
            ready = sorted(Path(dwg).parent.glob("*tuuver*.xlsx"))
            if not ready:
                missing.append("Материалын тооцоо ороогүй: энэ зургийг JARVIS-ийн план гэж танисангүй.")
                return None
            return "" if B.copy(ready[0], path) else None
        products = jarvis_catalog.clean(plan.get("products"))
        if want["price"] and not products:
            missing.append("Үнэ ороогүй: дэлгүүрээс бараа сонгоогүй зураг байна.")
        elif want["price"]:
            have, errors = jarvis_cost.fill(self._catalog(), products)
            plan = dict(plan, products=have)
            if errors:
                missing.append("Зарим барааны үнэ дутуу байж магадгүй: " + errors[0][:150])
        B.write_xlsx(plan, path, want["price"])
        if want["sheets"] and any(r["price"] for r in products.values()):
            missing.append("Зургийн \"Материал, тавилгын түүвэр\" хуудсанд сонгосон барааны дэлгүүр, нэгж үнэ бичигдсэн байгаа. Захиалагчид үзүүлэх эсэхээ шалгаарай.")
        return "үнэтэй" if want["price"] and products else "үнэгүй, нэмэх бол \"unetei\" гэж хэлнэ" if products else ""

    def _bundle_3d(self, last, c, out, missing):
        """Сая гаргасан 3D энэ планых бол түүнийг, үгүй бол Blender-ээр шинээр гаргана."""
        B, W = jarvis_bundle, jarvis_web3d
        if not last:
            missing.append("3D ороогүй: энэ зургийг JARVIS-ийн план гэж танисангүй. \"ene autocad plang 3d bosgo\" гэж тусад нь гаргаж болно.")
            return None
        has = lambda kws: self._has(c, kws)
        want = {"pano": not W.NO_PANO.search(c), "only": False, "glass": has(W.GLASS) and not W.NO_GLASS.search(c), "quiet": True}
        note = lambda n: f"{n} өрөөний 360° зурагтай" if n else ""
        old = self._web3d_last
        if old and old["key"] == self._web3d_key(last) and os.path.isfile(old["file"]) and bool(old["panos"]) == want["pano"]:
            return note(old["panos"]) if B.copy(old["file"], out / B.NAMES["3d"]) else None
        blender = self._find_program("blender")
        if not blender:
            missing.append("3D ороогүй: Blender олдсонгүй. Тохиргоонд blender.exe-ийн замыг оруулна.")
            return None
        res = self._web3d_run(blender, last, c, has, want)
        if res["want"] > res["panos"]:
            missing.append(f"{res['want'] - res['panos']} өрөөний 360° зураг гарсангүй, шалтгаан нь data\\jarvis.log-д.")
        if not res["file"]:
            return None
        return note(res["panos"]) if B.copy(res["file"], out / B.NAMES["3d"]) else None

    def _dress_scene(self, sc, out_dir, walls):
        """Сценд 3D сангийн загвар, дэлгэцийн зургийг өгнө. Болохгүй бол рендер JARVIS-ийн өөрийн загвараар үргэлжилнэ."""
        sc["dress"] = not walls                          # ханын дэлгээст зурагт байхгүй ургамал, хөшиг тавихгүй
        try:
            lib = self._library()
            for slot, kind in (("tlamp", "table"), ("flamp", "floor")):      # "3d san"-гаас өөрөө сонгосон, эсвэл өөрийн файл нь түрүүлнэ
                if lib.mine(slot) or lib.data["pick"].get(slot):
                    (sc.get("shades") or {}).pop(kind, None)
            sc["models"] = lib.prepare(jarvis_models.slots_for(sc), sc["style"], lambda n: self.reply(
                f"Нээлттэй 3D сангаас {n} загвар татаж байна. Компьютер дээр тань хадгалагдах тул дараагийн удаа татахгүй."), sc.get("furn") or 0, jarvis_models.long_sofa(sc))
            text = lib.credits(sc["models"])
            if text.strip():
                (out_dir / "3d_zagvar_eh_survalj.txt").write_text(text, encoding="utf-8")
            sc["screens"] = jarvis_screens.make(sc, out_dir)
        except Exception as e:
            log(f"3d library: {e!r}")
        try:
            jarvis_wallpaper.dress(sc, DATA_DIR / "oboi")     # обой: дэлгээстэй ижил хээ; болохгүй бол будагтай хана
        except Exception as e:
            log(f"wallpaper: {e!r}")
        try:
            jarvis_carpet.dress(sc, DATA_DIR / "hivsentser")  # хивсэнцэрийн нэхээс; болохгүй бол зөвхөн өнгөөр
        except Exception as e:
            log(f"carpet: {e!r}")

    def library_command(self, c, what):
        """3D сан: харуулах, хайх ("3d sangaas tsag hai"), дугаараар сонгох ("3d san 3"), буцаах."""
        L = jarvis_models
        try:
            lib = self._library()
            if what == "reset":
                lib.reset()
                self.reply("За, 3D загварыг дахин хэв маягт нь тааруулж өөрөө сонгоно.")
            elif what == "folder":
                d = lib.root / "minii"
                for s, (name, *_) in L.SLOTS.items():
                    (d / s).mkdir(parents=True, exist_ok=True)
                (d / "TAILBAR.txt").write_text("Өөрийн 3D загвараа тохирох хавтсанд хийнэ (glb, gltf, obj, blend).\n" + "\n".join(f"{s}: {v[0]}" for s, v in L.SLOTS.items()), encoding="utf-8")
                os.startfile(str(d))
                self.reply("Өөрийн 3D загварын хавтсыг нээлээ. glb, obj эсвэл blend файлаа тохирох хавтсанд нь хийвэл дараагийн рендерт орно.")
            elif what == "list":
                self.reply(lib.report() + "\nХайх: \"3d sangaas tsag hai\". Өөрийн файл нэмэх: \"3d sangiin havtas neej\".", raw=True, speak="3D сангаа харууллаа.")
            elif isinstance(what, int):
                found = self._models_found
                if not found or not 0 < what <= len(found[1]):
                    self.reply("Эхлээд хайгаарай, жишээ нь \"3d sangaas tsag hai\".")
                    return
                m = found[1][what - 1]
                self.reply("Татаж байна...")
                lib.choose(found[0], m["key"])
                self.reply(f"{what}-р {L.SLOTS[found[0]][0]} компьютер дээрх санд орлоо. Дараагийн рендерт үүнийг тавина. Болиулах: \"3d san butsaa\".")
            else:
                self.reply(f"Нээлттэй 3D сангаас {L.SLOTS[what][0]} хайж байна...")
                found = lib.search(what)
                if not found:
                    self.reply("Тохирох загвар олдсонгүй.")
                    return
                lib.root.mkdir(parents=True, exist_ok=True)
                sheet = L.thumbs(found, lib.root / "hailt.png")
                self._models_found = (what, found)
                self.last_found = str(sheet)
                os.startfile(str(sheet))
                self.reply(f"{len(found)} {L.SLOTS[what][0]} олдлоо, зургийг нь нээлээ. Дугаараар нь сонгоорой: \"3d san 3\".")
        except Exception as e:
            log(f"3d library {what}: {e!r}")
            self.reply(f"3D сангийн ажил болсонгүй: {type(e).__name__}: {e}. Интернэт холболтоо шалгаарай.")
        finally:
            self.ui(lambda: self.set_hud("idle"))

    def arch_render(self, command, quality=None, model_dir=None):
        """Blender + Cycles архитектурын рендер: сүүлийн байшингийн план (эсвэл шинэ) → эхлээд түргэн зураг →
        зөвшөөрвөл эцсийн чанар. Өдөр / орой / өвөл, булангаас / урдаас."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        c = command.lower()
        has = lambda kws: self._has(c, kws)
        preset = "evening" if has(["орой", "oroi", "evening", "үдэш", "udesh", "шөнө", "shono", "night"]) else \
            "winter" if has(["өвөл", "өвлий", "uvul", "uvlii", "ovol", "ovlii", "winter", "цас", "tsas", "snow"]) else "day"
        view = "front" if has(["урдаас", "urdaas", "front", "нүүр тал", "nuur tal"]) else \
            "back" if not model_dir and has(["ардаас", "ardaas", "ар тал", "ar tal", "back"]) else "corner"
        if model_dir and view == "corner" and not has(["булан", "bulan", "corner"]):
            view = "sketchup"  # SketchUp-д харж буй өнцгөөрөө
        if not model_dir and quality is None and self._room_render(command, c, has, preset == "evening"):
            return
        quality = quality or ("final" if has(["эцсийн", "etssiin", "final", "өндөр чанар", "undur chanar", "ondor chanar",
                                             "бүрэн", "buren"]) else "preview")
        if self._rendering:
            self.reply("Өмнөх рендер дуусаагүй байна. Дуусмагц хэлнэ. Зогсоох бол \"zogsoo\".")
            return
        blender = self._find_program("blender")
        if not blender:
            self.reply("Blender олдсонгүй. Тохиргоонд blender.exe-ийн замыг оруулаарай эсвэл blender.org-оос суулгаарай.")
            return
        pdir = DATA_DIR / "sketchup_plans"
        plans = sorted(pdir.glob("house_*.json"), key=lambda p: p.stat().st_mtime) if pdir.exists() else []
        if model_dir:
            plans = []
        new_words = has(["шинэ", "shine", "new"]) or has(["давхар", "davhar", "дээвэр", "deever", "өрөө", "uruu", "м2"])
        if model_dir:
            plan_path = Path(model_dir) / "view.json"
            src = "SketchUp-ийн загвар"
        elif not new_words and (last := self._render_plan()):       # нээлттэй эсвэл сүүлд зурсан план
            plan = last["plan"]
            src = "сүүлийн план"
        else:
            self.reply("Байшингийн планыг гаргаж байна...")
            plan = self._ai_plan(command) if self._ai_attempts(False) else None
            if plan is None:
                p = jarvis_sketchup.parse_house(command)
                plan = jarvis_plan.default_plan(p["floors"], p["w"], p["d"], p["roof"])
            pdir.mkdir(exist_ok=True)
            plan_path = pdir / f"house_{datetime.now():%Y%m%d_%H%M%S}.json"
            plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
            src = "шинэ план"
        if not model_dir:           # фасадын зурагтай ижил өнгө, материал, онцлох бүс
            plan = jarvis_plan.normalize(plan)
            try:
                plan["ext"] = jarvis_facade.scene3d(plan)
            except Exception as e:
                log(f"facade render: {e!r}")
            pdir.mkdir(exist_ok=True)
            plan_path = pdir / "render_ext.json"
            plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        out_dir = Path.home() / "Pictures" / "JARVIS" / "render"
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / f"render_{preset}_{quality}_{datetime.now():%Y%m%d_%H%M%S}.png"
        names = {"day": "өдрийн", "evening": "оройн", "winter": "өвлийн"}
        self.reply(f"{names[preset].capitalize()} {'эцсийн' if quality == 'final' else 'түргэн'} рендер эхэллээ "
                   f"({src}). {'Хэдэн минут' if quality == 'preview' else '10-30 минут'} болно, JARVIS-ийг ашиглаж болно.")
        script = BASE_DIR / "blender" / "jarvis_archviz.py"
        cmd = [blender, "-b", "--factory-startup", "-P", str(script), "--", str(plan_path), str(out), preset, quality, view]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        t0 = time.time()
        self._rendering = True
        job = self._render_job
        job.todo = 1
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=flags,
                                    text=True, encoding="utf-8", errors="replace")
            job.watch(proc)
            last, tail, device = 0, [], "?"
            for line in proc.stdout:
                tail = (tail + [line.rstrip()])[-30:]
                if "JARVIS_ARCHVIZ device=" in line:
                    device = line.split("device=")[1].split()[0]
                m = re.search(r"Sample (\d+)/(\d+)", line)
                if m and time.time() - last > 20:
                    last = time.time()
                    job.note = f"нэг зургийн {int(m.group(1)) * 100 // max(1, int(m.group(2)))}% нь болсон"
                    self.ui(lambda m=m: self.set_status(f"Рендер: {m.group(1)}/{m.group(2)}")
                            if hasattr(self, "set_status") else None)
                if time.time() - t0 > (900 if quality == "preview" else 5400):
                    proc.kill()
                    self.reply("Рендер хэт удаан байсан тул зогсоолоо.")
                    return
            proc.wait()
            job.check()
            job.done = int(proc.returncode == 0 and out.exists())
        except jarvis_ask.Stopped:
            self._render_stopped()
            return
        except Exception as e:
            log(f"render error: {e!r}")
            self.reply(f"Blender-ийг ажиллуулж чадсангүй: {e}")
            return
        finally:
            self._rendering = False
        if proc.returncode != 0 or not out.exists():
            log("render failed:\n" + "\n".join(tail))
            self.reply("Рендер амжилтгүй боллоо. Дэлгэрэнгүйг data\\jarvis.log-оос харна уу.")
            return
        mins = (time.time() - t0) / 60
        try:
            os.startfile(str(out))
        except Exception:
            pass
        self.last_found = str(out)
        self.reply(f"Рендер бэлэн ({mins:.1f} минут, {'видео карт' if device == 'GPU' else 'процессор'}): {out}")
        if quality == "preview" and self.ask_yes_no("JARVIS - рендер", "Түргэн рендер бэлэн боллоо. Эцсийн өндөр чанартай "
                                                    "(1920×1080) рендер хийх үү? 10-30 минут болно."):
            self.arch_render(command + " final", quality="final", model_dir=model_dir)

    def image_enhance(self, command):
        """Photoshop-д нээлттэй эсвэл нэрлэсэн зургийг сайжруулж ШИНЭ файл болгоно (эхэд нь хүрэхгүй)."""
        c = command.lower()
        logo = self._has(c, ["лого", "logo"])
        path, ps = None, None
        m = re.search(r"(?i)([\w\-. ()]+\.(?:png|jpe?g|bmp|tiff?|webp|gif))\b", command)
        if m:
            _, files = self._scan(m.group(1), limit=20, time_limit=30)
            files = [f for f in files if f.lower().endswith(jarvis_image.IMG_EXT)]
            if files:
                files.sort(key=lambda x: self._match_score(m.group(1), x), reverse=True)
                path = files[0]
        if path is None and os.name == "nt":
            try:
                path, ps = self._get_office().call(jarvis_image.active_photoshop_file)
            except Exception as e:
                log(f"photoshop COM: {e}")
                if self._has(c, jarvis_image.WORDS_PS):
                    self.reply("Photoshop-той холбогдож чадсангүй. Зургийн файлын нэрийг хэлээрэй, жишээ нь "
                               "\"logo.png-г сайжруул\".")
                    return
            if path is None and ps is not None:
                self.reply("Photoshop дээрх зураг хадгалагдаагүй байна. Эхлээд Ctrl+S-ээр хадгалаад дахин хэлээрэй.")
                return
        if path is None:
            self.reply("Ямар зургийг сайжруулах вэ? Photoshop дээр зургаа нээгээд хадгалсан байх эсвэл файлын нэрийг "
                       "хэлээрэй, жишээ нь \"logo.png-г сайжруул\".")
            return
        if path.lower().endswith(".psd"):
            self.reply("PSD давхаргатай файлыг би шууд засахгүй. Photoshop-оос PNG болгож хадгалаад (File → Export) "
                       "дахин хэлээрэй.")
            return
        self.reply(f"\"{os.path.basename(path)}\" зургийг сайжруулж байна...")
        try:
            out, steps = jarvis_image.enhance(path, logo=logo)
        except Exception as e:
            log(f"image enhance: {e!r}")
            self.reply(f"Зургийг сайжруулж чадсангүй: {e}")
            return
        opened = ""
        if ps is not None:
            try:
                self._get_office().call(lambda: ps.Open(out))
                opened = " Photoshop-д нээлээ."
            except Exception as e:
                log(f"photoshop open: {e}")
        if not opened:
            try:
                os.startfile(out)
            except Exception:
                pass
        self.last_found = out
        self.reply(f"Боллоо: {', '.join(steps)}. Эх зураг хэвээрээ, шинэ хуулбар: {out}.{opened} "
                   "Лого бол цэвэр вектор болгох, дизайныг өөрчлөх зэргийг би хийж чадахгүй.")

    def paint_draw(self, command):
        """'paint deer ... zur': AI хэлбэр/өнгө өгнө → шалгаад PNG → шинэ файлаар Paint-д нээнэ."""
        topic = re.sub(r"(?i)\b(paint|пэйнт|пейнт|mspaint)\b(\s*(deer|дээр|-д|d))?", " ", command)
        topic = re.sub(r"(?i)\b(зур|zur|draw|зураад|zuraad|зурж|zurj|зураач|zuraach|зураарай|zuraarai)\b", " ", topic)
        topic = " ".join(topic.split()) or "хүүхдэд зориулсан хөгжилтэй зураг"
        self.reply(f"\"{topic}\" зургийг зурж байна...")
        self.ui(lambda: self.set_hud("thinking"))
        pic = None
        for attempt in range(2):
            ans = self.ask_ai(f"Draw: {topic}" + ("" if attempt == 0 else "\nReturn valid JSON only."),
                              system=jarvis_paint.PROMPT)
            if ans.startswith("AI ") or ans.startswith("Энэ "):
                self.ui(lambda: self.set_hud("idle"))
                self.reply(ans)
                return
            try:
                pic = jarvis_paint.parse(ans)
                break
            except Exception as e:
                log(f"paint parse error: {e}")
        self.ui(lambda: self.set_hud("idle"))
        if pic is None:
            self.reply("Зургийн өгөгдлийг уншиж чадсангүй. Дахин оролдоод үзээрэй.")
            return
        try:
            path = jarvis_paint.render(pic, jarvis_paint.new_path(pic["title"]))
            jarvis_paint.open_in_paint(path)
            self.last_found = str(path)
            self.reply(f"Зурлаа! \"{pic['title']}\" зургийг шинэ файлаар хадгалаад Paint-д нээлээ: {path}")
        except Exception as e:
            log(f"paint render error: {e!r}")
            self.reply(f"Зураг зурахад алдаа гарлаа: {e}")

    def screen_command(self, act):
        """Дэлгэц удирдах: нэг үйлдэл эсвэл олон алхамтай даалгавар."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        if self.screen is None:
            self.screen = jarvis_screen.Screen(self)
            time.sleep(0.6)
        try:
            if act["action"] == "task":
                self.screen_task(act["task"])
                return
            if jarvis_phone.current() is not None and not self.ask_yes_no("JARVIS - дэлгэц", f"Компьютерийн нээлттэй цонхон дээр үүнийг хийх үү?\n{jarvis_screen.describe_step(act)}"):
                self.reply("За, хийсэнгүй.")
                return
            ok, text = self.screen.do(act)
            log(f"screen {act} -> {ok}: {text}")
            self.reply(text)
        except Exception as e:
            log(f"screen error: {e!r}")
            self.reply(f"Дэлгэцийн үйлдэл амжилтгүй: {e}")

    def screen_task(self, task):
        title, names = self.screen.window_summary()
        if not title:
            self.reply("Ямар цонх дээр ажиллахаа олсонгүй. Эхлээд тэр програмаа нээгээрэй.")
            return
        if names is None:
            self.reply(f"\"{title}\" нь нууц үг, банк эсвэл төлбөрийн цонх шиг байна. Ийм цонхонд би хүрэхгүй.")
            return
        if not self.ask_yes_no("JARVIS - дэлгэц", f"\"{title}\" цонхны товчнуудын НЭРСИЙГ (зураг биш) AI руу илгээж "
                               "алхмуудыг төлөвлүүлэх үү?"):
            self.reply("За, илгээсэнгүй.")
            return
        self.reply("Алхмуудыг төлөвлөж байна...")
        prompt = (f"User goal: {task}\nWindow title (data): {title}\nVisible controls (data):\n" +
                  "\n".join(names[:150]))
        try:
            steps = jarvis_screen.parse_plan(self.ask_ai(prompt, system=jarvis_screen.PLAN_PROMPT))
        except Exception as e:
            self.reply(f"Төлөвлөж чадсангүй: {e}")
            return
        if not steps:
            self.reply("Энэ даалгаврыг аюулгүйгээр хийх алхам олдсонгүй.")
            return
        plan = "\n".join(f"{i}. {jarvis_screen.describe_step(st)}" for i, st in enumerate(steps, 1))
        if not self.ask_yes_no("JARVIS - дэлгэцийн алхмууд", f"\"{title}\" дээр дараах алхмуудыг хийх үү?\n\n{plan}\n\n"
                               "Esc дарах эсвэл хулганаа хөдөлгөвөл шууд зогсоно."):
            self.reply("За, хийсэнгүй.")
            return
        for i, st in enumerate(steps, 1):
            if st["action"] == "wait":
                time.sleep(st["seconds"])
                continue
            ok, text = self.screen.do(st)
            log(f"screen task step {i} {st} -> {ok}: {text}")
            if not ok:
                self.reply(f"{i}-р алхам дээр зогслоо: {text}")
                return
            time.sleep(0.5)
        self.reply(f"Боллоо. {len(steps)} алхам хийлээ.")

    def gold_price(self):
        """Суурь чадвар: алтны ханш. Татаж чадаагүй бол тоо хэлэхгүй."""
        self.reply("Алтны ханшийг шалгаж байна...")
        q = jarvis_gold.fetch(log)
        log(f"gold: {q}")
        self.reply(jarvis_gold.describe(q))

    def run_skill(self, meta, command):
        if jarvis_gold.is_gold_skill(meta):  # сурсан алтны чадварыг суурь чадвар орлоно (сурсныг устгахгүй)
            log(f"gold: built-in used instead of learned skill {meta.get('name')}")
            threading.Thread(target=self.gold_price, daemon=True).start()
            return
        slug = meta["slug"]
        if not self.skills.is_approved(slug):
            code = self.skills.code(slug)
            if not self.review_code("JARVIS - Чадварын код өөрчлөгдсөн",
                                    f"\"{meta.get('title')}\" чадварын код зөвшөөрснөөс хойш өөрчлөгдсөн байна. "
                                    "Ажиллуулахаас өмнө шалгана уу.", code):
                self.reply("Ажиллуулсангүй.")
                return
            self.skills.save(meta, code, approved=True)
        self.ui(lambda: self.set_hud("thinking"))
        self.brain_flash("skill:" + slug)
        err = self.skills.run(slug, SkillAPI(self, slug), command)
        self.ui(lambda: self.set_hud("idle"))
        if err:
            log(f"Skill {slug} error:\n{err}")
            self.note_gap("skill_error", f"{slug}: {err.strip().splitlines()[-1][:300]}", command)
            short = err.strip().splitlines()[-1][:200]
            self.reply(f"\"{meta.get('title')}\" чадвар алдаа өглөө: {short}")
            if self.ask_yes_no("JARVIS - Чадвар алдаа өглөө",
                               f"Алдаа:\n{short}\n\nJARVIS өөрөө засаж сайжруулах уу? (Шинэ кодыг харуулж асууна.)"):
                old = self.skills.get(slug)
                fixed = self._generate_skill(command, "Алдааг засахын тулд кодыг дараах байдлаар өөрчиллөө.", old,
                                             self.skills.code(slug), "It crashed with this error:\n" + err[-2500:])
                if fixed:
                    self.reply("Засчихлаа. Дахин туршиж байна.")
                    err2 = self.skills.run(slug, SkillAPI(self, slug), command)
                    if err2:
                        self.reply("Дахиад алдаа гарлаа: " + err2.strip().splitlines()[-1][:200])

    def improve_skill(self, command):
        sk = self.skills.find_by_name(command)
        if not sk:
            self.reply("Аль чадварыг сайжруулах вэ? Нэрийг нь хэлээрэй. \"skilluudaa haruul\" гэвэл жагсаалт гарна.")
            return
        self.reply(f"\"{sk.get('title')}\" чадварыг сайжруулж байна...")
        meta = self._generate_skill(command, "Таны хүссэнээр чадварыг дараах байдлаар өөрчиллөө.", sk,
                                    self.skills.code(sk["slug"]), "The user wants this change/improvement: " + command)
        if meta:
            self.reply(f"\"{meta.get('title')}\" чадварыг сайжрууллаа (хувилбар {meta.get('version')}).")

    def delete_skill(self, command):
        sk = self.skills.find_by_name(command)
        if not sk:
            self.reply("Аль чадварыг устгах вэ? Нэрийг нь хэлээрэй.")
            return
        if self.ask_yes_no("JARVIS - Чадвар устгах", f"\"{sk.get('title')}\" чадварыг бүр мөсөн устгах уу?"):
            self.skills.delete(sk["slug"])
            self.ui(lambda s=sk["slug"]: [v.remove_skill(s) for v in self._brain_views()])
            self.reply(f"\"{sk.get('title')}\" чадварыг устгалаа.")
        else:
            self.reply("Устгасангүй.")

    def list_skills(self):
        items = self.skills.all()
        self._append("🏠 Хибрид байшин (JARVIS-ийн бэлэн чадвар): хоёр хийцийг хослуулсан 4 төрлийн байшингийн зураг, зангилаа, шинэ материал, барих аргачлал\n"
                     "     дуудах: hibrid baishin haruul, 12x10 2 davhar hibrid baishin zur, shine tehnologi haruul\n"
                     "🏗 Метал каркас байшин (JARVIS-ийн бэлэн чадвар): дурын хэмжээ, 7 загварын төмөр каркасын 3D, план, огтлол, зангилаа, төмрийн жагсаалт, рендер\n"
                     "     дуудах: metal karkasiin zagvar haruul, 14x10 3 davhar metal karkas baishin zur, karkasiin render hii\n"
                     "🔩 Хөнгөн ган каркас, LGS байшин (JARVIS-ийн бэлэн чадвар): ойрхон босоо, фермэн дээвэр, 7 хэлбэр, ханын давхарга, түүвэр, рендер\n"
                     "     дуудах: lgs zagvar haruul, 14x11 hungun gan karkas baishin zur, 12x8 dorvoljin lgs baishin zur")
        if not items:
            self.reply("Одоогоор сурсан чадвар алга. Жишээ нь \"tsag agaar haruuldag skill sur\" гэж заагаад өгөөрэй. "
                       "Код бичих бол \"kod gorim\" гэж хэлээрэй.")
            return
        lines = [f"🧠 {s.get('title')} (v{s.get('version', 1)}, {s.get('uses', 0)} удаа): {s.get('description', '')}\n"
                 f"     дуудах: {', '.join(s.get('triggers', [])[:5])}" for s in items]
        self._append("\n".join(lines))
        self.reply(f"{len(items)} чадвар сурсан байна: " + ", ".join(s.get("title", s["slug"]) for s in items) + ".")

    # ---------- Мэргэжлийн код горим ----------
    CODE_START = ["kod gorim", "код горим", "code mode", "programmist gorim", "программист горим", "programmer mode",
                  "kod bichih gorim", "код бичих горим", "proyekt deer ajil", "төсөл дээр ажил", "tusul deer ajil",
                  "project deer ajil", "kod bichij ug", "код бичиж өг", "kod bich", "код бич", "write code", "programm bich",
                  "програм бич", "kodiig zas", "кодыг зас", "kodoo zas", "fix my code"]
    CODE_STOP = ["kod gorim duusga", "код горим дуусга", "kod gorimoos gar", "код горимоос гар", "exit code mode",
                 "kod gorim boli", "код горим боль", "энгийн горим", "engiin gorim", "kod duusga", "код дуусга"]

    def _code_folder_name(self, command):
        name = self._extract_name(command) if self._has(command.lower(), self.NAME_MARKERS) else ""
        return name or None

    def code_mode_dialog(self):
        folder = filedialog.askdirectory(title="Код горим: төслийн хавтсаа сонгоно уу")
        if folder:
            threading.Thread(target=self._enter_code_mode, args=(folder, "Энэ төслийг товч тайлбарла: юу хийдэг, "
                             "гол файлууд, хоорондоо хэрхэн уялддаг вэ."), daemon=True).start()

    TEST_WORDS = ["тест", "test", "турш", "tursh", "ажиллуулаад үз", "ajilluulaad uz", "ajilluulaad uzeh", "run it",
                  "run test", "шалгаад үз", "shalgaad uz", "aldaa bga eseh", "алдаа байгаа эсэх"]

    def start_code_mode(self, command, folder_name=None, then_test=False):
        folder = None
        if folder_name:
            self.reply(f"\"{folder_name}\" төслийн хавтсыг хайж байна...")
            folders, _ = self._scan(folder_name, limit=40)
            if folders:
                folders.sort(key=lambda x: self._match_score(folder_name, x), reverse=True)
                folder = folders[0]
            else:
                self.reply(f"\"{folder_name}\" нэртэй хавтас олдсонгүй. Хавтсаа сонгоорой.")
        elif self.last_found and os.path.isdir(self.last_found):
            folder = self.last_found
        elif self.project:
            folder = self.project
        if not folder:
            done, box = threading.Event(), {}

            def ask():
                box["f"] = filedialog.askdirectory(title="Код горим: төслийн хавтсаа сонгоно уу")
                done.set()
            self.ui(ask)
            done.wait()
            folder = box.get("f")
            if not folder:
                self.mode = "code"
                self.project, self.project_files, self.project_map = None, [], ""
                self.history = []
                self.reply("Код горим асаалаа (төсөлгүй). Ямар код бичих вэ? Төсөл дээр ажиллах бол хавтсаа сонгоорой.")
                return
        self._enter_code_mode(folder, command, then_test)

    def _enter_code_mode(self, folder, command, then_test=False):
        self.ui(lambda: self.set_hud("thinking"))
        try:
            self.project_map, self.project_files = jarvis_code.project_map(folder)
        except Exception as e:
            log(f"project_map error: {e}")
            self.ui(lambda: self.set_hud("idle"))
            self.reply(f"Төслийг уншиж чадсангүй: {e}")
            return
        self.project = str(folder)
        self.mode = "code"
        self.history = []
        self.file_context = None
        self.ui(self._refresh_kids_button)
        self._append(f"💻 Код горим: {folder} ({len(self.project_files)} код файл). Гарах бол \"kod gorim duusga\".")
        provider = "Gemini" if CONFIG.get("ai_provider", "gemini") == "gemini" and CONFIG.get("gemini_api_key") else "NVIDIA"
        if CONFIG.get("confirm_file_send", True) and not self.ask_yes_no(
                "JARVIS - Код горим", f"{folder}\n\nЭнэ төслийн кодыг AI ({provider}) руу илгээж ажиллах уу?\n"
                "(.env, config.json, түлхүүрийн файлуудыг илгээхгүй.)"):
            self.mode = "chat"
            self.ui(lambda: self.set_hud("idle"))
            self.reply("За, код горим цуцлагдлаа.")
            return
        if then_test:
            self.test_project(command)
        else:
            self.code_chat(command)

    def code_chat(self, command):
        self.ui(lambda: self.set_hud("thinking"))
        system = jarvis_code.CODE_PROMPT
        if self.project:
            hist = " ".join(h["content"][:400] for h in self.history[-6:])
            files = jarvis_code.pick_files(self.project, self.project_files, command, hist)
            system += f"\n\nPROJECT MAP (files, definitions, dependencies):\n{self.project_map}\n\nRELEVANT FILES:\n{files}"
        answer = self.ask_ai(command, system=system, chat=True)
        self.ui(lambda: self.set_hud("idle"))
        changes = jarvis_code.proposed_changes(answer, self.project) if self.project else []
        shown = jarvis_code.FILE_BLOCK.sub(lambda m: f"[📄 {m.group(1).strip()} — өөрчлөлтийг доор харуулна]", answer) \
            if changes else answer
        self.reply(shown, speak=self._short_speech(jarvis_code.FILE_BLOCK.sub(" ", answer)))
        if not changes:
            return
        diff = "\n\n".join(jarvis_code.make_diff(rel, old, new) for _, rel, new, old in changes)
        names = ", ".join(rel for _, rel, _, _ in changes)
        if self.review_code("JARVIS - Кодын өөрчлөлт",
                            f"AI дараах файлуудыг өөрчлөхийг санал болгож байна: {names}\n"
                            "Ногоон = нэмэгдэх, улаан = хасагдах мөр. Зөвшөөрвөл хуучныг нь backup хийгээд бичнэ.", diff):
            bdir = jarvis_code.apply_changes(changes, DATA_DIR / "code_backups")
            self.project_map, self.project_files = jarvis_code.project_map(self.project)
            msg = f"{len(changes)} файлд бичлээ: {names}. Хуучин хувилбар нь {bdir} хавтсанд хадгалагдсан."
            self.history += [{"role": "user", "content": "(JARVIS)"}, {"role": "assistant", "content": msg}]
            self.reply(msg)
        else:
            self.reply("За, файлуудад бичсэнгүй. Өөр яаж өөрчлөх вэ?")

    PY_RUN_RE = re.compile(r"(?i)(?P<n>(?:[a-z]:\\[^\"<>|*?]+?|[\w\-. ()]+?)\.py)\b(?:\s*-?(?:файл\w*|fail\w*|file\w*|скрипт\w*|"
                           r"script\w*|ийг|ыг|г|iig|ig|g))*(?:\s+\S+){0,3}?\s+(?:ажиллуул|ajilluul|ajiluul|run|асаа|asaa|"
                           r"турш|tursh)\w*")
    PY_FIX = ["зас", "zas", "fix", "засаад", "zasaad", "алдаа", "aldaa"]

    def python_run(self, name, want_fix=False, rounds=3):
        """Python скрипт ажиллуулна; алдаатай бол тайлбарлаж, засварыг (diff) харуулж зөвшөөрвөл засаад дахин ажиллуулна."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        name = re.sub(r"(?i)^(?:python|питон|пайтон|пайтоны)\s+(?:(?:deer|дээр|-?д)\s+)?", "", name).strip()
        path = name if os.path.isfile(name) else None
        if not path:
            self.reply(f"\"{name}\" файлыг хайж байна...")
            _, files = self._scan(name, limit=40, time_limit=40)
            files = [f for f in files if f.lower().endswith(".py")]
            if not files:
                self.reply(f"\"{name}\" нэртэй Python файл олдсонгүй.")
                return
            files.sort(key=lambda x: self._match_score(name, x), reverse=True)
            path = files[0]
        folder, fname = os.path.dirname(path), os.path.basename(path)
        py = jarvis_code._python_for(folder)
        try:
            head = "".join(open(path, encoding="utf-8", errors="replace").readlines()[:25])
        except OSError as e:
            self.reply(f"Файлыг уншиж чадсангүй: {e}")
            return
        if not self.review_code("JARVIS - Python ажиллуулах", f"{path}\n\nЭнэ скриптийг таны компьютер дээр ажиллуулах уу? "
                                f"({py}, 30 секунд хүртэл; эхний мөрүүд доор)", head):
            self.reply("За, ажиллуулсангүй.")
            return
        for round_no in range(rounds + 1):
            self.reply(f"{fname} ажиллаж байна...")
            self.ui(lambda: self.set_hud("thinking"))
            status, code, out = jarvis_code.run_plan(folder, [py, fname], 30, True)
            self.ui(lambda: self.set_hud("idle"))
            tail = out.strip()[-1500:] or "(гаралт хоосон)"
            self._append(f"▶ {fname} гаралт:\n{tail}")
            if status == "ok":
                self.reply(f"✅ {fname} алдаагүй ажиллаж дууслаа." + (" Засвар амжилттай боллоо." if round_no else ""))
                return
            if status == "running":
                if self.ask_yes_no("JARVIS - Python", f"{fname} 30 секундээс удаан ажиллаж байна (цонхтой эсвэл сервер "
                                   "програм байж магадгүй), тиймээс зогсоолоо.\n\nШинэ цонхонд ердийнхөөрөө асаах уу?"):
                    flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
                    subprocess.Popen([py, fname], cwd=folder, creationflags=flags)
                    self.reply(f"{fname}-г шинэ цонхонд асаалаа.")
                else:
                    self.reply(f"{fname} алдаагүй асаж ажиллаж байсан. Зогсоосон.")
                return
            if round_no >= rounds:
                self.reply(f"❌ {rounds} удаа засаад ч алдаа арилсангүй. Гаралтыг дээр харуулсан.")
                return
            if jarvis_code.SECRET.search(fname):
                self.reply(f"❌ {fname} алдаатай. Энэ файл нууц мэдээлэлтэй байж болзошгүй тул AI руу илгээхгүй.")
                return
            if not (want_fix or round_no) and not self.ask_yes_no(
                    "JARVIS - Python алдаа", f"{fname} алдаатай дууслаа (код {code}).\n\n{tail[-600:]}\n\n"
                    "Алдааг тайлбарлаж засуулахын тулд энэ файлын кодыг AI руу илгээх үү?"):
                self.reply(f"❌ {fname} алдаатай. Гаралтыг дээр харууллаа.")
                return
            self.reply("Алдааг судалж, засвар бэлдэж байна...")
            self.ui(lambda: self.set_hud("thinking"))
            src = open(path, encoding="utf-8", errors="replace").read()
            prompt = (f"The user's Python script failed on their PC. File: {fname}\nExit code: {code}\nOutput:\n"
                      f"{out[-5000:]}\n\nFull file:\n```python\n{src[:60000]}\n```\n"
                      "Explain briefly in Cyrillic Mongolian what is wrong and why, then give the COMPLETE corrected "
                      f"file as a ```file:{fname}``` block. If the error is not in this file (missing package, missing "
                      "input file, wrong Python), explain how to fix it and give no file block. Do not add destructive "
                      "code (no deleting files, no network uploads).")
            answer = self.ask_ai(prompt, system=jarvis_code.CODE_PROMPT)
            self.ui(lambda: self.set_hud("idle"))
            changes = [ch for ch in jarvis_code.proposed_changes(answer, folder) if ch[1] == fname]
            explain = jarvis_code.FILE_BLOCK.sub("", answer).strip()
            self.reply(explain[:1500] or "Тайлбар ирсэнгүй.")
            if not changes:
                return
            diff = "\n\n".join(jarvis_code.make_diff(rel, old, new) for _, rel, new, old in changes)
            if not self.review_code("JARVIS - Python засвар", f"{fname}-д дараах засварыг хийгээд дахин ажиллуулах уу? "
                                    "Хуучин хувилбарыг backup хийнэ.", diff):
                self.reply("За, засаагүй.")
                return
            bdir = jarvis_code.apply_changes(changes, DATA_DIR / "code_backups")
            self.reply(f"Засварыг бичлээ (хуучин нь {bdir}). Дахин ажиллуулж шалгаж байна...")

    def test_project(self, command):
        """Төслийг ажиллуулж, тест хийгээд, алдааг монголоор тайлбарлана. Тайланг clipboard-д хуулна."""
        if not self.project:
            self.reply("Эхлээд төслийн хавтсаа сонгоорой: \"jarvis gsn project deer kod gorim\" эсвэл 💻 товч.")
            return
        plans = jarvis_code.detect_tests(self.project)
        if not plans:
            self.reply("Энэ төсөлд ажиллуулах Python эсвэл Node.js файл, тест олдсонгүй.")
            return
        listing = "\n".join(f"• {name}:  {' '.join(cmd)}" for name, cmd, _, _ in plans)
        if not self.ask_yes_no("JARVIS - Төсөл турших",
                               f"{self.project}\n\nДараах шалгалтуудыг таны компьютер дээр ажиллуулах уу?\n\n{listing}"):
            self.reply("За, ажиллуулсангүй.")
            return
        self.reply(f"{len(plans)} шалгалт ажиллуулж байна...")
        self.ui(lambda: self.set_hud("thinking"))
        results = []
        for name, cmd, timeout, long_ok in plans:
            self._append(f"▶ {name} ...")
            status, code, out = jarvis_code.run_plan(self.project, cmd, timeout, long_ok)
            mark = {"ok": "✅ амжилттай", "running": "✅ асаж ажиллаж байна (зогсоолоо)", "fail": "❌ алдаатай"}[status]
            self._append(f"   {mark}" + (f" (код {code})" if code not in (None, 0) else ""))
            results.append((name, cmd, status, code, out))
        failed = [r for r in results if r[2] == "fail"]
        report = [f"# JARVIS тестийн тайлан", f"Төсөл: {self.project}", f"Огноо: {datetime.now():%Y-%m-%d %H:%M}", ""]
        for name, cmd, status, code, out in results:
            report += [f"## {name}: {status.upper()}" + (f" (exit {code})" if code is not None else ""),
                       f"Команд: {' '.join(cmd)}", "```", out.strip()[-6000:] or "(гаралт хоосон)", "```", ""]
        if failed:
            # Алдаанд гарсан файлуудыг AI-д үзүүлж, монголоор тайлбарлуулна
            fail_text = "\n\n".join(f"[{n}] {' '.join(c)}\n{o[-5000:]}" for n, c, _, _, o in failed)
            names = set()
            for *_, o in failed:
                names |= jarvis_code.traceback_files(o, self.project)
            files = jarvis_code.pick_files(self.project, self.project_files, " ".join(names) + " " + fail_text[:2000],
                                           budget=30000)
            system = (jarvis_code.CODE_PROMPT + f"\n\nPROJECT MAP:\n{self.project_map}\n\nRELEVANT FILES:\n{files}")
            prompt = ("JARVIS ran the project's checks on the user's PC and some failed. Output below.\n"
                      "Explain in simple Cyrillic Mongolian: (1) what failed, file and line, (2) the most likely cause, "
                      "(3) how to fix it (show the corrected code for the broken part). Be concise.\n\n" + fail_text)
            explanation = self.ask_ai(prompt, system=system, chat=True)
            report += ["## JARVIS-ийн тайлбар", explanation]
        else:
            explanation = None
        text = "\n".join(report)
        rdir = DATA_DIR / "code_reports"
        rdir.mkdir(exist_ok=True)
        rpath = rdir / f"report_{datetime.now():%Y%m%d_%H%M%S}.md"
        rpath.write_text(text, encoding="utf-8")
        self.last_report = text

        def copy():
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(text)
            except Exception as e:
                log(f"clipboard error: {e}")
        self.ui(copy)
        self.ui(lambda: self.set_hud("idle"))
        self._remember(command, f"Тест: {len(results) - len(failed)} амжилттай, {len(failed)} алдаатай.")
        if failed:
            self.reply(explanation + f"\n\n📋 Бүтэн тайланг clipboard-д хууллаа ({rpath.name}). Claude-д шууд paste хийж "
                       "явуулж болно.", speak=f"{len(failed)} шалгалт алдаатай байна. " + self._short_speech(explanation, 300))
        else:
            self.reply(f"Бүх {len(results)} шалгалт амжилттай боллоо. Алдаа олдсонгүй. 📋 Тайланг clipboard-д хууллаа.")

    # ---------- Өөрийгөө хөгжүүлэх тэмдэглэл ----------
    CANT_WORDS = ["чадахгүй", "боломжгүй", "хийж чадсангүй", "мэдэхгүй байна", "i can't", "i cannot", "not able to",
                  "unable to"]
    GROWTH_REPORT = ["хөгжлийн тайлан", "hugjliin tailan", "hugjiliin tailan", "huguljliin tailan", "growth report",
                     "алдаануудаа харуул", "aldaanuudaa haruul", "дутуу зүйл", "dutuu zuil", "сайжруулах зүйл",
                     "saijruulah zuil", "yu dutuu bn", "юу дутуу"]
    GROWTH_KINDS = {"ai_error": "AI холболтын алдаа", "skill_error": "Чадвар алдаа өгсөн", "learn_failed": "Сурч чадаагүй",
                    "cant_do": "Хийж чадаагүй хүсэлт", "user_note": "Хэрэглэгчийн санал", "crash": "JARVIS алдаа"}

    def note_gap(self, kind, detail, request=""):
        """Алдаа, дутуу чадвар, саналыг data/growth_log.jsonl-д бичнэ (дараагийн хувилбарт ашиглана)."""
        try:
            entry = {"time": datetime.now().strftime("%Y-%m-%d %H:%M"), "kind": kind, "request": str(request)[:300],
                     "detail": str(detail)[:1000], "version": APP_VERSION}
            with open(DATA_DIR / "growth_log.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except Exception as e:
            log(f"note_gap error: {e}")

    def growth_report(self):
        path = DATA_DIR / "growth_log.jsonl"
        entries = []
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines()[-200:]:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        skills = self.skills.all()
        lines = [f"# JARVIS хөгжлийн тайлан (v{APP_VERSION}, {datetime.now():%Y-%m-%d})", ""]
        lines.append(f"Сурсан чадварууд ({len(skills)}): " +
                     (", ".join(f"{k.get('title')} v{k.get('version', 1)}" for k in skills) or "алга"))
        counts = {}
        for e in entries:
            counts[e["kind"]] = counts.get(e["kind"], 0) + 1
        for kind, title in self.GROWTH_KINDS.items():
            items = [e for e in entries if e["kind"] == kind][-15:]
            if not items:
                continue
            lines += ["", f"## {title} ({counts.get(kind, 0)})"]
            for e in items:
                req = f" — хүсэлт: \"{e['request']}\"" if e.get("request") and kind != "user_note" else ""
                lines.append(f"- [{e['time']}] {e['detail']}{req}")
        text = "\n".join(lines)
        (DATA_DIR / "growth_report.md").write_text(text, encoding="utf-8")

        def copy():
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(text)
            except Exception as e:
                log(f"clipboard error: {e}")
        self.ui(copy)
        self._append(text)
        if not entries:
            self.reply("Одоогоор тэмдэглэсэн алдаа, дутуу зүйл алга. Санал байвал \"temdegle: ...\" гэж хэлээрэй.")
        else:
            self.reply(f"Хөгжлийн тайлан: {len(entries)} тэмдэглэл байна. Тайланг clipboard-д хууллаа. Claude-д paste "
                       "хийж явуулбал дараагийн хувилбарт засуулж болно.")

    # ---------- Өөрийн шалгалт (jarvis_health) ----------
    _health = None          # явж байгаа шалгалтын процесс
    _health_busy = _health_stop = False
    _health_step = ""

    def _health_after_update(self):
        """Шинэ хувилбар анх асахад AutoCAD-ийн зураг, Blender-ийн хэсгээ нэг удаа шалгана. Нээлттэй AutoCAD-д хүрэхгүй."""
        time.sleep(90)
        while not self._closing:
            if not CONFIG.get("auto_health_check", True) or jarvis_health.Memory(DATA_DIR).data.get("version") == APP_VERSION:
                return
            if time.time() - self.last_cmd_time > 180 and not (self._acad_job or self._rendering or self._both_busy or self._health_busy):
                self.health_command(["draw", "blender"], auto=True)
                return
            time.sleep(30)

    def health_command(self, parts, auto=False):
        """AutoCAD, Blender хэсгийн бүх боломжийг тусдаа процесст жинхэнэ командаар нь шалгаж, тайлагнана."""
        if self._health_busy:
            self.reply(f"Шалгалт явж байна ({self._health_step}). Дуусмагц дүнг хэлнэ.")
            return
        if "autocad" in parts and self._acad_job:
            self.reply(f"AutoCAD дээр ажил явж байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
            return
        self._health_busy, self._health_stop, self._health_step = True, False, "бэлдэж байна"
        n = len(jarvis_health.checks(parts))
        try:
            if not auto:
                self.reply(f"{n} зүйлийг нэг бүрчлэн ажиллуулж шалгаж байна. Компьютерээс хамаарч хэдэн минутаас хагас цаг болж магадгүй. Таны план, зураг, тохиргоо өөрчлөгдөхгүй."
                           + (" Төгсгөлд нь AutoCAD-д тусдаа шинэ зураг нээж туршаад хадгалалгүй хаана: тэр үед AutoCAD-д битгий хүрээрэй, хэлнэ." if "autocad" in parts else ""))
            told = []

            def step(i, total, part, name):
                self._health_step = f"{i}/{total}: {name}"
                self.ui(lambda t=f"Шалгалт {self._health_step}": self.set_status(t))
                if part == "autocad" and not told:
                    told.append(1)
                    self.reply("Одоо AutoCAD дээр туршиж байна. 1-2 минут AutoCAD-д битгий хүрээрэй.")
            waited = []

            def hold():
                """Рендертэй видео картаа булаацалдахгүй: рендер дуустал шалгалт зогсоно."""
                if self._rendering and not waited:
                    waited.append(1)
                    self.reply("Таны рендер явж байгаа тул өөрийн шалгалтаа түр зогсоолоо. Рендер дуусмагц үргэлжлүүлнэ.", speak="")
                return self._rendering
            rows, facts, left = jarvis_health.run(parts, DATA_DIR, step, keep=lambda p: setattr(self, "_health", p), stop=lambda: self._closing or self._health_stop, hold=hold)
            if rows is None:
                return
            memory = jarvis_health.Memory(DATA_DIR)
            text, speak, full = jarvis_health.report(rows, facts, left, APP_VERSION, memory.compare(rows))
            # Гараар нэг хэсгийг нь шалгасан бол шинэчлэлтийн дараах шалгалтыг хийсэнд тооцохгүй
            memory.save(rows, APP_VERSION if {"draw", "blender"} <= set(parts) else memory.data.get("version"))
            (DATA_DIR / "health_report.txt").write_text(full, encoding="utf-8")
            broken = any(r["state"] == "fail" for r in rows)

            def copy():
                try:
                    self.root.clipboard_clear()
                    self.root.clipboard_append(full)
                except Exception as e:
                    log(f"clipboard error: {e}")
            if auto:
                self.reply(f"v{APP_VERSION} суусны дараа AutoCAD, Blender хэсгээ өөрөө шалгалаа.\n" + text +
                           ("\n\"shalgaltiin tailan\" гэвэл Claude-д явуулах тайланг хуулж өгнө." if broken else "")
                           + "\nЖинхэнэ AutoCAD дээр туршуулах бол \"autocad blender shalga\" гэж бичээрэй.",
                           speak="" if self._resume.get("quiet") and not self.last_cmd_time else speak)
            else:
                self.ui(copy)
                self.reply(text + ("\nБүтэн тайланг хууллаа. Claude-д paste хийж явуулбал засна." if broken else ""), speak=speak)
        except Exception as e:
            log(f"health check error: {e}")
            self.reply(f"Шалгалтыг ажиллуулж чадсангүй: {e}")
        finally:
            self._health, self._health_busy = None, False
            self.ui(lambda: self.set_hud("idle"))

    def health_report(self):
        """"shalgaltiin tailan": сүүлийн шалгалтын бүтэн тайланг хуулж өгнө."""
        path = DATA_DIR / "health_report.txt"
        if not path.exists():
            self.reply("Шалгалтын тайлан алга. \"autocad blender shalga\" гэвэл шалгаад гаргана.")
            return
        full = path.read_text(encoding="utf-8")
        self.root.clipboard_clear()
        self.root.clipboard_append(full)
        self.reply("Сүүлийн шалгалтын тайланг хууллаа. Claude-д paste хийж явуулаарай.\n" + full[:1500], speak="Тайланг хууллаа.")

    # ---------- SketchUp ----------
    SKETCHUP_WORDS = ["sketchup", "sketch up", "скетчап", "скечап", "skechup", "sketchap", "skechap", "sketchupt"]
    HOUSE_WORDS = ["байшин", "baishin", "bayshin", "house", "барилга", "barilga", "building", "орон сууц", "oron suuts",
                   "гэр!", "ger!", "вилла", "villa", "хаус", "haus", "давхар", "davhar"]

    def _house_is_simple(self, c):
        """Зөвхөн давхар, хэмжээ, дээвэр хэлсэн бол AI-гүй шууд бүтээнэ."""
        if not self._has(c, self.HOUSE_WORDS):
            return False
        extras = [w for w in re.findall(r"[a-zа-яёөү]+(?:tai|tei|toi|тай|тэй|той)\b", c)
                  if not re.search(r"deever|дээвэр|metr|метр", w)]
        return not extras and not self._has(c, ["гараж", "garaj", "тагт", "tagt", "балкон", "balkon", "бассейн", "basein",
                                                  "шат", "shat!", "хашаа", "hashaa", "мод", "mod!", "интерьер", "interior"])

    # ---------- Байшингийн план → SketchUp (суурнаас эхэлж үе шаттай) ----------
    PLAN_WORDS = ["план", "plan!", "planaa", "planiig", "planyg", "plan garga", "zurag tusul", "зураг төсөл", "floor plan",
                  "layout", "өрөөний байршил", "oroonii bairshil"]

    def _ai_plan(self, command, current=None, change=None):
        """AI-аар план гаргуулна/засуулна. Алдаатай бол None."""
        if current is None:
            hint = jarvis_sketchup.parse_house(command)
            prompt = (f"User request: {command}\nDefaults if the user did not say: {hint['floors']} floors, "
                      f"{hint['w']:g} x {hint['d']:g} m, roof {hint['roof']}.")
            if not (jarvis_venue.request(command) or self._has(command.lower(), jarvis_interior.OFFICE_WORDS + ["гейм", "game", "ажилч", "ajilch", "ajiltn"])):
                prompt += jarvis_trend.plan_hint(command) + jarvis_house.HINT
        else:
            prompt = jarvis_plan.MODIFY_PROMPT.format(plan=json.dumps(current, ensure_ascii=False), change=change)
            multi = len(current["levels"]) > 1
            nums = "; ".join(f"{(f'{li + 1}.{n + 1:02d}' if multi else str(n + 1))} = {r['name']} ({li + 1}-р давхар)"
                             for li, lv in enumerate(current["levels"]) for n, r in enumerate(lv["rooms"]))
            prompt += ("\nRoom numbers shown on the drawing (floor.index in the rooms list): " + nums +
                       "\nTo merge rooms, replace them with one rectangle covering both (only if together they form a "
                       "rectangle). Keep every other room, size and opening unchanged unless the change needs it.")
        steel = self._has(f"{command} {change or ''}".lower(), self.STEEL_WORDS) or (
            current is not None and current.get("structure") == "steel_sandwich")
        problems, last, covered = None, None, None
        claude = "draw" if self._claude_draw(f"{command} {change or ''}") else ""
        for _ in range(2):
            if problems:
                prompt += "\n\nYour previous plan had problems: " + "; ".join(problems) + ". Fix them."
            answer = self.ask_ai(prompt, system=jarvis_plan.PLAN_PROMPT, claude=claude)
            try:
                plan = jarvis_plan.parse_json(answer)
                if current is not None and current.get("solo"):       # нэг өрөө: AI байшин болгож хувиргахгүй
                    plan.update({k: current.get(k) for k in ("solo", "purpose", "roof", "storey", "wall", "floors")})
                plan = jarvis_plan.normalize(plan)
                if current is not None and current.get("solo"):       # хэлээгүй угаалгын өрөө, агуулах нэмэхгүй
                    one = jarvis_oneroom.only(plan, current, change)
                    extra = [r["name"] for r in plan["levels"][0]["rooms"] if r["name"] not in [q["name"] for q in one["levels"][0]["rooms"]]]
                    plan = jarvis_plan.normalize(one)
                    if extra and not problems:
                        last, problems = plan, ["the user never asked for these rooms, do not add them: " + ", ".join(extra)]
                        continue
            except Exception as e:
                problems = [f"invalid JSON: {e}"]
                log(f"Plan parse error: {e}: {answer[:300]}")
                continue
            if not steel:  # хүсээгүй метал рам, сэндвич ханыг AI дур мэдэн нэмэхээс сэргийлнэ
                plan["structure"] = "masonry"
            for k in ("accent", "decor", "light", "deskled", "barseat", "zones", "lamps", "ceilings", "sconces", "wallart", "products", "style", "furn", "door_h", "facade", "tones", "paints", "papers", "carpets", "parquet", "veneer", "bare", "decks", "blind", "windows", "isle", "tech", "form", "yards", "party", "basement", "closet", "furnedit", "trend", "roomy", "adj"):      # ханын материал, чимэглэл, гэрэлтүүлгийн сонголтыг AI-ийн хариу хаяхгүй
                if current is not None and current.get(k) is not None:
                    plan[k] = current[k]
            if current is not None and current.get("roof") in ("mansard", "aframe"):
                plan["roof"] = current["roof"]
            tall = jarvis_plan.door_height(change if current is not None else command)
            if tall:
                plan["door_h"] = tall
                plan = jarvis_plan.normalize(plan)
            if current is not None:        # арк, задгай холболтыг хадгална
                named, plan = jarvis_plan.keep_kitchen(plan, current, change)
                self._kitchen_kept = bool(named)
                new_name = lambda li, n: named.get((li, n), n)
                keep = [dict(lv, passes=[dict(x, rooms=[new_name(li, n) for n in x["rooms"]]) for x in lv.get("passes") or old.get("passes") or []],
                             doors=[[new_name(li, n) for n in x] for x in old.get("doors") or []]) for li, (lv, old) in enumerate(zip(plan["levels"], current["levels"] + [{}] * len(plan["levels"])))]
                plan = jarvis_plan.normalize(dict(plan, levels=keep))
            problems = jarvis_plan.coverage_problems(plan)
            if current is not None and current.get("form") and (abs(plan["w"] - current["w"]) > 0.01 or abs(plan["d"] - current["d"]) > 0.01 or len(plan["levels"]) != len(current["levels"])):
                problems = [f"keep w={current['w']:g}, d={current['d']:g} and exactly {len(current['levels'])} levels: this house form depends on them"] + list(problems)
            if not problems and current is not None and not self._has(change.lower(), self.SHRINK_WORDS):      # нэг өрөөг томруулахдаа нөгөөг нь хэрэглэхэд багадахаар болгохгүй
                small = jarvis_planner.squeezed(plan, current)
                if small:
                    covered, problems = covered or plan, ["these rooms became too small: " + ", ".join(small) + "; keep every bedroom at least 9 m2 net (about 3.0 x 3.6 m) and every other room at its "
                                                          "current size, move other walls instead"]
                    last = plan
                    continue
            if not problems:
                try:  # коридор нэмээд ч хүрэх замгүй өрөө үлдвэл AI-аар нэг удаа дахин төлөвлүүлнэ
                    problems = [] if current is not None else jarvis_plan.access_problems(jarvis_plan.repair(plan, access=True)[0])
                except Exception as e:
                    log(f"plan access: {e}")
                if not problems:
                    return plan
                covered = covered or plan
            last = plan
        return covered or last  # жижиг давхцал/цоорхойтой ч хэрэглэгч харж засаж болно

    KITCHEN_KEPT = "Хана авахад гал тогоог хэвээр үлдээлээ: зочны өрөөтэйгөө нэг өрөөнд байна. Хэрэггүй бол \"gal togoog has\" гэж бичээрэй."

    SHRINK_WORDS = ["жижигр", "jijigr", "жижигх", "jijigh", "багасга", "bagasga", "нарийс", "nariis", "богинос", "boginos"]
    BACK_WORDS = ["буцаа", "butsaa", "butsaaj", "өмнөх план", "omnoh plan", "umnuh plan", "omnohoor", "umnuhuur", "өмнөхөөр", "undo"]

    def plan_review(self, plan, image_path, text, draw_label="🏗 SketchUp-д зурах", title=None, hint=None):
        """Планыг цонхонд (утаснаас өгсөн команд бол утсан дээр) харуулна. ('draw', None) / ('change', 'текст') / ('cancel', None)."""
        job = jarvis_phone.current()
        if job is not None:
            return job.plan(image_path, text, draw_label)
        done, result, heading = threading.Event(), {"v": ("cancel", None)}, title

        def show():
            try:
                office, food = plan.get("purpose") == "office", jarvis_venue.is_public(plan)
                title = "Оффисын план" if office else jarvis_venue.MN[plan["purpose"]] + ", план" if food else "Өрөөний план" if plan.get("solo") else "Байшингийн план"

                def close(v):
                    result["v"] = v
                    done.set()
                jarvis_planview.open_window(
                    self.root, "JARVIS - " + (heading or title), image_path, text, hint or
                    "Өөрчлөх зүйл байвал бичээд \"Өөрчлөх\" дарна (жишээ: " +
                    ("хурлын өрөөг томруул, агуулах нэм, захирлын өрөөг жижигрүүл):" if office else
                     "агуулахыг томруул, ариун цэврийн өрөөг нөгөө тал руу):" if jarvis_shop.is_shop(plan) else
                     "гал тогоог томруул, агуулах нэм, ариун цэврийн өрөөг нөгөө тал руу):" if food else
                     "zuun hana gadna hana, haalgiig baruun hanand zoo, 7x5 bolgo):" if plan.get("adj") else
                     "унтлагын өрөөг томруул, угаалгын өрөө нэм, гал тогоог хойд тал руу):"), draw_label, close)
            except Exception as e:
                log(f"plan_review error: {e}")
                ok = messagebox.askyesno("JARVIS - План", text[:900] + f"\n\nПланы зураг: {image_path}\n\n{draw_label.split(' ', 1)[-1]} үү?")
                result["v"] = ("draw", None) if ok else ("cancel", None)
                done.set()
        self.ui(show)
        done.wait()
        return result["v"]

    # ---------- AutoCAD ----------
    def acad_command(self, command):
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        self.last_app = "autocad"
        c = command.lower()
        has = lambda ws: self._has(c, ws)
        try:
            if has(jarvis_acad.DIAG_WORDS) and not has(jarvis_acad.DRAW_WORDS):
                self.reply("AutoCAD-тай холбогдох алхам бүрийг шалгаж байна (юу ч өөрчлөхгүй)...")
                rows = jarvis_acad.diagnose()
                bad = [r for r in rows if not r[0]]
                self.reply("AutoCAD шалгалт:\n" + jarvis_acad.diagnose_text(rows) +
                           ("\nБүх алхам амжилттай. Зурах, засах, рендер бүгдийг туршуулах бол \"autocad blender shalga\" гэж бичээрэй." if not bad else f"\nЭхний асуудал: {bad[0][1]}."),
                           speak="Бүх алхам амжилттай." if not bad else f"{len(bad)} алхам амжсангүй.")
            elif has(jarvis_acad.DIM_WORDS):
                self._acad_dims()
            elif has(jarvis_acad.LAYER_WORDS):
                self._acad_layer(command)
            elif self._condo_request(c) or self._home_request(c):
                self._acad_house(command)
            elif has(["pdf", "пдф"]) and not has(jarvis_acad.HOUSE_WORDS):
                self._acad_pdf()
            elif has(jarvis_acad.DREAM_WORDS):
                self._acad_dream()
            elif self._finish_request(c) and (self._last_plan or self._plan_from_open_drawing()):
                self.acad_finish_edit(command)
            elif has(jarvis_elev.WORDS) and not re.search(r"\d+\s*[*xх]\s*\d+", c) and (
                    self._last_plan or self._plan_from_open_drawing()
                    or not (has(jarvis_acad.HOUSE_WORDS + jarvis_interior.OFFICE_WORDS) or jarvis_venue.detect(c))):
                self._acad_elevations(command)
            elif has(self.PLAN_EDIT_WORDS) and has(self.PLAN_THING_WORDS) and not re.search(r"\d+\s*[*xх]\s*\d+", c) and (
                    self._last_plan or self._plan_from_open_drawing()):
                self.acad_plan_edit(command)
            elif has(jarvis_interior.OFFICE_WORDS) or jarvis_venue.request(c):
                self._acad_house(command)
            elif has(jarvis_struct.COLUMN_WORDS) and not has(jarvis_acad.HOUSE_WORDS) and not jarvis_acad.parse_room(c):
                self._acad_column(command)
            elif has(jarvis_acad.HOUSE_WORDS) or not jarvis_acad.parse_room(c):
                self._acad_house(command)
            else:
                self._acad_sized(command, c)
        except jarvis_acad.AcadError as e:
            self.reply(str(e))
        except Exception as e:
            log(f"acad error: {e}")
            self.note_gap("skill_error", f"autocad: {str(e)[:300]}", command)
            self.reply(f"AutoCAD-тай ажиллахад алдаа гарлаа: {jarvis_acad.err_text(e)[:250]}. Зурсан хэсгийг AutoCAD-д Ctrl+Z-ээр нэг дор буцааж болно.")
        finally:
            self.ui(lambda: self.set_hud("idle"))

    def _acad_out_dir(self):
        d = Path.home() / "Documents" / "JARVIS" / "autocad" / datetime.now().strftime("%Y%m%d_%H%M%S")
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _acad_columns(self, command, storey_mm=None):
        """Командад багана дурдсан бол {'spec', 'example'}, үгүй бол None."""
        if not self._has(command.lower(), jarvis_struct.COLUMN_WORDS):
            return None
        return jarvis_struct.parse(command, storey_mm)

    def _acad_column_ok(self, cols):
        """Өгөөгүй утгыг жишээгээр бөглөх тухай хэрэглэгчээс асууна."""
        if not cols or not cols["example"]:
            return True
        sp = cols["spec"]
        return self.ask_yes_no(
            "JARVIS - Төмөр бетон багана",
            f"Дараах утгыг өгөөгүй тул ЖИШЭЭ утгаар бөглөж, зураг дээр \"ЖИШЭЭ\" гэж тэмдэглэнэ:\n"
            + "\n".join(f"• {jarvis_struct.NAMES[k]}: {sp[k]}" for k in cols["example"])
            + "\n\nЖинхэнэ утгыг ингэж хэлж болно: \"400x400 8d16 hamut d8 200 hamgaalalt 30 B25\".\n"
            "Конструкцийн тооцоог JARVIS хийхгүй, инженер батална.\n\nЖишээ утгаар үргэлжлүүлэх үү?")

    def _acad_column(self, command):
        cols = jarvis_struct.parse(command)
        if not self._acad_column_ok(cols):
            self.reply("За, зурсангүй. Баганын хэмжээ, арматураа хэлээд дахин оролдоорой.")
            return
        sp = cols["spec"]
        res = jarvis_acadpro.build_columns_only(sp, cols["example"])
        if not self.ask_yes_no("JARVIS - AutoCAD", f"AutoCAD-д шинэ зураг нээгээд {jarvis_struct.label(sp)} баганын "
                               "огтлол, арматурын хүснэгтийг зурах уу?"):
            self.reply("За, зурсангүй.")
            return
        self._checked_run(None, lambda p: res, "К-1 баганын зураг", None, (command, (), False), False)

    def _frame_want(self, c):
        """Метал каркас байшингийн хүсэлт. Засвар, "render hii" нь сүүлд зурсан каркаст, дараа нь шинэ план зураагүй бол."""
        live = self._metal["mod"] if self._metal and time.time() - self._metal["time"] < 3600 and (self._last_plan or {}).get("time", 0) <= self._metal["time"] else None
        K, want = self._frame_ask(c, live)
        if not want:
            return None
        if K is live and want["do"] == "draw" and not set(K.changes(c, self._has)) & {"L", "kind", "n"}:      # "metal karkasiin zurag zur": сүүлд ярьсан байшингаа
            return {"do": "edit", "draw": True, "mod": K}
        if want["do"] == "edit" and self._metal.get("render"):      # сүүлд рендер харсан: зассаныг нь рендерээр харуулна
            return {"do": "render", "what": self._metal["render"], "edit": True, "mod": K}
        return dict(want, mod=K)

    def _frame_ask(self, c, live):
        """(модуль, хүсэлт): хөнгөн ган каркас ("lgs", "hungun gan") эхэлж, бусад нь том дам нуруутай метал каркас. live: сүүлд зурсан модуль."""
        return next(((K, want) for K in (jarvis_lgs, jarvis_frame) for want in [K.request(c, self._has, live is K)] if want), (None, None))

    def _frame_lines(self, command):
        """Нэг дор бичсэн олон мөр: ([команд], [ойлгоогүй мөр]). Каркасын команд хоёроос цөөн бол None, өмнөх шигээ нэг команд гэж үзнэ."""
        rows = [re.sub(r"(?i)^\s*(?:you|та)\s*:\s*", "", x).strip(" \t\"'•-") for x in command.splitlines()]
        good, bad, live = [], [], (self._frame_want("render hii") or {}).get("mod")
        for x in filter(None, rows):
            K = None if self._is_capability_question(x.lower()) else self._frame_ask(x.lower(), live)[0]
            if K:
                good.append(x)
                live = K
            else:
                bad.append(x)
        return (good, bad) if len(good) > 1 else None

    def frame_batch(self, lines, bad):
        """Олон командыг дарааллаар нь: өмнөх нь бүтээгүй, цуцлагдсан бол үлдсэнийг хийхгүй."""
        self.reply(f"{len(lines)} команд байна, дарааллаар нь хийнэ." + (" Үүнийг ойлгосонгүй, алгаслаа: " + "; ".join(bad[:5]) if bad else ""), raw=True)
        for i, x in enumerate(lines):
            want, before = self._frame_want(x.lower()), self._metal
            if want:
                self.frame_run(x, want)
            if not want or want["do"] != "show" and self._metal is before:
                if lines[i + 1:]:
                    self.reply("Энэ алхам бүтээгүй тул үлдсэнийг хийсэнгүй: " + "; ".join(lines[i + 1:]), raw=True)
                return

    def frame_run(self, command, want):
        (self.frame_render if want["do"] == "render" else self.metal_command)(command, want)

    def frame_catalog(self, K):
        """Каркасын загваруудыг дугаартай зургаар."""
        folder = Path.home() / "Pictures" / "JARVIS" / "karkas"
        folder.mkdir(parents=True, exist_ok=True)
        pic = str(folder / ("lgs_zagvar.png" if K is jarvis_lgs else "karkasiin_zagvar.png"))
        K.picture(pic)
        self.last_found = pic
        os.startfile(pic)
        how = "\"14x11 hungun gan karkas baishin zur\" эсвэл \"7-r zagvaraar 12x8 lgs baishin zur\"" if K is jarvis_lgs else "\"14x10 3 davhar metal karkas baishin zur\" эсвэл \"4-r zagvaraar 12x12 metal karkas baishin zur\""
        self.reply(f"{K.NAME}гийн загварууд:\n{K.listing()}\nЗураг: {pic}\nЗуруулах: {how}.", raw=True, speak=f"{K.WHAT} загваруудаа гаргалаа.")

    def frame_render(self, command, want):
        """Каркас ба өнгөлгөөтэй байшингийн рендер: командад хэмжээ байвал түүгээр, үгүй бол сүүлд зурсан каркасаас."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        if self._rendering:
            self.reply("Өмнөх рендер дуусаагүй байна. Дуусмагц дахин бичээрэй.")
            return
        K, c, spec = want["mod"], command.lower(), None
        blender = self._find_program("blender")
        if not blender:
            self.reply("Blender олдсонгүй. Тохиргоонд blender.exe-ийн замыг оруулаарай эсвэл blender.org-оос суулгаарай.")
            return
        self._rendering = True
        self.ui(lambda: self.set_hud("thinking"))
        try:
            if self._metal and self._metal["mod"] is K and (want.get("edit") or not re.search(r"\d\s*[xх×*]\s*\d", c)):
                spec = K.change(self._metal["spec"], K.changes(command, self._has))
            else:
                spec = K.parse(command, self._has)
                if spec is None:
                    self.reply(K.ASK, raw=True)
                    return
            why = K.limits(spec)
            if why:
                self.reply(why + " Хэмжээгээ засаад дахин бичээрэй.")
                return
            preset = "evening" if self._has(c, ["орой", "oroi", "үдэш", "udesh", "шөнө", "shono"]) else "winter" if self._has(c, ["өвөл", "өвлий", "uvul", "uvlii", "ovol", "ovlii", "цастай", "tsastai"]) else "day"
            quality = "final" if self._has(c, ["эцсийн", "etssiin", "etsiin", "final", "өндөр чанар", "undur chanar", "ondor chanar", "сайн чанар", "sain chanar"]) else "preview"
            modes = ("frame", "house") if want["what"] == "both" else (want["what"],)
            names = {"frame": "төмөр каркасын", "house": "өнгөлгөөтэй байшингийн"}
            self.reply(f"{K.title_of(spec)}: {' ба '.join(names[m] for m in modes)} рендер эхэллээ. " + ("Хэдэн минут болно." if quality == "preview" else "10-30 минут болно.") + (" " + "Хэлээгүй тул сонгосон: " + ", ".join(spec["assumed"]) + "." if spec["assumed"] else "") + (" " + spec["note"] if spec.get("note") else ""))
            out_dir = Path.home() / "Pictures" / "JARVIS" / "render"
            out_dir.mkdir(parents=True, exist_ok=True)
            job = DATA_DIR / "karkas_scene.json"
            job.write_text(json.dumps(K.scene3d(spec)), encoding="utf-8")
            done, live = [], self._render_job
            live.todo = len(modes)
            for m in modes:
                out = out_dir / f"karkas_{m}_{datetime.now():%Y%m%d_%H%M%S}.png"
                live.check()
                p = self._run_stoppable([blender, "-b", "--factory-startup", "-P", str(BASE_DIR / "blender" / getattr(K, "SCRIPT", "jarvis_frame.py")), "--", str(job), str(out), m, preset, quality], 1200 if quality == "preview" else 5400)
                if p.returncode or not out.exists():
                    raise RuntimeError("Blender: " + (p.stderr or p.stdout or "").strip()[-300:])
                done.append(str(out))
                live.done += 1
                self.last_found = str(out)
                os.startfile(str(out))
            self._metal = {"spec": spec, "time": time.time(), "mod": K, "render": want["what"]}
            self.last_app = "autocad"
            self.reply("Рендер бэлэн:\n" + "\n".join(done) + ("\nӨндөр чанараар: \"karkasiin render hii etssiin chanar\". Засах бол: \"16x12 bolgo\", \"dorvoljin bolgo\". AutoCAD зураг: \"" + ("lgs" if K is jarvis_lgs else "metal") + " karkasiin zurag zur\"." if quality == "preview" else ""), raw=True, speak="Рендер бэлэн боллоо.")
        except jarvis_ask.Stopped:
            self._render_stopped()
        except subprocess.TimeoutExpired:
            self.reply("Рендер хэт удаан байсан тул зогсоолоо.")
        except Exception as e:
            log(f"frame render error: {type(e).__name__}: {e}")
            self.note_gap("skill_error", f"frame render: {str(e)[:300]}", command)
            self.reply(f"Рендер амжилтгүй боллоо: {type(e).__name__}: {str(e)[:200]}")
        finally:
            self._rendering = False
            self.ui(lambda: self.set_hud("idle"))

    def _metal_want(self, c):
        """Металл хавтангийн хүсэлт: {"do", "mod"}. Засвар нь сүүлд зурсан төрөлд нь, "metal havtan" гэж ялгаагүй бол фасадынх."""
        if self._metal and time.time() - self._metal["time"] < 3600 and (self._last_plan or {}).get("time", 0) <= self._metal["time"]:      # дараа нь шинэ план зурсан бол засвар нь планых
            want = self._metal["mod"].request(c, self._has, True)
            if want and want["do"] == "edit" and want.get("kind") != "masonry" and not (self._metal["mod"] is jarvis_buildtech and self._last_plan and self._has(c, jarvis_buildtech.PLANW)):
                return dict(want, mod=self._metal["mod"])
        want = jarvis_roofing.request(c, self._has, False, time.time() - self._roofs_at < 900)
        if want:
            return dict(want, mod=jarvis_roofing)
        return next((dict(want, mod=m) for m in (jarvis_buildtech, jarvis_cladding, jarvis_metal) for want in [m.request(c, self._has)] if want and (m is not jarvis_buildtech or want["do"] == "draw")), None)

    # ---------- Барилгын технологи, хибрид байшин ----------
    def _tech_route(self, command, c):
        """Хийц, аргачлал, мэдээ, дулааны тооцооны команд бол ажиллуулаад True."""
        now = time.time()
        if self._is_capability_question(c) and not self._has(c, jarvis_buildtech.METHOD + jarvis_buildheat.HEATW):
            return False
        want = jarvis_technews.request(c, self._has, now - self._news_at < 900) or jarvis_buildheat.request(c, self._has)
        if not want:
            draws = self._has(c, self.SKETCHUP_WORDS + self.RENDERER_WORDS + self.RENDER_WORDS + jarvis_dream.WORDS + jarvis_interior.OFFICE_WORDS + ["3d", "blender", "блендер", "web!", "вэб"])
            if not draws and not jarvis_venue.request(c) and jarvis_buildtech.wants_house(c, self._has) and not jarvis_buildtech.request(c, self._has):
                want = {"do": "house"}
            else:
                live = not (self._last_plan and self._has(c, jarvis_buildtech.PLANW)) and self._metal and self._metal["mod"] is jarvis_buildtech and now - self._metal["time"] < 3600 and (self._last_plan or {}).get("time", 0) <= self._metal["time"]
                plan = (self._last_plan or {}).get("plan") or {}
                house = self.last_app == "autocad" and bool(plan) and plan.get("purpose", "house") == "house"
                want = jarvis_buildtech.request(c, self._has, house, now - self._hiits_at < 900)
                if not want or want["do"] not in ("show", "edit") or want["do"] == "edit" and live and want.get("kind") != "masonry":
                    return False
        if want["do"] in ("house", "edit") and self._acad_job:
            self.reply(f"Өмнөх ажил дуусаагүй байна ({self._acad_job['stage']}). Дуусмагц дахин бичээрэй.")
            return True
        threading.Thread(target=self.acad_command if want["do"] == "house" else self.tech_command, args=(command,) if want["do"] == "house" else (command, want), daemon=True).start()
        return True

    def _with_tech(self, plan, text):
        """Планд хэлсэн хийцийг өгнө. Энэ давхарт тохирохгүй бол хэвээр буцаана."""
        got = jarvis_buildtech.named_tech(text, self._has, plan)
        if got is None or got and jarvis_buildtech.why_not(got["kind"], plan["floors"]):
            return plan
        out = {k: v for k, v in plan.items() if k != "tech"}
        return jarvis_plan.normalize(dict(out, tech=got) if got else dict(out, wall=0.38))

    @staticmethod
    def _tech_text(plan):
        got = plan.get("tech")
        return f"Ханын хийцийг {jarvis_buildtech.tech(got['kind'])[0]} болголоо, гадна хана {plan['wall'] * 1000:.0f} мм" + (" (-40 °C-ийн горим)." if got.get("warm") else ".") if got else "Ханыг энгийн тоосгон хана болголоо."

    def _tech_page(self, name, page, text, speak):
        """HTML хуудсыг хадгалж нээгээд, товчийг нь чатад бичнэ."""
        tail = ""
        try:
            folder = Path.home() / "Documents" / "JARVIS" / "barilga"
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / name
            path.write_text(page, encoding="utf-8")
            self.last_found = str(path)
            os.startfile(str(path))
            tail = f"\nБүтэн хуудас: {path}"
        except Exception as e:
            log(f"tech page: {type(e).__name__}: {e}")
            tail = "\n⚠️ Хуудсыг нээж чадсангүй."
        self.reply(text + tail, raw=True, speak=speak)

    def tech_command(self, command, want):
        """Хийцийн каталог, солих, аргачлал, шинэ технологийн мэдээ, дулааны тооцоо."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        N, do = jarvis_technews, want["do"]
        try:
            if do in ("on", "off"):
                CONFIG["tech_news"] = do == "on"
                save_config()
                self.reply("За, барилгын шинэ технологийг 7 хоногт нэг удаа шалгаж, шинэ зүйл гарвал мэдэгдэнэ." if do == "on" else
                           "За, шинэ технологийг өөрөө шалгахаа болилоо. \"shine tehnologi hai\" гэвэл хүссэн үедээ шалгуулж болно.")
            elif do == "show":
                self._hiits_show(want.get("what") == "hybrid")
            elif do == "edit":
                self.acad_tech(command, want)
            elif do == "heat":
                self._heat(command)
            elif do == "materials":
                self._tech_page("shine_material.html", N.materials_page(), N.materials_text(), "Шинэ материалын саналаа гаргалаа.")
            elif do == "how" and want.get("n"):
                self._news_how(want["n"])
            elif do == "how":
                which = want["guide"] if N.keys(want["guide"]) else "all"
                self._tech_page(f"argachlal_{which}.html", N.guide_page(which), N.guide_text(which), "Барих аргачлалыг гаргалаа.")
            elif do == "check":
                self.reply("Дэлхийн барилгын шинэ технологийн мэдээг шалгаж байна...")
                try:
                    fresh = self._news_check()
                except OSError as e:
                    self.reply(f"Шалгаж чадсангүй: {e}. Интернэтээ шалгаад дахин бичээрэй.")
                    return
                if fresh is None:
                    self.reply("Яг одоо шалгаж байна, дуусмагц мэдэгдэнэ.")
                elif fresh:
                    self._news_show(f"{len(fresh)} шинэ мэдээ олдлоо.")
                else:
                    self.reply("Сүүлийн шалгалтаас хойш шинэ зүйл алга. Өмнөхийг \"shine tehnologi haruul\" гэж харна.")
            else:
                if not self.tech_news.items:
                    self.reply("Хадгалсан мэдээ алга. Одоо шалгах бол \"shine tehnologi hai\", шалгасан материалын жагсаалтыг \"shine material sanal bolgo\" гэж бичээрэй.")
                    return
                self._news_show("Барилгын шинэ технологийн сүүлийн мэдээ.")
        except Exception as e:
            log(f"tech error: {type(e).__name__}: {e}")
            self.note_gap("skill_error", f"tech: {str(e)[:300]}", command)
            self.reply(f"Гаргаж чадсангүй: {type(e).__name__}: {str(e)[:200]}")

    def _hiits_show(self, hybrid):
        M, name = (jarvis_hybrid, "Хибрид байшингийн 4 хослол") if hybrid else (jarvis_buildtech, "Байшингийн ханын хийцүүд")
        folder = Path.home() / "Pictures" / "JARVIS" / "hiits"
        folder.mkdir(parents=True, exist_ok=True)
        pic = str(folder / ("hibrid.png" if hybrid else "hiits.png"))
        M.picture(pic)
        self.last_found = pic
        self._hiits_at = time.time()
        os.startfile(pic)
        self.reply(f"{name}:\n{M.listing()}\nЗураг: {pic}\n" + ("Зуруулах: \"12x10 2 davhar hibrid baishin zur\". Барих дараалал: \"hibrid baishin barih argachlal\". Шинэ материал: \"shine material sanal bolgo\"." if hybrid else
                   "Зуруулах: \"12x10 sip baishin zur\". -40 °C-д хэдэн кВт халаалт хэрэгтэйг: \"hiitsuudiin dulaaniig haritsuul\"."), raw=True, speak=f"{name}ийг гаргалаа.")

    def _heat(self, command):
        """Зурсан план, эсвэл хэлсэн хэмжээний байшингийн дулаан алдагдал, хийцүүдийн харьцуулалт."""
        B, spec, note = jarvis_buildheat, jarvis_buildtech.parse(command, self._has), ""
        if spec is None:
            found = self._plan_from_open_drawing() or self._last_plan
            plan = (found or {}).get("plan")
            if plan and plan.get("purpose", "house") == "house":
                spec = jarvis_buildtech.from_plan(jarvis_plan.normalize(plan))
            else:
                spec = jarvis_buildtech.parse("12x10 1 davhar", self._has)
                note = "Зурсан байшин алга тул жишээ болгож 12x10 м, 1 давхрыг тооцлоо. Өөрийнхөө хэмжээг хэлж болно: \"12x9 2 davhar dulaan aldagdal bod\".\n"
        if not spec["kind"]:
            got = jarvis_buildtech.named(command, self._has)
            spec = jarvis_buildtech.change(spec, jarvis_buildtech.changes(command, self._has) if got and got != "masonry" else {"kind": "sip"})
            note += "" if got and got != "masonry" else "Ханын хийцийг хэлээгүй тул СИП хавтангаар тооцлоо, бусдыг нь харьцуулсан хүснэгтээс харна уу.\n"
        rows = B.compare(spec)
        self._tech_page("dulaan_aldagdal.html", B.page(spec, rows), note + B.text(spec, rows), "Дулааны тооцоог гаргалаа.")

    def acad_tech(self, command, want):
        """"hanaa sip bolgo": зурсан айлын байшингийн ханын хийцийг сольж, зургийг шинэчилнэ."""
        self.last_app = "autocad"
        found = self._plan_from_open_drawing()
        if found and (not self._last_plan or os.path.normcase(found["dwg"]) != os.path.normcase(str(self._last_plan.get("dwg")))):
            self._last_plan = found
        last = self._last_plan
        if not last or not last.get("plan"):
            self.reply("Хийцийг нь солих JARVIS-ийн зураг алга. Шинээр зуруулах бол \"12x10 sip baishin zur\" гэж бичээрэй.")
            return False
        old = jarvis_plan.normalize(last["plan"])
        if old.get("purpose", "house") != "house" or old.get("structure") == "steel_sandwich":
            self.reply("Ханын хийцийг одоогоор айлын байшинд солино. Энэ зургийг өөрчлөөгүй.")
            return False
        plan = self._with_tech(old, command)
        if self._same_plan(plan, old):
            self.reply((jarvis_buildtech.why_not(want.get("kind") or "sip", old["floors"]) or "Хана аль хэдийн ийм хийцтэй байна.") + " Зураг өөрчлөгдөөгүй.")
            return False
        self._acad_job = {"stage": "ханын хийцийг сольж байна", "start": time.time()}
        self.reply("Ханын хийц, зузааныг сольж, холбоотой хуудсуудыг шинэчилж байна...")
        self.ui(lambda: self.set_hud("thinking"))
        ok = False
        try:
            self._last_plan = dict(last, plan=plan, time=time.time())
            ok = bool(self._acad_pro(plan, "байшингийн иж бүрдэл, ханын хийц", self._home_name(plan), edit=dict(last, direct=True) if last.get("handles") else None, elevations=True,
                                     asked=("ханын хийц", (), True), autofix=False, columns=self._acad_columns(last.get("command", ""), plan["storey"] * 1000)))
            if ok:
                self.reply(self._tech_text(plan) + (" Хийцийн бүрэн зураг: \"hiitsiin zurag garga\"." if plan.get("tech") else ""), raw=True)
        except jarvis_acad.AcadError as e:
            self.reply(f"Хийцийг сольж чадсангүй: {e}")
        except Exception as e:
            log(f"acad_tech: {e!r}")
            self.reply(f"Хийцийг сольж чадсангүй: {type(e).__name__}: {e}")
        finally:
            if not ok:
                self._last_plan = last
            self._acad_job = None
            self.ui(lambda: self.set_hud("idle"))
        return ok

    def _news_ai(self):
        return (lambda p: self.ask_ai(p, system="You are a careful technical translator. Output only what is asked.")) if self._ai_attempts(False) else None

    def _news_check(self):
        """Эх сурвалжуудыг шалгаж шинэ мэдээг буцаана. Өөр шалгалт явж байвал None."""
        if not self._news_busy.acquire(blocking=False):
            return None
        try:
            def get(url):
                req = urllib.request.Request(url, headers={"User-Agent": "JARVIS-desktop"})
                with urllib.request.urlopen(req, timeout=30, context=_ssl_context()) as resp:
                    return resp.read(jarvis_technews.MAX_BYTES + 1)
            return self.tech_news.check(get, self._news_ai(), log=log)
        finally:
            self._news_busy.release()

    def _news_show(self, head):
        items = self.tech_news.ready(self._news_ai())
        self._news_at = time.time()
        text = jarvis_technews.news_text(items[:6])
        if any(not i.get("mn") for i in items[:6]) and not self._ai_attempts(False):
            text += "\nМонголоор орчуулахын тулд Тохиргоонд Gemini түлхүүрээ оруулаарай."
        self._tech_page("shine_tehnologi.html", jarvis_technews.news_page(items), f"{head}\n{text}\nБарих аргыг нь: \"1-r tehnologiin argachlal\".", head)

    def _news_how(self, n):
        items = self.tech_news.items[:12]
        if not 1 <= n <= len(items):
            self.reply(f"{n}-р мэдээ алга. \"shine tehnologi haruul\" гэж дугаарыг нь хараарай.")
            return
        if not self._ai_attempts(False):
            self.reply(f"Энэ технологийн аргачлалыг бичихэд AI түлхүүр хэрэгтэй. Эх мэдээ: {items[n - 1]['link']}", raw=True)
            return
        self.reply("Аргачлалыг бэлдэж байна...")
        text = self.ask_ai(jarvis_technews.how_prompt(items[n - 1]), system="You are a careful building engineer writing for a layman.")
        if text.startswith("AI ") and "\nДэлгэрэнгүй" in text:
            self.reply(text)
            return
        self._tech_page("shine_tehnologi_argachlal.html", jarvis_technews.how_page(items[n - 1], text), text + "\n⚠️ Үүнийг AI бичсэн, шалгагдаагүй. Инженер, үйлдвэрлэгчийн зааврыг авна.", "Аргачлалыг бэлдлээ.")

    def _news_loop(self):
        """7 хоногт нэг удаа шалгана. Унтраалттай байж өнгөрөөсөн бол JARVIS асаад нэг минутын дараа шалгана."""
        time.sleep(60)
        while True:
            try:
                if CONFIG.get("tech_news", True) and self.tech_news.due():
                    self._news_tell(self._news_check())
            except Exception as e:          # интернэтгүй: дараагийн цагт дахин оролдоно
                log(f"technews: {type(e).__name__}")
            time.sleep(3600)

    def _news_tell(self, fresh):
        if not fresh:
            return
        first = (fresh[0].get("mn") or fresh[0])["title"]
        self._append(f"📰 Барилгын шинэ технологи, {len(fresh)} мэдээ:\n" + jarvis_technews.news_text(fresh[:3]) + "\nБүгдийг харах: \"shine tehnologi haruul\".")
        if self.tray is not None:
            try:
                self.tray.notify(f"Барилгын шинэ технологи: {first[:150]}", "JARVIS")
            except Exception:
                pass

    def roof_catalog(self, what):
        """Дээврийн хэлбэр эсвэл материалыг дугаартай зургаар харуулна."""
        R, name = jarvis_roofing, "Дээврийн хэлбэрүүд" if what == "shape" else "Дээврийн материал"
        try:
            folder = Path.home() / "Pictures" / "JARVIS" / "deever"
            folder.mkdir(parents=True, exist_ok=True)
            pic = str(folder / ("deeveriin_helber.png" if what == "shape" else "deeveriin_material.png"))
            (R.shapes_picture if what == "shape" else R.materials_picture)(pic)
            self.last_found = pic
            os.startfile(pic)
            tail = f"\nЗураг: {pic}"
        except Exception as e:
            log(f"roof picture: {type(e).__name__}: {e}")
            tail = "\n⚠️ Зургийг нь гаргаж чадсангүй, жагсаалтаас сонгоорой."
        self._roofs_at = time.time()
        self.reply(f"{name}:\n" + R.listing(what) + tail, raw=True, speak=f"{name}ээ гаргалаа. Дугаараар нь сонгоорой." if what == "shape" else "Дээврийн материалуудаа гаргалаа. Дугаараар нь сонгоорой.")

    def roof_pick(self, command):
        """Каталогоос сонгосон хэлбэр, хучилтыг зурсан айлын планд оруулна. План байхгүй бол False."""
        R, last = jarvis_roofing, self._plan_from_open_drawing() or self._last_plan
        if not last or not last.get("plan") or last["plan"].get("purpose", "house") != "house":
            return False
        got, other = R.for_plan(R.changes(command, self._has))
        if other:
            w, d = last["plan"]["w"], last["plan"]["d"]
            self.reply(f"Айлын планд одоогоор хоёр, дөрвөн налуу, хавтгай дээвэр л орно, тиймээс {R.SHAPES[other][0]} дээврийг планд оруулсангүй. "
                       f"Энэ хэлбэрийн дээврийн зургийг тусад нь гаргаж болно: \"{R.ORDER.index(other) + 1}-r helbereer {w:g}x{d:g} deeveriin tomor zur\".", raw=True)
        if got:
            self.acad_facade(command, {"do": "edit", "set": got})
        return True

    def metal_command(self, command, want):
        """Металл хавтангийн иж бүрдэл (сэндвич эсвэл фасадын кассет): хэлсэн хэмжээгээр, эсвэл зурсан планаас. Үргэлж шинэ зурагт: планы DWG-д хүрэхгүй."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        M, last, done = want["mod"], self._last_plan, False
        if want["do"] == "show":
            self.frame_catalog(M) if M in (jarvis_frame, jarvis_lgs) else self.roof_catalog(want["what"])
            return
        if want["do"] == "pick" and self.roof_pick(command):
            return
        what = getattr(M, "WHAT", "Метал хавтангийн")
        self.last_app = "autocad"
        self._acad_job = {"stage": f"{what.lower()} зургийг бэлдэж байна", "start": time.time()}
        self.ui(lambda: self.set_hud("thinking"))
        try:
            if want["do"] == "edit":
                spec = M.change(self._metal["spec"], M.changes(command, self._has))
            else:
                spec = M.parse(command, self._has)
                if spec is None:
                    found = self._plan_from_open_drawing() or last
                    if not found or not found.get("plan"):
                        self.reply(M.ASK, raw=True)
                        return
                    spec = M.change(M.from_plan(jarvis_plan.normalize(found["plan"])), M.changes(command, self._has))
            while True:
                why = M.limits(spec)
                if why:
                    self.reply(why + " Хэмжээгээ засаад дахин бичээрэй.")
                    return
                res = M.build(spec)
                folder = DATA_DIR / "metal"
                folder.mkdir(parents=True, exist_ok=True)
                img = folder / "preview.png"
                first = res["sheets"][:2]
                jarvis_acadpro.preview(dict(res, model=[o for sh in first for o in sh["ops"]], sheets=first), img)
                text = M.describe(spec, res["metal"]["rows"])
                self._append("📐 " + text.replace("\n", "\n   "))
                self.reply(f"{what} зураг бэлэн боллоо. Цонхонд харж, засах зүйл байвал бичээрэй, эсвэл \"AutoCAD-д зурах\" товчийг дарна уу.",
                           speak=f"{what} зураг бэлэн боллоо. Харж байгаад зөвшөөрнө үү.")
                action, change = self.plan_review({}, str(img), text, "📐 AutoCAD-д зурах", title=M.NAME, hint=M.HELP)
                if action == "cancel":
                    self.reply("За, зурсангүй.")
                    return
                if action != "change":
                    if action == "draw":
                        break
                    continue
                got = M.changes(change, self._has)
                if not got:
                    self.reply("Юуг өөрчлөхийг ойлгосонгүй. " + M.HELP, raw=True)
                    continue
                spec = M.change(spec, got)
            self._last_plan, self._acad_dir, self._acad_dxf = None, None, None      # хавтангийн зургийг айлын план гэж тэмдэглэхгүй
            try:
                done = bool(self._checked_run(None, lambda p: res, f"{what.lower()} зураг", None, (command, (), False), False))
            finally:
                self._last_plan = last
            if M is jarvis_roofing and spec["src"] == "plan" and "cover" in spec["set"] and last and last.get("plan"):      # сонгосон хучилт дараагийн планд бичигдэнэ
                last["plan"]["facade"] = dict(last["plan"].get("facade") or {}, cover=spec["cover"])
            self._metal = {"spec": spec, "time": time.time(), "mod": M}
            if done or self._acad_dxf:
                path = Path(self._acad_dxf or self._acad_dir or self._acad_out_dir()) / M.XLSX
                try:
                    M.write_xlsx(spec, res, path)
                    self.reply(f"{what} түүвэр, материалын жагсаалт Excel-ээр: {path}\n" + M.HELP, speak="", raw=True)
                except Exception as e:
                    log(f"metal xlsx: {type(e).__name__}: {e}")
                    self.reply(f"⚠️ Excel түүврийг хадгалж чадсангүй: {str(e)[:150]}. Хүснэгтүүд зургийн сүүлийн хуудсанд бий.")
                if M is jarvis_buildtech and spec["kind"] in jarvis_hybrid.TECH:
                    self.reply(jarvis_technews.suggest(spec["kind"]), speak="", raw=True)
        except jarvis_acad.AcadError as e:
            self.reply(str(e))
        except Exception as e:
            log(f"metal error: {type(e).__name__}: {e}")
            self.note_gap("skill_error", f"metal: {str(e)[:300]}", command)
            self.reply(f"{what} зургийг гаргаж чадсангүй: {type(e).__name__}: {str(e)[:200]}")
        finally:
            self._acad_job = None
            self.ui(lambda: self.set_hud("idle"))
        return done

    def acad_wall_paint(self, command, want):
        """"delgees 10 ongiig soli": нэрлэсэн дугаартай ханын будгийн өнгийг л солино. Ойлгосон, хийсэн, хийгээгүйгээ тодорхой хэлнэ."""
        self.last_app = "autocad"
        found = self._plan_from_open_drawing()
        if found and (not self._last_plan or os.path.normcase(found["dwg"]) != os.path.normcase(str(self._last_plan.get("dwg")))):
            self._last_plan = found
        last = self._last_plan
        if not last or not last.get("plan"):
            self.reply("Өнгийг нь солих JARVIS-ийн зураг олдсонгүй, юу ч өөрчлөөгүй. JARVIS-ийн зурсан DWG-ээ AutoCAD-д нээгээд дахин бичээрэй.")
            return False
        self._acad_job = {"stage": "ханын өнгийг сольж байна", "start": time.time()}
        self.ui(lambda: self.set_hud("thinking"))
        ok = False
        try:
            plan = json.loads(json.dumps(last["plan"]))
            style, shops, F, WP = jarvis_arch.style_of(plan, last.get("command", "")), self._catalog(), jarvis_finish, jarvis_wallpaint
            if not (plan.get("products") or {}).get("paint"):
                got, errors = shops.auto(["paint"], style)
                if not got:
                    self.reply("Будгийн бараа, өнгөний код олдсонгүй" + (f" ({errors[0]})" if errors else "") + ". Зураг өөрчлөгдөөгүй.")
                    return False
                self._use_products(plan, got, auto=True)
            code = want["code"]
            goal = next((jarvis_catalog.PAINT_GOAL[k] for k in want["colors"] if k in jarvis_catalog.PAINT_GOAL), None)
            if goal and not code:               # нэрлэсэн өнгөний хананд тохирох зөөлөн, жинхэнэ код
                L, C, h = jarvis_harmony.lch(goal[1:])
                code = WP.near(max(L, 0.83), min(C, 0.045), h)
            walls = {t["n"]: t for t in self._plan_walls(plan)}
            done, left = [], []
            for n in want["walls"]:
                t = walls.get(n)
                where = f"Дэлгээс {n:02d}" + (f" ({t['room']}, {jarvis_elev.SIDE_MN[t['side']]} хана)" if t else "")
                if not t:
                    left.append(f"{where}: ийм дугаар алга, энэ зурагт 01-{len(walls):02d} байна")
                    continue
                if t["wall"]["glass"] and sum(b - a for a, b in t["wall"]["glass"]) > 0.9 * t["wall"]["L"]:
                    left.append(f"{where}: бүхэлдээ шил тул будахгүй")
                    continue
                if t.get("mat") and t["mat"] != "plaster":
                    left.append(f"{where}: будаг биш, {F.MATS[t['mat']]['short']} наасан хана. Өөрөөр болгох бол \"{F.MATS[t['mat']]['short']}г хас\" "
                                "эсвэл \"өөр хавтан санал болго\" гэж бичээрэй")
                    continue
                if t.get("mat"):            # чимэглэлийн шавардлагын оронд өнгийн будаг
                    plan["bare"] = sorted({*(plan.get("bare") or ()), F.wall_key(plan, t)})
                got = WP.repaint(plan, t["level"], t["idx"], t["side"], style, code or None)
                if not got:
                    left.append(f"{where}: {code} кодыг Samhwa-гийн өнгөнөөс олсонгүй")
                    continue
                done.append(f"{where}: {got[1]}" + (", чимэглэлийн шавардлагын оронд" if t.get("mat") else "") + (", плитаны дээд хэсэг" if t["wet"] else ""))
            if not done:
                self.reply("Зураг өөрчлөгдөөгүй.\n" + "\n".join("• " + x for x in left), raw=True)
                return False
            self._last_plan = dict(last, plan=plan, time=time.time())
            ok = bool(self._acad_redraw(plan, last, command))
            if ok:
                self.reply("Өнгийг солилоо:\n" + "\n".join("• " + x for x in done) + ("\nСолиогүй:\n" + "\n".join("• " + x for x in left) if left else "") +
                           "\nӨөр өнгө бол \"" + f"delgees {want['walls'][0]} saaral bolgo" + "\" гэж бичээрэй.", speak="Ханын өнгийг солилоо.", raw=True)
        except jarvis_acad.AcadError as e:
            self.reply(f"Ханын өнгийг сольж чадсангүй: {e}")
        except Exception as e:
            log(f"acad_wall_paint: {type(e).__name__}: {e}")
            self.reply(f"Ханын өнгийг сольж чадсангүй: {type(e).__name__}: {e}")
        finally:
            if not ok:
                self._last_plan = last
            self._acad_job = None
            self.ui(lambda: self.set_hud("idle"))
        return ok

    def _acad_redraw(self, plan, last, command):
        """Зурсан иж бүрдлийг шинэ планаар шинэчилнэ: зөвхөн өөрчлөгдсөн хуудас солигдоно."""
        edit, first = dict(last, direct=True) if last.get("handles") else None, last.get("command", "")
        told = (command, (), True)
        if plan.get("purpose", "house") in jarvis_finish.HOME:
            return self._acad_pro(plan, "план, ханын дэлгээс", self._home_name(plan), edit=edit, elevations=True, asked=told, autofix=False,
                                  columns=self._acad_columns(first, plan["storey"] * 1000))
        food = jarvis_venue.is_public(plan)
        return self._acad_pro(plan, (jarvis_venue.GEN[plan["purpose"]] if food else "оффисын") + " интерьерийн зураг",
                              jarvis_venue.MN[plan["purpose"]] if food else "Оффисын интерьер", interior=True, edit=edit,
                              style=jarvis_arch.style_of(plan, first), asked=told, autofix=False)

    def _acad_elevations(self, command=""):
        """"haniin delgees garga": сүүлд зурсан (эсвэл нээлттэй JARVIS-ийн) планд өрөө бүрийн ханын дэлгээсийг нэмж,
        иж бүрдлийг шинэ зурагт гаргана. Нээлттэй зурагт хүрэхгүй."""
        if not self._last_plan or not self._last_plan.get("plan"):
            found = self._plan_from_open_drawing()
            if not found:
                self.reply("Дэлгээс гаргах план олдсонгүй. Эхлээд \"autocad deer 22x8 office interior zur, 15 ajiltan\" гэх мэтээр план зуруулаарай.")
                return
            self._last_plan = found
        have = [n for n in self._last_plan.get("layouts") or [] if "Дэлгээс" in n]
        if have and not self._has(command.lower(), ["дахин", "dahin", "шинээр", "shineer", "шинэ зураг", "shine zurag"]):
            if self._has(command.lower(), jarvis_elev.MAKE):
                self.reply("Ханын дэлгээс энэ зурагт аль хэдийн байна: " + ", ".join(have) + ". Шинэ зурагт бүтнээр нь гаргах бол \"delgeesiig shineer garga\" гэж бичээрэй.")
            else:
                self.reply("Дэлгээсийг яаж өөрчлөхийг ойлгосонгүй, тиймээс зургийг дахин зурсангүй. Жишээ: \"delgees 10 ongiig soli\", "
                           "\"delgees 10 nogoon bolgo\", \"hurliin oroonii hanand chuluu oruul\".")
            return
        plan, command = self._last_plan["plan"], self._last_plan.get("command", "")
        if "accent" not in plan and "wallart" not in plan:
            plan = dict(plan, wallart={"v": random.randrange(1000), "rooms": {}}, veneer=jarvis_veneer.auto(jarvis_arch.style_of(plan, command), plan.get("purpose")))
        plan = jarvis_finish.defaults(dict(plan), jarvis_arch.style_of(plan, command))     # материал, чимэглэл, гэрэлтүүлэг сонгоогүй бол өөрөө
        self._last_plan = {"plan": plan, "command": command, "time": time.time()}
        self.reply("Сүүлийн планаар өрөө бүрийн ханын дэлгээстэй иж бүрдлийг шинэ зурагт гаргаж байна...")
        if plan.get("purpose") == "office":
            self._acad_pro(plan, "оффисын интерьерийн зураг, ханын дэлгээс", "Оффисын интерьер", interior=True,
                           style=jarvis_arch.style_of(plan, command))
        elif jarvis_venue.is_public(plan):
            name = jarvis_venue.MN[plan["purpose"]]
            self._acad_pro(plan, f"{jarvis_venue.GEN[plan['purpose']]} интерьерийн зураг, ханын дэлгээс", name, interior=True,
                           style=jarvis_arch.style_of(plan, command))
        else:
            self._acad_pro(plan, "план, ханын дэлгээс", self._home_name(plan), elevations=True)

    def _acad_pro(self, plan, what, project, columns=None, edit=None, interior=False, style=None, elevations=False, asked=None,
                  autofix=True):
        """Мэргэжлийн план: шинэ зураг → загвар → A3 хуудас, штамп → PDF, DWG → шалгалт.
        AutoCAD-тай COM-оор холбогдож чадахгүй бол DXF файл гаргаж AutoCAD-д нээнэ.
        edit: өмнө зурсан зураг ({'dwg', 'out_dir', 'handles', 'layouts'}) — тэр файл дээрээ засна.
        asked: (хүсэлт, [дараагийн өөрчлөлт], засвар эсэх) — хянагч зургийг үүнтэй тулгана. autofix: хянагч планыг засаж болох эсэх."""
        def build(p):
            if interior:
                res = jarvis_interior.build_office(p, project=project, style=style)
                res["describe"] = jarvis_interior.describe(res)
                return res
            return jarvis_acadpro.build(p, project=project, columns=columns, elevations=elevations)
        return self._checked_run(plan, build, what, edit, asked or ("", (), False), autofix and asked is not None)

    def _checked_run(self, plan, build, what, edit, asked, autofix):
        """Хянагчаар шалгуулж (шаардлагатай бол засуулж) байж AutoCAD-д зурна, дараа нь богино дүн хэлнэ."""
        state, only = (edit or {}).get("state"), None
        if state and plan is not None:              # зурагт байгаатай нь тулгаад, зөвхөн өөрчлөгдсөн хуудсыг шалгаж, солино
            first, make = build(plan), build
            if jarvis_delta.usable(state, first):
                redo, renum, gone = jarvis_delta.changed(state, first)
                if not (redo or renum or gone):
                    self.reply("Энэ өөрчлөлтөөр зургийн аль ч хуудас өөрчлөгдөхгүй тул зурагт хүрсэнгүй.")
                    return False
                build = lambda p: first if p is plan else make(p)
                only = lambda r: jarvis_delta.changed(state, r)[0] if jarvis_delta.usable(state, r) else range(len(r["sheets"]))
                self.reply(f"{len(first['sheets'])} хуудаснаас {len(redo)} нь өөрчлөгдөнө, зөвхөн тэднийг шинэчилж байна...", speak="")
        try:
            out, off = self._check_drawing(plan, build, asked, autofix, only)
        except Exception as e:          # хянагч эвдэрсэн ч зураг зурагдана, харин "шалгасан" гэж хэлэхгүй
            log(f"checker: {type(e).__name__}: {e}")
            self.reply(f"⚠️ Хянагч ажиллаж чадсангүй ({type(e).__name__}). Зургийг хянагчгүйгээр зурж байна.")
            return self._acad_run(build(plan), what, edit=edit)
        res = out["res"]
        res["checks"] = list(res["checks"]) + [r[:3] for r in out["rows"]]
        if out["plan"] is not plan and self._last_plan is not None:
            self._last_plan["plan"] = out["plan"]
        self._acad_dxf = self._acad_part = None
        done = self._acad_run(res, what, edit=edit)
        if done or self._acad_dxf:
            self._check_report(out, res["checks"], off, self._last_plan.get("out_dir") if done and self._last_plan else self._acad_dxf, done, self._acad_part)
        return done

    # ---------- Хянагч (jarvis_check) ----------
    def _check_look(self, system, prompt, images, claude=""):
        """Хянагч AI-ийн нүд: зургуудыг Gemini-д үзүүлж хариуг буцаана. Бүх загвар бүтэлгүйтвэл Exception. claude="draw": эхлээд Claude, болохгүй бол Gemini."""
        import base64
        failed = None
        if claude and self._claude_ready(claude):
            try:
                return self._claude_call(claude, [{"role": "system", "content": system}, {"role": "user", "content": jarvis_claude.picture(prompt, images)}])
            except jarvis_claude.Error as e:
                failed = self._claude_failed(e)
        content = [{"type": "text", "text": prompt}] + [
            {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(b).decode()}} for b in images]
        messages = [{"role": "system", "content": system}, {"role": "user", "content": content}]
        last = failed or RuntimeError("Gemini түлхүүр алга")
        for provider, base, key, model in [a for a in self._ai_attempts(False) if a[0] == "gemini"][:3]:
            try:
                return self._chat_call(provider, base, key, model, messages, temperature=0.1)
            except urllib.error.HTTPError as e:
                body = getattr(e, "jarvis_body", "") or ""
                log(f"checker {model}: {e.code} {body[:200]}")
                last = RuntimeError(f"Gemini алдаа {e.code}" + (" (хязгаар хэтэрсэн)" if e.code == 429 else ""))
                if e.code in (401, 403):
                    break
            except Exception as e:
                log(f"checker {model}: {e!r}")
                last = e
        raise last

    def _check_eyes(self, text):
        """(jarvis_check.Eyes эсвэл None, хийгээгүй шалтгаан). Зураг илгээх зөвшөөрлийг зөвхөн нэг удаа асууна."""
        if not CONFIG.get("check_ai", True):
            return None, "off"
        if self._has((text or "").lower(), jarvis_check.SECRET_WORDS):
            return None, "secret"
        if not any(a[0] == "gemini" for a in self._ai_attempts(False)):
            return None, "nokey"
        if not CONFIG.get("check_ai_ok"):
            ok = self.ask_yes_no("JARVIS - хянагч AI", "Зураг зурах бүрт хуудсуудын зургийг Google Gemini руу илгээж, тусдаа AI-аар "
                                 "нүдээр шалгуулах уу?\n\nБичиг давхцсан, тавилга буруу, хүссэн зүйл дутуу эсэхийг хайна.\n"
                                 "Нууцтай төсөлд хүсэлтдээ \"нууц\" гэж бичвэл илгээхгүй. Дараа нь \"hyanagch ai untraa\" эсвэл "
                                 "Тохиргооноос унтрааж болно.\n\nҮүнийг дахин асуухгүй.")
            CONFIG["check_ai"] = CONFIG["check_ai_ok"] = bool(ok)
            save_config()
            if not ok:
                return None, "declined"
        return jarvis_check.Eyes(self._check_look, self._check_stage), ""

    def _check_stage(self, text):
        if self._acad_job:
            self._acad_job["stage"] = text
        self.ui(lambda: self.status_label.config(text="● " + text[:60], fg="#b48cff"))

    def _check_drawing(self, plan, build, asked, autofix=True, only=None):
        """Хуудсуудыг зурахаас өмнө шалгаж, шаардлагатай бол планыг ихдээ 2 удаа засна. (jarvis_check.run-ийн дүн, AI хийгээгүй шалтгаан)."""
        command, changes, is_edit = asked
        first = (self._last_plan or {}).get("command", "") if plan is not None else ""
        want = jarvis_check.wishes(command, self._has, changes, is_edit)
        ask = "\n".join([command, *changes])
        eyes, off = self._check_eyes(first + " " + ask)
        if only is None:
            self.reply("🔎 Хянагч хуудсуудыг шалгаж байна" + (", AI нүдээр харахад 1-4 минут болно..." if eyes else "..."), speak="")

        def fix(p, todo):
            text = ("An independent checker found these problems in the finished drawing. Fix ONLY these by changing the plan as little as "
                    "possible. Unless a problem below says otherwise, keep the outer size, floors, purpose, occupants and every existing "
                    "room with its exact name:\n- " +
                    "\n- ".join(todo[:8]))
            new = self._ai_plan(command or first, p, text)
            if new is None:
                return None
            for k in ("purpose", "occupants", "structure", "luxury"):      # AI хариундаа орхисон талбар өөрчлөлт биш
                if k in p:
                    new[k] = p[k]
            return jarvis_plan.repair(new)[0]
        can = autofix and off != "secret" and bool(self._ai_attempts(False))
        self.ui(lambda: self.set_hud("thinking"))
        return jarvis_check.run(plan, build, want, ask, eyes, fix if can else None, self._check_stage,
                                kinds=("missing",) if is_edit else jarvis_check.FIXABLE, only=only), off

    def _check_report(self, out, checks, off, folder, drawn=True, part=None):
        if part:
            text, full = jarvis_check.edit_report(out, checks, part["bad"], off, part["pages"])
            speak = ""
        else:
            text, speak, full = jarvis_check.report(out, checks, off, drawn)
        if folder:
            try:
                path = Path(folder) / "hyanagch.txt"
                path.write_text(full, encoding="utf-8")
                text += f"\nТайлан: {path}"
            except OSError as e:
                log(f"checker report: {e}")
        self.reply(text, speak=speak)

    def acad_check(self):
        """"zurgaa shalga": сүүлийн (эсвэл нээлттэй JARVIS-ийн) зургийг шалгана. Зурагт юу ч өөрчлөхгүй."""
        found = self._plan_from_open_drawing()
        if found and (not self._last_plan or os.path.normcase(found["dwg"]) != os.path.normcase(str(self._last_plan.get("dwg")))):
            self._last_plan = found
        last = self._last_plan
        if not last or not last.get("plan"):
            self.reply("Шалгах JARVIS-ийн зураг олдсонгүй. JARVIS-ийн зурсан DWG-ээ AutoCAD-д нээгээд дахин бичээрэй.")
            return
        plan, command = last["plan"], last.get("command", "")
        self._acad_job = {"stage": "хянагч зургийг шалгаж байна", "start": time.time()}
        try:
            interior = plan.get("purpose") == "office" and any("жагсаалт" in n for n in last.get("layouts", [])) or jarvis_venue.is_public(plan)
            elev = any("Дэлгээс" in n for n in last.get("layouts", []))

            def build(p):
                if interior:
                    return jarvis_interior.build_office(p, style=jarvis_arch.style_of(p, command))
                return jarvis_acadpro.build(p, elevations=elev)
            # Дараа нь хийсэн засварууд анхны хүсэлтийг өөрчилсөн байж болох тул хүсэлттэй нь тулгахгүй
            out, off = self._check_drawing(plan, build, ("", (), False), autofix=False)
            checks = list(out["res"]["checks"]) + [r[:3] for r in out["rows"]]
            if found:
                app, _ = jarvis_acad.connect(start=False)
                have = jarvis_acad.layout_names(jarvis_acad.active_document(app))
                lack = [n for n in last.get("layouts", []) if n not in have]
                checks.append(("fail" if lack else "pass", "JARVIS-ийн хуудсууд нээлттэй зурагт бүгд байгаа",
                               "алга: " + ", ".join(lack[:5]) if lack else f"{len(last.get('layouts', []))} хуудас"))
            self._check_report(out, checks, off, last.get("out_dir"))
            self.reply("Зураг өөрчлөгдөөгүй. JARVIS-ийн хадгалсан планаар шалгасан, таны гараар зурсан зүйлийг хараагүй.", speak="")
        except Exception as e:
            log(f"acad_check: {type(e).__name__}: {e}")
            self.reply(f"Шалгаж чадсангүй: {type(e).__name__}: {str(e)[:200]}. Зураг өөрчлөгдөөгүй.")
        finally:
            self._acad_job = None
            self.ui(lambda: self.set_hud("idle"))

    CLEAN_WORDS = ["давхц", "давхард", "давхарла", "davhts", "davhc", "davhard", "davharla", "davhtsaj"]
    CLEAN_WHAT = ["текст", "text", "tekst", "бичиг", "бичвэр", "bichig", "bichver", "хуучин зураг", "huuchin zurag", "үлдэгд", "uldegd"]

    @classmethod
    def _clean_request(cls, c):
        """"text davhtsaj baina", "huuchin zurag uldegdeliig tseverle": зурагт үлдсэн хуучин бичгийг арилгах хүсэлт."""
        has = lambda ws: any(w in c for w in ws)
        return has(cls.CLEAN_WHAT) and (has(cls.CLEAN_WORDS) or has(["үлдэгд", "uldegd"]) and has(["цэвэрл", "tseverl", "арилг", "arilg", "устга", "ustga"]))

    def acad_clean(self):
        """Засварын дараа хуучин текст, шугам шинэ дээрээ давхарласан бол арилгана. Шинээр юу ч зурахгүй, хэрэглэгчийн зурсанд хүрэхгүй."""
        found = self._plan_from_open_drawing()
        if found and (not self._last_plan or os.path.normcase(found["dwg"]) != os.path.normcase(str(self._last_plan.get("dwg")))):
            self._last_plan = found
        last = self._last_plan
        if not last or not last.get("plan") or not last.get("state"):
            self.reply("Цэвэрлэх JARVIS-ийн зураг олдсонгүй. JARVIS-ийн зурсан DWG-ээ AutoCAD-д нээгээд дахин бичээрэй.")
            return False
        self._acad_job = {"stage": "давхардсан бичгийг хайж байна", "start": time.time()}
        try:
            A, D, plan, state = jarvis_acad, jarvis_delta, last["plan"], last["state"]
            if plan.get("purpose") == "office" and any("жагсаалт" in n for n in last.get("layouts", [])) or jarvis_venue.is_public(plan):
                res = jarvis_interior.build_office(plan, style=jarvis_arch.style_of(plan, last.get("command", "")))
            else:
                res = jarvis_acadpro.build(plan, elevations=any("Дэлгээс" in n for n in last.get("layouts", [])),
                                           columns=self._acad_columns(last.get("command", ""), plan["storey"] * 1000))
            if not D.usable(state, res):
                self.reply("Энэ зургийг хуудсаар нь цэвэрлэх боломжгүй байна. Зураг өөрчлөгдөөгүй.")
                return False
            D.place(state, res)
            app, _ = A.connect()
            edit = dict(last, direct=True)
            doc = self._acad_edit_doc(app, edit)
            if not doc:
                self.reply("Зураг AutoCAD-д олдсонгүй. DWG-ээ нээгээд дахин бичээрэй.")
                return False
            A.draw(doc, [], zoom=False, dimsc=state["dimsc"], sweep=(D.handles(state), res["model"]))
            n = A.SWEPT[0]
            for sh in res["sheets"]:
                old = state["sheets"].get(D.title(sh))
                if old:
                    try:
                        n += A.sweep_sheet(doc, A.call(A.get(doc, "Layouts"), "Item", A.layout_name(old["name"])), sh, old["paper"])
                    except A.AcadError:
                        continue
            bad = [t for t in A.ISSUES if "устгах" in t]
            try:
                A.call(doc, "Regen", 1)
            except A.AcadError as e:
                log(f"regen: {e}")
            log(f"acad_clean: {n} арилгав, {len(bad)} болсонгүй {bad[:1]}")
            if n:
                A.call(doc, "Save")
                self.reply(f"Өмнөх засвараас үлдсэн {n} объектыг (бичиг, шугам) арилгаж, зургаа хадгаллаа. Таны өөрөө зурсан зүйл хэвээр."
                           + (f" Нөөц: {edit['backup']}" if edit.get("backup") else ""))
            elif not bad:
                self.reply("Давхардаж үлдсэн хуучин бичиг олдсонгүй, зураг өөрчлөгдөөгүй. Давхцсан хэвээр харагдвал дэлгэцийн зургийг нь явуулаарай.")
            if bad:
                self.reply(f"⚠️ {len(bad)} хуучин объектыг AutoCAD устгуулсангүй: {bad[0][:200]}")
            return bool(n)
        except Exception as e:
            log(f"acad_clean: {type(e).__name__}: {e}")
            self.reply(f"Цэвэрлэж чадсангүй: {type(e).__name__}: {str(e)[:200]}")
            return False
        finally:
            self._acad_job = None
            self.ui(lambda: self.set_hud("idle"))

    def _acad_edit_doc(self, app, edit):
        """Засах зургаа олно (нээлттэй эсвэл дискнээс нээнэ). Хэрэглэгч зөвшөөрөхгүй бол False, олдохгүй бол None."""
        dwg = edit.get("dwg")
        if not dwg or not edit.get("handles"):
            return None
        doc = jarvis_acad.find_document(app, dwg)
        if doc is None and os.path.exists(dwg):
            doc = jarvis_acad.open_file(app, dwg)
        if doc is None:
            return None
        if not edit.get("direct") and not self.ask_yes_no("JARVIS - AutoCAD засвар",
                               f"{dwg} зураг дээрээ засах уу?\n"
                               f"JARVIS-ийн өмнө зурсан {len(edit['handles'])} объект ба {len(edit.get('layouts', []))} хуудсыг "
                               "шинэ планаар солино. Таны өөрөө нэмж зурсан зүйл хэвээр үлдэнэ (JARVIS-ийн зурсан шугамыг "
                               "гараар өөрчилсөн бол тэр нь солигдоно).\nӨмнөх DWG-ийн нөөц хуулбар хадгална. "
                               "Загварын өөрчлөлт Ctrl+Z нэг дарахад буцна."):
            return False
        try:
            backup = Path(dwg).with_name(f"plan_nooc_{datetime.now().strftime('%H%M%S')}.dwg")
            shutil.copy2(dwg, backup)
            edit["backup"] = str(backup)
        except Exception as e:
            log(f"dwg backup: {e}")
        return doc

    @staticmethod
    def _acad_checks(res):
        return f"Шалгалт ({sum(c[0] == 'pass' for c in res['checks'])}/{len(res['checks'])} тэнцсэн):\n" + \
            jarvis_acadpro.checks_text(res["checks"])

    def _acad_run(self, res, what, edit=None):
        """Зураад үр дүнг хэлнэ. AutoCAD-ийн зураг үнэхээр өөрчлөгдсөн бол True."""
        out_dir = Path(edit["out_dir"]) if edit and edit.get("out_dir") else self._acad_out_dir()
        checks = self._acad_checks(res)
        part = None                 # хэсэгчилсэн засвар: {"redo", "renum", "state"}
        self._acad_part = None
        if not (edit and edit.get("state")):
            self.reply("AutoCAD-д холбогдож байна...")
        self.ui(lambda: self.set_hud("thinking"))
        try:
            app, _ = jarvis_acad.connect()
            doc = self._acad_edit_doc(app, edit) if edit else None
            if doc is False:
                self.reply("За, нээлттэй зурагт хүрсэнгүй.")
                return False
            if doc is None:
                if edit:
                    self.reply("Өмнөх зураг олдсонгүй, шинэ зураг дээр зурна.")
                edit = None
                out_dir = self._acad_out_dir()
                self._acad_dir = out_dir
                doc = jarvis_acad.new_document(app)
            elif jarvis_delta.usable(edit.get("state"), res):
                part = self._acad_part_of(doc, edit["state"], res)
            else:
                jarvis_acad.remove_layouts(doc, edit.get("layouts", []))
            split = jarvis_delta.splittable(res)
            todo = [res["sheets"][i] for i in part["redo"]] if part else res["sheets"]
            model = [o for sh in todo for o in sh["ops"]] if part else res["model"]
            groups = [jarvis_delta.title(sh) for sh in todo for _ in sh["ops"]] if split else None
            first_dim = next((o for o in model if o[0] == "dim"), None)
            dimsc = part["state"]["dimsc"] if part else float(first_dim[5]) if first_dim and len(first_dim) > 5 else jarvis_acad.DIM_SCALE
            sweep = None
            if edit:                # өмнөх засвар, Ctrl+Z-ийн дараа тэмдэглэлгүй үлдсэн хуучин зургийг цуг арилгана
                olds = [h for o in ((edit.get("state") or {}).get("sheets") or {}).values() for h in o["old"]]
                sweep = ([h for t, o in part["state"]["sheets"].items() if t in part["kept"] for h in o["model"]] if part else (), res["model"])
            n = jarvis_acad.draw(doc, model, layers=jarvis_acadpro.LAYERS, track=True, groups=groups, dimsc=dimsc if part else None,
                                 replace=part["erase"] if part else [*edit["handles"], *olds] if edit else (), zoom=not part, sweep=sweep)
            if part:                # дахин зурахгүй хуудсуудын хүрээ, штамп дээр давхарлаж үлдсэнийг ч арилгана
                for sh in res["sheets"]:
                    if jarvis_delta.title(sh) in part["kept"]:
                        try:
                            lay = jarvis_acad.call(jarvis_acad.get(doc, "Layouts"), "Item", jarvis_acad.layout_name(sh["name"]))
                            jarvis_acad.SWEPT[0] += jarvis_acad.sweep_sheet(doc, lay, sh, part["state"]["sheets"][jarvis_delta.title(sh)]["paper"])
                        except jarvis_acad.AcadError:
                            continue
            if res.get("rgb"):
                jarvis_acad.true_colors(doc, res["rgb"])
            made = dict(jarvis_acad.MADE)
            handles = list(jarvis_acad.CREATED)
            if part:
                handles += [h for t, o in part["state"]["sheets"].items() if t in part["kept"] for h in o["model"]]
            replaced = jarvis_acad.REPLACED[0]
            issues = list(jarvis_acad.ISSUES)
            planned = len(model)
            info = None
            if self._last_plan is not None:  # зургийн дотор хадгална: дараа нээсэн ч JARVIS танина
                info = {"plan": self._last_plan["plan"], "command": self._last_plan["command"], "handles": handles,
                        "layouts": [jarvis_acad.layout_name(sh["name"]) for sh in res["sheets"]]}
                jarvis_acad.save_plan_info(doc, info)
        except jarvis_acad.AcadError as e:
            if str(e) == jarvis_acad.LT_MSG:
                raise
            self._acad_dxf_fallback(res, out_dir, what, str(e), checks)
            if edit:
                self.reply("Нээлттэй зураг дээрх засвар дуусаагүй. Хагас зурагдсан бол Ctrl+Z нэг дарж буцаана уу.")
            return False
        if not n and model:
            self.reply(("AutoCAD шинэ зургийг зурсангүй. Өмнөх хуудсууд устсан байж магадгүй тул зургаа хадгалахгүй хаагаад дахин "
                        "нээгээрэй." + (f" Нөөц: {edit['backup']}." if edit.get("backup") else "") if edit else
                        "AutoCAD нэг ч объект зурсангүй.") + (f" Эхний алдаа: {issues[0][:200]}" if issues else ""))
            return False
        if self._acad_job:
            self._acad_job["stage"] = "хуудас, штампыг шинэчилж байна"
        if not part:
            self.reply(f"Загвар зурагдлаа ({n} объект). A3 хуудас, штамп бэлдэж байна...")
        state = None

        def note(out):              # DWG хадгалахын өмнө: хуудас бүрийн объектыг зурагт нь тэмдэглэнэ, дараагийн засвар үүгээр хийгдэнэ
            nonlocal state
            state = self._acad_state(res, part, made, out, dimsc) if split else None
            if info and state:
                jarvis_acad.save_plan_info(doc, dict(info, state=state, bad=self._acad_bad(res)))
        try:
            sheets = jarvis_acad.make_sheets(app, doc, res, out_dir, pdf=False, before_save=note,        # PDF зөвхөн "pdf garga" гэхэд
                                             **({"only": set(part["redo"]), "was": part["was"]} if part else {}))
        except jarvis_acad.AcadError as e:
            sheets = {"layouts": [], "pdf": [], "dwg": None, "errors": [str(e)], "facts": [],
                      "missing": [jarvis_acad.layout_name(sh["name"]) for sh in res["sheets"]]}
        issues += jarvis_acad.ISSUES
        if jarvis_acad.SWEPT[0]:
            log(f"acad edit: {jarvis_acad.SWEPT[0]} үлдэгдэл объект арилгав")
        for t in [t for t in issues if "устгах" in t][:3]:
            log(f"acad edit: {t}")
        if edit:
            edit["confirmed"] = True  # "Нээлттэй зураг дээр засах" товчийг дарсан
        if self._last_plan is not None:
            self._last_plan.update({"dwg": sheets.get("dwg"), "out_dir": str(out_dir), "handles": handles, "state": state,
                                    "bad": self._acad_bad(res), "layouts": list(sheets.get("layouts", []))})
            if info and sheets.get("dwg"):
                jarvis_acad.save_plan_info(None, dict(info, layouts=self._last_plan["layouts"], state=state, bad=self._last_plan["bad"]), sheets["dwg"])
            try:                                   # JARVIS дахин асаж, зураг хаалттай байсан ч "render hii" энэ планыг олно
                self.SAVED_PLAN.write_text(json.dumps({k: self._last_plan.get(k) for k in ("plan", "command")}, ensure_ascii=False), encoding="utf-8")
            except (OSError, TypeError, ValueError) as e:
                log(f"save plan: {e}")
        # Хуудасны тоог төлөвлөснөөр биш, AutoCAD-д үнэхээр үүссэнээр нь хэлнэ
        total, missing = len(res["sheets"]), list(sheets.get("missing", []))
        text = res.get("describe") or jarvis_acadpro.describe(res)
        if missing:
            text = re.sub(rf"(?<!\d){total} хуудас", f"{total} хуудаснаас {total - len(missing)} нь", text, count=1)
        res["checks"].append(("fail" if missing else "pass", "Төлөвлөсөн хуудас бүгд AutoCAD-д үүссэн",
                              f"{total - len(missing)}/{total}" + (f", дутуу: {', '.join(missing)}" if missing else "")))
        # Объект, хуудасны агуулгыг ч AutoCAD-ийн буцаасан тоогоор шалгана
        res["checks"].append(("warn" if n < planned else "pass", "Төлөвлөсөн объект бүр AutoCAD-д зурагдсан", f"{n}/{planned}"))
        thin = sheets.get("thin", [])
        if sheets.get("layouts"):
            res["checks"].append(("fail" if thin else "pass", "Хуудас бүр хүрээ, штамп, зурагтай", "дутуу: " + ", ".join(thin[:4]) if thin
                                  else f"{len(sheets['layouts'])} хуудас"))
        checks = self._acad_checks(res)
        if part:
            self._acad_part = {"pages": len(part["redo"]), "bad": edit.get("bad") or []}
            for f in sheets.get("facts", []):
                log(f"sheet: {f}")
            return self._acad_part_reply(res, part, sheets, issues, missing, thin, n, planned)
        if edit:
            lines = [f"Нээлттэй зураг дээрээ засварлалаа: JARVIS-ийн өмнөх {replaced} объектыг сольж, {n} объект зурлаа; "
                     + ("хуудсуудыг шинэчиллээ." if not missing else f"{total} хуудаснаас {total - len(missing)} нь шинэчлэгдлээ.")
                     + " Таны өөрөө зурсан зүйл хэвээр." + (f" Нөөц: {edit['backup']}" if edit.get("backup") else ""), text + "."]
        else:
            lines = [f"AutoCAD-д {what} зурлаа: {text}."]
        if missing:
            lines.append(f"⚠️ {len(missing)} хуудас үүссэнгүй: " + ", ".join(missing))
        if sheets["layouts"]:
            lines.append("Хуудас: " + ", ".join(sheets["layouts"]))
        if sheets["dwg"]:
            lines.append(f"DWG: {sheets['dwg']}  (PDF хэрэгтэй бол \"pdf garga\" гэж бичээрэй)")
        for e in sheets["errors"][:6]:
            lines.append("⚠️ " + e)
        if sheets.get("facts"):
            lines.append("Хуудасны баримт (алдаа гарвал энэ хэсгийг хуулж явуулаарай):")
            lines += ["  " + f for f in sheets["facts"]]
        if issues:
            lines.append(f"⚠️ {len(issues)} жижиг тохиргоо амжсангүй, эхнийх нь: {issues[0][:200]}")
        lines.append(checks)
        if self._last_plan and self._last_plan.get("plan"):
            tips = [t for t in jarvis_arch.review(self._last_plan["plan"]) if t[0] != "pass"]
            if tips:
                lines.append("Архитекторын зөвлөмж:\n" + jarvis_arch.review_text(tips))
            lines.append(jarvis_arch.OFFICE_NOTE if self._last_plan["plan"].get("purpose") in jarvis_acadpro.PUBLIC else jarvis_arch.NORM_NOTE)
        lines.append("Загвар (Model) бүхэлдээ нэг Undo-д орсон, Ctrl+Z нэг дарахад арилна.")
        bad = [c for c in res["checks"] if c[0] != "pass"]
        self._acad_last_status = lines[0]
        self.reply("\n".join(lines), speak=f"AutoCAD-д {what} зурлаа. {len(bad)} анхааруулга байна." if bad
                   else f"AutoCAD-д {what} зурлаа. Бүх шалгалт тэнцлээ.")
        self._remember("autocad", f"AutoCAD-д {what} зурсан ({out_dir})")
        if sheets["pdf"]:
            try:
                os.startfile(str(out_dir))
            except Exception:
                pass
        return True

    @staticmethod
    def _acad_bad(res):
        """Энэ зургийн анхааруулгууд: дараагийн засвар зөвхөн шинээр гарсныг нь хэлнэ."""
        return [[c[1], c[2]] for c in res["checks"] if c[0] != "pass"]

    @staticmethod
    def _acad_part_of(doc, state, res):
        """Нээлттэй зурагт юуг солих вэ. Гараар устгасан, Ctrl+Z-ээр буцаасан хуудсыг ч дахин зурна."""
        D = jarvis_delta
        D.place(state, res)
        redo, renum, gone = D.changed(state, res)
        tabs, old = set(jarvis_acad.layout_names(doc)), state["sheets"]
        for i, sh in enumerate(res["sheets"]):
            o = old.get(D.title(sh))
            if i not in redo and not (jarvis_acad.layout_name(o["name"]) in tabs and jarvis_acad.alive(doc, o["model"])):
                redo.append(i)
        redo.sort()
        moved = []
        for i in renum:
            sh = res["sheets"][i]
            o = old[D.title(sh)]
            if i not in redo:
                if jarvis_acad.rename_sheet(doc, o["name"], sh["name"], D.number(sh), o["paper"]):
                    moved.append(i)
                else:
                    redo.append(i)
        redo.sort()
        titles = [D.title(res["sheets"][i]) for i in redo]
        out = [old[t] for t in titles + gone if t in old]
        if gone:
            jarvis_acad.remove_layouts(doc, [jarvis_acad.layout_name(old[t]["name"]) for t in gone])
        return {"redo": redo, "renum": moved, "gone": gone, "state": state, "kept": {D.title(s) for s in res["sheets"]} - set(titles),
                "erase": [h for o in out for h in o["model"] + o["old"]],
                "was": {i: (old[t]["name"], old[t]["paper"]) for i, t in zip(redo, titles) if t in old}}

    @staticmethod
    def _acad_state(res, part, made, out, dimsc):
        """Зурагдсаны дараах тэмдэглэл. Дутуу зурагдсан хуудсыг дараагийн засвар дахин зурна (хээ нь хоосон)."""
        D, sheets, old = jarvis_delta, {}, part["state"]["sheets"] if part else {}
        for sh in res["sheets"]:
            t, name = D.title(sh), jarvis_acad.layout_name(sh["name"])
            if part and t in part["kept"]:
                sheets[t] = dict(old[t], name=sh["name"], num=D.number(sh))
                continue
            sheets[t] = D.entry(sh, made.get(t, []), out["handles"].get(name, []), old[t]["model"] if t in old else (), res.get("rgb"))
            if name in out.get("missing", []) + out.get("thin", []) or len(made.get(t, [])) < len(sh["ops"]):
                sheets[t]["sig"] = ""
        return {"dimsc": dimsc, "sheets": sheets}

    def _acad_part_reply(self, res, part, sheets, issues, missing, thin, n, planned):
        names = [jarvis_acad.layout_name(res["sheets"][i]["name"]) for i in part["redo"]]
        done = [x for x in names if x not in missing]
        rest = len(res["sheets"]) - len(names)
        lines = [f"Нээлттэй зураг дээрээ {len(done)} хуудас шинэчиллээ: {', '.join(done)}." if done else "Нээлттэй зургаа шинэчиллээ.",
                 f"Бусад {rest} хуудсыг дахин зураагүй" + (f" ({len(part['renum'])} хуудасны зөвхөн дугаар нь шилжсэн)." if part["renum"] else ".")]
        if part["gone"]:
            lines.append("Хэрэггүй болсон хуудсыг хассан: " + ", ".join(part["gone"]) + ".")
        if jarvis_acad.SWEPT[0]:
            lines.append(f"Өмнөх засвараас давхарлаж үлдсэн {jarvis_acad.SWEPT[0]} хуучин объектыг цуг арилгалаа.")
        stuck = [t for t in issues if t.startswith("хуучин объект")]
        if stuck:
            lines.append(f"⚠️ {len(stuck)} хуучин объектыг AutoCAD устгуулсангүй, бичиг давхцаж харагдаж магадгүй. \"text davhtsaj baina\" гэж бичвэл дахин арилгана. Алдаа: {stuck[0][:160]}")
        if missing:
            lines.append(f"⚠️ {len(missing)} хуудас үүссэнгүй: " + ", ".join(missing))
        if thin:
            lines.append("⚠️ Дутуу зурагдсан хуудас: " + ", ".join(thin[:4]))
        if n < planned:
            lines.append(f"⚠️ {planned} объектоос {n} нь зурагдлаа." + (f" Эхний алдаа: {issues[0][:200]}" if issues else ""))
        lines += ["⚠️ " + e for e in sheets["errors"][:6]]
        lines.append(f"DWG: {sheets['dwg']}" if sheets["dwg"] else "⚠️ DWG хадгалагдсангүй, AutoCAD дээрээ хадгална уу.")
        self._acad_last_status = lines[0]
        self.reply("\n".join(lines), speak=f"{len(done)} хуудсыг шинэчиллээ.")
        self._remember("autocad", lines[0])
        return True

    def _acad_dxf_fallback(self, res, out_dir, what, error, checks):
        """COM бүтэлгүйтвэл: бүх зургийг DXF болгож AutoCAD-аар нээнэ."""
        dxf = out_dir / "plan.dxf"
        jarvis_dxf.write(res, str(dxf))
        self._acad_dxf = str(out_dir)
        opened = False
        exe = (jarvis_acad.installs()["full"] or [None])[0]
        try:
            if exe:
                subprocess.Popen([exe, str(dxf)])
            else:
                os.startfile(str(dxf))
            opened = True
        except Exception as e:
            log(f"dxf open: {e}")
        self.reply(f"AutoCAD-ийг шууд удирдаж чадсангүй ({error[:200]}).\n"
                   f"Оронд нь {what}-ыг DXF файлаар гаргалаа: {dxf}" + (" , AutoCAD-д нээж байна." if opened else ".") +
                   "\nDXF-д хуудасны хүрээ, штамп загвар дээрээ масштабаараа байгаа. Хэвлэхдээ Window-оор сонгоно.\n"
                   + checks + "\n\"autocad shalga\" гэвэл холболтын аль алхам дээр зогссоныг хэлнэ.")
        self._remember("autocad", f"AutoCAD DXF {what} ({dxf})")

    ROOM_WORDS = ["өрөө", "uruu", "urou", "oroo", "room"]
    OTHER_KINDS = ["гейм", "geim", "game", "gaming", "ажилч", "ajilch", "байр", "bair", "вилла", "villa", "house", "хаус", "haus", "гэр!", "ger!"]

    def _acad_sized(self, command, c):
        """Хэмжээ хэлсэн ч барилгын төрлийг таньсангүй. Хүний тоо эсвэл интерьер хэлсэн том талбайг чимээгүй хоосон өрөө болгохгүй."""
        has = lambda ws: self._has(c, ws)
        w, d = jarvis_acad.parse_room(c)
        people = jarvis_interior.headcount(c)
        interior = has(jarvis_interior.INTERIOR_WORDS)
        if has(self.OTHER_KINDS):
            self._acad_house(command)
        elif has(self.ROOM_WORDS) or not (people or interior):
            self._acad_room(command)
        elif people and w * d >= 40:
            self.reply(f"Барилгын төрлийг таньсангүй. {people} хүн, {w:g}x{d:g} м гэснээр оффис гэж ойлголоо. Кофе шоп, ресторан, байшин бол "
                       "урьдчилж харах цонхыг хаагаад төрлийг нь бичээрэй.")
            self._acad_house(command + ", оффис")
        else:
            size = f"{w:g}x{d:g}"
            self.reply(f"Ямар барилгын интерьер вэ? Төрлийг нь хэлээгүй тул юу ч зураагүй. Жишээ: \"{size} office interior zur, 16 ajiltan\", "
                       f"\"{size} kofe shop interior zur, 35 suudal\". Зөвхөн хоосон өрөө бол \"{size} uruu zur\".")

    def _acad_room(self, command):
        w, d = jarvis_acad.parse_room(command.lower())
        one = jarvis_oneroom.request(command)
        plan = jarvis_oneroom.build(one) if one else jarvis_acad.room_plan(w, d)
        if one:
            self.reply(jarvis_oneroom.line(plan) + ". Тавилгатай хүсвэл өрөөг нь нэрлээрэй (жишээ: \"5x4 untlagiin oroo zur\").", speak="")
        cols = self._acad_columns(command, plan["storey"] * 1000)
        if cols and not self._acad_column_ok(cols):
            self.reply("За, зурсангүй.")
            return
        if not self.ask_yes_no("JARVIS - AutoCAD",
                               f"AutoCAD-д шинэ зураг нээгээд {w:g} x {d:g} м ({'дотор' if one else 'гадна'} хэмжээ) өрөөний план зурах уу?\n"
                               "Гадна хана 380 мм штрихтэй, хаалга, цонх, тэнхлэг, хэмжээс, хүснэгт, A3 хуудас, PDF.\n"
                               "Таны нээлттэй зурагт хүрэхгүй."):
            self.reply("За, зурсангүй.")
            return
        self._acad_pro(plan, f"{w:g}x{d:g} м өрөөний план", f"Өрөө {w:g}x{d:g} м", columns=cols, asked=(command, (), False), autofix=False)

    @staticmethod
    def _home_name(plan):
        """Штампын төслийн нэр. Засвар бүр ижил нэр бичнэ: нэр зөрвөл бүх хуудас өөрчлөгдсөнд тооцогдоно."""
        if plan.get("purpose") == "dormitory":
            return "Ажилчдын байр" + (f", {plan['occupants']} хүн" if plan.get("occupants") else "")
        floors = len(plan["levels"])
        if plan.get("solo"):
            return jarvis_oneroom.title(plan)
        if jarvis_condo.is_unit(plan):
            return jarvis_condo.title(plan)
        if plan.get("form"):
            return jarvis_form.MN[plan["form"]] + (f", {floors} давхар" if floors > 1 and plan["form"] != "mansard" else "")
        return f"{floors} давхар орон сууцны байшин" if floors > 1 else "Орон сууцны байшин"

    @staticmethod
    def _not_office(command):
        """"office bish, 2 davhar house" → "2 davhar house": үгүйсгэсэн "оффис" үгийг хасна."""
        return re.sub(r"(?i)\w*(?:off?ic|off?is|оффис|офис)\w*\s+(?:биш|bish|biw|bsh)\w*[,.]?\s*", "", command).strip() or command

    def _acad_house(self, command, start=None, edit=None, direct=False, change=None, label=None, elevations=False):
        command = self._not_office(command)
        tech = None
        if start is None and not self._has(command.lower(), jarvis_interior.OFFICE_WORDS) and not jarvis_venue.request(command) and jarvis_buildtech.wants_house(command, self._has):
            tech, command = command, jarvis_buildtech.drop_words(command)      # "karkas", "metal" үг сэндвич ханатай барилга болгохгүй
        if jarvis_acad.lt_only():
            raise jarvis_acad.AcadError(jarvis_acad.LT_MSG)

        cols = self._acad_columns(command, 3000)
        if cols and not direct and not self._acad_column_ok(cols):
            self.reply("За, зурсангүй.")
            return

        def render(plan, path):
            if plan.get("purpose") == "office" or jarvis_venue.is_public(plan):  # батлах цонхонд яг зурагдах тавилгын планыг харуулна
                return jarvis_interior.preview(plan, path, style=jarvis_arch.style_of(plan, command))
            return jarvis_acadpro.preview(jarvis_acadpro.build(plan, columns=cols), path, px=3)
        label = label or ("📐 Нээлттэй зураг дээр засах" if edit else "📐 AutoCAD-д зурах")
        got = self._plan_loop(command, draw_label=label, render=render, start=start, review=not direct, tech=tech,
                              fix=lambda p: self._office_finish(command, self._force_structure(command, p) or p, new=start is None))
        if not got:
            return
        plan, text, job = got
        if start is None and plan.get("purpose", "house") == "house":
            self.layout_turn.add(plan)
        asked = (change, (), True) if change else (command, tuple(self._plan_changes), False)
        self._remember(command, ("Оффисын план: " if plan.get("purpose") == "office" else
                                 jarvis_venue.MN.get(plan.get("purpose"), "Байшингийн план") + ": ") + text.splitlines()[0])
        keep = {k: v for k, v in (self._last_plan or {}).items() if k in ("dwg", "out_dir", "handles", "layouts", "state", "bad")} if edit else {}
        self._last_plan = dict(keep, plan=plan, command=command, time=time.time())
        floors = len(plan["levels"])
        if cols and "height" in cols["example"]:
            cols["spec"]["height"] = int(plan["storey"] * 1000)
            cols["example"].remove("height")
        interior = self._has(command.lower(), jarvis_interior.OFFICE_WORDS) and (
            self._has(command.lower(), jarvis_interior.INTERIOR_WORDS) or plan.get("purpose") == "office")
        if interior:
            style = jarvis_arch.style_of(plan, command)
            done = self._acad_pro(plan, "оффисын интерьерийн зураг", "Оффисын интерьер", edit=edit, interior=True, style=style,
                                  asked=asked)
            self._tell_products(done, plan)
            self.reply("Засвар шууд бичээрэй (жишээ: \"хурлын өрөөг томруул\", \"хананд хиймэл чулуу оруул\", \"гэрэлтүүлгийг тансаг болго\"). "
                       "PDF хэрэгтэй бол \"pdf garga\".", speak="")
            return done
        if jarvis_venue.is_public(plan):
            name = jarvis_venue.MN[plan["purpose"]]
            done = self._acad_pro(plan, f"{jarvis_venue.GEN[plan['purpose']]} интерьерийн зураг", name, edit=edit, interior=True,
                                  style=jarvis_arch.style_of(plan, command), asked=asked)
            self._tell_products(done, plan)
            self.reply("Засвар шууд бичээрэй (жишээ: \"" + ("агуулахыг томруул" if jarvis_shop.is_shop(plan) else "гал тогоог томруул") + "\"). PDF хэрэгтэй бол \"pdf garga\".", speak="")
            return done
        if plan.get("purpose") == "dormitory":
            project = self._home_name(plan)
        elif plan.get("purpose") == "office":
            project = "Оффисын барилга"
        else:
            project = self._home_name(plan)
        full = jarvis_house.is_full(plan, command)       # айлын байшин: дэлгээс, тавилга, ус, цахилгаантай бүрэн иж бүрдэл
        elev = elevations or self._has(command.lower(), jarvis_elev.WORDS) or any(plan.get(k) for k in ("accent", "decor", "light"))
        done = self._acad_pro(plan, ("өрөөний" if plan.get("solo") else "байрны" if jarvis_condo.is_unit(plan) else "байшингийн") + (" бүрэн иж бүрдэл" if full else " план"), project, columns=cols, edit=edit,
                              elevations=full or (elev and not jarvis_house.plan_only(command)), asked=asked)
        self._tell_products(done, plan)
        kind = (plan.get("tech") or {}).get("kind")
        if done and tech and kind:
            self.reply(f"Ханын хийц: {jarvis_buildtech.tech(kind)[0]}, {plan['wall'] * 1000:.0f} мм. Хийцийн бүрэн зураг, материалын тоо: \"hiitsiin zurag garga\". "
                       "Халаалтын кВт: \"dulaan aldagdal bod\"." + ("\n" + jarvis_technews.suggest(kind) if kind in jarvis_hybrid.TECH else ""), speak="", raw=True)
        self.reply("Зургийг засах бол шууд бичээрэй (жишээ: \"унтлагын өрөөнүүдийг 3 ортой болго\"), AutoCAD горимоос "
                   "гарах бол \"gar\" гэж бичнэ.", speak=False)
        return done

    STATUS_WORDS = ["байна уу", "bain uu", "baina uu", "bnuu", "bna uu", "дууссан", "duussan", "болсон уу", "bolson uu",
                    "хаана явж", "haana yavj", "яасан", "yasan", "ygd udaan", "удаан"]

    def _is_plan_edit(self, c):
        """AutoCAD горимд: зурсан план руу чиглэсэн өөрчлөлт мөн эсэх (үгийн жагсаалтаас өргөн)."""
        if re.search(r"\d+\s*[*xх]\s*\d+\s*(м|m|metr|метр)?\b.*(зур|zur)", c) or \
                self._has(c, ["шинээр", "shineer", "shine!", "шинэ!", "new"]):
            return False  # шинэ план
        if self._has(c, ["sketchup", "скетчап", "word", "excel", "paint", "blender", "youtube", "chrome", "google"]):
            return False
        if jarvis_planner.choice(c) and getattr(self, "_plan_variants", None):
            return True
        if self._last_plan and not jarvis_venue.is_public(self._last_plan["plan"]) and not re.search(r"\d\s*[*xх]\s*\d|\b(?:zur|зур)", c) and jarvis_plan.pass_request(c, self._last_plan["plan"]):
            return True         # "1.05 s 1.04 luu ark"
        if self._last_plan and not re.search(r"(?<!\w)(?:zur|зур)", c) and jarvis_oneroom.edit(c, self._last_plan["plan"]):
            return True         # "zuun hana gadna hana"
        room_ref = re.search(r"\b\d\.\d{2}\b", c)  # "2.06" — өрөөний дугаар
        return bool(room_ref) or (self._has(c, self.PLAN_EDIT_WORDS) and self._has(c, self.PLAN_THING_WORDS))

    PLAN_EDIT_WORDS = ["нэгтгэ", "negtge", "negteg", "нийлүүл", "niiluul", "нийлүүл", "хуваа", "huvaa", "устга", "ustga",
                       "арилга", "arilga", "оруул", "oruul", "нэмэ", "neme", "томсго", "tomsgo", "өргөсгө", "urgusgu",
                       "нарийсга", "nariisga", "урт", "urt", "богин", "bogin", "эргүүл", "erguul", "зас", "zas", "өөрчил", "uurchil", "oorchil", "нэм", "nem!", "nemj", "nemeh", "хас", "has!", "hasaj",
                       "хасах", "hasah", "томруул", "tomruul", "жижигрүүл", "jijigruul", "шилжүүл", "shiljuul", "соль",
                       "sol!", "solij", "болго", "bolgo", "дахин", "dahin", "байх ёсгүй", "baih yosgui", "биш", "bish"]
    PLAN_THING_WORDS = ["хаалг", "haalg", "цонх", "tsonh", "өрөө", "oroo", "uruu", "ugaalga", "угаалга", "шат", "shat",
                        "коридор", "koridor", "гал тогоо", "gal togoo", "хана", "ханы", "hana", "hani", "ор!", "or!", "шүршүүр", "shurshuur",
                        "dush", "душ", "жорлон", "jorlon", "план", "plan", "давхар", "davhar", "хурлын", "hurliin", "зураг", "zurag",
                        "агуулах", "aguulah", "заал", "zaal", "суудал", "suudal", "бар!", "bar!", "барын", "bariin"]

    def _acad_pdf(self):
        """Нээлттэй зургийн хуудсуудыг PDF болгоно (зөвхөн хэрэглэгч хүссэн үед)."""
        app, _ = jarvis_acad.connect(start=False)
        doc = jarvis_acad.active_document(app)
        try:
            full = str(jarvis_acad.get(doc, "FullName"))
        except jarvis_acad.AcadError:
            full = ""
        out_dir = os.path.dirname(full) if full and os.path.isabs(full) else str(self._acad_out_dir())
        names = None
        if self._last_plan and self._last_plan.get("dwg") and os.path.normcase(str(self._last_plan["dwg"])) == os.path.normcase(full):
            names = self._last_plan.get("layouts") or None
        self.reply("Хуудсуудыг PDF болгож байна...")
        files, errs = jarvis_acad.export_pdfs(app, doc, out_dir, names)
        msg = f"{len(files)} PDF хадгаллаа: {out_dir}" if files else "PDF гаргаж чадсангүй."
        if errs:
            msg += "\n" + "\n".join("⚠️ " + e for e in errs[:4])
        self.reply(msg)
        if files:
            try:
                os.startfile(out_dir)
            except Exception:
                pass

    def _plan_from_open_drawing(self):
        """AutoCAD-д нээлттэй зураг JARVIS-ийн зурсан бол түүний планыг уншина (JARVIS дахин асаасан ч)."""
        try:
            app, _ = jarvis_acad.connect(start=False)
            doc = jarvis_acad.active_document(app)
            info = jarvis_acad.load_plan_info(doc)
            if not info or "plan" not in info:
                return None
            info["dwg"] = str(jarvis_acad.get(doc, "FullName"))
            info["out_dir"] = os.path.dirname(info["dwg"])
            info["time"] = time.time()
            return info
        except Exception as e:
            log(f"plan from drawing: {e}")
            return None

    @staticmethod
    def _same_plan(a, b):
        """Хоёр план зурагт ижил гарах эсэх (AI хүсэлтийг ойлгоогүй буцаавал "засварлалаа" гэж хэлэхгүйн тулд)."""
        def key(p):
            p = jarvis_plan.repair(jarvis_plan.normalize(p))[0]
            return json.dumps([{k: p.get(k) for k in ("w", "d", "floors", "storey", "wall", "roof", "structure", "accent", "decor", "light", "deskled", "barseat", "zones", "lamps", "ceilings", "sconces", "wallart", "products", "style", "furn", "door_h", "facade", "tones", "paints", "papers", "carpets", "parquet", "veneer", "bare", "decks", "blind", "windows", "isle", "tech", "form", "yards", "party", "basement", "closet", "furnedit", "trend", "roomy", "adj")},
                               [[sorted(json.dumps(x, sort_keys=True, ensure_ascii=False) for x in lv[k]) for k in ("rooms", "openings")]
                                for lv in p["levels"]], [lv.get("passes") for lv in p["levels"]]], sort_keys=True, ensure_ascii=False)
        try:
            return key(a) == key(b)
        except Exception as e:
            log(f"same plan: {e}")
            return False

    def _finish_request(self, c):
        """Ханын өнгөлгөө, чимэглэл, гэрэлтүүлгийн хүсэлт бол задалсан нь, үгүй бол None."""
        return jarvis_finish.parse(c, lambda ws: self._has(c, ws))

    def _new_style(self, command, plan, new=True):
        """Шинэ зургийн хэв маяг: нэрлэсэн, эсвэл зургаас сурсан нь. Үгүй бол төрөлд нь (айл, оффис, бар, лаунж, кафе) тохирох, өмнөхөөсөө өөр хэв маяг, тавилга.
        new=False: аль хэдийн зурсан план. Хэв маяг нь бичигдээгүй хуучин зураг байсан хэвээрээ үлдэнэ."""
        if "style" in plan or "accent" in plan:
            return
        key, named = jarvis_arch.style_of(plan, command), jarvis_trend.named_style(command) is not None
        off = self._has(command.lower(), jarvis_modern.NO)          # "trendgui": "trend" гэдэг үг нь 2026 оны маягийг нэрлэсэн хэрэг биш
        named = named and not (off and key == jarvis_styles.HOME_NEW)
        if not named:
            key = self.my_styles.default(plan) or key
        if new and plan.get("purpose", "house") in jarvis_styles.POOLS:
            if not self._auto_style:                 # нэг хүсэлтийн бүх хувилбар нэг хэв маяг, нэг иж бүрдэл тавилгатай
                if not named and not key.startswith("my_"):
                    key = self.style_turn.next(plan, avoid=jarvis_styles.HOME_NEW if off else None)
                    chosen = "хэв маяг, өнгө, материал, тавилгыг бүгдийг нь 2026 оны чиг хандлагаар сонголоо." if key == jarvis_styles.HOME_NEW else f"{jarvis_arch.STYLES[key][0]} маягийг сонголоо."
                    self.reply(f"Хэв маяг нэрлээгүй тул {chosen} Өөрийг хүсвэл нэрийг нь хэлэх, эсвэл зурсны дараа \"hev mayagiig oor bolgo\" гэж бичээрэй.", speak="", raw=True)
                self._auto_style = (key, self.style_turn.add(key))
            key, plan["furn"] = self._auto_style
        plan["style"] = key

    def _office_finish(self, command, plan, new=True):
        """Шинэ интерьерийн зурагт ханын материал, чимэглэл, гэрэлтүүлгийг өгнө: нэрлэсэн бол тэр нь, үгүй бол хэв маягаар нь."""
        ruled = new and self.rules.items and "accent" not in plan and not self._has(command.lower(), jarvis_rules.OFF)       # хадгалсан дүрмээ зөвхөн шинэ зурагт
        used = []
        c = re.sub(r"\d+\s*[*xх]\s*\d+", " ", command.lower())
        picked = [r for r in map(self.ideas.get, jarvis_ideas.named(command.lower())) if r]
        if picked and "accent" not in plan:                      # "12x10 baishin zur, 5-r gal togootoi"
            jarvis_ideas.apply(plan, picked, whole=len(picked) == 1 and picked[0]["room"] not in jarvis_ideas.TONED)
        req = self._finish_request(c)
        self._new_style(command, plan, new)
        if new and plan.get("purpose", "house") in jarvis_harmony.HOME:              # том гал тогооны голд арал: "aralgui" гэвэл үгүй
            plan["isle"] = not self._has(c, jarvis_house.NO_ISLE)
            plan["roomy"] = True        # ширээ, сандлын ард гарцтай, ТВ цонхноос зайтай; хуучин зургийн тавилга хэвээр
            if "closet" not in plan and not self._has(c, ["намхан шүүг", "namhan shuug"]):       # хувцасны шүүгээ таазанд тулна; хуучин зурагт хэвээр
                plan["closet"] = True
            if "trend" not in plan:      # тавилгын хэлбэр, байрлал 2026 оных; сонгодог, уламжлалт маяг нэрлэвэл өөрийнхөөрөө
                plan["trend"] = jarvis_modern.wanted(plan.get("style"), c, self._has)
        if "facade" not in plan and plan.get("purpose", "house") == "house":       # гадна тал: нэрлэсэн өнгө, материал, эсвэл дотор хэв маягт нь тохируулна
            named = {k: v for k, v in jarvis_facade.parse(c, self._has).items() if k != "shape"} if self._has(
                c, jarvis_facade.WORDS + jarvis_facade.ROLE_WORDS[0][1]) else {}
            match = {"mongolian": "mongolian", "modern_classic": "classic", "soft_loft": "brick"}.get(plan.get("style"), jarvis_facade.DEFAULT)
            plan["facade"] = jarvis_facade.clean(dict({"style": match}, **named))
            if "windows" not in plan:                            # цонх нь гадна талынхаа хэв маягт таарна
                plan["windows"] = jarvis_window.auto(plan)
        if new and "windows" not in plan and "accent" not in plan and plan.get("purpose") in jarvis_styles.POOLS and plan.get("purpose") != "house":
            plan["windows"] = jarvis_window.indoor(plan)             # оффис, бар, кафе, кондо: цонх нь дотор хэв маягтаа таарна
        if plan.get("purpose") == "office" or jarvis_venue.is_public(plan) or req or self._has(c, jarvis_elev.WORDS) or jarvis_house.is_full(plan, command):
            jarvis_finish.defaults(plan, jarvis_arch.style_of(plan, command), req)      # айлд: "зөвхөн план" гээгүй бол
        bra, rest = jarvis_sconce.named(c, self._has)            # "лаан хэлбэртэй ханын гэрэлтэй"
        if plan.get("light") and "sconces" not in plan:          # ханын гэрэл зураг бүрт өөр
            plan["sconces"] = {"v": random.randrange(1000), "rooms": {}}
            if bra:
                new, why = jarvis_sconce.assign(plan, bra, [(q[2], q[3]) for q in jarvis_light.sconce_rooms(plan)])
                if new:
                    plan["sconces"] = new
                else:
                    self.reply(why + " Өөр төрлөөр зурна.", speak="", raw=True)
        want = jarvis_lamps.named(rest, lambda ws: self._has(rest, ws)) if plan.get("light") else None      # "ротан гэрэлтэй"
        if want and want["do"] == "set":
            plan["lamps"] = jarvis_lamps.assign(dict(plan.get("lamps") or {}), want, jarvis_light.lamp_places(plan), jarvis_cafe.is_food(plan))[0] or plan["lamps"]
        if plan.get("light") and "ceilings" not in plan:         # таазны загвар зураг бүрт өөр; "kesson taaztai" гэж нэрлэж болно
            got = None if jarvis_arch.CONCRETE_RE.search(c) else jarvis_ceiling.named(c, lambda ws: self._has(c, ws))      # "beton taaz hanatai" бол хэв маяг нь өөрөө
            plan["ceilings"] = jarvis_ceiling.fresh(random.randrange(1000), jarvis_arch.style_of(plan, command))
            if got:
                new, why = jarvis_ceiling.assign(plan, got, jarvis_light.design(plan))
                if new:
                    plan["ceilings"] = new
                else:
                    self.reply(why + " Өөр загвараар зурна.", speak="", raw=True)
        if ruled and "accent" in plan:
            used = jarvis_rules.wood(plan, self.rules.items)
        if "accent" in plan and "wallart" not in plan:           # ханын загвар зураг бүрт өөр; "numan hanatai" гэж нэрлэж болно
            plan["wallart"] = {"v": random.randrange(1000), "rooms": {}, "new": 2}
            style = jarvis_arch.style_of(plan, command)          # модны өнгө, хулсан хавтангийн гадаргуу, залгаас зураг бүрт өөр
            plan["veneer"] = jarvis_veneer.auto(style, plan.get("purpose"), plan.get("veneer"))
            for part in re.split(r"[,.;]", c):                   # "tsagaan tsars veneertei, zes zalgaastai hulsan havtantai"
                mod = jarvis_veneer.request(part, lambda ws, part=part: self._has(part, ws), new=True)
                if not mod:
                    continue
                plan["veneer"] = jarvis_veneer.assign(plan, mod, jarvis_render3d.PALETTE.get(style, jarvis_render3d.PALETTE["scandinavian"])["wood"])[0] or plan["veneer"]
            extra = [] if req and (req["add"] or "bamboo" in req["remove"]) else jarvis_veneer.surprise(plan)
            if self._has(c, jarvis_veneer.BAMBOO) and not (req and (req["add"] or "bamboo" in req["remove"])):
                extra = ["bamboo"]
            plan["accent"] = [*extra, *[v for v in plan["accent"] if v not in extra]]
            if extra == ["bamboo"]:
                plan["wallart"]["first"] = ["bamboo"]
            if req:
                plan["wallart"].update(first=[v.split(":")[0] for v in req["add"]], no=list(req["remove"]))
            got = None if jarvis_arch.CONCRETE_RE.search(rest) else jarvis_walls.named(rest, lambda ws: self._has(rest, ws))      # rest: "гуулин ханын гэрэлтэй" нь ханын загвар биш
            if got:
                new, why = jarvis_walls.assign(plan, got, self._plan_walls(plan), jarvis_elev.ceiling_z(plan))
                if new:
                    plan["wallart"] = new
                else:
                    self.reply(why + " Өөр загвараар зурна.", speak="", raw=True)
        if ruled:
            used += self._apply_rules(plan, jarvis_arch.style_of(plan, command), c, rest)
            used = jarvis_rules.merge(used)
            if used:
                self.reply("Таны дүрмээс энэ зурагт хэрэглэсэн:\n" + "\n".join(jarvis_rules.line(r) for r in used) + "\nХэрэглэхгүй бол командандаа \"duremgui\" гэж нэмээрэй.", speak="", raw=True)
        if self._picked and "accent" in plan:           # түрүүлж сонгосон бодит бараа
            self._use_products(plan, self._picked)
            self._picked = {}
        if "accent" in plan and not self._has(c, ["сайтгүй", "saitgui"]):
            self._auto_products(plan, jarvis_arch.style_of(plan, command), named=bool(req and req["add"]), new=new)
        if new and "accent" in plan and "papers" not in plan and plan.get("purpose", "house") in jarvis_harmony.HOME:      # унтлагын өрөө: орны ард хавтан, бусад хана обойтой
            got = jarvis_wallpaper.named(c, lambda ws: self._has(c, ws))
            if got != "no":
                jarvis_wallpaper.auto(plan, jarvis_arch.style_of(plan, command), random.randrange(1000))
            if isinstance(got, dict) and (got["key"] or got["color"]):
                plan["papers"] = jarvis_wallpaper.apply(plan, got, self._plan_walls(plan), jarvis_arch.style_of(plan, command))[0] or plan.get("papers") or {}
        for mod in (jarvis_parquet, jarvis_carpet) if new else ():      # "22x8 offis zur, 50x50 saaral drojtoi", "12x10 baishin zur, zig zag shaltai"
            want = mod.named(c, self._has) if mod.KEY not in plan else None
            if not want:
                continue
            got, why = mod.apply(plan, want, jarvis_arch.style_of(plan, command))
            if got:
                plan[mod.KEY] = got
                jarvis_parquet.give_way(plan, mod.KEY)
            if why:
                self.reply("\n".join(why), speak="", raw=True)
        if plan.get("purpose", "house") in jarvis_harmony.HOME:      # "12x10 baishin zur, nogoon gal togootoi"; планд аль хэдийн байгаа сонголт давуу
            tones = {**(jarvis_harmony.request(c, lambda ws: self._has(c, ws), new=True) or {}), **jarvis_harmony.clean(plan.get("tones"))}
            if tones:
                plan["tones"] = tones
                jarvis_harmony.Store(DATA_DIR).put(plan, tones)
        want = jarvis_palette.named(command.lower()) if new else None      # "12x10 baishin zur, gal togoo n 2-r zohitsoloor". Хэлээгүй бол JARVIS өөрөө зохионо
        if want:
            r = self.palettes.get(want["id"]) if "id" in want else self.palettes.add(want["parts"])
            if r:
                self._palette_put(plan, r, want["room"])
                self.reply(f"{jarvis_harmony.ROOM_MN[self._palette_zone(plan, want['room'])].capitalize()}д {jarvis_palette.line(r)} гэсэн зохицлыг хэрэглэнэ.", speak="", raw=True)
            else:
                self.reply(f"{want['id']}-р зохицол алга, өнгийг өөрөө зохиолоо.", speak="", raw=True)
        return plan

    @staticmethod
    def _use_products(plan, got, auto=False):
        """Сонгосон барааг планд өгнө. Хавтан: нэг хана (ХӨ-11), чулуу: ХӨ-5. Хэрэглэгч будаг нэрлэсэн бол чимэглэлийн
        шавардлагын оронд хуурай ханыг бүгдийг нь будна. auto: JARVIS өөрөө сонгосон, эхний материалын дараа жагсаана."""
        if "paint" in got and not auto and got["paint"].get("color") != jarvis_wallpaint.main_color(plan):       # өнгөө нэрлэсэн: бүх хана тэр өнгөөр
            plan["paints"] = {"v": 0, "rooms": {}}
        plan["products"] = {**(plan.get("products") or {}), **got}
        if not auto:
            plan["mine"] = [*(plan.get("mine") or []), *got]
        acc = list(plan.get("accent") or [])
        if "board" in got and not any(v.split(":")[0] == "panel" for v in acc):
            acc.insert(1 if auto else 0, "panel")
        if "stone" in got and not any(v.split(":")[0] == "stone" for v in acc):
            acc = ["stone"] + [v for v in acc if v != "artstone"]        # бодит чулуун хавтан ерөнхий "хиймэл чулуу"-г орлоно
        if "paint" in got and not auto:
            acc = [v for v in acc if v.split(":")[0] != "plaster"]
        plan["accent"] = acc
        mine = [m for k, m in (("board", "panel"), ("stone", "stone")) if k in got and not auto]
        if mine and plan.get("wallart"):                       # хэрэглэгчийн сонгосон хавтан загвараас түрүүнд хана авна
            plan["wallart"] = jarvis_walls.clean(dict(plan["wallart"], first=mine + list(plan["wallart"].get("first") or [])))
        return plan

    def _catalog(self):
        if self._shops is None:
            self._shops = jarvis_catalog.Catalog(DATA_DIR)
        return self._shops

    def _auto_products(self, plan, style, named=False, new=False):
        """Хадгалсан дэлгүүрүүдээс бодит материалыг асуухгүйгээр сонгож планд өгнө. Сайт унасан ч зураг зогсохгүй."""
        # named: хэрэглэгч материалаа нэрлэсэн бол өөр онцлох материал нэмэхгүй, зөвхөн будаг, шал
        # wallart: онцлох ханыг загварууд (jarvis_walls) эзэлнэ; хавтан (jarvis_fronts) шинэ зурагт загвар оноогоогүй өрөөний хананд л орно
        kinds = ([] if named or plan.get("wallart") else ["board", "stone"]) + ([] if style in jarvis_styles.CONCRETE else ["paint"]) + (["floor"] if plan.get("purpose") == "office" or jarvis_house.is_full(plan) else [])
        kinds = [k for k in kinds if k not in (plan.get("products") or {}) and not (k == "stone" and "marble" in (plan.get("accent") or []))]
        if not kinds:
            self._auto_fronts(plan, style)
            self._auto_paint(plan, style)
            if new:
                self._auto_furniture(plan, style, new)
            return
        self.reply("Дэлгүүрүүдийн сайтаас материал сонгож байна (эхний удаад 1-2 минут)...", speak="")
        try:
            got, errors = self._catalog().auto(kinds, style)
            self._use_products(plan, got, auto=True)
            self._fit_products(plan)
            more = self._auto_fronts(plan, style, wall=new and not named and style not in jarvis_styles.CONCRETE)
            self._auto_paint(plan, style)
            more += self._auto_furniture(plan, style, new)
            errors = list(dict.fromkeys(errors + more))
            for e in errors:
                log(f"catalog: {e}")
            if errors:
                self.reply("⚠️ Материал хайхад: " + "; ".join(errors[:4]) + ".", speak="", raw=True)
        except Exception as e:
            log(f"auto products: {type(e).__name__}: {e}")
            self.reply(f"⚠️ Сайтаас материал сонгож чадсангүй ({type(e).__name__}). Ерөнхий нэрээр зурна.", speak="")

    def _auto_fronts(self, plan, style, wall=False, only=None):
        """Гал тогоо, тавилгын нүүрэнд b2b-f.mn-ийн бодит хавтан: зохиосон өнгөтэй нь хамгийн ойрыг. wall: загваргүй үлдсэн өрөөний нэг хананд тавилгын хавтангаа давтана."""
        try:
            if plan.get("purpose") in jarvis_harmony.HOME:
                plan["tones"] = jarvis_harmony.Store(DATA_DIR).get(plan) or plan.get("tones") or {}
            got, errors = jarvis_fronts.fill(self._catalog(), plan, style, self._plan_walls(plan), only)
            if got:
                plan["products"] = {**(plan.get("products") or {}), **got}
            cab = (plan.get("products") or {}).get("cab")
            if wall and plan.get("wallart") and cab and "board" not in plan["products"]:
                self._use_products(plan, {"board": dict(cab, goal="")}, auto=True)
                self._fit_products(plan)
            return errors
        except Exception as e:                     # хавтан олдоогүй ч зураг зогсохгүй
            log(f"fronts: {type(e).__name__}: {e}")
            return ["гал тогоо, тавилгын хавтан сонгож чадсангүй, ерөнхий өнгөөр зурлаа"]

    def _auto_paint(self, plan, style):
        """Ханын будгийн өнгө: байшин, өрөө бүрд өөр, тавилгатайгаа зохицсон (jarvis_wallpaint). Өмнө сонгосон бол хэвээр."""
        if plan.get("paints") or not (plan.get("products") or {}).get("paint") or "spsamhwa.com" not in {r["site"] for r in self._catalog().links()}:
            return
        plan["tones"] = jarvis_harmony.Store(DATA_DIR).get(plan)
        jarvis_wallpaint.choose(plan, style)

    def _auto_furniture(self, plan, style=None, new=True):
        """Буйдан, сандал, ширээнд дэлгүүрийн бараа: хэмжээ нь зурсан байрандаа багтах, айлд өнгө нь зохицохыг шалгасан. Алдааны жагсаалт."""
        if not new and jarvis_furnish.home(plan):          # хуучин айлын зургийн тавилга хэрэглэгч хүсээгүй бол хэвээр
            return []
        kinds = [k for k in jarvis_catalog.FURN if k not in (plan.get("products") or {})]
        got, errors, lost = jarvis_furnish.auto(self._catalog(), plan, kinds, style)
        if got:
            plan["products"] = {**(plan.get("products") or {}), **got}
        return errors + ([f"хэмжээ, өнгө нь таарах бараа дэлгүүрүүдэд олдоогүй тул өөрөө зурлаа: {', '.join(lost)}"] if lost else [])

    def _fit_products(self, plan):
        """Тохирох хана олдоогүй барааг планаас хасна: зурагт байхгүй зүйлийг "сонгосон" гэж хэлэхгүй. Хассаны нэрс."""
        have = plan.get("products") or {}
        walls = self._plan_walls(plan)
        ceil, codes = jarvis_elev.ceiling_z(plan), {"Ш-1"}
        for t in walls:
            codes |= {k for k, v in jarvis_elev.quantities(t["wall"], t["wet"], ceil, t.get("mat")).items() if v > 0}
        if any(k in jarvis_catalog.FURN for k in have) and jarvis_furnish.drawn(plan):
            codes |= {jarvis_catalog.CODE[k] for k in jarvis_interior.bought(plan, jarvis_interior.plan_slots(plan))}
        lost = [k for k in have if jarvis_catalog.CODE[k] not in codes]
        if lost:
            plan["products"] = {k: v for k, v in have.items() if k not in lost}
            gone = {{"board": "panel", "stone": "stone"}.get(k) for k in lost}
            plan["accent"] = [v for v in plan.get("accent") or [] if v not in gone]
        return [jarvis_catalog.KIND_MN[k] for k in lost]

    def _tell_products(self, done, plan):
        """Зурагдсаны дараа: ямар бараа, хаанаас сонгосон, хэрхэн солих."""
        rows = jarvis_catalog.report(plan) if done else []
        shades = jarvis_wallpaint.text(plan) if rows else []
        if shades:
            rows += ["Ханын өнгө:"] + ["• " + t for t in shades] + ["Өөр болгох: \"haniin budgiin ongiig oor bolgo\", \"untlagiin oroonii haniig nogoon bolgo\"."]
        if rows:
            self.reply("Материалыг дэлгүүрүүдийн сайтаас сонголоо:\n" + "\n".join(rows) + "\n" + self.SWAP_HINT, speak="Материалыг сонголоо.", raw=True)
            self._tell_cost(plan)

    def _tell_cost(self, plan):
        """Сонгосон барааны урьдчилсан дүн. Бодож чадаагүй ч зураг зурсан ажил хэвээр."""
        try:
            self.reply(jarvis_cost.text(plan, jarvis_cost.areas(plan)) + "\n" + jarvis_cost.HINT, speak="", raw=True)
        except Exception as e:
            log(f"cost: {type(e).__name__}: {e}")

    def cost_command(self, command, want):
        """Материалын дүн бодох ("cost"), багасгах, дүнд багтаах ("cheaper"), нэг барааны үнийг засах ("price")."""
        K, CT = jarvis_cost, jarvis_catalog
        try:
            found = self._plan_from_open_drawing() or self._last_plan
            plan = (found or {}).get("plan")
            have = CT.clean((plan or {}).get("products"))
            if not have:
                self.reply("Үнийг нь бодох бараа алга: дэлгүүрээс материал сонгосон JARVIS-ийн зураг хэрэгтэй. "
                           "Зургаа AutoCAD-д нээгээд, эсвэл \"egger havtan hanand oruul\" гэж бараа сонгуулаад дахин бичээрэй.")
                return
            kind = want["kind"] = jarvis_furnish.resolve(want.get("kind"), plan)
            if kind == "furn" and any(k in CT.FURN for k in have) and want["do"] != "price":
                pass
            elif kind and kind not in have:
                self.reply(f"Энэ зурагт дэлгүүрээс сонгосон {CT.KIND_MN[kind]} алга. Сонгосон нь: " + ", ".join(CT.KIND_MN[k] for k in have) + ".")
                return
            if want["do"] == "price":
                new = dict(have[kind], price=want["amount"], own="1", unit=want["unit"] or have[kind]["unit"])
                if self.acad_finish_edit(command, products={kind: new}, swap=True):
                    self._tell_cost(self._last_plan["plan"])
                return
            shops, areas = self._catalog(), K.areas(plan)
            have, errors = K.fill(shops, have)
            before = K.lines(have, areas)
            if want["do"] == "cost":
                self.reply(K.text(dict(plan, products=have), areas) + "\n" + K.HINT, speak="Материалын дүнг бодлоо.", raw=True)
                return
            self.reply("Хямд хувилбарыг дэлгүүрүүдээс хайж байна, 1-2 минут болж магадгүй...", speak="Хямд хувилбар хайж байна.")
            self.ui(lambda: self.set_hud("thinking"))
            got, more = K.cheaper(shops, plan, have, areas, jarvis_arch.style_of(plan, found.get("command", "")), kind, want.get("limit"))
            errors += more
            if errors:
                self.reply("⚠️ " + "; ".join(list(dict.fromkeys(errors))[:4]) + ".", speak="", raw=True)
            if not got:
                self.reply(K.verdict(before, before, kind, want.get("limit")) + "\n" + K.text(dict(plan, products=have), areas), raw=True)
                return
            if not self.acad_finish_edit(command, products={**have, **got}, swap=True):
                return
            plan = self._last_plan["plan"]
            areas = K.areas(plan)
            now = CT.clean(plan.get("products"))
            self.reply(K.verdict(before, K.lines(now, areas), kind, want.get("limit")) + "\n" + K.swaps(have, now) + "\n" + K.text(plan, areas) +
                       "\nСольсон барааны өнгө, хээг дэлгүүр дээр нь үзээрэй.", speak="Материалын дүнг багасгалаа.", raw=True)
        except Exception as e:
            log(f"cost: {type(e).__name__}: {e}")
            self.reply(f"Үнийн дүнг бодож чадсангүй: {type(e).__name__}: {e}")
        finally:
            self.ui(lambda: self.set_hud("idle"))

    SWAP_HINT = ("Солих бол: \"гал тогооны хавтанг өөр болго\", \"тавилгын хавтан харуул\", \"өөр хавтан санал болго\", \"өөр сандал санал болго\", \"будгийг Noroo болго\", \"будгийн өнгийг саарал болго\".\n"
                 "Үнэ, үлдэгдэл, өнгө найруулах эсэхийг захиалахын өмнө дэлгүүрээс нь лавлаарай.")

    NO_FRONTS = "Энэ хавтанг тавих гал тогоо, тавилга одоогийн зурагт алга. Эхлээд байшин, оффисын зургаа зуруулаарай."

    @staticmethod
    def _toned(plan):
        """Планыг өнгөний хадгалсан сонголттой нь."""
        return dict(plan, tones=jarvis_harmony.Store(DATA_DIR).get(plan) or plan.get("tones") or {}) if plan.get("purpose") in jarvis_harmony.HOME else plan

    def material_command(self, command, want):
        """Дэлгүүрийн холбоос нэмэх, хасах; материал хайх; сонгосныг зурагт оруулах, солих."""
        CT, shops = jarvis_catalog, self._catalog()
        do = want["do"]
        try:
            if do == "links":
                self.reply(CT.links_text(shops.links()), speak="Дэлгүүрийн жагсаалт.", raw=True)
                return
            if do == "add":
                self.reply(f"{want['site']}-ийг нэмээд, уншиж болох эсэхийг шалгаж байна...", speak="")
                self.reply(shops.add(want["url"]), raw=True)
                return
            if do == "remove":
                self.reply(f"{want['site']}-ийг жагсаалтаас хаслаа." if shops.remove(want["site"]) else f"{want['site']} жагсаалтад алга.")
                return
            if do == "search":
                self.reply("Сайтуудаас хайж байна, 1-2 минут болж магадгүй...", speak="Материал хайж байна.")
                self.ui(lambda: self.set_hud("thinking"))
                last = self._last_plan or {}
                want = dict(want, kind=jarvis_furnish.resolve(want["kind"], last.get("plan")))
                style = jarvis_arch.style_of(last.get("plan"), last.get("command", ""))
                res = jarvis_fronts.choices(shops, last.get("plan"), style, want["role"], want) if want.get("role") else shops.search(want, style=style)
                if last.get("plan") and jarvis_furnish.drawn(last["plan"]) and want["kind"] in CT.FURN:
                    sl = jarvis_interior.plan_slots(last["plan"])
                    if want["kind"] in sl:           # өрөөнд нь багтахыг жагсаалтын эхэнд
                        rows = CT.narrow(shops.rows({want["kind"]}, want.get("site"), want.get("url"))[0], want)[0]
                        best = jarvis_furnish.options(shops, last["plan"], want["kind"], rows, sl, want=2, style=style)[0]
                        res["rows"] = (best + [r for r in res["rows"] if r["url"] not in {b["url"] for b in best}])[:6]
                    for r in res["rows"]:
                        r["note"] = jarvis_furnish.fits(last["plan"], want["kind"], r, sl) or jarvis_furnish.note(want["kind"], r, sl[want["kind"]]["n"])
                self._materials, self._lamps_at, self._ceil_at, self._sconce_at, self._walls_at, self._veneer_at = res["rows"], 0, 0, 0, 0, 0
                self.reply(CT.text(res, want), speak=f"{len(res['rows'])} бараа олдлоо." if res["rows"] else "Тохирох бараа олдсонгүй.", raw=True)
                return
            if do == "clear":
                self._picked = {k: v for k, v in self._picked.items() if want["kind"] and k != want["kind"]}
                self.acad_finish_edit(command, products=want["kind"] or "all")
                return
            found = self._last_plan or self._plan_from_open_drawing()
            style = jarvis_arch.style_of(found.get("plan"), found.get("command", "")) if found else jarvis_arch.DEFAULT_STYLE
            if do == "pick":
                if not 1 <= want["n"] <= len(self._materials):
                    self.reply(f"Жагсаалтад 1-ээс {len(self._materials)} хүртэл дугаар байна.")
                    return
                row = self._materials[want["n"] - 1]
                if row["kind"] in jarvis_fronts.ROLES and (not found or row["kind"] not in jarvis_fronts.needs(found["plan"], self._plan_walls(found["plan"]))):
                    self.reply(self.NO_FRONTS)
                    return
                row, err = jarvis_fronts.own(shops, row, row["kind"], self._toned(found["plan"])) if row["kind"] in jarvis_fronts.ROLES else shops.detail(row)
                if row["kind"] == "paint":
                    keep = "" if want["color"] or not found else jarvis_wallpaint.main_color(found["plan"])       # өнгөө хэлээгүй бол зургийн өнгө хэвээр
                    row["color"] = keep or (shops.color(style, code=want["color"])[0] if row["brand"] == "Samhwa" or want["color"] else "")
                if row["kind"] in CT.FURN and found:
                    if jarvis_furnish.home(found["plan"]) and not row.get("color") and jarvis_furnish.shade(row):
                        row["color"] = "#" + jarvis_furnish.shade(row)[1]         # рендерт барааны өнгөөр
                    why = jarvis_furnish.fits(found["plan"], row["kind"], row) if jarvis_furnish.drawn(found["plan"]) else "нэг өрөөний зурагт дэлгүүрийн тавилга хараахан тавьдаггүй"
                    if why:
                        self.reply(f"{row['name']}: {why}. Зураг өөрчлөгдөөгүй.")
                        return
                    row["note"] = jarvis_furnish.note(row["kind"], row, jarvis_interior.plan_slots(found["plan"])[row["kind"]]["n"])
                got, errors = CT.clean({row["kind"]: row}), [err] if err else []
            else:
                now = ((found or {}).get("plan", {}).get("products") or {}).get("paint")
                if want.get("role"):
                    if not found or want["role"] not in jarvis_fronts.needs(found["plan"], self._plan_walls(found["plan"])):
                        self.reply(self.NO_FRONTS)
                        return
                    self.reply("Хавтанг b2b-f.mn-ээс сонгож байна...", speak="")
                    plan = self._toned(found["plan"])
                    res = jarvis_fronts.choices(shops, plan, style, want["role"], want)
                    errors = res["errors"] + (["ийм өнгөтэй хавтан олдсонгүй, ойролцоог авлаа"] if res["loose"] else [])
                    row, err = jarvis_fronts.own(shops, res["rows"][0], want["role"], plan) if res["rows"] else (None, "")
                    got, errors = CT.clean({want["role"]: row}) if row else {}, errors + ([err] if err else [])
                elif want["kind"] == "dtable" and not (found and jarvis_furnish.home(found["plan"])):
                    self.reply("Хоолны ширээг дэлгүүрийн бараагаар зөвхөн байшин, орон сууцны зурагт оруулдаг. \"hoolnii shiree hai\" гэвэл үнэ, холбоосыг нь харуулъя.")
                    return
                elif want["kind"] in CT.FURN or want["kind"] == "furn":
                    if not found or not jarvis_furnish.drawn(found["plan"]):
                        self.reply("Тавилга сонгох байшин, оффис, кофе шоп, рестораны зураг алга. Эхлээд зургаа зуруулаарай.")
                        return
                    self.reply("Тавилгыг дэлгүүрүүдээс сонгож байна, 1-2 минут болж магадгүй...", speak="")
                    kinds = None if want["kind"] == "furn" else [jarvis_furnish.resolve(want["kind"], found["plan"])]
                    got, errors, lost = jarvis_furnish.auto(shops, found["plan"], kinds, style)
                    errors = list(dict.fromkeys(errors)) + ([f"тохирох хэмжээтэй нь олдсонгүй: {', '.join(lost)}"] if lost else [])
                elif want["kind"] == "paint" and now and not want["brand"]:          # зөвхөн өнгийг нь солино
                    color, err = shops.color(style, want["colors"], want["color"])
                    got, errors = CT.clean({"paint": dict(now, color=color)}) if color else {}, [err] if err else []
                else:
                    self.reply("Сайтаас сонгож байна...", speak="")
                    got, errors = shops.auto([want["kind"] or "board"], style, want)
            if errors:
                self.reply("⚠️ " + "; ".join(errors[:4]) + ".", speak="", raw=True)
            if not got:
                self.reply("Тохирох бараа олдсонгүй. Зураг өөрчлөгдөөгүй.")
                return
            if not found:
                self._picked.update(got)
                self.reply("Сонголоо, гэхдээ одоо зурсан зураг алга. Дараагийн оффис, кофе шоп, рестораны зурагт орно:\n" +
                           "\n".join(CT.report({"products": got})), raw=True)
                return
            only = all(k in CT.FURN or k in jarvis_fronts.ROLES for k in got)
            if self.acad_finish_edit(command, products=got, swap=only) and only:
                plan = self._last_plan["plan"]
                now = {k: r for k, r in CT.clean(plan.get("products")).items() if k in got}
                self.reply(("Сонгосон хавтан:\n" if any(k in jarvis_fronts.ROLES for k in got) else "Сонгосон тавилга:\n") + "\n".join(CT.report({"products": now})), speak="Сонголоо.", raw=True)
                self._tell_cost(plan)
        except CT.CatalogError as e:
            self.reply(str(e))
        except Exception as e:
            log(f"material: {type(e).__name__}: {e}")
            self.reply(f"Материалын ажил болсонгүй: {type(e).__name__}: {e}")
        finally:
            self.ui(lambda: self.set_hud("idle"))

    def goods_command(self, command, want):
        """Facebook дэлгүүрийн барааг хэрэглэгчийн бичсэн, хуулсан зараас жагсаалтад нэмэх."""
        CT, shops = jarvis_catalog, self._catalog()
        try:
            pages = [r for r in shops.links() if CT.is_social(r["site"])]
            url = want["url"] or next((r["url"] for r in pages if r["site"].split("/")[-1] in command.lower()), pages[0]["url"] if len(pages) == 1 else None)
            if not url:
                self.reply("Аль хуудасных вэ? Хаягтай нь бичээрэй: \"https://facebook.com/miniibaishin baraa nem: Egger H1180 хавтан 165,000₮\".")
                return
            text = CT.goods_text(command, url)
            if not text:
                if want["url"]:
                    self.reply(shops.add(url), raw=True)
                self.ui(self.suppliers_dialog)
                self.reply("Дэлгүүрээ сонгоод \"Бараа нэмэх\" дарж, зарынх нь бичвэрийг буулгаарай.")
                return
            self.reply(shops.add_goods(url, text), speak="Дэлгүүрийн барааг шалгалаа.", raw=True)
        except CT.CatalogError as e:
            self.reply(str(e), raw=True)
        except Exception as e:
            log(f"goods: {type(e).__name__}: {e}")
            self.reply(f"Бараа нэмж чадсангүй: {type(e).__name__}: {e}")

    def goods_dialog(self, parent, shop, done):
        """Нэг Facebook дэлгүүрийн зарын бичвэрийг буулгаж бараа нэмэх. done(мэдээ): жагсаалтыг шинэчилнэ."""
        CT = jarvis_catalog
        win = tk.Toplevel(parent)
        win.title("Бараа нэмэх: " + shop["site"])
        win.configure(bg="#0b2030")
        win.geometry("620x420")
        tk.Label(win, text="Зарын бичвэрийг Facebook-ээс хуулаад энд буулгана (Ctrl+V), эсвэл өөрөө бичнэ. Нэг мөрөнд нэг бараа, үнэтэй нь.\n"
                           "Жишээ: Egger H1180 хавтан 2800x2070x18 мм, 165,000₮", fg="#c6e8f3", bg="#0b2030", justify="left", wraplength=580).pack(anchor="w", padx=16, pady=(14, 6))
        box = tk.Text(win, bg="#0d2638", fg="#e4f6fc", insertbackground="white", relief="flat", font=("Segoe UI", 10), height=12)
        box.pack(fill="both", expand=True, padx=16)
        row = tk.Frame(win, bg="#0b2030")
        row.pack(fill="x", padx=16, pady=10)
        auto = "Өөрөө таних"
        kinds = {auto: None, **{CT.KIND_MN[k]: k for k in CT.CODE if k not in jarvis_fronts.ROLES}}
        var = tk.StringVar(value=auto)
        tk.Label(row, text="Төрөл:", fg="#c6e8f3", bg="#0b2030").pack(side="left")
        ttk.Combobox(row, textvariable=var, values=list(kinds), state="readonly", width=24).pack(side="left", padx=8)
        info = tk.StringVar()

        def save():
            text = box.get("1.0", "end").strip()
            if not text:
                info.set("Эхлээд бичвэрээ буулгаарай.")
                return
            try:
                msg = self._catalog().add_goods(shop["url"], text, kinds.get(var.get()))
            except (CT.CatalogError, OSError) as e:
                info.set(str(e))
                return
            win.destroy()
            done(msg)
        ttk.Button(row, text="Хадгалах", command=save).pack(side="right")
        tk.Label(win, textvariable=info, fg="#ffb37a", bg="#0b2030", wraplength=580, justify="left").pack(anchor="w", padx=16, pady=(0, 10))
        box.focus_set()

    # ---------- Facebook пэйжийн чат (jarvis_page) ----------
    def _page_draft(self, text, before=(), photos=(), chat=None, ask=True):
        """(хариуны ноорог, тайлбар). Мессеж, зураг зөвхөн AI руу явна: үйлдэл хийх, ярианы түүхэд орох замгүй. ask=False: арын шалгалт, зөвшөөрөл асуухгүй."""
        on = CONFIG.get("page_ai", True)
        claude = "page" if len(text.split()) >= 3 or photos or chat and self.page.pictures(chat) else ""      # мэндчилгээг Claude-д төлбөртэй бичүүлэхгүй
        ai = (lambda p, system: self.ask_ai(p, system=system, claude=claude)) if on and (self._ai_attempts(False) or self._claude_ready(claude)) else None
        seen, why = None, ""
        if photos or chat and self.page.pictures(chat):
            why = self._page_photo_ready(ask)
            if not why:
                try:
                    photos = (list(photos) + (self.page.fetch(chat) if chat else []))[:jarvis_page.PHOTOS]
                    if photos:
                        seen = jarvis_page.look(photos, self._check_look)
                    else:
                        why = "Захиалагчийн зургийг татаж чадсангүй, \"Зураг нэмэх\"-ээр оруулж болно."
                except Exception as e:
                    log(f"page photo: {type(e).__name__}")
                    why = "Зургийг уншуулж чадсангүй, зөвхөн бичвэрээр нь бэлдлээ."
        got, note = jarvis_page.compose(text, self._has, ai, str(CONFIG.get("page_info") or ""), before, seen)
        return got, (f"Зургийг үзлээ: {seen['summary'] or 'тодорхойгүй'}. " if seen else why + " " if why else "") + note

    def _page_photo_ready(self, ask):
        """Захиалагчийн зургийг Gemini-д үзүүлж болох бол "", үгүй бол шалтгаан. Зөвшөөрлийг нэг удаа асууна."""
        if not CONFIG.get("page_ai", True):
            return "AI унтраалттай тул зургийг уншаагүй."
        if not any(a[0] == "gemini" for a in self._ai_attempts(False)):
            return "Зураг уншихад Gemini түлхүүр хэрэгтэй."
        if not CONFIG.get("page_photo_ok"):
            if not ask or not self.ask_yes_no("JARVIS - захиалагчийн зураг", "Захиалагчийн явуулсан зургийг Google Gemini руу илгээж, өрөө, хана, шал, тааз, гэмтлийг нь таниулах уу?\n\n"
                                              "Зургийг жижигрүүлж, байршлын мэдээллийг нь хасаж илгээнэ. JARVIS зургийг хадгалахгүй. Зурган дээр хүн, хувийн мэдээлэл байж болохыг анхаараарай.\n\n"
                                              "Зөвшөөрвөл дараа нь дахин асуухгүй."):
                return "Зөвшөөрөл өгөөгүй тул зургийг уншаагүй."
            CONFIG["page_photo_ok"] = True
            save_config()
        return ""

    def page_window(self, text=""):
        """💬 Пэйжийн чат. Зөвхөн цонхны thread-ээс. Нээлттэй бол шинэ мессежийг түүнд нь тавина."""
        w = self._page_win
        if w is not None and w.alive():
            if text:
                w.manual(text)
            w.win.deiconify()
            w.win.lift()
            return
        self._page_win = jarvis_page.Window(self.root, self.ui, self.page, self._page_draft, lambda: str(CONFIG.get("page_info") or ""), self.settings, text, self._clip_picture,
                                            types.SimpleNamespace(job=lambda t, b=(): jarvis_page.picture_job(t, self._has, b), draw=self._page_art, copy=self._copy_files, open=self._page_show))

    def _page_art(self, job, step=lambda t: None):
        """Төлбөр төлсөн захиалагчийн өрөөний санаанууд: нэр, дугаартай JPG файлууд. Хэрэглэгчийн өөрийн "minii uruu"-г өөрчлөхгүй."""
        M, E = jarvis_myroom, jarvis_page.PageError
        blender = self._find_program("blender")
        if not blender:
            raise E("Зураг гаргахад Blender хэрэгтэй, олдсонгүй. Тохиргоонд blender.exe-ийн замыг оруулаарай эсвэл blender.org-оос суулгаарай.")
        if self._rendering:
            raise E("JARVIS өөр рендер хийж байна. Дуусмагц \"Хариу бэлдэх\" дахин дарна уу.")
        self._rendering = True
        self._render_job.what = ""          # чатаас биш, пэйжийн цонхноос эхэлсэн
        try:
            plan, styles = M.build(job["spec"]), job["styles"]
            plans = [jarvis_plan.normalize(self._office_finish("saitgui duremgui", M.variant(plan, k))) for k in styles]
            plans = [jarvis_plan.normalize(p) for p, _ in jarvis_scheme.suit(plans, [])]
            scenes = M.scenes(plans)
            if not scenes:
                raise E("Энэ хэмжээтэй өрөөнд зургийн өнцөг олдсонгүй. Хэмжээг нь захиалагчаас тодруулаарай.")
            out_dir = Path.home() / "Pictures" / "JARVIS" / "peijiin_chat" / f"{datetime.now():%Y%m%d_%H%M%S}"
            out_dir.mkdir(parents=True, exist_ok=True)
            files, device = [], "?"
            for i, sc in enumerate(scenes, 1):
                step(f"Зураг {i}/{len(scenes)} бэлдэж байна, хэдэн минут болно...")
                if len(scenes) > 1:
                    sc["views"] = sc["views"][:1]                # олон санаа: тус бүр үндсэн нэг өнцгөөр, хурдан
                for k, v in enumerate(sc["views"]):
                    v["out"] = str(out_dir / f"render_{i}_{k + 1}.png")
                self._dress_scene(sc, out_dir, False)
                path = out_dir / f"scene_{i}.json"
                path.write_text(json.dumps(sc, ensure_ascii=False), encoding="utf-8")
                _, device = self._blender_rooms(blender, sc, path, out_dir, "good", len(files), sum(len(q["views"]) for q in scenes), device)
                name = jarvis_page.LOOKS[styles[i - 1]][0]
                files += [jarvis_page.label(v["out"], out_dir / f"sanaa_{i}_{k + 1}.jpg", (f"{i}. " if len(scenes) > 1 else "") + name)
                          for k, v in enumerate(sc["views"]) if os.path.exists(v["out"])]
            if len(files) < sum(len(q["views"]) for q in scenes):          # хариунд дурдсан бүх санаа зурагтай байх ёстой
                raise E(f"Рендер дутуу гарлаа ({len(files)} зураг). Дэлгэрэнгүй нь data\\jarvis.log-д. \"Хариу бэлдэх\" дарж дахин оролдоно уу.")
            return files
        except E:
            raise
        except jarvis_ask.Stopped:
            raise E("Рендерийг зогсоолоо. Дахин бэлдэх бол \"Хариу бэлдэх\" дарна уу.") from None
        except Exception as e:
            log(f"page art: {e!r}")
            raise E(f"Зураг гаргаж чадсангүй ({type(e).__name__}). Дэлгэрэнгүй нь data\\jarvis.log-д.") from None
        finally:
            self._rendering = False

    @staticmethod
    def _copy_files(files):
        """Файлуудыг Explorer-ийн "Copy" шиг хуулна: чат, хавтсанд Ctrl+V дарж тавина."""
        names = ",".join("'" + str(f).replace("'", "''") + "'" for f in files)
        subprocess.run(["powershell", "-NoProfile", "-STA", "-Command", f"Set-Clipboard -LiteralPath {names}"], check=True, timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    @staticmethod
    def _page_show(files):
        """Зургуудын хавтсыг нээнэ."""
        try:
            os.startfile(str(Path(files[0]).parent))
        except Exception as e:
            log(f"open page art: {e}")

    def _page_loop(self):
        """Пэйж холбосон үед минут тутам шинэ мессеж шалгаж, ноорог бэлдээд мэдэгдэнэ. Өөрөө хэзээ ч илгээхгүй."""
        told, wait, last = set(), jarvis_page.POLL, ""
        while True:
            time.sleep(wait)
            if not self.page.ready():
                wait, last = jarvis_page.POLL, ""
                continue
            try:
                new = [c for c in self.page.refresh() if c["last"]["id"] not in told]
                wait, last = jarvis_page.POLL, ""
            except jarvis_page.PageError as e:
                if str(e) != last:                      # ижил алдааг дахин дахин хэлэхгүй
                    last = str(e)
                    self._append("💬 Пэйжийн чат: " + last)
                wait = min(wait * 2, 1800)
                continue
            except Exception as e:
                log(f"page: {type(e).__name__}")
                wait = min(wait * 2, 1800)
                continue
            for c in new[:5]:
                told.add(c["last"]["id"])
                text, before = self.page.asked(c)
                try:
                    if (text or self.page.pictures(c)) and c["last"]["id"] not in self.page.drafts:
                        got = self._page_draft(text, before, chat=c, ask=False)
                        self.page.drafts.setdefault(c["last"]["id"], got)
                except Exception as e:
                    log(f"page draft: {type(e).__name__}")
            if new:
                self._page_tell(len(new))

    def _page_tell(self, n):
        # Мессежийн бичвэрийг энд гаргахгүй: консолын бичлэг логт үлддэг
        text = f"Пэйжид {n} шинэ мессеж ирлээ. Хариуны ноорог бэлэн: \"pagiin chat\" гэж нээгээд зөвшөөрнө үү."
        self._append("💬 " + text)
        if self._page_win is not None:
            self.ui(lambda: self._page_win.fill() if self._page_win.alive() and not self._page_win.busy else None)
        if self.tray is not None:
            try:
                self.tray.notify(text, "JARVIS")
            except Exception:
                pass

    def suppliers_dialog(self):
        """🏬 Материалын дэлгүүрүүд: холбоос нэмэх, шалгах, хасах. data/suppliers.json-д хадгална."""
        shops = self._catalog()
        top = tk.Toplevel(self.root)
        top.title("Материалын дэлгүүрүүд")
        top.configure(bg="#0b2030")
        top.geometry("760x460")
        tk.Label(top, text="JARVIS эдгээр сайтаас материал, үнэ, код хайж, зурагт өөрөө сонгож оруулна.", fg="#c6e8f3",
                 bg="#0b2030").pack(anchor="w", padx=16, pady=(14, 6))
        box = tk.Listbox(top, bg="#0d2638", fg="#e4f6fc", selectbackground="#14506a", relief="flat", font=("Segoe UI", 10))
        box.pack(fill="both", expand=True, padx=16)
        row = tk.Frame(top, bg="#0b2030")
        row.pack(fill="x", padx=16, pady=8)
        var = tk.StringVar()
        entry = ttk.Entry(row, textvariable=var)
        entry.pack(side="left", fill="x", expand=True)
        info = tk.StringVar(value="Сайтын хаягаа буулгаад \"Нэмэх\" дарна. Жишээ: https://koreacc.mn/products")
        sites = []

        def fill():
            if not top.winfo_exists():
                return
            box.delete(0, "end")
            sites.clear()
            for r in shops.links():
                sites.append(r)
                box.insert("end", r["url"] + (f"   ({r['note']})" if r["note"] else ""))
                for g in shops.goods(r["site"]) if jarvis_catalog.is_social(r["site"]) else ():
                    sites.append(dict(r, good=g["url"], name=g["name"]))
                    box.insert("end", f"        • {jarvis_catalog.KIND_MN[g['kind']]}: {g['name']}, {jarvis_catalog.money(g)} ({g['date']})")

        def add(_=None):
            url = var.get().strip()
            if not url:
                return
            var.set("")
            info.set("Хадгалж, шалгаж байна (1-2 минут болж магадгүй)...")

            def work():
                try:
                    msg = shops.add(url)
                except Exception as e:
                    msg = str(e) if isinstance(e, jarvis_catalog.CatalogError) else f"Болсонгүй: {type(e).__name__}: {e}"
                self.ui(lambda: (info.set(msg), fill()) if top.winfo_exists() else None)
            threading.Thread(target=work, daemon=True).start()

        def remove():
            if box.curselection():
                r = sites[box.curselection()[0]]
                if r.get("good"):
                    shops.remove_goods(r["good"])
                else:
                    shops.remove(r["site"])
                info.set(f"{r.get('name') or r['site']}-ийг хаслаа.")
                fill()

        def goods():
            pick = [sites[i] for i in box.curselection()]
            pages = [r for r in sites if jarvis_catalog.is_social(r["site"]) and not r.get("good")]
            shop = next((r for r in pick if jarvis_catalog.is_social(r["site"])), pages[0] if len(pages) == 1 and not pick else None)
            if not shop:
                info.set("Жагсаалтаас Facebook эсвэл Instagram дэлгүүрээ сонгоорой. Бусад сайтын барааг JARVIS өөрөө уншина.")
                return
            self.goods_dialog(top, shop, lambda msg: (info.set(msg), fill()) if top.winfo_exists() else None)
        entry.bind("<Return>", add)
        ttk.Button(row, text="Нэмэх", command=add).pack(side="left", padx=(8, 0))
        ttk.Button(row, text="Бараа нэмэх", command=goods).pack(side="left", padx=(8, 0))
        ttk.Button(row, text="Сонгосныг хасах", command=remove).pack(side="left", padx=(8, 0))
        tk.Label(top, textvariable=info, fg="#9ab7c5", bg="#0b2030", wraplength=720, justify="left").pack(anchor="w", padx=16, pady=(0, 12))
        fill()

    @staticmethod
    def _plan_walls(plan):
        """Планы бүх хана, сонгогдсон материал, чимэглэлтэй нь."""
        return jarvis_elev.collect(plan, jarvis_light.furniture_fn(plan))

    @staticmethod
    def _finish_text(plan, walls):
        """Зурагт байгаа материал, чимэглэл, гэрэлтүүлгийн жагсаалт (зурсан тоогоор)."""
        out = []
        rows = jarvis_finish.report([t for t in walls if t.get("mat")], jarvis_elev.ceiling_z(plan), jarvis_elev.quantities, jarvis_elev.SIDE_MN)
        if rows:
            out.append("Ханын материал:\n" + "\n".join(rows))
        rows = jarvis_veneer.report(plan, walls, jarvis_elev.ceiling_z(plan))
        if rows:
            out.append("Мод, хулсан хавтан:\n" + "\n".join("• " + r for r in rows))
        rows = jarvis_catalog.report(plan)
        if rows:
            out.append("Сонгосон бараа:\n" + "\n".join(rows))
        shades = jarvis_wallpaint.text(plan)
        if shades:
            out.append("Ханын өнгө:\n" + "\n".join("• " + t for t in shades))
        rows = jarvis_wallpaper.report(plan, walls, jarvis_elev.ceiling_z(plan))
        if rows:
            out.append("Обой:\n" + "\n".join("• " + r for r in rows) + "\n" + jarvis_wallpaper.NOTE)
        for mod in (jarvis_carpet, jarvis_parquet):
            rows = mod.report(plan)
            if rows:
                out.append(mod.NAME + ":\n" + "\n".join("• " + r for r in rows) + "\n" + mod.note(plan))
        rows = jarvis_finish.art_report(walls)
        if rows:
            out.append("Ханын чимэглэл:\n" + "\n".join(rows))
        if plan.get("light"):
            out.append("Гэрэлтүүлэг:\n" + jarvis_light.report(jarvis_light.design(plan)))
            rows = jarvis_light.ceiling_report(plan)
            if rows:
                out.append("Тааз:\n" + "\n".join("• " + r for r in rows))
            rows = jarvis_light.lamp_report(plan)
            if rows:
                out.append("Унжсан гэрэл:\n" + "\n".join("• " + r for r in rows))
        return "\n".join(out)

    def acad_finish_status(self):
        """Зурагт яг одоо ямар материал, чимэглэл, гэрэл байгааг планаас нь хэлнэ."""
        last = self._last_plan or self._plan_from_open_drawing()
        plan = last["plan"] if last else {}
        text = self._finish_text(plan, self._plan_walls(plan)) if plan else ""
        if text and plan.get("purpose") in jarvis_finish.HOME and not any("Дэлгээс" in n for n in last.get("layouts") or []):
            text = ""                      # байшингийн зурагт дэлгээс, таазны хуудас хараахан гараагүй
        if text:
            self.reply("Миний тэмдэглэлээр зурагт эдгээр байгаа:\n" + text +
                       "\nХарагдахгүй байвал өөр DWG нээлттэй эсэхээ шалгаарай.", raw=True)
        else:
            self.reply("Тийм, ханын материал, чимэглэл, онцлох гэрэл зурагт ороогүй байна. \"haniig goyo bolgo\" гэвэл өөрөө сонгож зурна.")

    def lamp_command(self, command, want):
        """Гэрлийн санг зурагтай нь харуулах, эсвэл сонгосон гэрлийг зурагт өлгөх."""
        if want["do"] == "shade":
            self.shade_command(want)
            return
        if want["do"] != "show":
            self.acad_finish_edit(command, lamps=want)
            return
        plan = (self._last_plan or {}).get("plan")
        if plan:
            plan = dict(plan, shades=jarvis_lamps.Store(DATA_DIR).get(plan))
        text = jarvis_lamps.listing(plan, jarvis_light.lamp_places(plan) if plan and plan.get("light") else ())
        try:
            folder = Path.home() / "Pictures" / "JARVIS" / "lamps"
            folder.mkdir(parents=True, exist_ok=True)
            pic = str(folder / "gerliin_san.png")
            jarvis_lamps.picture(pic)
            self.last_found = pic
            os.startfile(pic)
            text += f"\nЗураг: {pic}"
        except Exception as e:
            log(f"lamp picture: {type(e).__name__}: {e}")
            text += "\n⚠️ Зургийг нь нээж чадсангүй, жагсаалтаас сонгоорой."
        self._lamps_at, self._ceil_at, self._windows_at, self._sconce_at, self._walls_at = time.time(), 0, 0, 0, 0
        self._veneer_at = 0
        self.reply("Гэрлийн сан:\n" + text + "\nСонгох: \"2-r gerliig bar deer tavi\", \"zochnii uruund tsaasan denluu ulguj ug\". Заалд: \"zamtai gerel tavi\". Рендерийн абажур: \"shalnii abajur 35-r songo\", \"ornii hajuugiin abajuriig huniastai bolgo\".",
                   raw=True, speak="Гэрлийн сангаа гаргалаа. Дугаараар нь сонгоорой.")

    def shade_command(self, want):
        """Ширээний, шалны абажур сонгох. Зөвхөн рендерт ордог тул AutoCAD зургийг дахин зурахгүй."""
        v = jarvis_lamps.SHADES[want["key"]]
        last = self._last_plan or self._plan_from_open_drawing()
        if not last:
            self.reply("Эхлээд зургаа нээгээрэй эсвэл шинээр зуруулаарай, дараа нь абажур сонгоно.")
            return
        plan = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]))[0]
        store = jarvis_lamps.Store(DATA_DIR)
        store.put(plan, dict(store.get(plan), **{v["kind"]: want["key"]}))
        self.reply(f"{jarvis_lamps.SHADE_KINDS[v['kind']].capitalize()} абажур: {v['name']}. Дараагийн рендерт ийм гарна: \"oroin render hii\". "
                   + ("Шалны абажур буйдангийн хажууд зай байвал орно." if v["kind"] == "floor" else "Ширээний абажур орны хажуугийн шүүгээн дээр тавигдана."))

    def sconce_command(self, command, want):
        """Ханын гэрлийн санг зурагтай нь харуулах, эсвэл сонгосныг зурагт оруулах."""
        if want["do"] != "show":
            self.acad_finish_edit(command, sconces=want)
            return
        plan, now = (self._last_plan or {}).get("plan"), {}
        try:
            if plan and plan.get("light") and plan.get("sconces"):
                for num, name, _, key, _, _ in jarvis_light.sconce_rooms(plan):
                    now.setdefault(key, []).append(f"{num} {name}")
            folder = Path.home() / "Pictures" / "JARVIS" / "lamps"
            folder.mkdir(parents=True, exist_ok=True)
            pic = str(folder / "haniin_gerel.png")
            jarvis_sconce.picture(pic)
            self.last_found = pic
            os.startfile(pic)
            tail = f"\nЗураг: {pic}"
        except Exception as e:
            log(f"sconce picture: {type(e).__name__}: {e}")
            tail = "\n⚠️ Зургийг нь нээж чадсангүй, жагсаалтаас сонгоорой."
        self._sconce_at, self._lamps_at, self._ceil_at, self._windows_at, self._walls_at = time.time(), 0, 0, 0, 0
        self._veneer_at = 0
        self.reply("Ханын гэрлийн сан:\n" + jarvis_sconce.listing(now) + tail + "\nСонгох: \"3-r haniin gerliig songo\", \"untlagiin uruund tsaasan haniin gerel tavi\". "
                   "Бүгдийг өөрөөр: \"haniin gerliig oor bolgo\".", raw=True, speak="Ханын гэрлийн сангаа гаргалаа. Дугаараар нь сонгоорой.")

    def ceiling_command(self, command, want):
        """Өрөөний таазны хувилбаруудыг зэрэгцүүлж харуулах, эсвэл сонгосныг зурагт оруулах."""
        if want["do"] != "show":
            self.acad_finish_edit(command, ceiling=want)
            return
        last = self._last_plan or self._plan_from_open_drawing()
        plan, now, tail = (last or {}).get("plan"), {}, ""
        try:
            if plan and plan.get("light") and plan.get("ceilings"):
                for r in jarvis_light.design(plan):
                    if r.get("ctype"):
                        now.setdefault(r["ctype"], []).append(r["name"])
            folder = Path.home() / "Pictures" / "JARVIS" / "taaz"
            folder.mkdir(parents=True, exist_ok=True)
            pics = jarvis_light.variant_pictures(plan, str(folder / "taaznii_huvilbar"), want["rooms"], bool(want.get("mag")))
            if pics:
                self.last_found = pics[0]
                for p in pics:
                    os.startfile(p)
                tail = "\nЗураг: " + ", ".join(pics)
            else:
                tail = "\n⚠️ Соронзон замд дор хаяж 2.2x2.4 м өрөө хэрэгтэй, ийм өрөө олдсонгүй."
        except Exception as e:
            log(f"ceiling picture: {type(e).__name__}: {e}")
            tail = "\n⚠️ Зургийг нь гаргаж чадсангүй, жагсаалтаас сонгоорой."
        self._ceil_at, self._lamps_at, self._windows_at, self._sconce_at, self._walls_at, self._ceil_room = time.time(), 0, 0, 0, 0, (want["rooms"] or [None])[0]
        self._veneer_at = 0
        self._ceil_shown = tuple(jarvis_ceiling.PRESETS if want.get("mag") else jarvis_ceiling.TYPES)
        if want.get("mag"):
            self.reply("Соронзон замтай гэрлийн хувилбарууд:\n" + jarvis_ceiling.track_listing() + tail + "\nСонгох: \"3-r taaz songo\". Нэрээр нь ч болно: \"soronzon zamd grille nem\", "
                       "\"soronzon zamiig tsagaan bolgo\", \"soronzon zamiig hana ruu buulgaj hii\".", raw=True, speak="Соронзон замтай гэрлийн хувилбаруудаа гаргалаа. Дугаараар нь сонгоорой.")
            return
        self.reply("Таазны загварууд:\n" + jarvis_ceiling.listing(now) + tail + "\nСонгох: \"3-r taaz songo\", \"untlagiin uruunii taaziig shatalsan bolgo\". "
                   "Бүгдийг өөрөөр: \"taaziig oor bolgo\".", raw=True, speak="Таазны хувилбаруудаа гаргалаа. Дугаараар нь сонгоорой.")

    def veneer_command(self, command, want):
        """Модон өнгөлгөө, хулсан хавтангийн каталогийг харуулах, эсвэл сонгосныг зурагт оруулах."""
        NV = jarvis_veneer
        if want["do"] != "show":
            self.acad_finish_edit(command, veneer=want)
            return
        try:
            folder = Path.home() / "Pictures" / "JARVIS" / "hana"
            folder.mkdir(parents=True, exist_ok=True)
            pic = str(folder / "mod_hulsan_havtan.png")
            NV.picture(pic)
            self.last_found = pic
            os.startfile(pic)
            tail = f"\nЗураг: {pic}"
        except Exception as e:
            log(f"veneer picture: {type(e).__name__}: {e}")
            tail = "\n⚠️ Зургийг нь гаргаж чадсангүй, жагсаалтаас сонгоорой."
        self._walls_at, self._ceil_at, self._lamps_at, self._windows_at, self._sconce_at, self._veneer_at = 0, 0, 0, 0, 0, time.time()
        self.reply(NV.listing((self._last_plan or {}).get("plan")) + tail + "\nСонгох: \"9-r ongiig songo\", \"modon haniig tsaivar bolgo\", \"hurliin oroond tsagaan gantig hulsan havtan tavi\", "
                   "\"hulsan havtang 10 mm zes zalgaastai bolgo\", \"hulsan havtang hevtee huvaa\". Өнгө дэлгэц дээр бага зэрэг өөр харагддаг: авахын өмнө дээжээр нь шалгаарай.",
                   raw=True, speak="Модон өнгөлгөө, хулсан хавтангийн өнгөнүүдийг гаргалаа. Дугаараар нь сонгоорой.")

    def wall_command(self, command, want):
        """Ханын загварын каталогийг харуулах, эсвэл сонгосныг зурагт оруулах."""
        WD = jarvis_walls
        if want["do"] != "show":
            if not want["rooms"] and time.time() - self._walls_at < 900 and self._walls_room:
                want = dict(want, rooms=self._walls_room)
            self.acad_finish_edit(command, wall=want)
            return
        last = self._last_plan or self._plan_from_open_drawing()
        plan, now = (last or {}).get("plan"), {}
        try:
            for t in self._plan_walls(plan) if plan and plan.get("wallart") else ():
                if t.get("mat") in WD.TYPES:
                    now.setdefault(t["mat"], []).append(t["room"])
        except Exception as e:
            log(f"wall listing: {type(e).__name__}: {e}")
        keys = [k for k, v in WD.TYPES.items() if not want["at"] or want["at"] in v["at"]]
        try:
            folder = Path.home() / "Pictures" / "JARVIS" / "hana"
            folder.mkdir(parents=True, exist_ok=True)
            pic = str(folder / f"hanii_zagvar{'_' + want['at'] if want['at'] else ''}.png")
            WD.picture(pic, keys, want["at"], plan["style"] if plan and plan.get("style") in WD.POOL else None)
            self.last_found = pic
            os.startfile(pic)
            tail = f"\nЗураг: {pic}"
        except Exception as e:
            log(f"wall picture: {type(e).__name__}: {e}")
            tail = "\n⚠️ Зургийг нь гаргаж чадсангүй, жагсаалтаас сонгоорой."
        self._walls_at, self._ceil_at, self._lamps_at, self._windows_at, self._sconce_at, self._walls_room = time.time(), 0, 0, 0, 0, want["rooms"]
        self._veneer_at = 0
        self.reply("Ханын загварууд:\n" + WD.listing(now, want["at"]) + tail + "\nСонгох: \"3-r hana songo\", \"untlagiin uruunii haniig numan bolgo\", \"tv-iin hanand tolin heetei gantig hii\". "
                   "Бүгдийг өөрөөр: \"haniin zagvariig oor bolgo\". Хасах: \"haniin zagvariig has\".", raw=True, speak="Ханын загваруудаа гаргалаа. Дугаараар нь сонгоорой.")

    def paper_command(self, command, want):
        """Обойны каталог харуулах, рулоныг тоолох, эсвэл сонгосон обойг зурсан зурагт оруулах."""
        PP = jarvis_wallpaper
        if want["do"] in ("set", "next", "drop"):
            self.acad_finish_edit(command, paper=want)
            return
        plan, now, rows = ((self._last_plan or self._plan_from_open_drawing()) or {}).get("plan"), {}, []
        try:
            if plan and plan.get("papers"):
                walls = self._plan_walls(plan)
                rows = PP.report(plan, walls, jarvis_elev.ceiling_z(plan))
                for t in walls:
                    if t["wall"].get("paper") and t["room"] not in now.setdefault(PP.split(t["wall"]["paper"])[0], []):
                        now[PP.split(t["wall"]["paper"])[0]].append(t["room"])
        except Exception as e:
            log(f"wallpaper listing: {type(e).__name__}: {e}")
        if want["do"] == "count":
            self.reply("Обойны тооцоо (рулон 1 x 15 м):\n" + "\n".join("• " + r for r in rows) + "\n" + PP.NOTE if rows else
                       "Одоогийн зурагт обой алга тул тоолох зүйлгүй. Оруулах бол \"untlagiin oroond oboi naa\" гэж бичээрэй.", raw=True)
            return
        try:
            folder = Path.home() / "Pictures" / "JARVIS" / "hana"
            folder.mkdir(parents=True, exist_ok=True)
            pic = PP.picture(str(folder / f"oboi{'_' + want['color'] if want['color'] else ''}.png"), want["color"])
            self.last_found = pic
            os.startfile(pic)
            tail = f"\nЗураг: {pic}"
        except Exception as e:
            log(f"wallpaper picture: {type(e).__name__}: {e}")
            tail = "\n⚠️ Зургийг нь гаргаж чадсангүй, жагсаалтаас сонгоорой."
        self._walls_at = self._ceil_at = self._lamps_at = self._windows_at = self._sconce_at = self._veneer_at = 0
        self._papers_at = time.time()
        self.reply("Обойны загварууд:\n" + PP.listing(now) + tail + "\nСонгох: \"5-r oboig songo\", \"untlagiin oroond nogoon navchit oboi naa\", \"ornii ard uultai oboi naa\". "
                   "Өрөө нэрлээгүй бол унтлагын өрөөнд орно. Рулон тоолох: \"heden rulon oboi heregtei ve\". Хасах: \"oboig has\".", raw=True, speak="Обойны загваруудаа гаргалаа. Дугаараар нь сонгоорой.")

    def carpet_command(self, command, want):
        """Хивсэнцэр, зигзаг шалны каталог харуулах, хэмжээг тоолох, эсвэл сонгосныг зурсан зурагт оруулах."""
        zig = want.get("what") == jarvis_parquet.WHAT
        CP = jarvis_parquet if zig else jarvis_carpet

        def shown():
            self._parquet_at, self._carpets_at = (time.time(), 0) if zig else (0, time.time())
        if want["do"] not in ("show", "count"):
            if self.acad_finish_edit(command, carpet=want):
                shown()
            return
        plan = ((self._last_plan or self._plan_from_open_drawing()) or {}).get("plan")
        try:
            rows = CP.report(plan) if plan else []
        except Exception as e:
            log(f"carpet report: {type(e).__name__}: {e}")
            rows = []
        if want["do"] == "count":
            shown()
            self.reply(("Зигзаг шалны" if zig else "Хивсэнцэрийн") + " тооцоо:\n" + "\n".join("• " + r for r in rows) + "\n" + CP.note(plan) if rows else
                       "Одоогийн зурагт зигзаг шал алга. Оруулах бол \"shaland zig zag shal oruul\" гэж бичээрэй." if zig else "Одоогийн зурагт хивсэнцэр алга тул тоолох зүйлгүй. Оруулах бол \"50x50 saaral droj devs\" гэж бичээрэй.", raw=True)
            return
        color = want["wood"] if zig else (want["colors"] or [None])[0]
        try:
            folder = Path.home() / "Pictures" / "JARVIS" / "shal"
            folder.mkdir(parents=True, exist_ok=True)
            pic = CP.picture(str(folder / f"{'zigzag' if zig else 'hivsentser'}{'_' + color if color else ''}.png"), color)
            self.last_found = pic
            os.startfile(pic)
            tail = f"\nЗураг: {pic}"
        except Exception as e:
            log(f"carpet picture: {type(e).__name__}: {e}")
            tail = "\n⚠️ Зургийг нь гаргаж чадсангүй, жагсаалтаас сонгоорой."
        shown()
        if zig:
            self.reply("Зигзаг шал:\n" + CP.listing(plan) + tail + "\nСонгох: \"shaland zig zag shal oruul\", \"zochnii oroond hushga shevron shal tavi\", \"zig zag shaliig 90x450 bolgo\", \"9-r ongiig songo\". "
                       "Өөр болгох: \"zig zag shaliig oor bolgo\". Хасах: \"zig zag shaliig has\".", raw=True, speak="Зигзаг шалны сонголтуудаа гаргалаа. Өнгийг дугаараар нь сонгоорой.")
            return
        self.reply("Хивсэнцэр (дорож):\n" + CP.listing(plan) + tail + "\nСонгох: \"50x50 saaral droj devs\", \"hurliin oroond 25x100 har saaral, nogoon holimog droj tavi\", \"untlagiin oroond butneer shargal droj devs\", "
                   "\"5, 17-r ongiig shatarchilj songo\". Тоолох: \"heden hairtsag droj heregtei ve\". Хасах: \"drojiig has\".", raw=True, speak="Хивсэнцэрийн сонголтуудаа гаргалаа. Өнгийг дугаараар нь сонгоорой.")

    def window_command(self, command, want):
        """Цонхны загварыг зурагтай нь харуулах, эсвэл сонгосон загвар, рамыг зурсан зурагт оруулах."""
        WN = jarvis_window
        if want["do"] == "show":
            text = WN.listing((self._last_plan or {}).get("plan"))
            try:
                folder = Path.home() / "Pictures" / "JARVIS" / "windows"
                folder.mkdir(parents=True, exist_ok=True)
                pic = str(folder / "tsonhnii_zagvar.png")
                WN.picture(pic)
                self.last_found = pic
                os.startfile(pic)
                text += f"\nЗураг: {pic}"
            except Exception as e:
                log(f"window picture: {type(e).__name__}: {e}")
                text += "\n⚠️ Зургийг нь нээж чадсангүй, жагсаалтаас сонгоорой."
            self._windows_at, self._lamps_at, self._ceil_at, self._sconce_at, self._walls_at = time.time(), 0, 0, 0, 0
            self._veneer_at = 0
            self.reply("Цонхны загварууд:\n" + text + "\n" + WN.HELP, raw=True, speak="Цонхны загваруудаа гаргалаа. Дугаараар нь сонгоорой.")
            return False
        self.last_app = "autocad"
        found = self._plan_from_open_drawing()
        if found and (not self._last_plan or os.path.normcase(found["dwg"]) != os.path.normcase(str(self._last_plan.get("dwg")))):
            self._last_plan = found
        last = self._last_plan
        if not last or not last.get("plan"):
            self.reply("Цонхыг нь солих JARVIS-ийн зураг олдсонгүй, юу ч өөрчлөөгүй. Зурсан DWG-ээ AutoCAD-д нээгээд дахин бичээрэй, эсвэл шинээр \"12x10 baishin zur, har metall ramtai tsonhtoi\" гэж бичээрэй.")
            return False
        old = jarvis_plan.normalize(last["plan"])
        if not any(o["type"] == "window" for lv in old["levels"] for o in lv["openings"]):
            self.reply("Энэ зурагт цонх алга. Зураг өөрчлөгдөөгүй.")
            return False
        plan = jarvis_plan.normalize(WN.apply(old, want))
        if want["rooms"] and not any(s["kind"] in want["rooms"] for _, _, s in WN.used(plan)):
            self.reply(f"Энэ зурагт цонхтой {', '.join(WN.ROOMS[r][0] for r in want['rooms'])} алга. Зураг өөрчлөгдөөгүй.")
            return False
        if self._same_plan(plan, old):
            self.reply("Цонх аль хэдийн ийм байна, зураг өөрчлөгдөөгүй.\n" + "\n".join("• " + r for r in WN.report(plan)), raw=True)
            return False
        self._acad_job = {"stage": "цонхыг сольж байна", "start": time.time()}
        self.reply("Цонхыг зурагт сольж байна...")
        self.ui(lambda: self.set_hud("thinking"))
        ok, first = False, last.get("command", "")
        try:
            self._last_plan = dict(last, plan=plan, time=time.time())
            edit, told = dict(last, direct=True) if last.get("handles") else None, (command, (), True)
            if plan.get("purpose") == "office" or jarvis_venue.is_public(plan):
                food = jarvis_venue.is_public(plan)
                ok = bool(self._acad_pro(plan, (jarvis_venue.GEN[plan["purpose"]] if food else "оффисын") + " интерьерийн зураг",
                                         jarvis_venue.MN[plan["purpose"]] if food else "Оффисын интерьер", interior=True, edit=edit,
                                         style=jarvis_arch.style_of(plan, first), asked=told, autofix=False))
            else:
                ok = bool(self._acad_pro(plan, "план, цонх, фасад", self._home_name(plan), edit=edit, elevations=True, asked=told, autofix=False,
                                         columns=self._acad_columns(first, plan["storey"] * 1000)))
            if ok:
                notes, out = WN.notes(plan), plan.get("purpose", "house") == "house" and not plan.get("blind")
                self.reply("Цонхыг солилоо. Цонхны төрлийн хуудас, дэлгээс, " + ("гадна тал, " if out else "") + "түүвэр цуг шинэчлэгдсэн.\n" + "\n".join("• " + r for r in WN.report(plan)) +
                           ("\n⚠️ " + "\n⚠️ ".join(notes) if notes else "") + "\n3D-ээр харах бол \"" + ("gadna talaas " if out else "") + "render hii\".", raw=True, speak="Цонхыг солилоо.")
        except jarvis_acad.AcadError as e:
            self.reply(f"Цонхыг сольж чадсангүй: {e}")
        except Exception as e:
            log(f"windows: {e!r}")
            self.reply(f"Цонхыг сольж чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
        finally:
            if not ok:
                self._last_plan = last
            self._acad_job = None
            self.ui(lambda: self.set_hud("idle"))
        return ok

    def acad_island(self, command, on):
        """Нээлттэй айлын зургийн гал тогоонд арал нэмнэ эсвэл хасна; план, гэрэл, түүвэр цуг шинэчлэгдэнэ."""
        self.last_app = "autocad"
        found = self._plan_from_open_drawing()
        if found and (not self._last_plan or os.path.normcase(found["dwg"]) != os.path.normcase(str(self._last_plan.get("dwg")))):
            self._last_plan = found
        last = self._last_plan
        if not last or not last.get("plan"):
            self.reply("Өөрчлөх JARVIS-ийн зураг олдсонгүй, юу ч өөрчлөөгүй. JARVIS-ийн зурсан DWG-ээ AutoCAD-д нээгээд дахин бичээрэй.")
            return False
        old = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]))[0]
        if old.get("purpose", "house") not in jarvis_harmony.HOME:
            self.reply("Гал тогооны арлыг айлын зурагт тавьдаг. Зураг өөрчлөгдөөгүй.")
            return False
        plan = dict(old, isle=on)
        count = lambda p: sum(i[0] == "_island" for B in jarvis_house._floors(p) for i in B.items)
        before, after = count(old), count(plan)
        if on and not after:
            self.reply("Энэ гал тогоонд арал багтахгүй байна, зураг өөрчлөгдөөгүй. Ойролцоогоор 14 м²-аас том, 3.2 м-ээс өргөн байж, хоолны ширээнд ч зай үлдэх хэрэгтэй. "
                       "Гал тогоогоо томруулах эсвэл зочны өрөөтэй нь нийлүүлээд дахин бичээрэй.")
            return False
        if on and before >= after or not on and not before:
            self.reply("Гал тогоонд арал аль хэдийн байна, зураг өөрчлөгдөөгүй." if on else "Энэ зурагт арал алга, зураг өөрчлөгдөөгүй.")
            return False
        self._acad_job = {"stage": "гал тогооны арлыг зурж байна", "start": time.time()}
        self.reply("Гал тогоонд арал нэмж байна..." if on else "Гал тогооны арлыг хасаж байна...")
        self.ui(lambda: self.set_hud("thinking"))
        ok = False
        try:
            self._last_plan = dict(last, plan=plan, time=time.time())
            edit = dict(last, direct=True) if last.get("handles") else None
            ok = bool(self._acad_pro(plan, "план, гал тогоо", self._home_name(plan), edit=edit, elevations=True, asked=(command, (), True), autofix=False,
                                     columns=self._acad_columns(last.get("command", ""), plan["storey"] * 1000)))
            if ok:
                self.reply("Гал тогооны голд арал нэмлээ. План, гэрэл, тавилгын түүвэр цуг шинэчлэгдсэн. Хасах бол \"araliig has\"." if on else
                           "Гал тогооны арлыг хаслаа. План, гэрэл, тавилгын түүвэр цуг шинэчлэгдсэн.")
        except jarvis_acad.AcadError as e:
            self.reply(f"Арлыг зурж чадсангүй: {e}")
        except Exception as e:
            log(f"island: {e!r}")
            self.reply(f"Арлыг зурж чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
        finally:
            if not ok:
                self._last_plan = last
            self._acad_job = None
            self.ui(lambda: self.set_hud("idle"))
        return ok

    def acad_furniture(self, command, want):
        """Зурсан айлын планы тавилгыг хасах, зөөх, эргүүлэх; асуултад зөвхөн хариулна (jarvis_furnedit)."""
        self.last_app = "autocad"
        found = self._plan_from_open_drawing()
        if found and (not self._last_plan or os.path.normcase(found["dwg"]) != os.path.normcase(str(self._last_plan.get("dwg")))):
            self._last_plan = found
        last, ok = self._last_plan, False
        old = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]))[0]
        if old.get("purpose", "house") not in jarvis_harmony.HOME:
            self.reply("Тавилгыг ингэж айлын зурагт засдаг. Зураг өөрчлөгдөөгүй.")
            return False
        try:
            plan, said = jarvis_furnedit.run(old, want)
            if plan is None:
                self.reply(said)
                return False
            self._acad_job = {"stage": "тавилгыг засаж байна", "start": time.time()}
            self.reply("Тавилгыг зурагт засаж байна...")
            self.ui(lambda: self.set_hud("thinking"))
            plan = jarvis_plan.normalize(plan)
            self._last_plan = dict(last, plan=plan, time=time.time())
            edit = dict(last, direct=True) if last.get("handles") else None
            first = last.get("command", "")
            ok = bool(self._acad_pro(plan, "план, тавилга", self._home_name(plan), edit=edit, elevations=not jarvis_house.plan_only(first), asked=(command, (), True), autofix=False,
                                     columns=self._acad_columns(first, plan["storey"] * 1000)))
            if ok:
                self.reply(said.replace(" Буцаах бол \"butsaa\" гэж бичээрэй.", ""))
        except jarvis_acad.AcadError as e:
            self.reply(f"Тавилгыг засаж чадсангүй: {e}")
        except Exception as e:
            log(f"furniture: {e!r}")
            self.reply(f"Тавилгыг засаж чадсангүй: {type(e).__name__}: {e}. Дэлгэрэнгүй нь data\\jarvis.log-д бий.")
        finally:
            if not ok:
                self._last_plan = last
            self._acad_job = None
            self.ui(lambda: self.set_hud("idle"))
        return ok

    def acad_finish_edit(self, command, products=None, restyle=None, swap=False, lamps=None, paint=None, ceiling=None, sconces=None, wall=None, paper=None, veneer=None, carpet=None, closet=None):
        """"haniig goyo bolgo", "hanand hiimel chuluu oruul", "gereltuulgiig luxury bolgo": сүүлийн зургийн материал, чимэглэл,
        гэрэлтүүлгийг өөрчилж бүх холбогдох хуудсыг цуг шинэчилнэ. "Зурлаа" гэж зөвхөн AutoCAD-д зурагдсаны дараа хэлнэ.
        products: сонгосон бодит бараа {төрөл: ...}, эсвэл хасах төрлийн нэр ("all" = бүгд). swap: байгаа барааг нь л орлуулна.
        restyle: шинэ хэв маягийн түлхүүр; материал, бараа, чимэглэл, гэрлийг бүхэлд нь тэр хэв маягаар дахин сонгоно."""
        self.last_app = "autocad"
        found = self._plan_from_open_drawing()
        if found and (not self._last_plan or os.path.normcase(found["dwg"]) != os.path.normcase(str(self._last_plan.get("dwg")))):
            self._last_plan = found
        last = self._last_plan
        if not last or not last.get("plan"):
            self.reply("Өөрчлөх JARVIS-ийн зураг олдсонгүй, юу ч өөрчлөөгүй. JARVIS-ийн зурсан DWG-ээ AutoCAD-д нээгээд дахин бичээрэй.")
            return False
        if restyle == "other":                              # "hev mayagiig oor bolgo"
            now = jarvis_arch.style_of(last["plan"], last.get("command", ""))
            restyle = self.style_turn.next(last["plan"], avoid=now)
        F = jarvis_finish
        none = {"add": [], "remove": [], "auto": False, "decor": None, "light": None, "deskled": None}
        req = none if products or lamps or paint or ceiling or sconces or wall or paper or veneer or carpet or closet is not None else self._finish_request(command.lower())
        if restyle:
            req = dict(none, remove=list(F.MATS), auto=True, decor=True, light=True)
        if veneer and veneer.get("add"):                    # өнгө нэрлэсэн ч хавтан нь зурагт алга, эсвэл өрөө нэрлэсэн бол хавтанг нь хамт тавина
            has_it = any(v.split(":")[0] == veneer["mat"] for v in last["plan"].get("accent") or [])
            if veneer["rooms"] or not has_it:
                req = dict(none, add=[f"{veneer['mat']}:{r}" for r in veneer["rooms"]] or [veneer["mat"]])
        c = command.lower()
        first = last.get("command", "")
        restyle = jarvis_arch.fit_style(restyle, last["plan"])
        style = restyle or jarvis_arch.fit_style(jarvis_arch.detect_style(command), last["plan"])
        if style == jarvis_arch.DEFAULT_STYLE:
            style = "luxury_modern" if self._has(c, F.LUX_WORDS) else jarvis_arch.style_of(last["plan"], first)
        old = F.apply(last["plan"], none)
        plan = F.apply(old, req, style)
        if restyle:
            plan["style"], plan["furn"], plan["mine"] = restyle, self.style_turn.add(restyle), ["style"]
            if restyle == jarvis_trend.TREND or restyle in jarvis_modern.CLASSIC:      # бусад маягт тавилгын хэлбэр хэвээр
                plan["trend"] = restyle == jarvis_trend.TREND
            plan["lamps"] = jarvis_lamps.choose(restyle, plan)
            plan["ceilings"] = jarvis_ceiling.fresh(random.randrange(1000), restyle)
            plan["sconces"] = {"v": random.randrange(1000), "rooms": {}}
            plan["wallart"] = {"v": random.randrange(1000), "rooms": {}, "new": 2}
            plan["veneer"] = jarvis_veneer.auto(restyle, plan.get("purpose"))
            plan.pop("products", None)
            plan.pop("paints", None)
            plan.pop("bare", None)
            if plan.get("papers"):
                jarvis_wallpaper.auto(plan, restyle, random.randrange(1000))
        if lamps:
            base = dict(plan.get("lamps") or {}) if plan.get("light") else jarvis_lamps.choose(style, plan)
            got, hung, why = jarvis_lamps.assign(base, lamps, jarvis_light.lamp_places(plan), jarvis_cafe.is_food(plan))
            if why:
                self.reply(why + " Зураг өөрчлөгдөөгүй.", raw=True)
                return False
            plan["lamps"], plan["light"] = got, True
        if ceiling:
            if not plan.get("light"):
                plan["light"] = True
                plan.setdefault("lamps", jarvis_lamps.choose(style, plan))
            base = plan if plan.get("ceilings") else dict(plan, ceilings={"v": 0, "rooms": {}})
            if ceiling["do"] == "next" or "open" in ceiling["rooms"]:      # оффисын ажлын талбайн 600x600 хавтан ч загвартай тааз болно
                base = dict(base, ceilings=dict(base["ceilings"], open=True))
            rooms = jarvis_light.design(base)
            main = jarvis_light.main_room(rooms)
            got, why = jarvis_ceiling.assign(base, dict(ceiling, main=self._ceil_room or (main or {}).get("czone")), rooms)
            if why:
                self.reply(why + " Зураг өөрчлөгдөөгүй.", raw=True)
                return False
            plan["ceilings"] = got
        elif req["light"] and (req.get("lux") or not plan.get("ceilings")):      # "gereltuulgiig goyo bolgo": тааз ч шинэчлэгдэнэ
            plan["ceilings"] = jarvis_ceiling.fresh(random.randrange(1000), style)
            plan["sconces"] = {"v": random.randrange(1000), "rooms": {}}
        if sconces:
            if not plan.get("light"):
                plan["light"] = True
                plan.setdefault("lamps", jarvis_lamps.choose(style, plan))
            probe = plan if plan.get("sconces") else dict(plan, sconces={"v": random.randrange(1000), "rooms": {}})
            got, why = jarvis_sconce.assign(probe, sconces, [(q[2], q[3]) for q in jarvis_light.sconce_rooms(probe)])
            if why:
                self.reply(why + " Зураг өөрчлөгдөөгүй.", raw=True)
                return False
            plan["sconces"] = got
        if wall:
            got, why = jarvis_walls.assign(plan, wall, self._plan_walls(plan), jarvis_elev.ceiling_z(plan))
            if why:
                self.reply(why + " Зураг өөрчлөгдөөгүй.", raw=True)
                return False
            plan["wallart"] = got
        if paper:
            got, why = jarvis_wallpaper.apply(plan, paper, self._plan_walls(plan), style)
            if why:
                self.reply(why + " Зураг өөрчлөгдөөгүй.", raw=True)
                return False
            plan["papers"] = got
            if paper["do"] == "set" and not paper["rooms"] and not paper["walls"] and not paper["bed"] or "bedroom" in paper["rooms"]:
                jarvis_wallpaper.headboard(plan)
            plan = jarvis_plan.normalize(plan)
        if closet is not None:                              # хувцасны шүүгээ: таазанд тулсан эсвэл өмнөх h=2100
            plan["closet"] = closet
        fixed = []
        if carpet:
            soft = jarvis_parquet if carpet.get("what") == jarvis_parquet.WHAT else jarvis_carpet
            got, fixed = soft.apply(plan, carpet, style)
            if got is None:
                self.reply(" ".join(fixed) + " Зураг өөрчлөгдөөгүй.", raw=True)
                return False
            plan[soft.KEY] = got
            if not got:
                plan.pop(soft.KEY)
            elif carpet["do"] != "drop":
                jarvis_parquet.give_way(plan, soft.KEY)
        if veneer:
            got, why = jarvis_veneer.assign(plan, veneer, jarvis_render3d.PALETTE.get(style, jarvis_render3d.PALETTE["scandinavian"])["wood"])
            if why:
                self.reply(why + " Зураг өөрчлөгдөөгүй.", raw=True)
                return False
            plan["veneer"] = got
        painted = []
        if paint and plan.get("purpose") not in F.HOME:
            self.reply("Өрөө бүрийн будгийн өнгийг айлын зурагт зохиодог. Энэ зурагт бол \"budgiin ongiig saaral bolgo\" эсвэл кодоор нь (\"s 1005-g\") бичээрэй. Зураг өөрчлөгдөөгүй.")
            return False
        if paint:                                           # ханын будгийн өнгө (jarvis_wallpaint.request)
            if not (plan.get("products") or {}).get("paint"):
                got, errors = self._catalog().auto(["paint"], style)
                self._use_products(plan, got, auto=True)
            if not (plan.get("products") or {}).get("paint"):
                self.reply("Дэлгүүрүүдээс будаг олдсонгүй. Зураг өөрчлөгдөөгүй." + (f" ({'; '.join(errors[:2])})" if errors else ""))
                return False
            plan["tones"] = jarvis_harmony.Store(DATA_DIR).get(plan)
            painted = jarvis_wallpaint.apply(plan, paint, style)
            plan["mine"] = [*(plan.get("mine") or []), "paint"]
            if not painted:
                self.reply("Энэ зурагт тийм өрөө, эсвэл өрөөний хананд тохирох Samhwa-гийн цайвар өнгөнүүдийн дунд тийм код алга. Зураг өөрчлөгдөөгүй.")
                return False
        if isinstance(products, dict):
            self._use_products(plan, products, auto=swap)
        elif products:
            plan["products"] = {k: v for k, v in (plan.get("products") or {}).items() if products != "all" and k != products}
            if "board" not in plan["products"]:
                plan["accent"] = [v for v in plan.get("accent") or [] if v.split(":")[0] != "panel"]
            if "stone" not in plan["products"] and products in ("stone", "all"):
                plan["accent"] = ["artstone" if v == "stone" else v for v in plan.get("accent") or []]
        elif req["auto"]:
            self._auto_products(plan, style)
        if plan.get("purpose") in F.HOME and (plan.get("products") or {}).get("front"):
            plan["tones"] = jarvis_harmony.Store(DATA_DIR).get(plan) or plan.get("tones") or {}
        old_fronts = [k for k in jarvis_fronts.stale(plan) if not (isinstance(products, dict) and k in products)]
        if old_fronts:                                      # гал тогоо, модны өнгө солигдсон: хавтанг дагуулж дахин сонгоно
            plan["products"] = {k: v for k, v in plan["products"].items() if k not in old_fronts}
            self._auto_fronts(plan, style, only=old_fronts)
        lost = self._fit_products(plan) if plan.get("products") else []
        walls = self._plan_walls(plan)
        picked = [t for t in walls if t.get("mat")]
        home = plan.get("purpose") in F.HOME
        shown = not home or any("Дэлгээс" in n for n in last.get("layouts") or [])
        same = shown and all((old.get(k) or None) == (plan.get(k) or None) for k in ("accent", "decor", "light", "deskled", "lamps", "ceilings", "sconces", "wallart", "products", "style", "paints", "papers", "carpets", "parquet", "veneer", "closet"))
        if same:
            text = "\n".join("• " + r for r in jarvis_light.lamp_report(plan)) if lamps else "\n".join("• " + r for r in jarvis_light.ceiling_report(plan)) if ceiling else "\n".join("• " + r for r in jarvis_light.sconce_report(plan)) if sconces else "\n".join("• " + r for r in jarvis_walls.report(walls)) if wall else "\n".join("• " + r for r in jarvis_wallpaper.report(plan, walls, jarvis_elev.ceiling_z(plan))) if paper else "\n".join("• " + r for r in soft.report(plan)) if carpet else self._finish_text(plan, walls)
            self.reply("Зураг өөрчлөгдөөгүй: " + ("аль хэдийн ийм байна.\n" + text if text else "хасах зүйл энэ зурагт алга."), raw=True)
            return False
        asked = req["add"] + [m for k, m in (("board", "panel"), ("stone", "stone")) if isinstance(products, dict) and k in products]
        if isinstance(products, dict) and "tile" in products and not any(t["wet"] for t in walls):
            self.reply("Энэ зурагт плита наах нойтон өрөөний хана алга. Зураг өөрчлөгдөөгүй.")
            return False
        lack = [v for v in asked if not any(t["mat"] == v.split(":")[0] and v.partition(":")[2] in ("", t["zone"]) for t in picked)]
        if asked and len(lack) == len(asked) and not (req["remove"] or req["auto"] or req["decor"] is not None or req["light"] is not None):
            self.reply("Энэ материалыг тавих тохиромжтой хана олдсонгүй (хаалга, цонх, шил, шүүгээгүй, өөр материалгүй хана хэрэгтэй). "
                       "Зураг өөрчлөгдөөгүй. Өрөөг нь нэрлэж болно, эсвэл өмнөх материалыг эхлээд хасуулаарай.")
            return False
        self._acad_job = {"stage": "ханын өнгөлгөө, гэрэлтүүлгийг зурж байна", "start": time.time()}
        self.reply("Гэрлийг зурагт оруулж байна..." if lamps else "Таазыг зурагт сольж байна..." if ceiling else "Ханын гэрлийг зурагт сольж байна..." if sconces else "Ханын өнгийг зурагт сольж байна..." if paint else "Модон өнгөлгөө, хавтанг зурагт сольж байна..." if veneer else "Ханын загварыг зурагт сольж байна..." if wall else "Обойг зурагт оруулж байна..." if paper and paper["do"] != "drop" else "Обойг зургаас хасаж байна..." if paper else soft.NAME + ": зургаас хасаж байна..." if carpet and carpet["do"] == "drop" else soft.NAME + ": зурагт оруулж байна..." if carpet else "Ханын материал, чимэглэл, гэрэлтүүлгийг зурагт оруулж байна...")
        self.ui(lambda: self.set_hud("thinking"))
        ok = False
        try:
            self._last_plan = dict(last, plan=plan, time=time.time())
            edit = dict(last, direct=True) if last.get("handles") else None
            told = (command, (), True)
            if home:
                ok = bool(self._acad_pro(plan, "план, ханын дэлгээс, гэрэлтүүлэг", self._home_name(plan), edit=edit, elevations=True, asked=told, autofix=False,
                                         columns=self._acad_columns(first, plan["storey"] * 1000)))
            else:
                food = jarvis_venue.is_public(plan)
                name = jarvis_venue.MN[plan["purpose"]] if food else "Оффисын интерьер"
                what = (jarvis_venue.GEN[plan["purpose"]] if food else "оффисын") + " интерьерийн зураг"
                ok = bool(self._acad_pro(plan, what, name, interior=True, edit=edit, style=jarvis_arch.style_of(plan, first),
                                         asked=told, autofix=False))
            if ok:
                text = "Барааг зургийн бүх холбогдох хуудсанд шинэчиллээ." if swap else self._finish_text(plan, walls) or "Онцлох материал, чимэглэлийг хасаж, ханыг будгаар нь буцаалаа."
                if painted:
                    if paint["temp"]:
                        jarvis_harmony.Store(DATA_DIR).put(plan, plan["tones"])
                    text = "Ханын будгийг сольж, дэлгээс, материалын хүснэгт, тооцоог цуг шинэчиллээ.\n" + "\n".join(
                        "• " + t for t in jarvis_wallpaint.text(plan) or [f"ХӨ-1 {jarvis_wallpaint.main_color(plan)}: бүх хана"]) + "\nӨнгө бүр Samhwa-гийн жинхэнэ код. Дэлгэц дээр бага зэрэг өөр харагддаг тул авахын өмнө өнгөний дээжээр нь үзээрэй."
                if lamps:
                    rows = jarvis_light.lamp_report(plan)
                    text = "Гэрлийг солилоо. Тааз, дэлгээс, гэрлийн жагсаалт, чадлын тооцоо цуг шинэчлэгдсэн." + ("\nУнжсан гэрэл:\n" + "\n".join("• " + r for r in rows) if rows else "")
                    if lamps["key"] in jarvis_lamps.LAMPS and any(jarvis_lamps.pick(plan, p, jarvis_elev.ceiling_z(plan))[0] != lamps["key"] for p in hung):
                        text += "\n⚠️ Тааз нам тул унждаг гэрлийн оронд таазанд наадгийг тавилаа (хүн дайрахгүй байх ёстой)."
                if ceiling:
                    text = "Таазыг солилоо. Таазны план, огтлол, хувилбарууд, гэрлийн жагсаалт, чадлын тооцоо цуг шинэчлэгдсэн, рендерт ч ийм гарна.\n" + "\n".join(
                        "• " + r for r in jarvis_light.ceiling_report(plan)) + "\nДахин өөр болгох: \"taaziig oor bolgo\"." + ("\n" + jarvis_light.mag_warning(plan, ceiling)).rstrip()
                if sconces:
                    text = "Ханын гэрлийг солилоо. Дэлгээс, таазны план, гэрлийн жагсаалт, чадлын тооцоо цуг шинэчлэгдсэн, рендерт ч ийм гарна.\n" + "\n".join(
                        "• " + r for r in jarvis_light.sconce_report(plan)) + "\nДахин өөр болгох: \"haniin gerliig oor bolgo\"."
                if wall:
                    rows = jarvis_walls.report(walls)
                    text = "Ханын загварыг шинэчиллээ. Дэлгээс, материалын түүвэр, LED-ийн урт, чадлын тооцоо цуг өөрчлөгдсөн, рендерт ч ийм гарна.\n" + ("\n".join("• " + r for r in rows) or "Загваргүй, энгийн хана үлдлээ.") + \
                        "\nДахин өөр болгох: \"haniin zagvariig oor bolgo\". 3D-ээр харах: \"render hii\"."
                if veneer:
                    rows = jarvis_veneer.report(plan, walls, jarvis_elev.ceiling_z(plan))
                    text = "Модон өнгөлгөө, хавтанг шинэчиллээ. Дэлгээс, материалын түүвэр, рендер цуг өөрчлөгдөнө.\n" + "\n".join("• " + r for r in rows) + \
                        "\nБүх өнгийг харах: \"modon hanii ongo haruul\". 3D-ээр харах: \"render hii\"."
                if paper:
                    rows = jarvis_wallpaper.report(plan, walls, jarvis_elev.ceiling_z(plan))
                    text = "Обойг шинэчиллээ. Дэлгээс, материалын хүснэгт цуг өөрчлөгдсөн, рендерт ч ийм хээтэй гарна.\n" + "\n".join("• " + r for r in rows) + "\n" + jarvis_wallpaper.NOTE + \
                        "\nӨөр болгох: \"oboig oor bolgo\". Каталог: \"oboinii songolt haruul\"." if rows else "Обойг хаслаа, хана будагтай үлдлээ."
                if carpet:
                    rows, zig = soft.report(plan), soft is jarvis_parquet
                    text = soft.NAME + " шинэчлэгдлээ. Шалны зураг, материалын хүснэгт цуг өөрчлөгдсөн, рендерт ч ийм өнгө, хээтэй гарна.\n" + "\n".join("• " + r for r in rows) + "\n" + "\n".join(["⚠️ " + t for t in fixed] + [soft.note(plan)]) + \
                        ("\nӨөр болгох: \"zig zag shaliig oor bolgo\". Бүх өнгө: \"zig zag shalnii songolt haruul\"." if zig else "\nӨөр болгох: \"drojiig oor bolgo\". Бүх өнгө: \"drojiin songolt haruul\".") if rows else soft.NAME + " хасагдлаа, шал үндсэн материалтайгаа үлдлээ."
                if closet is not None:
                    text = (f"Хувцасны шүүгээнүүдийг таазанд тулгалаа, h={jarvis_elev.ceiling_z(plan)}. " if closet else "Хувцасны шүүгээнүүдийг өмнөх шиг h=2100 болголоо. ") + \
                        "Ханын дэлгээс, тавилгын жагсаалт цуг шинэчлэгдсэн." + ("\nХарах: \"shuugeeg neelttei haalttai render hii\". Тавилгачинд: \"huvtsasnii shuugeenii hemjeest zurag zur\"." if closet else "")
                if restyle:
                    text = f"Хэв маяг: {jarvis_arch.STYLES[restyle][0]}. Өрөөний байрлал хэвээр, материал, чимэглэл, гэрэл солигдлоо.\n" + text
                if picked and not swap and not lamps and not paint and not ceiling and not sconces and not wall and not paper and not veneer and not carpet and closet is None:
                    text += ("\nХасуулах бол \"хулсан хавтанг хас\" гэх мэт, өөр өрөөнд бол нэрлээрэй (\"хурлын өрөөний хананд гантиг оруул\"). "
                             "Мод, хулсыг гарах зам (коридор, хүлээн авах)-д өөрөө тавиагүй: тэндхийн өнгөлгөөг галын инженер зөвшөөрөх ёстой.")
                if plan.get("products") and not lamps and not paint and not ceiling and not sconces and not wall and not paper and not veneer and not carpet and closet is None:
                    text += "\n" + self.SWAP_HINT
                    if "board" in plan["products"]:
                        text += " Тавилгын хавтанг хананд өнгөлгөө болгоход галын ангиллыг нь худалдагчаас асууж, инженерээр зөвшөөрүүлнэ."
                if plan.get("light") and not swap and not paint and not paper and not carpet:
                    text += "\nГэрлийн тоо, лк нь урьдчилсан, инженер тооцоолж батална."
                if lost:
                    text += "\n⚠️ Тохирох сул хана үлдээгүй тул зурагт ороогүй: " + ", ".join(lost) + "."
                if lack:
                    text += "\n⚠️ Тохирох хана олдоогүй: " + ", ".join(
                        F.MATS[v.split(":")[0]]["short"] + (f" ({F.ROOM_MN[v.split(':')[1]]})" if ":" in v else "") for v in lack)
                self.reply(text, raw=True)
        except jarvis_acad.AcadError as e:
            self.reply(f"Ханын өнгөлгөө, гэрэлтүүлгийг зурж чадсангүй: {e}")
        except Exception as e:
            log(f"acad_finish_edit: {e}")
            self.reply(f"Ханын өнгөлгөө, гэрэлтүүлгийг зурж чадсангүй: {type(e).__name__}: {e}")
        finally:
            if not ok:
                self._last_plan = last
            self._acad_job = None
            self.ui(lambda: self.set_hud("idle"))
        return ok

    def style_command(self, c, what):
        """Хэв маягийн сан харуулах, хадгалсан зургаас сурах, мартах, өнгөт/хар ханатай план гаргах."""
        S = jarvis_styles
        try:
            if what == "library":
                self.reply(S.library_text(S.kind_of(c), self.my_styles.styles), raw=True, speak="Хэв маягуудаа бичлээ.")
            elif what == "forget":
                n = self.my_styles.forget()
                self.reply("Таны зургаас сурсан хэв маягийг устгалаа. Зургийн файлууд тань хэвээрээ." if n else "Таны зургаас сурсан хэв маяг алга.")
            elif what == "learn":
                self._learn_styles()
            else:
                self._present_plan(what)
        except Exception as e:
            log(f"styles {what}: {type(e).__name__}: {e}")
            self.reply(f"Хэв маягийн ажил болсонгүй: {type(e).__name__}: {e}")
        finally:
            self.ui(lambda: self.set_hud("idle"))

    def _learn_styles(self):
        """Хэрэглэгчийн зургийн сангаас (data\\idea, хуучин Pictures\\JARVIS\\design) хэв маяг сурна. Урьд үзсэн зургийг дахин илгээхгүй."""
        S, G = jarvis_styles, self.gallery
        fresh = G.fresh()
        if not fresh and not G.seen:
            self.gallery_command("open")
            return
        if fresh:
            if not self._gallery_ready():
                return
            self.reply(f"Шинэ {len(fresh)} файл байна, үзэж байна...")
            self._gallery_learn()
        if not G.rows:
            self.reply("Зургаас дотор заслын хэв маяг таньж чадсангүй. Хэв маяг өөрчлөгдөөгүй.")
            return
        got = S.learn(G.rows)
        self.my_styles.set(got)
        lines = [f"• {S.TYPES[k].capitalize()} ({r['count']} зураг): {r['desc']}" for k, r in got.items()]
        auto = [S.TYPES[k] for k, r in got.items() if r["count"] >= S.MIN_AUTO]
        text = f"Таны {len(G.rows)} зургаас хэв маяг сурлаа:\n" + "\n".join(lines)
        if auto:
            text += "\nШинэ зурагт (" + ", ".join(auto) + ") хэв маяг нэрлээгүй бол үүнийг хэрэглэнэ."
        text += "\nБэлэн зурагт: \"minii zagvaraar bolgo\". Болиулах: \"minii hev mayagiig mart\"."
        self.reply(text, raw=True, speak="Зургуудаас тань хэв маяг сурлаа.")

    IDEA_HINT = "Хэрэглэх: \"{n}-r {room} hii\". Хасах: \"{n}-r sanaag ustga\". Бүгдийг харах: \"sanaanuudaa haruul\"."

    # ---------- Дизайны санаа ----------
    def idea_command(self, command, want):
        """Зургаас санаа авах (Pinterest цонх, хуулсан зураг, нээлттэй сан), жагсаах, хасах, зурагт хэрэглэх."""
        try:
            {"look": self._idea_look, "clip": self._idea_clip, "find": self._idea_find, "list": self._idea_list,
             "forget": self._idea_forget, "use": self._idea_use}[want["do"]](command, want)
        except Exception as e:
            log(f"idea {want['do']}: {type(e).__name__}: {e}")
            self.reply(f"Санааны ажил болсонгүй: {type(e).__name__}: {e}")
        finally:
            self.ui(lambda: self.set_hud("idle"))

    # ---------- Дизайны дүрэм (jarvis_rules) ----------
    def rule_command(self, want):
        """Reels үзэж эсвэл хэлсэн үгнээс дүрэм гаргах, жагсаах, хасах. Зөвшөөрөлгүйгээр юу ч хадгалахгүй."""
        try:
            {"reel": self._rule_reel, "say": self._rule_say, "list": self._rule_list, "forget": self._rule_forget}[want["do"]](want)
        except Exception as e:
            log(f"rule {want['do']}: {type(e).__name__}: {e}")
            self.reply(f"Дүрмийн ажил болсонгүй: {type(e).__name__}: {e}")
        finally:
            self.ui(lambda: self.set_hud("idle"))

    def _rule_ready(self, reel):
        if not any(a[0] == "gemini" for a in self._ai_attempts(False)):
            self.reply("Дүрэм гаргахад Gemini түлхүүр хэрэгтэй. Тохиргоонд оруулаарай.")
            return False
        if reel and not CONFIG.get("reel_look_ok"):
            if not self.ask_yes_no("JARVIS - reels-ээс сурах", "Линкийг хөтөч дээр тань нээнэ. Видеог та өөрөө тоглуулж, таалагдсан кадр дээрээ зогсоогоод \"Энэ кадрыг ав\" товчийг дарна.\n\n"
                                   "Дарсан БҮРТ тэр цонхны хуудсыг НЭГ удаа зураг авч, эцэст нь Google Gemini руу илгээж дүрэм гаргуулна. Хуудсан дээр харагдаж байгаа сэтгэгдэл, чат ч зурагт орно, "
                                   "тиймээс хувийн зүйлээ хаагаарай.\n\nВидеог татахгүй, өөрөө зураг авахгүй, кадрыг хадгалахгүй.\n\nЗөвшөөрөх үү? (Дахин асуухгүй.)"):
                self.reply("За, reels-ийг үзсэнгүй.")
                return False
            CONFIG["reel_look_ok"] = True
            save_config()
        return True

    def _rule_reel(self, want):
        if sys.platform != "win32":
            self.reply("Дэлгэц харах нь зөвхөн Windows дээр ажиллана.")
            return
        if self._reel:
            self.reply("Өмнөх видеоны \"Reels-ээс сурах\" цонх нээлттэй байна. Тэрийг дуусгаад эсвэл болиод дахин илгээгээрэй.")
            return
        if not self._rule_ready(True):
            return
        self._reel = {"url": want["url"], "site": jarvis_rules.site_of(want["url"]), "shots": [], "busy": False}
        webbrowser.open(want["url"])
        self.reply(f"{self._reel['site']}-ийн видеог хөтөч дээр нээлээ. Тоглуулаад, таалагдсан газраа зогсоогоод \"Энэ кадрыг ав\" товчийг дараарай. "
                   f"{jarvis_rules.FRAMES} хүртэл кадр авч болно, өөр өөр өнцгөөс 3-5 байхад хангалттай.", raw=True, speak="Видеог нээлээ. Таалагдсан кадраа сонгоорой.")
        self.ui(self._reel_panel)

    def _reel_panel(self):
        """Дэлгэцийн буланд байх жижиг цонх: кадр авах, дүрэм гаргах, болих."""
        s = self._reel
        try:
            win = s["win"] = tk.Toplevel(self.root)
            win.title("Reels-ээс сурах")
            win.configure(bg="#04101a")
            win.attributes("-topmost", True)
            win.resizable(False, False)
            s["text"] = tk.StringVar(value="Видеогоо зогсоогоод кадраа аваарай.")
            tk.Label(win, textvariable=s["text"], bg="#04101a", fg="#c6e8f3", justify="left", wraplength=300, font=("Segoe UI", 10)).pack(anchor="w", padx=12, pady=(10, 6))
            row = tk.Frame(win, bg="#04101a")
            row.pack(fill="x", padx=12, pady=(0, 10))
            work = lambda fn: threading.Thread(target=fn, daemon=True).start()
            ttk.Button(row, text="Энэ кадрыг ав", command=lambda: work(self._reel_shot)).pack(side="left")
            ttk.Button(row, text="Дүрэм гарга", command=lambda: work(self._reel_done)).pack(side="left", padx=6)
            ttk.Button(row, text="Болих", command=self._reel_cancel).pack(side="left")
            win.protocol("WM_DELETE_WINDOW", self._reel_cancel)
            win.update_idletasks()
            win.geometry(f"+{win.winfo_screenwidth() - win.winfo_reqwidth() - 30}+{win.winfo_screenheight() - win.winfo_reqheight() - 110}")
            self.root.iconify()                              # JARVIS-ийн цонх видеог халхлахгүй
        except Exception as e:
            log(f"reel panel: {e}")
            self._reel_close()
            self.reply("Кадр авах цонхыг нээж чадсангүй. Видеоны дэлгэцийн зургийг хуулаад \"huulsan zurgaas sanaa av\" гэж болно.", raw=True)

    def _reel_close(self):
        s, self._reel = self._reel, None

        def close():
            if s and s.get("win"):
                s["win"].destroy()
                s["text"] = None                             # tk хувьсагчийг үндсэн thread дээр чөлөөлнө
            self.root.deiconify()
        self.ui(close)
        return s

    def _reel_cancel(self):
        if self._reel and self._reel["busy"]:
            return
        self._reel_close()
        self.reply("За, болилоо. Юу ч хадгалаагүй.")

    def _reel_shot(self):
        """Товч нэг дарахад нэг кадр."""
        s = self._reel
        if not s or s["busy"]:
            return
        s["busy"], say = True, lambda t: self.ui(lambda: s["text"].set(t))
        try:
            if len(s["shots"]) >= jarvis_rules.FRAMES:
                say(f"{jarvis_rules.FRAMES} кадр болсон. \"Дүрэм гарга\" дээр дараарай.")
                return
            hidden = threading.Event()
            self.ui(lambda: (s["win"].withdraw(), hidden.set()))
            hidden.wait(3)
            try:
                img, why = self._idea_window(True, s["site"], s)
            finally:
                self.ui(s["win"].deiconify)
            if img is None:
                say({"private": "Тэр цонх нууц үг, банкны цонх шиг тул зураг аваагүй.", "covered": "Хөтчийн цонх өөр цонхны ард байна. Урд нь гаргаад дахин дараарай.",
                     "declined": "Кадр аваагүй. Видеотой табаа урд нь гаргаад дахин дараарай."}.get(why, "Видеотой хөтчийн цонх олдсонгүй. Нээгээд дахин дараарай."))
                return
            import io
            buf = io.BytesIO()
            img.save(buf, "PNG")
            s["shots"].append(jarvis_styles.shrink(buf.getvalue(), 1200))
            say(f"{len(s['shots'])} кадр авлаа ({jarvis_rules.FRAMES} хүртэл). Үргэлжлүүлээд дараагийн кадраа, эсвэл \"Дүрэм гарга\" дээр дараарай.")
        except Exception as e:
            log(f"reel shot: {type(e).__name__}: {e}")
            say(f"Кадр авч чадсангүй ({type(e).__name__}). Дахин дараарай.")
        finally:
            s["busy"] = False

    def _reel_done(self):
        s = self._reel
        if not s or s["busy"]:
            return
        if not s["shots"]:
            self.ui(lambda: s["text"].set("Эхлээд дор хаяж нэг кадр аваарай."))
            return
        self._reel_close()
        try:
            self.reply(f"{len(s['shots'])} кадраас дизайны дүрэм гаргаж байна...")
            self.ui(lambda: self.set_hud("thinking"))
            self._rule_offer(*jarvis_rules.watch(s["shots"], self._check_look), s["site"], s["url"], "Кадруудаас дүрэм болгох дотор засал таньж чадсангүй. Өрөө тод харагдаж байгаа кадрууд сонгоорой.")
        except Exception as e:
            log(f"reel rules: {type(e).__name__}: {e}")
            self.reply(f"Дүрэм гаргаж чадсангүй: {e}. Юу ч хадгалаагүй.")
        finally:
            self.ui(lambda: self.set_hud("idle"))

    def _rule_say(self, want):
        if not self._rule_ready(False):
            return
        self.ui(lambda: self.set_hud("thinking"))
        self._rule_offer(*jarvis_rules.said(want["text"], self._check_look), "таны үг", "", "Үүнийг зурагт хэрэглэх дүрэм болгож чадсангүй. Би мод, металл, чулуу, өнгө, гал тогооны арал, ханын болон таазны загварын дүрэм ойлгоно. "
                         "Жишээ нь: \"durem nem: hushga modtoi bol har bish, guulin metall hosluul\".")

    def _rule_offer(self, rules, notes, src, link, none):
        """Санал болгосон дүрмүүдийг харуулж, хэрэглэгчийн сонгосныг хадгална."""
        R = jarvis_rules
        tips = "\nЗурагт өөрөө хэрэглэж чадахгүй ч анхаарах зөвлөмж:\n" + "\n".join("• " + n for n in notes) if notes else ""
        if not rules:
            self.reply(none + tips, raw=True)
            return
        new = self.rules.fresh(rules)
        if not new:
            self.reply("Эдгээр дүрэм санд аль хэдийн байна:\n" + "\n".join("• " + R.describe(r) for r in rules) + tips, raw=True)
            return
        picked = self._pick_rules([R.describe(r) for r in new])
        added = self.rules.add([new[i] for i in picked], src, link)
        if not added:
            self.reply(("Дүрмийн сан дүүрсэн, хэрэггүйг нь устгаарай." if picked else "За, дүрэм хадгалсангүй.") + tips, raw=True)
            return
        self.reply(f"{len(added)} дүрэм хадгаллаа, шинэ зураг бүрт хэрэглэнэ:\n" + "\n".join(R.line(r) for r in added) + "\n" + R.HINT + tips, raw=True, speak=f"{len(added)} дүрэм хадгаллаа.")

    def _pick_rules(self, lines):
        """Чагттай жагсаалт: зөвшөөрсөн мөрүүдийн дугаар. Цонхыг хаавал юу ч сонгоогүй."""
        job = jarvis_phone.current()
        if job is not None:
            return list(range(len(lines))) if job.ask("", "Эдгээр дүрмийг шинэ зураг бүрт хэрэглэх үү?\n\n" + "\n".join("• " + t for t in lines)) else []
        done, out = threading.Event(), []

        def show():
            try:
                win = tk.Toplevel(self.root)
                win.title("JARVIS - дүрэм зөвшөөрөх")
                win.configure(bg="#04101a")
                tk.Label(win, text="Эдгээр дүрмийг шинэ зураг бүрт хэрэглэх үү? Хэрэггүйнхээ чагтыг аваарай.", bg="#04101a", fg="#c6e8f3", font=("Segoe UI", 11)).pack(anchor="w", padx=14, pady=(12, 6))
                marks = []
                for t in lines:
                    v = tk.BooleanVar(win, value=True)
                    marks.append(v)
                    tk.Checkbutton(win, text=t, variable=v, bg="#04101a", fg="#d7f6ff", selectcolor="#0b2030", activebackground="#04101a", activeforeground="#d7f6ff", justify="left",
                                   anchor="w", wraplength=640, font=("Segoe UI", 10)).pack(anchor="w", fill="x", padx=14, pady=3)
                row = tk.Frame(win, bg="#04101a")
                row.pack(fill="x", padx=14, pady=12)

                def close(ok):
                    out.extend(i for i, v in enumerate(marks) if ok and v.get())
                    win.destroy()
                    done.set()
                ttk.Button(row, text="Хадгалах", command=lambda: close(True)).pack(side="right", padx=6)
                ttk.Button(row, text="Болих", command=lambda: close(False)).pack(side="right")
                win.protocol("WM_DELETE_WINDOW", lambda: close(False))
                win.lift()
                win.focus_force()
            except Exception as e:
                log(f"pick rules: {e}")
                done.set()
        self.ui(show)
        done.wait()
        return out

    def _rule_list(self, want):
        R, items = jarvis_rules, self.rules.items
        if not items:
            self.reply("Дизайны дүрэм хадгалаагүй байна. Reels-ийн линкээ \"durem gargaj sur\" гэдэгтэй хамт илгээх, эсвэл \"durem nem: hushga modtoi bol guulin metall hosluul\" гэж бичээрэй.", raw=True)
            return
        self.reply("Хадгалсан дизайны дүрмүүд:\n" + "\n".join(R.line(r) + (f" ({r['src']})" if r["src"] else "") for r in items) + "\n" + R.HINT, raw=True, speak=f"{len(items)} дүрэм байна.")

    def _rule_forget(self, want):
        if want["all"] and not want["ids"] and self.rules.items and not self.ask_yes_no("JARVIS - дүрэм устгах", f"Хадгалсан {len(self.rules.items)} дүрмийг бүгдийг устгах уу?"):
            self.reply("За, дүрмүүд хэвээр.")
            return
        gone = self.rules.forget(want["ids"], want["all"] and not want["ids"])
        self.reply((", ".join(map(str, gone)) + "-р дүрмийг хаслаа. Зурсан зургууд өөрчлөгдөхгүй.") if gone else "Ийм дугаартай дүрэм алга. \"durmuudee haruul\" гэж дугаарыг нь хараарай.", raw=True)

    def _apply_rules(self, plan, style, c, rest):
        """Хадгалсан дүрмүүдийг шинэ планд: металл, гал тогоо, өрөөний өнгө, онцлох хана, тааз. Энэ командад нэрлэсэн зүйл давуу. Хэрэглэсэн дүрмүүд."""
        R, rules = jarvis_rules, self.rules.items
        pal = jarvis_render3d.PALETTE.get(style, jarvis_render3d.PALETTE["scandinavian"])
        asked = jarvis_harmony.request(c, lambda ws: self._has(c, ws), new=True) if R.kind_of(plan) == "house" else None
        used = R.tones(plan, rules, pal, asked)
        if plan.get("wallart") or plan.get("ceilings"):
            named = [k for k, hit in (("wallart", jarvis_walls.named(rest, lambda ws: self._has(rest, ws))), ("ceiling", jarvis_ceiling.named(c, lambda ws: self._has(c, ws)))) if hit]
            used += R.shapes(plan, rules, self._plan_walls(plan), jarvis_elev.ceiling_z(plan), jarvis_light.design(plan), named)
        return used

    # ---------- Үзүүлсэн байшингийн хэв шинж ----------
    LOOK_HINT = "Дараа нь хэрэглэх: \"iim hev mayagtai 15x10 baishin zur\", эсвэл зурсан планд: \"ene hev mayagiig minii pland oruul\"."
    LOOK_NONE = ("Хадгалсан байшингийн хэв шинж алга. Pinterest дээр таалагдсан байшингийнхаа зургийг дарж томруулаад \"pinterest deerh zurag shig baishin zur\" "
                 "гэж, эсвэл зургаа хуулаад \"huulsan zurag shig baishin zur\" гэж бичээрэй.")

    def look_command(self, command, want):
        """Байшингийн зургийн хэв шинжийг уншиж хадгалах, шинэ хэмжээ, өрөөнд эсвэл бэлэн планд тохируулах."""
        try:
            do, item = want["do"], None
            if do == "list":
                self.reply("Хадгалсан байшингийн хэв шинжүүд:\n" + "\n".join(map(jarvis_housepic.line, self.house_looks.items)) + "\nДугаараар нь: \"" +
                           f"{self.house_looks.items[-1]['id']}-r zagvaraar 15x10 baishin zur\"." if self.house_looks.items else self.LOOK_NONE, raw=True)
                return
            if do == "forget":
                self.reply(f"{want['id']}-р хэв шинжийг хаслаа." if self.house_looks.forget(want["id"]) else "Ийм дугаартай хэв шинж алга.")
                return
            if do == "read":
                item = self._look_read(want)
                if not item:
                    return
                if not want["draw"]:
                    self.reply(f"{item['id']}-р хэв шинж болгож хадгаллаа.\n" + "\n".join(jarvis_housepic.describe(item["look"])) + "\n" + self.LOOK_HINT, raw=True,
                               speak="Байшингийн хэв шинжийг хадгаллаа.")
                    return
            item = item or self.house_looks.get(want["id"])
            if not item:
                self.reply(f"{want['id']}-р хэв шинж алга. \"baishingiin zagvaruudaa haruul\" гэж дугаарыг нь хараарай." if want["id"] and self.house_looks.items else self.LOOK_NONE, raw=True)
                return
            if do == "apply":
                self._look_apply(command, item)
            else:
                self._look_draw(command, item, confirm=do == "read")
        except jarvis_acad.AcadError as e:
            self.reply(str(e))
        except Exception as e:
            log(f"house look {want['do']}: {type(e).__name__}: {e}")
            self.reply(f"Хэв шинжийн ажил болсонгүй: {type(e).__name__}: {e}")
        finally:
            self._house_look = None
            self.ui(lambda: self.set_hud("idle"))

    def _look_read(self, want):
        """Нээлттэй Pinterest цонх, сүүлийн цонх эсвэл хуулсан зургийг НЭГ удаа уншина. Хадгалсан мөр эсвэл None."""
        import io
        from PIL import Image, ImageGrab
        if sys.platform != "win32":
            self.reply("Дэлгэц харах нь зөвхөн Windows дээр ажиллана.")
            return None
        if not any(a[0] == "gemini" for a in self._ai_attempts(False)):
            self.reply("Зураг үзэхэд Gemini түлхүүр хэрэгтэй. Тохиргоонд оруулаарай.")
            return None
        if not CONFIG.get("house_look_ok"):
            if not self.ask_yes_no("JARVIS - байшингийн зургаас санаа авах", "Таныг зураг шиг байшин зур гэх БҮРТ би нээлттэй Pinterest цонх, таны нэрлэсэн цонх эсвэл "
                                   "хуулсан зургийг НЭГ удаа Google Gemini руу илгээж, давхар, өрөөний бүрдэл, ойролцоо байрлал, гадна талын материалыг нь таниулна.\n\n"
                                   "Өөр цонх, хөтчийн бусад таб илгээхгүй. Зургийг хадгалахгүй, өөрөө гүйлгэж, дарахгүй.\n\nЗөвшөөрөх үү? (Дахин асуухгүй.)"):
                self.reply("За, зургийг үзсэнгүй.")
                return None
            CONFIG["house_look_ok"] = True
            save_config()
        if want["src"] == "clip":
            img, why, src = ImageGrab.grabclipboard(), "clip", "хуулсан зураг"
            if isinstance(img, list):
                img = next((Image.open(p) for p in img if str(p).lower().endswith(jarvis_styles.EXT)), None)
        else:
            img, why = self._idea_window(want["src"] == "pin")
            src = "Pinterest" if want["src"] == "pin" else "дэлгэц"
        if img is None:
            copy_ = self.IDEA_COPY.format(say="huulsan zurag shig baishin zur")
            self.reply({"declined": "За, цонхыг харсангүй. Байшингийн зурагтай табаа урд нь гаргаад дахин бичээрэй. " + copy_,
                        "private": "Тэр цонх нууц үг, банк эсвэл төлбөрийнх байж магадгүй тул зургийг нь аваагүй. " + copy_,
                        "covered": "Цонх өөр цонхны ард байна. Урд нь гаргаад дахин бичээрэй.",
                        "clip": "Хуулсан зураг алга. Зураг дээр баруун товч дараад \"Copy image\" гэж сонгоод дахин бичээрэй."}.get(
                            why, "Нээлттэй хөтчийн цонх олдсонгүй. Байшингийн зургаа Chrome, Edge дээр нээгээд дахин бичээрэй. " + copy_), raw=True)
            return None
        self.reply("📸 Зургийг нэг удаа харж, байшингийн хэв шинжийг нь уншиж байна...")
        self.ui(lambda: self.set_hud("thinking"))
        buf = io.BytesIO()
        img.convert("RGB").save(buf, "PNG")
        look = jarvis_housepic.read(jarvis_styles.shrink(buf.getvalue(), 1800), self._check_look)
        if not look:
            self.reply("Зургаас байшингийн план, гадна талыг таньж чадсангүй. Нэг зургийг томруулж нээгээд дахин үзүүлээрэй.")
            return None
        return self.house_looks.add(look, src)

    def _look_draw(self, command, item, confirm):
        """Хэв шинжийг хэрэглэгчийн хэлсэн хэмжээ, өрөөнд тохируулж шинэ байшин төлөвлөнө. confirm: ойлгосныг нь эхлээд батлуулна."""
        H, asked, look = jarvis_housepic, command, item["look"]
        look, said = H.tweak(look, command)
        while confirm:
            path = DATA_DIR / "house_look.png"
            H.board(look, path)
            self.ui(lambda: self.set_hud("idle"))
            text = f"Зургаас ингэж ойлголоо ({item['id']}-р хэв шинж болгож хадгалсан):\n" + "\n".join("• " + t for t in H.describe(look)) + \
                "\n\nХуулбарлахгүй: энэ санаагаар шинэ план гаргана. Хэмжээг таны хэлснээр, хэлээгүй бол өрөөндөө хүрэлцэхээр авна."
            action, change = self.plan_review({}, str(path), text, "📐 Ийм маягтай план гаргах", title="Байшингийн зургаас ойлгосон нь",
                                              hint="Буруу ойлгосон, өөр байх зүйл байвал бичээд \"Өөрчлөх\" дарна (жишээ: 16x12, 4 унтлагын өрөөтэй, гаражгүй, тагтгүй):")
            if action == "cancel":
                self.reply(f"За, зурсангүй. Хэв шинж {item['id']}-р дугаараар хадгалагдсан. " + self.LOOK_HINT, raw=True)
                return
            if action == "draw":
                break
            if action == "change":
                asked = change + ", " + asked               # сүүлд хэлсэн нь түрүүлж уншигдана
                look, more = H.tweak(look, change)
                self.reply(("Зассан: " + ", ".join(more) + ".") if more else "Тэмдэглэлээ, план гаргахдаа тусгана.")
        if not confirm:
            self.reply(f"{item['id']}-р хэв шинжээр зурж байна" + (f" ({', '.join(said)})" if said else "") + ": " + ". ".join(H.describe(look)[:1]) + ".")
        self._house_look = look
        c = command.lower()
        if self._has(c, self.SKETCHUP_WORDS + ["sketch!", "скетч!", "skech!"]) or self.last_app == "sketchup" and not self._has(c, ["autocad", "автокад", "autokad", "cad", "кад"]):
            self.house_plan_task(asked)
        else:
            self.last_app = "autocad"
            self._acad_house(asked)

    def _look_apply(self, command, item):
        """Хэв шинжийг хэрэглэгчийн бэлэн (JARVIS-ийн зурсан) планд оруулна. Өрөөг хөдөлгөхгүй."""
        H = jarvis_housepic
        self.last_app = "autocad"
        found = self._plan_from_open_drawing()
        if found and (not self._last_plan or os.path.normcase(found["dwg"]) != os.path.normcase(str(self._last_plan.get("dwg")))):
            self._last_plan = found
        last = self._last_plan
        if not last or not last.get("plan"):
            self.reply("Нээлттэй зураг JARVIS-ийн зурсан план биш тул өрөө, ханыг нь найдвартай уншиж чадахгүй. Хэмжээ, өрөөг нь хэлбэл шинээр гаргана, "
                       "жишээ нь: \"iim hev mayagtai 2 davhar 14x10 baishin zur, 3 untlagiin oroo\".", raw=True)
            return
        if last["plan"].get("purpose", "house") != "house":
            self.reply("Байшингийн хэв шинжийг зөвхөн айлын байшингийн планд оруулна. Энэ зураг өөр төрлийнх тул өөрчлөөгүй.")
            return
        look, _ = H.tweak(item["look"], command)
        new, got, left = H.apply(jarvis_plan.normalize(last["plan"]), look, H.named(command, self._has))
        if self._same_plan(new, last["plan"]):
            self.reply("Энэ хэв шинж планд тань аль хэдийн орсон байна, зураг өөрчлөгдөөгүй.")
            return
        self.reply(f"{item['id']}-р хэв шинжийг планд тань оруулж байна. Өрөөний байрлал, хэмжээ хэвээр.\nОрсон: " + ", ".join(got) + "." +
                   (f"\nОруулаагүй, өрөө нэмэх эсвэл зөөх шаардлагатай: {', '.join(left)}. Хүсвэл тусад нь хэлээрэй." if left else ""))
        self._acad_job = {"stage": "хэв шинжийг планд оруулж байна", "start": time.time()}
        try:
            ok = self._acad_house(last.get("command") or "baishin", start=new, edit=dict(last, direct=True) if last.get("handles") else None, direct=True, change=command)
            if not ok:
                self._last_plan = last
        except Exception:
            self._last_plan = last
            raise
        finally:
            self._acad_job = None

    def _look_house(self, command, look):
        """Хэв шинжээр шинэ байшин: хэлсэн хэмжээ, давхар, өрөөг баримталж, хэлээгүйг нь зургаас авна. Хувилбарууд эсвэл []."""
        H, N, c = jarvis_housepic, jarvis_planner, command.lower()
        self._look_left = []
        p, floors, cars = jarvis_sketchup.parse_house(command), look["floors"], look["cars"]
        if re.search(r"(?:\d|нэг|neg|хоёр|hoyor|гурван|gurvan)\s*-?\s*(?:давхар|davhar)", c):
            floors = p["floors"]
        if floors == 1 and (look["floors"] > 1 or {"lounge", "balcony"} & set(look["feat"])):
            look = copy.deepcopy(look)
            look["feat"] = [k for k in look["feat"] if k not in ("lounge", "balcony")]
            if look["facade"]:
                look["facade"]["extra"] = [k for k in look["facade"].get("extra") or [] if k != "glazed"]
            self._house_look = look
            self.reply("1 давхар тул зургийн 2-р давхрын хэсэг (тагт, дээд холл, өндөр шил)-ийг авсангүй.")
        sized, told = re.search(r"\d\s*(?:m|м|metr|метр)?\s*[xх×*]\s*\d", c), N.bedrooms(command)
        beds = min(5, told or H.beds_of(look) or (3 if floors > 1 else 2))
        if sized:
            w, d = max(p["w"], p["d"]), min(p["w"], p["d"])
            if (w, d) != (p["w"], p["d"]):
                self.reply(f"Амьдрах өрөөнүүд нар үзэхээр урт талыг нь урагш харууллаа ({w:g}x{d:g} м).")
        else:
            w, d = H.default_size(look, floors, beds, cars)
            self.reply(f"Хэмжээ хэлээгүй тул {beds} унтлагын өрөөнд хүрэлцэхээр {w:g}x{d:g} м-ээр төлөвлөлөө. Өөр хэмжээ бол бичээрэй.")
        self.reply("Шат, өрөөний байрлалыг өөр өөрөөр туршиж, хувилбаруудыг харьцуулж байна...")
        items, left = H.design(look, w, d, floors, beds, storey=p["storey"], fixed_beds=bool(told))
        if (told or 0) > 5:
            left.append(f"{told} унтлагын өрөө (төлөвлөгч 5 хүртэл гаргадаг)")
        self._look_left = left
        if left and items:
            self.reply(f"{w:g}x{d:g} м-т багтаагүй тул хассан, өөрчилсөн: " + "; ".join(left) + ".")
        return items

    # ---------- Зургийн сан data\\idea (jarvis_gallery) ----------
    def gallery_command(self, want):
        """Хавтсыг нээх эсвэл шинэ зургуудыг нь үзэх."""
        folder = DATA_DIR / "idea"
        try:
            folder.mkdir(parents=True, exist_ok=True)
            if want == "again":
                self.gallery.again()
            n, bad = len(self.gallery.fresh()), jarvis_gallery.files(DATA_DIR)[1]
            have = self.gallery.now
            if bad:
                self.reply(f"{bad} файлыг (HEIC г.м.) уншиж чадахгүй, JPG эсвэл PNG болговол үзнэ.", speak="")
            if self.gallery.bad:
                self.reply("Нээгдэхгүй файл: " + "; ".join(self.gallery.bad[:5]), speak="")
            if want == "open" or not have:
                try:
                    os.startfile(str(folder))
                except Exception as e:
                    log(f"open idea folder: {e}")
                self.reply(f"Таалагдсан зургуудаа энэ хавтсанд хийгээрэй: {folder}\nБуйдан, ТВ хана, өрөө, гадна талын зураг, Pinterest-ийн бүтэн хуудасны зураг холилдсон байж болно, би өөрөө ялгана." +
                           (f"\nОдоо {len(have)} зураг байна, үүнээс {n}-ийг үзээгүй" + (": \"idea havtasaa uz\" гээрэй." if n else ".") if have else "\nОдоо хавтас хоосон байна (.png, .jpg, .webp, .bmp уншина)."), raw=True, speak="Зургийн хавтас.")
                return
            if not n:
                self.reply(f"Хавтсанд {len(have)} зураг байна, бүгдийг үзсэн:\n{jarvis_gallery.table(self.gallery.state())}\nТаны зургаас гаргасан ТВ ханын {len(self.gallery.walls)} загвар санд байна." +
                           "".join(f"\n• №{w['id']}: {jarvis_tvwall.info(w['recipe'])}" for w in self.gallery.walls[-8:]) + "\nДахин үзүүлэх: \"idea havtasaa dahin uz\".", raw=True)
                return
            if self._gallery_ready():
                self.reply(f"Зургийн хавтсанд шинэ {n} файл байна, үзэж байна. Бүтэн хуудас олон бол хэдэн минут болно, дуусмагц хэлнэ.")
                self._gallery_learn()
        except Exception as e:
            log(f"gallery {want}: {type(e).__name__}: {e}")
            self.reply(f"Зургийн хавтасны ажил болсонгүй: {type(e).__name__}: {e}")
        finally:
            self.ui(lambda: self.set_hud("idle"))

    def _gallery_ready(self, quiet=False):
        """Gemini түлхүүр, нэг удаагийн зөвшөөрөл. quiet: түлхүүргүй бол дуугүй алгасна, татгалзсан бол энэ удаагийн ажиллагаанд дахин асуухгүй."""
        if not any(a[0] == "gemini" for a in self._ai_attempts(False)):
            if not quiet:
                self.reply("Зураг үзэхэд Gemini түлхүүр хэрэгтэй. Тохиргоонд оруулаарай.")
            return False
        if CONFIG.get("gallery_look_ok"):
            return True
        if quiet and getattr(self, "_gallery_no", False):
            return False
        if not self.ask_yes_no("JARVIS - зургийн сан", f"{DATA_DIR / 'idea'} болон Pictures\\JARVIS\\design хавтсанд таны хийсэн зургуудыг жижигрүүлээд Google Gemini руу илгээж, ТВ хана, буйдан, өнгө, "
                               "материалыг нь таниулах уу?\n\nЗураг бүрийг НЭГ удаа илгээнэ. Дараа шинэ зураг нэмбэл өрөөний дизайн сонгохын өмнө өөрөө үзнэ. Энэ хавтсанд хувийн зураг битгий хийгээрэй.\n\n"
                               "Үүнийг дахин асуухгүй."):
            self._gallery_no = True
            self.reply("За, хавтасны зургуудыг үзсэнгүй.", speak="")
            return False
        CONFIG["gallery_look_ok"] = True
        save_config()
        return True

    def _gallery_learn(self, quiet=False):
        """Шинэ зургуудыг үзэж ТВ хана, буйдан, өрөөний санааг санд нэмнэ. Тайланг хэлж, үр дүнг буцаана."""
        self.ui(lambda: self.set_hud("thinking"))
        r = self.gallery.learn(self._check_look, self._check_stage, *(() if quiet else (jarvis_gallery.MAX_ALL, time.sleep)))
        for e in r["errors"]:
            log(f"gallery: {e}")
        new, _ = self.ideas.add(r["ideas"], "таны хавтас")
        text = jarvis_gallery.report(r, self.gallery.walls)
        if new:
            text += f"\nӨрөөний {len(new)} санаа дугаартай хадгаллаа ({new[0]['id']}-{new[-1]['id']}). " + self.IDEA_HINT.format(n=new[0]["id"], room=jarvis_ideas.SAY[new[0]["room"]])
        if not quiet or r["pics"]:
            self.reply(text, raw=True, speak="Зургуудыг чинь үзлээ.")
        return r

    def _gallery_fresh(self):
        """Дизайн сонгохын өмнө: хавтсанд үзээгүй зураг байвал үзнэ. Болохгүй бол ажлыг зогсоохгүй, бэлэн загвараас сонгоно."""
        try:
            n = len(self.gallery.fresh())
            if n and self._gallery_ready(quiet=True):
                self.reply(f"Зургийн хавтсанд шинэ {n} файл байна, эхлээд үзэж байна...", speak="")
                self._gallery_learn(quiet=True)
        except Exception as e:
            log(f"gallery fresh: {type(e).__name__}: {e}")

    def _idea_ready(self):
        """Зураг үзэх түлхүүр, нэг удаагийн зөвшөөрөл."""
        if not any(a[0] == "gemini" for a in self._ai_attempts(False)):
            self.reply("Зураг үзэхэд Gemini түлхүүр хэрэгтэй. Тохиргоонд оруулаарай.")
            return False
        if not CONFIG.get("idea_look_ok"):
            if not self.ask_yes_no("JARVIS - зургаас санаа авах", "Таныг \"pinterest har\" эсвэл \"huulsan zurgaas sanaa av\" гэх БҮРТ би тэр цонхны хуудас "
                                   "эсвэл хуулсан зургийг НЭГ удаа Google Gemini руу илгээж, өнгө, материал, гэрлийг нь таниулна.\n\nӨөр цонх, хөтчийн "
                                   "бусад таб илгээхгүй. Зургийг хадгалахгүй, өөрөө гүйлгэж, дарахгүй.\n\nЗөвшөөрөх үү? (Дахин асуухгүй.)"):
                self.reply("За, зургийг үзсэнгүй.")
                return False
            CONFIG["idea_look_ok"] = True
            save_config()
        return True

    IDEA_COPY = "Эсвэл зураг дээрээ баруун товч дараад \"Copy image\" гэж сонгоод \"{say}\" гэж бичээрэй."

    def _idea_window(self, pinterest, site="Pinterest", keep=None):
        """Pinterest цонхны (эсвэл сүүлд ашигласан цонхны) агуулгын зураг: хөтчийн таб, хаягийн мөргүй. (зураг | None, шалтгаан)
        site: гарчигт нь хайх сайт (reels: Facebook, Instagram). keep: олсон цонхыг дараагийн кадрт санах dict.
        Томруулсан зургийн табын гарчигт "Pinterest" гэдэг үг байхгүй нь бий: тэгвэл сүүлд ашигласан хөтчийн цонхыг гарчгаар нь асууж харна."""
        if self.screen is None:
            self.screen = jarvis_screen.Screen(self)
            time.sleep(0.6)

        def find(b):
            """(цонх | None, асуух хөтчийн цонхнууд [(цонх, гарчиг)], хувийн цонх алгассан эсэх)"""
            if not pinterest:
                return b.target_window(), [], False
            wins = [h for h in b.zorder(60) if b._pid(h) != b.my_pid]
            words = jarvis_ideas.PIN + "|pinimg" if site == "Pinterest" else re.escape(site.lower())
            h = next((h for h in wins if h == (keep or {}).get("hwnd")), None) or next((h for h in wins if re.search(words, b.title(h).lower()) and (site == "Pinterest" or b.exe_name(h) in jarvis_screen.BROWSERS)), None)
            web = [] if h else [(w, b.title(w)) for w in wins if b.exe_name(w) in jarvis_screen.BROWSERS]
            open_ = [q for q in web if not jarvis_screen.SENSITIVE.search(q[1])]
            return h, open_[:3], len(open_) < len(web)

        def shot(b, h):
            if jarvis_screen.SENSITIVE.search(b.title(h)):
                return None, "private"
            b.activate(h)
            time.sleep(0.5)
            x0, y0, x1, y1 = b.window_rect(h)
            if not b.is_foreground(h) or b.window_at((x0 + x1) // 2, (y0 + y1) // 2) != h:
                return None, "covered"
            try:
                scale = b.u32.GetDpiForWindow(h) / 96 or 1
            except Exception:
                scale = 1
            edge = int(8 * scale)
            top = int(125 * scale) if b.exe_name(h) in jarvis_screen.BROWSERS else int(35 * scale)
            from PIL import ImageGrab
            return ImageGrab.grab(bbox=(x0 + edge, y0 + top, x1 - edge, y1 - edge), all_screens=True).convert("RGB"), ""

        h, ask, private = self.screen.call(find)
        if not h and ask:
            log(f"idea window: no {site} title, {len(ask)} browser windows")
            for w, title in ask:
                if self.ask_yes_no("JARVIS - аль цонхыг харах вэ", f"Гарчигтаа \"{site}\" гэсэн цонх олдсонгүй. Нээлттэй хөтчийн цонх:\n\n"
                                   f"\"{title[:120]}\"\n\nТаны {'зураг' if site == 'Pinterest' else 'видео'} энэ цонхонд, одоо харагдаж байгаа таб дээр байна уу?\n\n\"Yes\" гэвэл зөвхөн энэ цонхыг НЭГ удаа харна."):
                    h = w
                    break
            if not h:
                return None, "declined"
        if not h:
            return None, "private" if private else "none"
        if keep is not None:
            keep["hwnd"] = h
        was = {}

        def hide():
            was["v"] = self.root.state() == "normal"
            if was["v"]:
                self.root.iconify()
        self.ui(hide)
        time.sleep(0.6)
        try:
            return self.screen.call(lambda b: shot(b, h))
        finally:
            self.ui(lambda: self.root.deiconify() if was.get("v") else None)

    def _idea_look(self, command, want):
        if sys.platform != "win32":
            self.reply("Дэлгэц харах нь зөвхөн Windows дээр ажиллана.")
            return
        if not self._idea_ready():
            return
        img, why = self._idea_window(not want["screen"])
        if img is None:
            if why == "none" and not want["screen"]:
                has = lambda ws: self._has(command.lower(), ws)
                q = jarvis_trend.query(command.lower(), has)
                if q and want["color"]:
                    q = f"{jarvis_ideas.COLOR[want['color']][0]} {q}"
                webbrowser.open(jarvis_trend.pin_url(q))
                self.reply("Нээлттэй Pinterest хуудас олдсонгүй тул хөтөч дээр нээлээ. Таалагдсан зургаа дарж томруулаад \"pinterest har\" гэж бичээрэй. " +
                           self.IDEA_COPY.format(say="huulsan zurgaas sanaa av"), raw=True)
            else:
                self.reply({"declined": "За, цонхыг харсангүй. Зурагтай табаа урд нь гаргаад дахин бичээрэй. " + self.IDEA_COPY.format(say="huulsan zurgaas sanaa av"),
                            "private": "Тэр цонх нууц үг, банк эсвэл төлбөрийнх байж магадгүй тул зургийг нь аваагүй.",
                            "covered": "Цонх өөр цонхны ард байна. Урд нь гаргаад дахин бичээрэй."}.get(why, "Харах цонх олдсонгүй. Зургаа нээгээд дахин бичээрэй."), raw=True)
            return
        self.reply("📸 Хуудсыг нэг удаа харж, дизайны санааг нь авч байна...")
        self._idea_learn(img, want, "Pinterest" if not want["screen"] else "дэлгэц", screen=True)

    def _idea_clip(self, command, want):
        from PIL import Image, ImageGrab
        got = ImageGrab.grabclipboard()
        if isinstance(got, list):
            got = next((Image.open(p) for p in got if str(p).lower().endswith(jarvis_styles.EXT)), None)
        if got is None:
            self.reply("Хуулсан зураг алга. Зураг дээр баруун товч дараад \"Copy image\" (Зургийг хуулах) гэж сонгоод дахин бичээрэй. "
                       "Pinterest нээлттэй байгаа бол \"pinterest har\" гэхэд болно.", raw=True)
            return
        if self._idea_ready():
            self.reply("Хуулсан зургийг үзэж байна...")
            self._idea_learn(got.convert("RGB"), want, "хуулсан зураг")

    def _idea_learn(self, img, want, src, screen=False):
        import io
        buf = io.BytesIO()
        img.save(buf, "PNG")
        self.ui(lambda: self.set_hud("thinking"))
        found, walls, new = self.gallery.glance(buf.getvalue(), self._check_look, src, screen)
        if want["room"] and any(r["room"] == want["room"] for r in found):
            found = [r for r in found if r["room"] == want["room"]]
        note = ""
        if walls:
            note = ("ТВ ханын шинэ загвар сандаа нэмлээ, өрөөнд тань зохивол сонгоно:\n" if new else "Энэ ТВ ханын загвар санд аль хэдийн байна:\n") + "\n".join(f"• №{w['id']}: {jarvis_tvwall.info(w['recipe'])}" for w in walls)
        if walls and not found:
            self.reply(note, raw=True, speak="ТВ ханын загварыг таньлаа.")
            return
        self._idea_saved(found, src, note)

    def _idea_saved(self, found, src, note=""):
        if not found:
            self.reply("Зургаас дотор заслын санаа таньж чадсангүй. Нэг зургийг томруулж нээгээд дахин үзүүлээрэй.")
            return
        I = jarvis_ideas
        new, old = self.ideas.add(found, src)
        out = []
        if new:
            out += [f"{len(new)} санаа хадгаллаа:"] + [I.line(r) + (f"\n   Эх сурвалж: {r['by']}, {r['link']}" if r.get("link") else "") for r in new]
        if old:
            out.append("Ийм санаа аль хэдийн байна: " + ", ".join(f"{r['id']}-р" for r in old) + ".")
        first = (new or old)
        if not first:
            out.append(f"Санааны сан дүүрсэн ({I.MAX}). Хэрэггүйг нь устгаад дахин оролдоорой.")
        else:
            out.append(self.IDEA_HINT.format(n=first[0]["id"], room=I.SAY[first[0]["room"]]))
        self.reply("\n".join(out + ([note] if note else [])), raw=True, speak=f"{len(new)} санаа хадгаллаа." if new else "Энэ санаа аль хэдийн байна.")

    def _idea_find(self, command, want):
        """Нээлттэй лицензтэй зургаас санаа хайна. Зөвхөн ерөнхий хайлтын үг (өрөө, өнгө, хэв маяг) илгээнэ."""
        I = jarvis_ideas
        if not any(a[0] == "gemini" for a in self._ai_attempts(False)):
            self.reply("Зураг үзэхэд Gemini түлхүүр хэрэгтэй. Тохиргоонд оруулаарай.")
            return
        room = want["room"] or "living"
        self.reply(f"Нээлттэй лицензтэй зургаас {I.ROOMS[room][0]}ны санаа хайж байна..." if room == "kitchen" else f"Нээлттэй лицензтэй зургаас санаа хайж байна: {I.ROOMS[room][0]}...")
        self.ui(lambda: self.set_hud("thinking"))
        style = jarvis_trend.named_style(command.lower())
        try:
            pics, base = I.search(room, want["color"], jarvis_trend.STYLE_EN.get(style, ""), fetch=self._idea_fetch)
        except urllib.error.HTTPError as e:
            log(f"idea search: {e.code}")
            self.reply("Нээлттэй зургийн сан үнэгүй хайлтын хязгаарт хүрсэн байна. Дараа дахин оролдоорой." if e.code == 429 else f"Нээлттэй зургийн сан хариу өгсөнгүй (код {e.code}).")
            return
        except OSError as e:
            log(f"idea search: {e}")
            self.reply("Нээлттэй зургийн сантай холбогдож чадсангүй. Интернэтээ шалгаарай.")
            return
        shots, src = [], []
        for p in pics:
            try:
                shots.append(jarvis_styles.shrink(p["raw"]))
                src.append(p)
            except Exception as e:
                log(f"idea picture: {type(e).__name__}")
        found = I.look(shots, self._check_look) if shots else []
        good = sorted((dict(r, link=src[r["i"] - 1]["link"], by=src[r["i"] - 1]["by"]) for r in found if r["room"] == room and r["good"] >= 4), key=lambda r: -r["good"])[:4]
        if not good:
            self.reply(f"{len(shots)} зураг үзсэн ч хадгалахаар сайн санаа олдсонгүй. Pinterest дээрээс таалагдсанаа нээгээд \"pinterest har\" гэвэл илүү сайн.", raw=True)
            return
        self._idea_saved(good, base, I.NOTE[base])

    @staticmethod
    def _idea_fetch(url, limit):
        req = urllib.request.Request(url, headers={"User-Agent": "InteriorIdeas/1.0 (personal desktop app; Python-urllib)"})
        with urllib.request.urlopen(req, timeout=25, context=_ssl_context()) as r:
            return r.read(limit)

    def _idea_list(self, command, want):
        I = jarvis_ideas
        items = self.ideas.pick(want["room"], want["color"])
        if not items:
            self.reply("Ийм санаа хадгалаагүй байна. Pinterest дээр таалагдсан зургаа нээгээд \"pinterest har\" гэж бичээрэй.", raw=True)
            return
        order = list(I.ROOMS)
        items = sorted(items, key=lambda r: (order.index(r["room"]), r["id"]))
        path = DATA_DIR / "ideas.png"
        I.board(items[-60:], path)
        self.last_found = str(path)
        try:
            os.startfile(str(path))
        except Exception as e:
            log(f"open ideas: {e}")
        self.reply("Хадгалсан санаанууд:\n" + "\n".join(I.line(r) for r in items) + "\n" + self.IDEA_HINT.format(n=items[0]["id"], room=I.SAY[items[0]["room"]]), raw=True,
                   speak=f"{len(items)} санаа байна.")

    def _idea_forget(self, command, want):
        gone = self.ideas.forget(want["ids"])
        self.reply((", ".join(map(str, gone)) + "-р санааг хаслаа.") if gone else "Ийм дугаартай санаа алга.")

    def _idea_use(self, command, want):
        """Санааг сүүлийн зурагт хэрэглэнэ. Зураг байхгүй бол дараагийн шинэ зурагт хэрхэн хэлэхийг заана."""
        I = jarvis_ideas
        picked = [r for r in map(self.ideas.get, want["ids"]) if r]
        if not picked:
            self.reply("Ийм дугаартай санаа алга. \"sanaanuudaa haruul\" гэж дугаарыг нь хараарай.", raw=True)
            return
        whole = self._has(command.lower(), ["байшин", "baishin", "бүх", "buh", "бүхэл", "buhel", "гэр!", "ger!", "гэрээ", "geree"])
        wrong = [r for r in picked if want["room"] and r["room"] != want["room"] and not whole]
        if wrong:
            self.reply(f"{wrong[0]['id']}-р санаа бол {I.ROOMS[wrong[0]['room']][0]}: {I.describe(wrong[0])}. {I.ROOMS[want['room']][0].capitalize()}ны санаа биш." if want["room"] == "kitchen"
                       else f"{wrong[0]['id']}-р санаа бол {I.ROOMS[wrong[0]['room']][0]}: {I.describe(wrong[0])}. Өөр дугаар сонгоорой.")
            return
        last = self._render_plan()
        n, room = picked[0]["id"], I.SAY[picked[0]["room"]]
        if not last or not last.get("plan"):
            self.reply(f"Санааг оруулах зураг алга. Шинэ зурагт ингэж бичээрэй: \"autocad deer 12x10 baishin zur, {n}-r {room}toi\".", raw=True)
            return
        plan = jarvis_plan.repair(jarvis_plan.normalize(json.loads(json.dumps(last["plan"]))))[0]
        store = jarvis_harmony.Store(DATA_DIR)
        home = plan.get("purpose") in jarvis_harmony.HOME
        if home:
            plan["tones"] = store.get(plan)
        old = jarvis_arch.style_of(plan, last.get("command") or "")
        used, unfit = I.apply(plan, picked, whole)
        if not used:
            self.reply(f"{unfit[0]}-р санаа ({I.ROOMS[picked[0]['room']][0]}) одоогийн зургийн төрөлд тохирохгүй байна.")
            return
        if plan.get("style") in (I.style_key(i) for i in used) and plan["style"] != old:     # хэв маяг солигдвол материал, гэрэл, хуудсууд цуг шинэчлэгдэнэ
            if self.acad_finish_edit(command, None, plan["style"]) and home and plan.get("tones"):
                store.put(plan, plan["tones"])
            return
        if not plan.get("tones"):
            self.reply(f"Одоогийн зураг {n}-р санаагаар хийгдсэн байна.")
            return
        lines = []
        for li in range(len(plan["levels"])):                            # тэр өрөө нь зурагт байгаа эсэх, юу зохиогдсоныг рендерийн өмнө
            sc = jarvis_render3d.scene(plan, li, old, False)
            names = {r["name"] for r in sc["rooms"] if any(p["room"] == r["zone"] or p["room"] == "kitchen" and r.get("kit") for p in picked)}
            lines += [t for t in sc["tones"] if t.split(":")[0] in names]
        if not lines:
            self.reply(f"Энэ зурагт {', '.join(dict.fromkeys(I.ROOMS[r['room']][0] for r in picked))} алга.")
            return
        store.put(plan, plan["tones"])
        last["plan"]["tones"] = plan["tones"]
        self.reply("Санааг зурагт орууллаа: " + "; ".join(I.line(r) for r in picked) + ".\nЗохиосон нь: " + "\n".join(dict.fromkeys(lines)) + "\nБайрлал, хэмжээ нь өрөөндөө тааруулсан хэвээр. Рендерлэж байна...", raw=True,
                   speak="Санааг зурагт орууллаа.")
        self.arch_render(" ".join(I.SAY[r["room"]] for r in picked) + " render hii")

    def _present_plan(self, mode):
        """Сүүлийн планыг өнгөт эсвэл хар ханатай танилцуулгын зураг болгоно (AutoCAD зурагт хүрэхгүй)."""
        last = self._render_plan()
        if not last or not last.get("plan"):
            self.reply("План алга. Эхлээд планаа зуруулаарай.")
            return
        plan = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]))[0]
        style = jarvis_arch.style_of(plan, last.get("command") or "")
        out = Path.home() / "Pictures" / "JARVIS" / "plan" / f"{datetime.now():%Y%m%d_%H%M%S}"
        out.mkdir(parents=True, exist_ok=True)
        files = [jarvis_styles.present(plan, str(out / f"plan_{li + 1}.png"), style, mode, li) for li in range(len(plan["levels"]))]
        self.last_found = files[0]
        try:
            os.startfile(files[0])
        except Exception as e:
            log(f"open plan: {e}")
        self.reply(f"{'Өнгөт' if mode == 'color' else 'Хар ханатай'} план бэлэн: {out}" + (f"\nХэв маяг: {jarvis_arch.STYLES[style][0]}." if mode == "color" else ""))

    def trend_ideas(self, c, kind):
        """Дизайны санаа: Pinterest хайлтыг хөтөч дээр нээх, хадгалсан чиг хандлага, эсвэл Google-ээс шинийг хайх."""
        T = jarvis_trend
        has = lambda ws: self._has(c, ws)
        q, style = T.query(c, has), T.named_style(c)
        if kind == "pinterest":
            webbrowser.open(T.pin_url(q))
            self.reply((f"Pinterest дээр \"{q}\" хайлтыг нээлээ. " if q else "Pinterest нээлээ. ") + T.PIN_NOTE, raw=True,
                       speak="Pinterest нээлээ. Таалагдсан зургаа нээгээд, Pinterest хар гэж хэлээрэй.")
            return
        if kind == "live":
            gem = next((a for a in self._ai_attempts(False) if a[0] == "gemini"), None)
            if gem:
                self.reply("Google-ээс шинэ нийтлэл хайж байна...", speak="")
                try:
                    text, links, sugg = T.live(q, gem[2], gem[3], context=_ssl_context())
                    page = DATA_DIR / "trend.html"
                    page.write_text(T.live_page(q, text, links, sugg), encoding="utf-8")
                    webbrowser.open(page.as_uri())
                    self.reply(f"{len(links)} эх сурвалжтай хариуг хөтөч дээр нээлээ. Таалагдсан санаагаа хэлбэл зурагт оруулна.")
                    return
                except Exception as e:
                    log(f"trend live: {type(e).__name__}: {e}")
                    why = f"код {e.code}" if isinstance(e, urllib.error.HTTPError) else type(e).__name__
                    self.reply(f"Google-ээс хайж чадсангүй ({why}). Миний хадгалсан санаанууд:")
            else:
                self.reply("Шинээр хайхад Gemini түлхүүр хэрэгтэй. Миний хадгалсан санаанууд:")
        text = T.ideas_text(T.topic(c, has), style)
        example = {"mongolian": "mongol zagvar", "japanese": "yapon zagvar", "hanok": "hanok"}.get(style, "2026 trend")
        self.reply(text + f"\nЗуруулах бол: \"autocad deer 12x10 baishin zur, {example}\". Бэлэн зурагт: \"{example} zagvartai bolgo\".", raw=True,
                   speak="Санаануудаа бичлээ.")

    def acad_facade(self, command, want):
        """Зурсан байшингийн гадна тал: фасад нэмэх, өнгө, материал, дээврийн хэлбэрийг солих, цонхыг босоо тэнхлэгт нь тэгшлэх."""
        if self.persona == "kiti":
            self.reply("Үүнийг томчууд хийдэг юм аа. Том хүн \"Жарвис\" гэж дуудвал болно.")
            return
        F = jarvis_facade
        self.last_app = "autocad"
        found = self._plan_from_open_drawing()
        if found and (not self._last_plan or os.path.normcase(found["dwg"]) != os.path.normcase(str(self._last_plan.get("dwg")))):
            self._last_plan = found
        last = self._last_plan
        if not last or not last.get("plan"):
            self.reply("Фасад гаргах JARVIS-ийн байшингийн зураг алга. Эхлээд \"autocad deer 2 davhar 12x10 baishin zur, orchin ueiin fasadtai\" гэх мэтээр "
                       "зуруулаарай, эсвэл өмнө зурсан DWG-ээ AutoCAD-д нээгээд дахин бичээрэй.")
            return
        if last["plan"].get("purpose", "house") != "house":
            self.reply("Фасадын зургийг одоогоор айлын байшинд гаргадаг. Энэ зураг айлын байшин биш тул өөрчлөөгүй.")
            return
        if want["do"] == "help":
            self.reply("Гадна талын аль хэсгийг ямар болгохыг ойлгосонгүй, зураг өөрчлөгдөөгүй. " + F.HELP, raw=True)
            return
        old = jarvis_plan.normalize(last["plan"])
        drawn = any("Фасад" in n for n in last.get("layouts") or [])
        notes, plan = [], old
        if want["do"] == "align":
            plan, notes = F.compose(old)
            if not notes:
                self.reply("Цонхнууд аль хэдийн тэгшхэн, эсвэл өрөөний хана саад болж цааш шилжүүлэх боломжгүй байна. Зураг өөрчлөгдөөгүй.")
                return
        elif want["do"] == "edit":
            plan = jarvis_plan.normalize(F.apply(old, want["set"]))
        if drawn and self._same_plan(plan, old):
            self.reply(("Фасад, дээврийн план энэ зурагт аль хэдийн байна. " if want["do"] == "draw" else "Гадна тал аль хэдийн ийм байна, зураг өөрчлөгдөөгүй. ") + F.HELP, raw=True)
            return
        self._acad_job = {"stage": "фасадыг зурж байна", "start": time.time()}
        self.reply("Байшингийн фасад, гадна өнгөлгөөг зурагт оруулж байна...")
        self.ui(lambda: self.set_hud("thinking"))
        ok = False
        try:
            self._last_plan = dict(last, plan=plan, time=time.time())
            ok = bool(self._acad_pro(plan, "байшингийн иж бүрдэл, фасад", self._home_name(plan),
                                     edit=dict(last, direct=True) if last.get("handles") else None, elevations=True, asked=(command, (), True), autofix=False,
                                     columns=self._acad_columns(last.get("command", ""), plan["storey"] * 1000)))
            if ok:
                self.reply((("Цонх: " + "; ".join(notes) + ".\n") if notes else "") + F.describe(plan) + ".\n" + F.HELP +
                           "\n3D-ээр харах бол \"gadna talaas render hii\".", raw=True, speak="Фасадыг зурлаа.")
        except jarvis_acad.AcadError as e:
            self.reply(f"Фасадыг зурж чадсангүй: {e}")
        except Exception as e:
            log(f"acad_facade: {e!r}")
            self.reply(f"Фасадыг зурж чадсангүй: {type(e).__name__}: {e}")
        finally:
            if not ok:
                self._last_plan = last
            self._acad_job = None
            self.ui(lambda: self.set_hud("idle"))
        return ok

    def acad_plan_edit(self, command):
        """Зурсан планыг хэрэглэгчийн хэлснээр засаж, харуулж, тэр зураг дээрээ JARVIS-ийн объектуудыг солино."""
        self.last_app = "autocad"
        found = self._plan_from_open_drawing()
        if found and (not self._last_plan or os.path.normcase(found["dwg"]) != os.path.normcase(str(self._last_plan.get("dwg")))):
            self._last_plan = found  # хэрэглэгч өөр (JARVIS-ийн зурсан) зураг нээсэн байна
        last = self._last_plan
        if not last:
            self.reply("Нээлттэй зураг JARVIS-ийн зурсан план биш тул өрөө, хаалгыг нь найдвартай ойлгож чадахгүй. "
                       "Шинэ план зуруулах бол \"autocad deer ... plan zur\" гэж бичээрэй.")
            return
        tall = jarvis_plan.door_height(command) if jarvis_plan.only_door_height(command) else None
        linked, other = None, self._variant(command)
        req = None if tall or other else jarvis_plan.pass_request(command, last["plan"])
        if isinstance(req, str) and not self._ai_attempts(False):
            self.reply(f"Арк, задгай холболт хийсэнгүй: {req}. Өрөөний дугаараар бичээрэй (жишээ: \"1.05, 1.04 хооронд арк\").")
            return
        if isinstance(req, tuple):
            linked = jarvis_plan.add_pass(last["plan"], req)
            notes = [self._pass_text(linked, req)[:-1]]
        got = None if tall or other else jarvis_oneroom.edit(command, jarvis_plan.normalize(last["plan"]))
        if got:                 # нэг өрөө: аль хана гадна, аль нь өөр өрөөтэй залгаа, цонх, хаалганы тал
            if got[0] is None:
                self.reply(got[1])
                return
            linked, notes = got[0], [got[1].rstrip(".")]
        if other:
            if other[1] is None:
                self.reply(f"{other[0]}-р хувилбар алга (хувилбарууд JARVIS-ийг хаах хүртэл хадгалагдана). Планыг дахин зуруулбал шинээр гаргана.")
                return
            linked, notes = other[1], [f"{other[0]}-р хувилбарыг авлаа"]
        if not tall and not other and not linked and jarvis_plan.access_request(command) and jarvis_plan.access_problems(last["plan"], soft=True):
            try:  # орох хаалга, шатнаас хүрэхгүй өрөө: коридор нэмж засна (AI хэрэггүй)
                linked, notes, _ = jarvis_plan.repair(jarvis_plan.normalize(last["plan"]), access=True)
                if jarvis_plan.access_problems(linked):
                    linked = None
            except Exception as e:
                log(f"plan access: {e}")
        if not tall and not linked and not self._ai_attempts(False):
            self.reply("Планыг өөрчлөхөд AI түлхүүр хэрэгтэй. Тохиргоонд Gemini түлхүүрээ оруулаарай.")
            return
        self._acad_job = {"stage": "AI планы өөрчлөлтийг бодож байна", "start": time.time()}
        self.reply("Нээлттэй зураг дээр " + (f"бүх хаалганы өндрийг {tall * 1000:.0f} мм болгож байна..." if tall else f"{other[0]}-р хувилбараар сольж байна..." if other else notes[0] + "." if isinstance(req, tuple) else "өрөөнүүдийн холболтыг засаж байна: " + "; ".join(notes) + "." if linked else "засаж байна..."))
        self.ui(lambda: self.set_hud("thinking"))
        ok = False
        try:
            new = jarvis_plan.normalize(dict(last["plan"], door_h=tall)) if tall else linked or self._ai_plan(last["command"], last["plan"], command)
            self.ui(lambda: self.set_hud("idle"))
            if new is None:
                self.reply("Ингэж өөрчилж чадсангүй, зураг өөрчлөгдөөгүй. Өөрөөр тайлбарлаад үзээрэй "
                           "(жишээ: \"2.06, 2.07 өрөөг нэг өрөө болгож нэгтгэ\").")
                return
            self._force_structure(last["command"], new)
            if not tall and not linked and self._kitchen_kept:
                self.reply(self.KITCHEN_KEPT)
            if tall and round(last["plan"].get("door_h") or 2.1, 3) == new["door_h"]:
                self.reply(f"Хаалганы өндөр аль хэдийн {new['door_h'] * 1000:.0f} мм байна, зураг өөрчлөгдөөгүй.")
                return False
            if self._same_plan(new, last["plan"]):
                self.reply("Энэ хүсэлтээр планд өөрчлөх зүйл олдсонгүй, зураг өөрчлөгдөөгүй. Өрөөний дугаар эсвэл нэр, хэмжээтэй нь "
                           "бичээрэй (жишээ: \"2.06 өрөөг 1 метрээр өргөсгө\", \"хурлын өрөөний хананд чулуун хавтан оруул\").")
                return False
            self._acad_job["stage"] = "AutoCAD дээр зурж байна"
            ok = bool(self._acad_house(last["command"], start=new, edit=dict(last, direct=True) if last.get("handles") else None,
                                       direct=True, change=command))
            if not ok:
                self._last_plan = last      # зураг өөрчлөгдөөгүй: дараагийн засвар бодит зургаас эхэлнэ
        except jarvis_acad.AcadError as e:
            self._acad_last_status = f"засвар амжсангүй: {e}"
            self.reply(f"Засвар амжсангүй, зураг өөрчлөгдөөгүй байж магадгүй: {e}")
            self._last_plan = last
        except Exception as e:
            log(f"acad_plan_edit: {e}")
            self.reply(f"Засвар амжсангүй: {type(e).__name__}: {e}")
        finally:
            self._acad_job = None
            self.ui(lambda: self.set_hud("idle"))
        return ok

    STEEL_WORDS = ["метал", "metal", "төмөр рам", "tumur ram", "каркас", "karkas", "сэндвич", "sendvich", "sendwich",
                   "sandwich", "steel"]

    def _office_start(self, command, has_ai):
        """Оффисын план: хүний тоо, хэмжээгээр тавилгыг нь тавьж шалгасан төлөвлөлт (AI-гүй). Нэмэлт өрөө, нөхцөл хэлсэн бол
        AI түүнд тохируулна. Энэ аргаар болохгүй (олон давхар, хэт жижиг/том) бол None."""
        c = command.lower()
        p = jarvis_sketchup.parse_house(command)
        sized = re.search(r"\d\s*(?:m|м|metr|метр)?\s*[xх×*]\s*\d", c)
        if p["floors"] > 1 or not sized:
            return None
        plan = jarvis_interior.office_plan(p["w"], p["d"], jarvis_interior.headcount(command))
        if plan is None:
            return None
        self._force_structure(command, plan)
        rest = re.sub(r"хурлын суудал|ажлын байр|ajliin bair", " ", c)
        if self._has(rest, jarvis_interior.EXTRA_WORDS):
            if not has_ai:
                self.reply("Нэмэлт шаардлагыг тусгахад AI түлхүүр хэрэгтэй, стандарт бүрдлээр эхэллээ.")
                return plan
            new = self._ai_plan(command, plan, "This is a checked standard office layout. Change only what this request asks "
                                "beyond it, keep the desks area as large as possible: " + command)
            if new is not None and not jarvis_plan.coverage_problems(new):
                return new
            self.reply("Нэмэлт шаардлагыг планд тусгаж чадсангүй, стандарт бүрдлээр эхэллээ. Өөрчлөх хэсэгт бичээрэй.")
        return plan

    def _condo_request(self, c):
        """Шинээр кондо, байр зурах хүсэлт бол задалсан нь, үгүй бол None. Рендер, PDF, дэлгээс, материал, засварын хүсэлт биш."""
        got = jarvis_condo.request(c)
        if not got or not got["draw"] or jarvis_venue.request(c) or self._has(c, jarvis_interior.OFFICE_WORDS + self.STEEL_WORDS + jarvis_dream.WORDS + self.RENDER_WORDS + self.RENDERER_WORDS + [
                "pdf", "пдф", "фасад", "fasad", "facade", "blender", "блендер", "word!", "excel", "photoshop", "pinterest", "пинтерест", "хай!", "hai!", "ажилч", "ajilch", "dotuur", "дотуур"]):
            return None
        sized = any(got[k] is not None for k in ("beds", "w", "area"))
        if not sized and self._has(c, jarvis_elev.WORDS + jarvis_acad.DIM_WORDS + jarvis_acad.LAYER_WORDS + ["энэ", "ene", "зурсан", "zursan", "миний", "minii"]):
            return None             # бэлэн зурагт хийх ажил
        return got

    def _home_request(self, c):
        """Төрөл нэрлэсэн шинэ байшин зурах хүсэлт ("mansardtai baishin zur", "penthouse zur", "hos ail zur") бол төрлийг нь, үгүй бол None."""
        got = jarvis_homes.request(c)
        if not got or got["kind"] in ("base", "three") or not re.search(jarvis_condo._DRAW + r"|(?<!\w)(?:зураг|zurag|план|plan)", c):
            return None
        if jarvis_venue.request(c) or self._has(c, jarvis_interior.OFFICE_WORDS + jarvis_dream.WORDS + self.RENDER_WORDS + self.RENDERER_WORDS + [
                "pdf", "пдф", "фасад", "fasad", "facade", "word!", "excel", "photoshop", "pinterest", "пинтерест", "хай!", "hai!", "ажилч", "ajilch", "dotuur", "дотуур", "төмөр", "төмр", "tomor", "tomr", "tumur",
                "цонх", "tsonh", "conh", "хаалганы", "haalganii"]):
            return None
        if not self.SIZE_RE.search(c) and self._has(c, jarvis_elev.WORDS + jarvis_acad.DIM_WORDS + jarvis_acad.LAYER_WORDS + ["энэ", "ene", "зурсан", "zursan", "миний", "minii"]):
            return None             # бэлэн зурагт хийх ажил
        return got

    def _home_start(self, command, has_ai):
        """Мансард, зуслан, A-frame, хос айл, таунхаус, Г/П хэлбэр, зоорь, 3 давхар, 2 түвшний кондо, пентхаус (AI-гүй).
        Энэ төрлийн хүсэлт биш бол False, багтахгүй бол шалтгаанаа хэлээд None."""
        c = command.lower()
        q = jarvis_homes.request(c)
        if not q or q["kind"] in ("base", "three") and self._has(c, jarvis_planner.OTHER_WORDS):
            return False
        p, look = jarvis_sketchup.parse_house(command), self._house_look
        sized = re.search(r"\d\s*(?:m|м|metr|метр)?\s*[xх×*]\s*\d", c)
        told = re.search(r"(?:\d|нэг|neg|хоёр|hoyor|гурван|gurvan|gurav|гурав)\s*-?\s*(?:н\s*)?(?:давхар|davhar|dawhar)", c)
        self.reply("Шат, өрөөний байрлалыг өөр өөрөөр туршиж, хувилбаруудыг харьцуулж байна...")
        got = jarvis_homes.start(c, (p["w"], p["d"]) if sized else None, p["floors"] if told else None, jarvis_planner.bedrooms(command),
                                 p["storey"], p["roof"], jarvis_planner.cars(command))
        if got["items"] and not sized:
            plan = got["items"][0][0]
            self.reply(f"Хэмжээ хэлээгүй тул {plan['w']:g}x{plan['d']:g} м-ээр төлөвлөлөө.")
        if got["notes"]:
            self.reply("\n".join(got["notes"]))
        if not got["items"]:
            return None
        items, turned = self.layout_turn.order(got["items"])
        if turned:
            self.reply("Ийм хэмжээтэй байшинг өмнө зурсан тул энэ удаад өрөөнүүдийг өөрөөр байрлууллаа.", speak="", raw=True)
        tall = jarvis_plan.door_height(command)
        if tall:
            items = [(jarvis_plan.normalize(dict(plan, door_h=tall)), s) for plan, s in items]
        if look:            # төрөл нь хэлбэр, дээврийг шийднэ: зургаас гадна материал, өнгийг нь л авна
            self._house_look = dict(look, roof=None, feat=[k for k in look["feat"] if k not in ("terrace", "balcony")])
        return self._house_extra(command, jarvis_homes.strip_known(c), items, has_ai)

    def _condo_start(self, command, has_ai):
        """Нэг айлын байрны план (AI-гүй): хувилбаруудаас хамгийн сайныг нь. Багтахгүй бол шалтгаанаа хэлээд None."""
        K, c = jarvis_condo, command.lower()
        q = K.request(c)
        size = {k: q[k] for k in ("w", "d", "area")}
        if q["building"]:
            self.reply("Олон айлын бүтэн барилгыг хараахан зурдаггүй тул доторх нэг айлынх нь байрыг зурлаа.")
        beds = q["beds"]
        if beds is None and not q["w"] and not q["area"]:
            beds = 2
            self.reply("Өрөө, хэмжээ хэлээгүй тул 3 өрөө (зочны + 2 унтлагын), 70 м² орчмоор төлөвлөлөө.")
        elif q["w"] and q["area"]:
            size["area"] = None      # хоёуланг нь хэлсэн бол гадна хэмжээг нь барина
        opts = dict(view=q["view"], split=q["split"], balcony=q["balcony"], storey=3.0)
        self.reply("Өрөөний байрлалыг өөр өөрөөр туршиж, хувилбаруудыг харьцуулж байна...")
        items = K.design(beds=beds, **size, **opts)
        if not items and beds is None:       # өрөөний тоог JARVIS сонгосон: цөөлж үзнэ
            first = K.beds_for(q["area"] or q["w"] * q["d"] * 0.83)
            items = next((x for n in range(first - 1, -1, -1) for x in [K.design(beds=n, **size, **opts)] if x), [])
        if not items and q["w"]:
            items = K.design(beds=beds, w=q["d"], d=q["w"], area=None, **opts)
            if items:
                self.reply(f"{q['w']:g} м-ийн талыг цонхтой тал болговол өрөөнүүд багтахгүй тул {q['d']:g} м-ийн талыг цонхтой тал болголоо.")
        if not items:
            fit = K.design(beds=beds, **opts) if beds is not None and (q["w"] or q["area"]) else []
            self.reply("Энэ хэмжээ, өрөөнд шаардлага хангасан план олдсонгүй. " + (
                f"{K.title(fit[0][0])}анд {fit[0][0]['w']:g}x{fit[0][0]['d']:g} м (цэвэр {K.net_area(fit[0][0]):.0f} м²) орчим зөвлөж байна. " if fit else "") + K.LIMITS)
            return None
        if q["balcony"] and not items[0][0].get("decks"):
            self.reply("Тагтны хаалга зочны өрөөний цонхны хажууд багтсангүй, тагтгүй зурлаа.")
        self.reply(f"Барилгын зураг байхгүй тул {K.VIEW_MN[q['view']]} байр гэж үзлээ, бусад хана нь хөрш айл, нийтийн коридор. Өөр бол \"булангийн\" эсвэл "
                   "\"2 талдаа цонхтой\" гэж бичээрэй." if q["view"] == "one" else f"{K.VIEW_MN[q['view']].capitalize()} байраар төлөвлөлөө.")
        tall = jarvis_plan.door_height(command)
        if tall:
            items = [(jarvis_plan.normalize(dict(plan, door_h=tall)), s) for plan, s in items]
        return self._house_extra(command, K.strip_known(c), items, has_ai, K.score)

    def _house_start(self, command, has_ai):
        """Айлын байшингийн план: олон хувилбар үүсгэж, шалгуураар оноо өгч хамгийн сайныг нь авна (AI-гүй). Хувилбаруудыг
        self._plan_variants-д үлдээнэ. Нэмэлт өрөө, нөхцөл хэлсэн бол AI тохируулна. Энэ схемд тохирохгүй бол None."""
        c, look = command.lower(), self._house_look
        one = jarvis_oneroom.request(c)
        if one:                                     # "8x6 oroond gal togoo zochnii oroo negdsen", "5x4 untlagiin oroo zur": байшин биш, нэг өрөө
            plan = jarvis_oneroom.build(one)
            self.reply(jarvis_oneroom.line(plan) + ". " + ("" if one["sized"] else "Хэмжээ хэлээгүй тул би сонголоо. ") +
                       jarvis_oneroom.walls(plan) + (" Ханыг хэлээгүй тул би ингэж сонголоо. " + jarvis_oneroom.hint(plan) if one["picked"] else "") + " Байшин хэрэгтэй бол \"baishin\" гэж бичээрэй.")
            return plan
        if self._has(c, jarvis_planner.OTHER_WORDS + self.STEEL_WORDS):
            return None
        if look:
            size = re.search(r"\d\s*(?:m|м|metr|метр)?\s*[xх×*]\s*\d", c) and jarvis_sketchup.parse_house(command)
            if jarvis_homes.villa_like(look, size and (size["w"], size["d"])) and not self._has(c, ["1 davhar", "1 давхар", "neg davhar", "нэг давхар"]):
                self.reply("Зураг тань сонгодог вилла маягтай тул портал, фронтон, урд тагттай виллагаар төлөвлөлөө.")
                no = self._has(c, ["garajgui", "garajgvi", "гаражгүй"])
                one = re.search(r"(?:\b1|\bnig|\bneg|нэг)\s*(?:машин|mashin|car)", c)
                more = "" if no else " garajgui" if not look.get("cars") and not jarvis_planner.cars(c) else \
                    " 2 mashinii garajtai" if look.get("cars") == 2 and not one and (not size or max(size["w"], size["d"]) >= 15.9) else ""
                plan = self._home_start("villa " + command + more, has_ai)
                if plan:
                    return plan
            items = self._look_house(command, look)
            if not items:
                self.reply("Энэ хэмжээ, өрөөнд төлөвлөгчийн шалгасан схем олдсонгүй (урт тал 8.5-24 м, богино тал 8-13 м, 1-2 давхарт гаргадаг).")
                return None
            return self._house_extra(command, jarvis_housepic.strip_known(c), items, has_ai)
        p, cars = jarvis_sketchup.parse_house(command), jarvis_planner.cars(command)
        w, d, floors = p["w"], p["d"], p["floors"]
        beds = jarvis_planner.bedrooms(command)
        if not re.search(r"\d\s*(?:m|м|metr|метр)?\s*[xх×*]\s*\d", c):
            beds = beds or (3 if floors > 1 else 2)
            w, d = jarvis_planner.default_size(floors, beds, cars)
            self.reply(f"Хэмжээ хэлээгүй тул {w:g}x{d:g} м, {beds} унтлагын өрөөтэйгөөр төлөвлөлөө.")
        elif d > w:
            w, d = d, w
            self.reply(f"Амьдрах өрөөнүүд нар үзэхээр урт талыг нь урагш харууллаа ({w:g}x{d:g} м).")
        beds = beds or jarvis_planner.default_beds(w, d, floors, cars)
        self.reply("Шат, өрөөний байрлалыг өөр өөрөөр туршиж, хувилбаруудыг харьцуулж байна...")
        items = jarvis_planner.choices(w, d, floors, beds, office=self._has(c, jarvis_planner.STUDY_WORDS), garage=cars, storey=p["storey"], roof=p["roof"])
        items, turned = self.layout_turn.order(items)
        if turned:
            self.reply("Ийм хэмжээтэй байшинг өмнө зурсан тул энэ удаад өрөөнүүдийг өөрөөр байрлууллаа.", speak="", raw=True)
        if not items:
            if cars and not jarvis_planner.fits(w, d, floors, beds, cars):
                beds = max(2, beds)
                self.reply(f"{w:g}x{d:g} м-т гараж, амьдрах хэсэг хоёр тав тухтай багтахгүй. {cars} машины гараж, {beds} унтлагын өрөөнд "
                           "{:g}x{:g} м орчим зөвлөж байна.".format(*jarvis_planner.default_size(floors, beds, cars)))
            return None
        tall = jarvis_plan.door_height(command)
        if tall:
            items = [(jarvis_plan.normalize(dict(plan, door_h=tall)), q) for plan, q in items]
        return self._house_extra(command, c, items, has_ai)

    def _house_extra(self, command, c, items, has_ai, score=jarvis_planner.score):
        """Төлөвлөгчийн схемд байхгүй нэмэлт шаардлагыг (c-д үлдсэн үгээр) AI-аар тусгаж, хувилбаруудыг хадгална."""
        if self._has(c, jarvis_planner.EXTRA_WORDS):
            if has_ai:
                new = self._ai_plan(command, items[0][0], "This is a checked house layout. Change only what this request asks beyond it, "
                                    "keep the entrance, corridor and stairs working: " + command)
                fixed = jarvis_plan.repair(new, access=True)[0] if new is not None and not jarvis_plan.coverage_problems(new) else None
                if fixed and not jarvis_plan.access_problems(fixed) and score(fixed)["total"] > items[0][1]["total"] - 20:
                    return new
                self.reply("Нэмэлт шаардлагыг планд тусгаж чадсангүй, шалгасан хувилбараар эхэллээ. Өөрчлөх хэсэгт бичээрэй.")
            else:
                self.reply("Нэмэлт шаардлагыг тусгахад AI түлхүүр хэрэгтэй, шалгасан хувилбараар эхэллээ.")
        self._plan_variants = [plan for plan, _ in items]
        return items[0][0]

    @staticmethod
    def _pass_text(plan, req):
        li, i, j, kind = req
        a, b = (plan["levels"][li]["rooms"][k]["name"] for k in (i, j))
        return f"{a}, {b} хоёрыг {'хаалгагүй аркаар' if kind == 'arch' else 'ханагүй нээлттэй'} холболоо. Тэр хана тулгуур бол дээр нь дам нуруу хэрэгтэй, инженерээр шалгуулаарай."

    def _joined_variant(self, command, plan):
        """Гал тогоо, зочны өрөөг нэгтгэх үед: бүх планыг нэг том өрөөтэйгөөр дахин зохиосон хувилбарын дугаар (0-ээс), гарахгүй бол None."""
        have = lambda p: any(r["name"] == jarvis_planner.OPEN for r in p["levels"][0]["rooms"])
        if plan.get("purpose", "house") != "house" or len(plan["levels"]) != 1 or plan.get("decks") or any("гараж" in r["name"].lower() for r in plan["levels"][0]["rooms"]) or have(plan):
            return None
        n = next((i for i, v in enumerate(self._plan_variants) if have(v)), None)
        if n is None:
            beds = sum(jarvis_planner._is_bed(r["name"]) for r in plan["levels"][0]["rooms"])
            study = any("ажлын" in r["name"].lower() for r in plan["levels"][0]["rooms"])
            try:
                got = jarvis_planner.design(plan["w"], plan["d"], 1, beds, office=study, storey=plan["storey"], roof=plan["roof"], top=1, joined=True)
            except Exception as e:
                log(f"joined variant: {e}")
                got = []
            if not got:
                return None
            self._plan_variants, n = self._plan_variants + [self._named_windows(command, got[0][0])], len(self._plan_variants)
        return n

    def _variant(self, text):
        """"2-r huvilbar" → (дугаар, план). Хувилбар сонгоогүй бол None, тийм дугаар байхгүй бол (дугаар, None)."""
        n = jarvis_planner.choice(text)
        if not n:
            return None
        have = getattr(self, "_plan_variants", [])
        return n, copy.deepcopy(have[n - 1]) if n <= len(have) else None

    def _food_start(self, command, kind, has_ai):
        """Кофе шоп, рестораны план: бар, гал тогоо, ширээг тавьж шалгасан төлөвлөлт (AI-гүй). Хэмжээ хэлээгүй бол суудлын
        тоогоор сонгоно. Энэ схемд тохирохгүй (олон давхар, хэт жижиг/том) бол None."""
        c = command.lower()
        p, seats = jarvis_sketchup.parse_house(command), jarvis_venue.count(command, kind)
        if p["floors"] > 1:
            return None
        w, d = p["w"], p["d"]
        if not re.search(r"\d\s*(?:m|м|metr|метр)?\s*[xх×*]\s*\d", c):
            w, d = jarvis_venue.default_size(kind, seats)
            self.reply(f"Хэмжээ хэлээгүй тул {w:g}x{d:g} м-ээр төлөвлөлөө.")
        if kind in jarvis_cafe.MN:
            self.reply("Гал тогоо, ариун цэвэр, орцны байрлалыг өөр өөрөөр туршиж, зочин, ажилтны замаар нь харьцуулж байна...")
        items = jarvis_venue.choices(w, d, kind, seats)
        if not items:
            return None
        vip_words = ("vip", "вип", "тасалга", "tasalga")
        with_vip = [q for q in items if any(jarvis_cafe._is_vip(r["name"]) for r in q[0]["levels"][0]["rooms"])]
        vip = bool(with_vip) and self._has(c, list(vip_words))
        if vip:                                      # VIP хэлсэн бол тасалгаатай хувилбарыг түрүүлнэ
            items = with_vip + [q for q in items if q not in with_vip]
        plan = items[0][0]
        if items[0][1]:                              # оноотой хувилбарууд: "2-r huvilbar"
            for p_, _ in items:
                self._force_structure(command, p_)
            self._plan_variants = [p_ for p_, _ in items]
        self._force_structure(command, plan)
        if kind in jarvis_shop.MN and jarvis_shopsign.brand(command):       # гэрэлт хаяг дээрх нэр
            plan["brand"] = jarvis_shopsign.brand(command)
        if self._has(c, [x for x in jarvis_venue.extra(kind) if not (vip and x in vip_words)]):
            if not has_ai:
                self.reply("Нэмэлт шаардлагыг тусгахад AI түлхүүр хэрэгтэй, стандарт бүрдлээр эхэллээ.")
                return plan
            new = self._ai_plan(command, plan, "This is a checked standard " + ("shop/salon/spa" if kind in jarvis_shop.MN else "cafe/restaurant") + " layout. Change only what this request asks "
                                "beyond it, keep the customer hall as large as possible and keep the room names: " + command)
            if new is not None and not jarvis_plan.coverage_problems(new) and not jarvis_plan.access_problems(jarvis_plan.repair(new, access=True)[0]):
                self._plan_variants = []
                return new
            self.reply("Нэмэлт шаардлагыг планд тусгаж чадсангүй, стандарт бүрдлээр эхэллээ. Өөрчлөх хэсэгт бичээрэй.")
        return plan

    def _force_structure(self, command, plan):
        """Хэрэглэгч метал рам / сэндвич гэж хэлсэн бол заавал тусгана."""
        c = command.lower()
        if self._has(c, self.STEEL_WORDS):
            plan["structure"] = "steel_sandwich"
        if self._has(c, ["тансаг", "tansag", "lux", "люкс", "премиум", "premium", "villa", "вилла"]):
            plan["luxury"] = True
        food = jarvis_venue.request(c)
        if food:
            plan["purpose"] = food
            plan["occupants"] = plan.get("occupants") or jarvis_venue.count(c, food)
            jarvis_venue.name_rooms(plan)
        elif self._has(c, jarvis_interior.OFFICE_WORDS):
            plan["purpose"] = "office"
        return plan

    def _acad_dims(self):
        app, _ = jarvis_acad.connect(start=False)
        doc = jarvis_acad.active_document(app)
        ops, what = jarvis_acad.dims_plan(doc)
        if not ops:
            self.reply(f"Хэмжээс тавих юм олдсонгүй: {what}. Шугам эсвэл полилин сонгоод дахин хэлээрэй.")
            return
        if not self.ask_yes_no("JARVIS - AutoCAD", f"\"{jarvis_acad.get(doc, 'Name')}\" зураг дээр {what} {len(ops)} хэмжээс тавих уу?\n"
                               "A-ANNO-DIMS давхаргад орно, Ctrl+Z-ээр нэг дор буцна."):
            self.reply("За, тавьсангүй.")
            return
        n = jarvis_acad.draw(doc, ops, zoom=False)
        self.reply(f"{n} хэмжээс тавилаа ({what})." if n else "Хэмжээс тавьж чадсангүй, зураг өөрчлөгдөөгүй.")

    def _acad_layer(self, command):
        app, _ = jarvis_acad.connect(start=False)
        doc = jarvis_acad.active_document(app)
        walls = self._has(command.lower(), jarvis_acad.WALL_WORDS)
        layer = jarvis_acad.target_layer(command)
        ents, what = jarvis_acad.layer_targets(doc, walls)
        if not ents:
            self.reply(f"Давхарга солих объект олдсонгүй: {what}. AutoCAD-д объектуудаа сонгоод "
                       f"\"autocad songoson zuilsiig {layer} layer bolgo\" гэж хэлээрэй.")
            return
        if not self.ask_yes_no("JARVIS - AutoCAD", f"\"{jarvis_acad.get(doc, 'Name')}\" зураг дээр {what}-ийг {layer} давхарга руу шилжүүлэх үү?\n"
                               "Ctrl+Z-ээр нэг дор буцна."):
            self.reply("За, өөрчилсөнгүй.")
            return
        n = jarvis_acad.move_layer(doc, ents, layer)
        self.reply(f"{n} объектыг {layer} давхарга руу шилжүүллээ." if n else "Давхаргыг сольж чадсангүй, зураг өөрчлөгдөөгүй.")

    def _acad_dream(self):
        last = getattr(self, "dream_last", None)
        dxf = last.get("dxf") if last else None
        if not dxf or not Path(dxf).exists():
            self.reply("Эхлээд DREAM-ээр layout гаргаарай, жишээ нь \"dream deer 12x8 restoran layout garga\". "
                       "Дараа нь \"dream layout-iig autocad-d nee\" гэвэл энд нээнэ.")
            return
        app, _ = jarvis_acad.connect()
        jarvis_acad.open_file(app, dxf)
        self.reply(f"DREAM-ийн \"{last.get('name', 'layout')}\" layout-ыг AutoCAD-д нээлээ: {dxf}")

    def _arch_improve(self, command, plan):
        """AI-ийн гаргасан планыг архитекторын үнэлгээгээр шалгаж, сайжруулсан хувилбар илүү бол түүнийг авна."""
        try:
            base, _, _ = jarvis_plan.repair(plan, access=True)
            before = jarvis_arch.review(base)
            req = jarvis_arch.improvement_request(before)
            if not req:
                return plan
            self.reply("Архитекторын нүдээр шалгаад планыг сайжруулж байна...")
            new = self._ai_plan(command, plan, req)
            if new is None or jarvis_plan.coverage_problems(new):
                return plan
            new = self._force_structure(command, new)
            fixed, _, _ = jarvis_plan.repair(new, access=True)
            after = jarvis_arch.review(fixed)
            if jarvis_arch.score(after) > jarvis_arch.score(before):
                was = {n: st for st, n, *_ in before}
                gained = [n for st, n, *_ in after if st == "pass" and was.get(n) not in (None, "pass")]
                if gained:
                    self.reply("Сайжруулсан: " + "; ".join(gained) + ".")
                return new
        except Exception as e:
            log(f"arch improve: {e}")
        return plan

    def _named_windows(self, command, plan):
        """Шинэ зургийн хүсэлтэд нэрлэсэн цонхыг планд өгнө."""
        for want in jarvis_window.named(command, lambda text, ws: self._has(text, ws)):
            if "windows" not in plan and want["rooms"] and plan.get("purpose", "house") == "house" and not plan.get("blind"):
                plan = dict(plan, windows=jarvis_window.auto(plan))      # бусад өрөө нь гадна талдаа тохирсон цонхтой
            plan = jarvis_window.apply(plan, want)
        return plan

    def _plan_loop(self, command, draw_label="🏗 SketchUp-д зурах", render=None, start=None, fix=None, review=True, tech=None):
        """План гаргаж, хэрэглэгчээр харуулж засуулна. (plan, text, job) эсвэл цуцалбал None.
        start: засах гэж буй бэлэн план. fix: план бүрт хэрэглэгчийн шаардлагыг заавал тусгах функц."""
        has_ai = bool(self._ai_attempts(False))
        command = self._not_office(command)
        food = jarvis_venue.request(command)
        office = not food and self._has(command.lower(), jarvis_interior.OFFICE_WORDS)
        home = jarvis_homes.request(command.lower()) if start is None and not food and not office else None
        condo = start is None and not food and not office and not (home and home["kind"] in ("duplex", "pent")) and bool(self._condo_request(command.lower()))
        if start is None:
            self.reply(f"Эхлээд {'оффисын' if office else jarvis_venue.GEN[food] if food else 'байрны' if condo else 'өрөөний' if jarvis_oneroom.request(command) else 'байшингийн'} планыг гаргаж байна...")
        self.ui(lambda: self.set_hud("thinking"))
        plan = start
        self._auto_style = None
        ready = False
        if plan is None and office:
            plan = self._office_start(command, has_ai)
            ready = plan is not None  # тавилгаар нь шалгасан: AI-аар дахин өөрчлөхгүй
        if plan is None and food:
            self._plan_variants = []
            plan = self._food_start(command, food, has_ai)
            ready = plan is not None
        pick = None         # төлөвлөгчийн хэддүгээр хувилбар; өөрчилсөн бол None
        if start is None and food:
            pick = 0 if self._plan_variants else None
        elif start is None:
            self._plan_variants = []
        if condo:
            self._house_look = None     # үзүүлсэн байшингийн гадна тал нэг айлын байранд хамаарахгүй
            plan = self._condo_start(command, has_ai)
            if plan is None:            # шалтгааныг нь хэлсэн: айлын байшин зурж орлуулахгүй
                self.ui(lambda: self.set_hud("idle"))
                return None
            ready, pick = True, 0 if self._plan_variants else None
        if plan is None and home and not condo:
            plan = self._home_start(command, has_ai)
            if plan is None:            # шалтгааныг нь хэлсэн: өөр төрлийн байшин зурж орлуулахгүй
                self.ui(lambda: self.set_hud("idle"))
                return None
            plan = plan or None         # False: энгийн байшин
            ready, pick = plan is not None, 0 if self._plan_variants else None
        if plan is None and not office and not food:
            try:
                plan = self._house_start(command, has_ai)
            except Exception as e:
                log(f"house planner: {e}")
            ready = plan is not None
            pick = 0 if self._plan_variants else None
        if plan is None and has_ai:
            plan = self._ai_plan(command)
        if plan is None and food:  # айлын загвар план энд тохирохгүй
            self.ui(lambda: self.set_hud("idle"))
            self.reply("Энэ хэмжээнд план гаргаж чадсангүй. Нэг давхар, урт тал 9-36 м, богино тал 6-19 м бол шууд зурна. "
                       "Жишээ: \"autocad deer 16x8 kofe shop interior zur, 35 suudal\".")
            return None
        if plan is None:
            p = jarvis_sketchup.parse_house(command)
            plan = jarvis_plan.default_plan(p["floors"], p["w"], p["d"], p["roof"])
            if has_ai:
                self.reply("AI план гаргаж чадсангүй, энгийн загвар планаар эхэллээ.")
        if self._house_look and start is None and not office and not food:      # үзүүлсэн зургийн гадна тал, задгай хэсэг, террас, тагт
            named = jarvis_housepic.named(command, self._has)
            plan, got, left = jarvis_housepic.apply(plan, self._house_look, named)
            self._plan_variants = [jarvis_housepic.apply(v, self._house_look, named)[0] for v in self._plan_variants]
            left = [x for x in left if not any(x in t for t in getattr(self, "_look_left", []))]      # багтаагүйг нь нэг л удаа хэлнэ
            self.reply("Зургийн хэв шинжээс орсон: " + ", ".join(got) + "." + (f"\nЭнэ планд ороогүй: {', '.join(left)}." if left else ""))
        if start is None and not office and not food:       # "ark", "neelttei gal togoo": хувилбар бүрт
            req = jarvis_plan.pass_request(command, plan)
            opened = [(v, jarvis_plan.pass_request(command, v)) for v in self._plan_variants]
            self._plan_variants = [jarvis_plan.add_pass(v, r) if isinstance(r, tuple) else v for v, r in opened]
            if isinstance(req, tuple):
                plan = jarvis_plan.add_pass(plan, req)
            elif jarvis_plan.join_request(command) and not any(jarvis_plan._f(jarvis_planner.OPEN) == jarvis_plan._f(r["name"]) for r in plan["levels"][0]["rooms"]):
                big = self._joined_variant(command, plan)      # хооронд нь танхим байвал хана авах боломжгүй: нэг том өрөөтэй байрлал
                if big is not None:
                    plan, pick = copy.deepcopy(self._plan_variants[big]), big
                else:
                    self.reply("Энэ хэмжээнд гал тогоо, зочны өрөөг нэг болгосон байрлал гарсангүй, тусдаа өрөөтэйгөөр эхэллээ.")
            elif req:
                self.reply(f"Арк, задгай холболт хийсэнгүй: {req}.")
        if start is None:       # "har metall ramtai tsonhtoi": хувилбар бүрт
            plan = self._named_windows(command, plan)
            self._plan_variants = [self._named_windows(command, v) for v in self._plan_variants]
        if tech:                # "sip baishin": ханын хийц, зузаан
            plan, self._plan_variants = self._with_tech(plan, tech), [self._with_tech(v, tech) for v in self._plan_variants]
        job = datetime.now().strftime("house_%Y%m%d_%H%M%S")
        self._plan_changes = []      # цонхонд бичсэн өөрчлөлтүүд: хянагч эцсийн зургийг эдгээртэй тулгана
        improved = ready
        lined = start is not None      # фасадын цонхыг шинэ планд нэг удаа зэрэгцүүлнэ (бэлэн зургийн цонхыг хөдөлгөхгүй)
        pdir = DATA_DIR / "sketchup_plans"
        pdir.mkdir(exist_ok=True)
        before = []         # цонхонд хийсэн засвар бүрийн өмнөх (план, хувилбар, өөрчлөлтүүд): "butsaa"
        while True:
            if fix:
                plan = fix(plan) or plan
            if start is None:                 # SketchUp, DREAM Studio: дараа нь рендерлэхэд ч энэ хэв маягаар
                self._new_style(command, plan)
            if start is None and has_ai and not improved and not plan.get("solo"):  # архитекторын үнэлгээгээр нэг удаа өөрөө сайжруулна
                improved = True
                plan = self._arch_improve(command, plan)
            try:  # шат, сул зай, цонхгүй өрөөг зурахаас өмнө автоматаар засна
                plan, fixes, unresolved = jarvis_plan.repair(plan, access=start is None)      # бэлэн зургийн өрөөг хөдөлгөхгүй
            except Exception as e:
                log(f"plan repair: {e}")
                fixes, unresolved = [], []
            if not lined:
                lined = True
                try:
                    plan, more = jarvis_facade.compose(plan)
                    fixes = list(fixes) + more
                except Exception as e:
                    log(f"facade compose: {e}")
            img = (render or jarvis_plan.render_plan)(plan, pdir / f"{job}.png")
            (pdir / f"{job}.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
            text = jarvis_plan.summary(plan)
            if plan.get("tech"):
                text += f"\nХанын хийц: {jarvis_buildtech.tech(plan['tech']['kind'])[0]}, гадна хана {plan['wall'] * 1000:.0f} мм" + (", -40 °C-ийн горим." if plan["tech"].get("warm") else ".")
            if fixes:
                text += "\nJARVIS автоматаар зассан: " + "; ".join(fixes) + "."
            if unresolved:
                text += "\n⚠️ Засаж чадаагүй (та өөрчлөх хэсэгт бичээрэй): " + "; ".join(unresolved) + "."
            self.ui(lambda: self.set_hud("idle"))
            arch = jarvis_arch.review(plan)
            text += "\nАрхитекторын үнэлгээ (дадлагын зөвлөмж):\n" + jarvis_arch.review_text(arch)
            unit = bool(plan.get("blind")) and not plan.get("solo") and jarvis_condo.is_unit(plan)
            if start is None and (plan.get("purpose") == "house" and (len(plan["levels"]) <= 2 or pick is not None) or unit):
                try:
                    rate = jarvis_condo.score if unit and len(plan["levels"]) == 1 else jarvis_planner.score
                    items = [(v, rate(v)) for v in self._plan_variants] if pick is not None else []
                    text += "\n" + jarvis_planner.report(items or [(plan, rate(plan))], pick or 0)
                except Exception as e:
                    log(f"plan score: {e}")
            if start is None and jarvis_cafe.is_food(plan):
                try:
                    items = [(v, jarvis_layout.score(v)) for v in self._plan_variants] if pick is not None else []
                    text += "\n" + jarvis_layout.report(items or [(plan, jarvis_layout.score(plan))], pick or 0)
                except Exception as e:
                    log(f"venue score: {e}")
            ideas = jarvis_trend.used(plan, jarvis_arch.style_of(plan, command)) if start is None else []
            if ideas:
                text += "\nПланд орсон санаа: " + "; ".join(ideas) + "."
            if plan.get("purpose") == "office":
                try:
                    text += "\n" + jarvis_interior.capacity_text(plan)
                except Exception as e:
                    log(f"office capacity: {e}")
            elif jarvis_venue.is_public(plan):
                try:
                    text += "\n" + jarvis_venue.capacity_text(plan)
                except Exception as e:
                    log(f"cafe capacity: {e}")
            self._append("📐 " + text.replace("\n", "\n   "))
            if not review:  # засвар: цонхгүйгээр шууд (нэг Undo, нөөц DWG хамгаална)
                break
            self.reply(f"План бэлэн боллоо. Цонхонд харж, засах зүйл байвал бичээрэй, эсвэл \"{draw_label.split(' ', 1)[-1]}\" товчийг дараарай.",
                       speak="План бэлэн боллоо. Харж байгаад зөвшөөрнө үү.")
            action, change = self.plan_review(plan, str(img), text, draw_label)
            if action == "cancel":
                self.reply(f"За, зурсангүй. План {pdir / (job + '.png')} хавтсанд хадгалагдсан.")
                return None
            if action == "noop":
                continue
            if action == "change":
                self._append("YOU (планы цонх): " + change)
                if self._has(change.lower(), self.BACK_WORDS):
                    while before and before[-1][0] == plan:
                        before.pop()
                    if before:
                        plan, pick, self._plan_changes, self._plan_variants = before.pop()
                        self.reply("Сүүлийн засварыг буцаалаа.")
                    else:
                        self.reply("Буцаах засвар алга.")
                    continue
                before.append((copy.deepcopy(plan), pick, list(self._plan_changes), list(self._plan_variants)))
                want = jarvis_furnedit.request(change) if plan.get("purpose", "house") in jarvis_harmony.HOME else None
                if want:        # "neg shireeg has", "2 shiree yagaad baigaa yum": AI хэрэггүй
                    new, said = jarvis_furnedit.run(plan, want)
                    if new is None:
                        before.pop()
                    else:       # сонгосон хувилбар дээрээ: оноо, дугаар нь хэвээр
                        plan = jarvis_plan.normalize(new)
                        self._plan_changes.append(change)
                    self.reply(said)
                    continue
                got = jarvis_oneroom.edit(change, plan)
                if got:         # "zuun hana gadna hana", "haalgiig baruun hanand zoo", "7x5 bolgo": нэг өрөө, AI хэрэггүй
                    if got[0] is None:
                        before.pop()
                    else:
                        plan, pick = got[0], None
                        self._plan_changes.append(change)
                    self.reply(got[1])
                    continue
                if jarvis_plan.join_request(change) and any(jarvis_plan._f(jarvis_planner.OPEN) == jarvis_plan._f(r["name"]) for r in plan["levels"][0]["rooms"]):
                    self.reply("Энэ планд гал тогоо, зочны өрөө аль хэдийн нэг өрөө байна.")
                    continue
            if action == "change" and jarvis_plan.only_door_height(change):
                plan = jarvis_plan.normalize(dict(plan, door_h=jarvis_plan.door_height(change)))
                self._plan_variants = [jarvis_plan.normalize(dict(v, door_h=plan["door_h"])) for v in self._plan_variants]
                self._plan_changes.append(change)
                self.reply(f"Бүх хаалганы өндрийг {plan['door_h'] * 1000:.0f} мм болголоо.")
                continue
            want = jarvis_buildtech.request(change, self._has) if action == "change" and plan.get("purpose", "house") == "house" else None
            if want and want["do"] == "edit":
                new = self._with_tech(plan, change)
                if new.get("tech") == plan.get("tech"):
                    self.reply(jarvis_buildtech.why_not(want.get("kind") or "sip", plan["floors"]) or "Хана аль хэдийн ийм хийцтэй байна.")
                    continue
                plan, self._plan_variants = new, [self._with_tech(v, change) for v in self._plan_variants]
                self.reply(self._tech_text(plan))
                continue
            req = jarvis_plan.pass_request(change, plan) if action == "change" else None
            if isinstance(req, tuple):
                plan = jarvis_plan.add_pass(plan, req)
                self._plan_variants = [jarvis_plan.add_pass(v, r) if isinstance(r, tuple) else v for v, r in [
                    (v, jarvis_plan.pass_request(change, v)) for v in self._plan_variants]] if pick is None else self._plan_variants[:pick] + [plan] + self._plan_variants[pick + 1:]
                self._plan_changes.append(change)
                big = self._joined_variant(command, plan) if start is None and jarvis_plan.join_request(change) else None
                self.reply(self._pass_text(plan, req) + (f" Бусад өрөө жижгэрээгүй. Нэг том тэгш өрөөтэйгөөр бүх планыг дахин зохиосныг үзэх бол \"{big + 1}-r huvilbar\" гэж бичээрэй." if big is not None else ""))
                continue
            big = self._joined_variant(command, plan) if action == "change" and start is None and jarvis_plan.join_request(change) else None
            if big is not None:         # хоёр өрөө хажуу хажуудаа биш: хана авах боломжгүй тул нэг том өрөөтэй шалгасан байрлалыг авна
                plan, pick = copy.deepcopy(self._plan_variants[big]), big
                self._plan_changes.append(change)
                self.reply("Энэ планд гал тогоо, зочны өрөө зэрэгцээ биш тул хоёрыг нэг том өрөө болгосон, бусад өрөө нь жижгэрээгүй байрлалаар сольж байна. Буцаах бол \"butsaa\" гэж бичээрэй.")
                continue
            other = self._variant(change) if action == "change" else None
            if other:
                if other[1] is None:
                    self.reply(f"{other[0]}-р хувилбар алга. " + (f"1-{len(self._plan_variants)}-ээс сонгоорой." if self._plan_variants else "Энэ планд өөр хувилбар гаргаагүй."))
                else:
                    plan, pick, self._plan_changes = other[1], other[0] - 1, []
                    self.reply(f"{other[0]}-р хувилбарыг авлаа.")
                continue
            if action == "change":
                if not has_ai:
                    self.reply("Планыг өөрчлөхөд AI түлхүүр хэрэгтэй. Тохиргоонд Gemini түлхүүрээ оруулаарай.")
                    continue
                self.reply("Планыг засаж байна...")
                self.ui(lambda: self.set_hud("thinking"))
                new = self._ai_plan(command, plan, change)
                small = jarvis_planner.squeezed(new, plan) if new is not None and not self._has(change.lower(), self.SHRINK_WORDS) else []
                if new is None:
                    before.pop()
                    self.reply("Ингэж өөрчилж чадсангүй. Өөрөөр тайлбарлаад үзээрэй.")
                elif self._same_plan(new, plan):
                    before.pop()
                    self.reply("Энэ хүсэлтээр планд өөрчлөлт орсонгүй. Өрөөний дугаар, хэмжээтэй нь бичээрэй (жишээ: \"5-р өрөөг 1 метрээр өргөсгө\", \"2, 3-р өрөөний байрыг соль\"). Тавилга бол: \"ширээг хас\", \"буйданг зүүн хана руу зөө\".")
                else:
                    if small:
                        self.reply("⚠️ Ингэж өөрчилбөл хэт жижиг болж байна: " + ", ".join(small) + ". Энэ засварыг авахгүй бол \"butsaa\" гэж бичээрэй.")
                    plan, pick = new, None
                    self._plan_changes.append(change)
                    if self._kitchen_kept:
                        self.reply(self.KITCHEN_KEPT)
                continue
            break
        return plan, text, job

    SIZE_RE = re.compile(r"\d\s*(?:m|м|metr|метр)?\s*[xх×*]\s*\d|(?<!\w)(?:шинэ|shine)(?!\w)")
    THIS_PLAN_RE = re.compile(r"(?<!\w)(?:энэ|ene|энийг|eniig|нөгөө|nuguu|nogoo|сүүлийн|suuliin|suuld|түрүүний|turuunii|зурсан|zursan|нээлттэй байгаа)(?!\w)")

    def _drawn_plan(self):
        """AutoCAD-д нээлттэй, эсвэл сүүлд зурсан план ({'plan', 'command', ...}), байхгүй бол None."""
        found = None
        try:
            found = self._plan_from_open_drawing()
        except Exception as e:
            log(f"sketchup from drawing: {e}")
        found = found or self._last_plan
        return found if found and found.get("plan") else None

    def house_plan_task(self, command, existing=False):
        """1) План гаргана → 2) харуулж засуулна → 3) SketchUp-д суурнаас нь эхэлж үе шаттай зурна.
        existing: шинээр төлөвлөхгүй, AutoCAD-д зурсан планыг босгоно."""
        self.last_app = "sketchup"
        start, c = None, command.lower()
        if existing or not self._house_look and self.THIS_PLAN_RE.search(c) and not self.SIZE_RE.search(c):      # AutoCAD-д зурсан планаа SketchUp-д: шинээр төлөвлөхгүй
            start = (self._drawn_plan() or {}).get("plan")
            if start:
                self.reply("AutoCAD-д зурсан планыг тань SketchUp-д 3D болгоно. Өрөө, хэмжээ хэвээр.")
            elif existing:
                self.reply("AutoCAD-д JARVIS-ийн зурсан план олдсонгүй. Эхлээд \"autocad deer 2 davhar 12x9 baishin zuraad sketchup deer 3d bosgo\" гэх мэтээр зуруулаарай.")
                return
        got = self._plan_loop(command, start=copy.deepcopy(start) if start else None)
        if not got:
            return
        plan, text, job = got
        if not start and plan.get("purpose", "house") == "house":
            self.layout_turn.add(plan)
        if not start and "windows" not in plan and plan.get("purpose", "house") == "house" and not plan.get("blind"):
            plan["windows"] = jarvis_window.auto(plan)
        shop = jarvis_shop.is_shop(plan)
        if shop and not start:                      # тавилга, шал, хана нь нэг хэв маягтай
            self._new_style(command, plan)
        self._remember(command, (jarvis_shop.MN[plan["purpose"]] if shop else "Байшингийн план") + ": " + text.splitlines()[0])
        setup = self._sketchup_setup(command)
        if setup:
            self._raise_3d(command, plan, text, job, setup)

    def _raise_3d(self, command, plan, text, job, setup):
        """Бэлэн планыг SketchUp-д суурнаас дээвэр хүртэл үе шаттай босгоно. Бүх шат зурагдсан бол True."""
        exe, bridge = setup
        if not self._sketchup_ready(exe, bridge, command):
            return False
        stages = jarvis_plan.stage_bodies(plan, by_floor=True)
        purpose = plan.get("purpose", "house")
        shop, room = jarvis_shop.is_shop(plan), purpose == "office" or jarvis_venue.is_public(plan)
        title = jarvis_shop.MN[purpose] if shop else jarvis_condo.title(plan) if jarvis_condo.is_unit(plan) else \
            "Оффис" if purpose == "office" else jarvis_venue.MN[purpose] if room else text.splitlines()[0].split(",")[0] + " байшин"
        for k, (name, body) in enumerate(stages):
            self.reply(f"{k + 1}/{len(stages)}: {name} зурж байна...", speak=f"{name}")
            self.ui(lambda: self.set_hud("thinking"))
            result = jarvis_sketchup.send(bridge, jarvis_sketchup.assemble(body, f"{title} - {name}", job=job, first=(k == 0)),
                                          timeout=120)
            if result is None or not result.get("ok"):
                err = "хариу ирсэнгүй" if result is None else (result.get("error", "") + " " + result.get("where", ""))
                self.ui(lambda: self.set_hud("idle"))
                self.note_gap("skill_error", f"sketchup plan stage {name}: {err[:300]}", command)
                self.reply(f"\"{name}\" шатанд алдаа гарлаа: {err[:200]}. Өмнөх шатнууд хэвээр, энэ шат буцаагдсан.")
                return False
            time.sleep(1.2)  # хэрэглэгч шат бүрийг харах
        self.ui(lambda: self.set_hud("idle"))
        self.reply(f"Бэлэн! {text.splitlines()[0]}. " + ", ".join(name.lower() for name, _ in stages).capitalize() + " гэсэн дарааллаар зурлаа. " +
                   ("Оффис, кафены тавилга 3D загварт ороогүй, зөвхөн барилга нь боссон. " if room and not shop else "") +
                   ("Гадна материал бүр \"JARVIS ...\" нэртэй тул V-Ray, Enscape-ийн материалаар нэг дор сольж болно. " if plan.get("facade") else "") +
                   "Шат бүр тусдаа undo тул Ctrl+Z дарах бүрт нэг шат буцна. План data\\sketchup_plans хавтсанд байна.")
        return True

    # ---------- Нэг тушаалаар AutoCAD + SketchUp ----------
    SKETCH_WORDS = SKETCHUP_WORDS + ["sketch!", "скетч!", "skech!"]
    RAISE_WORDS = ["босго", "bosgo", "босож", "bosoj"]
    BOTH_DRAW = RAISE_WORDS + ["зур", "zur", "гарга", "garga", "хий", "hii", "үүсгэ", "uusge", "төлөвлө", "tuluvlu", "tolovlo"]
    WORKING_WORDS = ["ажлын зураг", "ajliin zurag", "ajlyn zurag", "ajiliin zurag"]
    _both_busy = _kitchen_kept = False
    _plan_variants = []        # зурсан планаас эхэлсэн засварт хувилбар байхгүй (солигддог, нэмэгддэггүй)

    def both_request(self, c):
        """"new": план гаргаж AutoCAD-д зураад SketchUp-д босгоно. "old": зурсан планд дэлгээсийг нь нэмээд босгоно.
        "su": AutoCAD-д зурсан планыг зөвхөн SketchUp-д босгоно. Үгүй бол None."""
        has = lambda ws: self._has(c, ws)
        if not has(self.SKETCH_WORDS) or not has(self.BOTH_DRAW) or has(["яаж", "yaaj", "хэрхэн", "herhen", "how"]):
            return None
        if has(self.RENDER_WORDS + self.RENDERER_WORDS + jarvis_dream.WORDS + ["материал", "material", "матерал", "materal", "blender", "блендер"]):
            return None
        if self._is_question(c) and not has(["болох уу", "boloh uu", "bolohuu", "чадах уу", "chadah uu", "өгөх үү", "ogoh uu", "uguh uu"]):
            return None
        if jarvis_housepic.request(c):
            return None
        sized = jarvis_acad.parse_room(c)
        old = not self.SIZE_RE.search(c) and bool(self.THIS_PLAN_RE.search(c) or has(["autocad deerh", "autocad дээрх", "автокад дээрх"]))
        if not has(jarvis_acad.WORDS):          # "ene planaa sketchup deer bosgo", AutoCAD-д зурсны дараа "sketchup deer 3d bosgo"
            drawn = self.last_app == "autocad" and self._last_plan and not sized and not has(self.HOUSE_WORDS)
            return "su" if has(self.RAISE_WORDS) and (old or drawn) else None
        known = has(jarvis_acad.HOUSE_WORDS + self.HOUSE_WORDS + jarvis_interior.OFFICE_WORDS) or jarvis_venue.request(c) or self._condo_request(c) or self._home_request(c)
        if old:
            return "old" if has(jarvis_elev.WORDS + self.WORKING_WORDS) else "su"
        return "new" if known or not sized and has(self.WORKING_WORDS + jarvis_elev.WORDS) else None

    def _both_clean(self, command):
        """Программын нэр, зургийн төрлийн үгийг хасна: "ajliin zurag" нь ажлын өрөө, "haniin" нь ханын загвар гэж ойлгогдохгүй."""
        words = sorted(self.SKETCHUP_WORDS, key=len, reverse=True) + ["sketch", "скетч", "skech"]
        text = re.sub(r"(?i)(?<!\w)(?:" + "|".join(map(re.escape, words)) + r")\w*(?:\s+(?:deer|дээр|der|dr))?(?!\w)", " ", command)
        text = re.sub(r"(?i)(?<!\w)(?:3d|3д|(?:босго|bosgo|босож|bosoj)\w*|(?:ажлын|ajliin|ajlyn|ajiliin)\s+(?:зураг|zurag)\w*|"
                      r"(?:(?:ханын|haniin|hanyn)\s+)?(?:дэлгээс|delgees)\w*)(?!\w)", " ", text)
        return re.sub(r"\s+([,.])", r"\1", re.sub(r"\s+", " ", text)).strip(" ,.") or command

    def draw_both(self, command, kind):
        """AutoCAD-д план, ажлын зураг, ханын дэлгээсийг гаргаад, яг тэр планыг SketchUp-д 3D-ээр босгоно. Планыг нэг л удаа батлуулна."""
        self._both_busy = True
        try:
            self._draw_both(command, kind)
        except Exception as e:
            log(f"draw both: {e}")
            self.note_gap("skill_error", f"autocad+sketchup: {str(e)[:300]}", command)
            self.reply(f"Зурж байхад алдаа гарлаа: {type(e).__name__}: {str(e)[:200]}.")
        finally:
            self._both_busy = False
            self.ui(lambda: self.set_hud("idle"))

    def _draw_both(self, command, kind):
        if kind == "su":
            self.house_plan_task(command, existing=True)
            self.last_app = "autocad"
            return
        self.last_app = "autocad"
        done, before = None, self._last_plan
        try:
            if kind == "old":
                found = self._drawn_plan()
                if not found:
                    self.reply("AutoCAD-д JARVIS-ийн зурсан план олдсонгүй. Хэмжээтэй нь бичээрэй: \"autocad deer 2 davhar 12x9 baishin zuraad sketchup deer 3d bosgo\".")
                    return
                self._last_plan = before = found
                if any("Дэлгээс" in n for n in found.get("layouts") or []):
                    self.reply("Ажлын зураг, ханын дэлгээс AutoCAD-д аль хэдийн байгаа тул дахин зурсангүй. SketchUp-д босгоно.")
                    done = True
                else:
                    self._acad_elevations("delgees garga")
                    done = bool((self._last_plan or {}).get("dwg")) and self._last_plan is not found
            else:
                self.reply("AutoCAD-д план, ажлын зураг, ханын дэлгээсийг зураад, дараа нь SketchUp-д 3D-ээр босгоно. Эхлээд планаа батлаарай.")
                done = self._acad_house(self._both_clean(command), label="📐 AutoCAD, SketchUp-д зурах", elevations=True)
                if done is None:            # цуцалсан
                    return
        except jarvis_acad.AcadError as e:
            self.reply(str(e))
        except Exception as e:
            log(f"acad error: {e}")
            self.note_gap("skill_error", f"autocad: {str(e)[:300]}", command)
            self.reply(f"AutoCAD-тай ажиллахад алдаа гарлаа: {jarvis_acad.err_text(e)[:250]}.")
        if kind == "new" and self._last_plan is before:      # план батлагдахаас өмнө зогссон
            return
        plan = copy.deepcopy(self._last_plan["plan"])
        self.reply("Одоо энэ планыг SketchUp-д 3D-ээр босгоно. SketchUp-ын цонхыг хараарай.")
        setup = self._sketchup_setup(command)
        job = datetime.now().strftime("house_%Y%m%d_%H%M%S")
        raised = bool(setup) and self._raise_3d(command, plan, jarvis_plan.summary(plan), job, setup)
        self.last_app = "autocad"           # дараагийн засвар ("untlagiin oroog tomruul") AutoCAD-ийн зурагт орно
        self.reply("AutoCAD: " + ("план, ажлын зураг, ханын дэлгээс бэлэн." if done else "зураг бүрэн гарсангүй, дээрх тайлбарыг үзээрэй.") +
                   " SketchUp: " + ("3D загвар боссон." if raised else "3D загвар бүрэн боссонгүй. Дахин оролдох бол \"ene planaa sketchup deer bosgo\" гэж бичээрэй.") +
                   (" Планаа зассаны дараа \"ene planaa sketchup deer bosgo\" гэвэл шинэ 3D нь хажууд нь босно." if raised else ""))

    def _su_ai_body(self, command, previous=None, error=None):
        prompt = f"Draw this in SketchUp: {command}"
        if previous and error:
            prompt += f"\n\nYour previous script failed in SketchUp with: {error}\nPrevious script:\n```ruby\n{previous}\n```\nFix it."
        answer = self.ask_ai(prompt, system=jarvis_sketchup.SU_PROMPT)
        m = re.search(r"```(?:ruby|rb)?\s*\n(.*?)```", answer, re.S)
        body = (m.group(1) if m else answer).strip()
        problem = jarvis_sketchup.check_code(body)
        if problem:
            return None, problem
        return body, None

    def _launch_sketchup(self, exe, bridge):
        os.startfile(exe)
        self.reply("SketchUp-ыг нээж байна. Нээгдмэгц зурна...")
        for i in range(120):
            if jarvis_sketchup.bridge_alive(bridge):
                return True
            if i == 35:
                self.reply("SketchUp дээр \"Welcome\" цонх гарсан бол загвар (template) сонгоод нээгээрэй.")
            time.sleep(1)
        return False

    def _sketchup_setup(self, command):
        """SketchUp.exe олж, bridge суулгана. (exe, bridge) эсвэл None."""
        exe = CONFIG.get("sketchup_path") or jarvis_sketchup.find_sketchup()
        if not exe or not os.path.exists(exe):
            done, box = threading.Event(), {}

            def ask():
                box["p"] = filedialog.askopenfilename(title="SketchUp.exe-г сонгоно уу", filetypes=[("SketchUp", "SketchUp.exe")])
                done.set()
            self.ui(ask)
            done.wait()
            exe = box.get("p")
            if not exe:
                self.reply("SketchUp олдсонгүй. Суулгасан эсэхээ шалгаарай.")
                return None
            CONFIG["sketchup_path"] = exe
            save_config()
        version = jarvis_sketchup.version_of(exe) or "2022"
        bridge = DATA_DIR / "sketchup_bridge"
        try:
            jarvis_sketchup.install_bridge(bridge, version)
        except Exception as e:
            self.reply(f"SketchUp-д JARVIS холбоос суулгаж чадсангүй: {e}")
            self.note_gap("crash", f"sketchup bridge install: {e}", command)
            return None
        return exe, bridge


    def _sketchup_ready(self, exe, bridge, command):
        """SketchUp нээгдэж JARVIS холбоос ажиллаж байгаа эсэх. Бэлэн бол True."""
        if not jarvis_sketchup.bridge_alive(bridge):
            if jarvis_system.is_running("sketchup"):
                if not self.ask_yes_no("JARVIS - SketchUp",
                                       "SketchUp нээлттэй байгаа ч JARVIS-ийн холбоос анх удаа суусан тул ачаалагдаагүй байна.\n\n"
                                       "Ажлаа ХАДГАЛААД SketchUp-аа хаагаарай. Хаасны дараа OK дарвал би SketchUp-ыг дахин "
                                       "нээгээд зурна. (Энэ нэг л удаа хэрэгтэй.)"):
                    self.reply("За, дараа нь дахин хэлээрэй.")
                    return False
                for _ in range(180):
                    if not jarvis_system.is_running("sketchup"):
                        break
                    time.sleep(1)
                else:
                    self.reply("SketchUp хаагдаагүй байна. Хадгалаад хаачихаад дахин хэлээрэй.")
                    return False
            if not self._launch_sketchup(exe, bridge):
                self.reply("SketchUp-тай холбогдож чадсангүй. SketchUp нээгдсэн бол Extensions > Extension Manager-ээс "
                           "\"jarvis_bridge\" идэвхтэй эсэхийг шалгаад дахин хэлээрэй.")
                self.note_gap("crash", "sketchup bridge not responding", command)
                return False
        else:
            jarvis_system.focus_program("sketchup")
        return True


    def sketchup_task(self, command):
        self.last_app = "sketchup"
        c = command.lower()
        if self._has(c, self.HOUSE_WORDS) or self._has(c, self.PLAN_WORDS) or self._condo_request(c) or self._home_request(c):
            self.house_plan_task(command)
            return
        setup = self._sketchup_setup(command)
        if not setup:
            return
        exe, bridge = setup
        # 1) AI-аар Ruby скрипт бичүүлж, хэрэглэгчээр зөвшөөрүүлнэ
        from_ai = True
        self.reply("SketchUp-д зурах загварыг AI-аар бэлтгэж байна...")
        self.ui(lambda: self.set_hud("thinking"))
        body, err = self._su_ai_body(command)
        self.ui(lambda: self.set_hud("idle"))
        if body is None:
            self.reply("AI бичсэн скриптэд зөвшөөрөгдөөгүй код байсан тул ажиллуулсангүй: " + err)
            return
        title = "таны хүссэн загварыг"
        if not self.review_code("JARVIS - SketchUp скрипт",
                                "AI дараах Ruby скриптийг бичлээ. Таны нээлттэй SketchUp дээр ШИНЭ group дотор, "
                                "байгаа загварын хажууд зурна. Юу ч устгахгүй, хадгалахгүй. Ctrl+Z-ээр бүхэлд нь буцаана. "
                                "Ажиллуулах уу?", body):
            self.reply("Цуцаллаа.")
            return

        if not self._sketchup_ready(exe, bridge, command):
            return
        # 3) Зурна (AI скрипт алдаатай бол 2 хүртэл удаа засуулна)
        self.ui(lambda: self.set_hud("thinking"))
        for attempt in range(3):
            result = jarvis_sketchup.send(bridge, jarvis_sketchup.assemble(body, title))
            if result is None:
                self.ui(lambda: self.set_hud("idle"))
                self.reply("SketchUp хариу өгсөнгүй (60 сек). SketchUp дээр нээлттэй цонх, асуулт байгаа эсэхийг шалгаарай.")
                return
            if result.get("ok"):
                self.ui(lambda: self.set_hud("idle"))
                warn = (" Таны байгаа загварт хүрэхгүй, юу ч устгадаггүй тул хажууд нь зурсан."
                        if self._has(c, ["устга", "ustga", "арилга", "arilga", "delete", "цэвэрл", "tseverl"]) else "")
                self.reply(f"SketchUp дээр {title} зурлаа. Тусдаа group болсон тул Ctrl+Z дарвал бүхэлд нь буцна.{warn}")
                return
            err = result.get("error", "") + " " + result.get("where", "")
            log(f"SketchUp script error: {err}")
            if not from_ai or attempt == 2:
                break
            self.reply("SketchUp алдаа өглөө, AI-аар засуулж байна...")
            new_body, problem = self._su_ai_body(command, body, err)
            if new_body is None:
                break
            body = new_body
        self.ui(lambda: self.set_hud("idle"))
        self.note_gap("skill_error", f"sketchup: {err[:300]}", command)
        self.reply(f"SketchUp дээр зурж чадсангүй: {err[:200]}. Ямар ч өөрчлөлт үлдээгээгүй (буцаасан).")

    # ---------- Компьютер даяар нэрээр хайх ----------
    SKIP_DIRS = {"windows", "program files", "program files (x86)", "programdata", "$recycle.bin",
                 "system volume information", "appdata", "node_modules", ".git", "__pycache__",
                 "$windows.~bt", "$windows.~ws", "recovery", "msocache"}

    @staticmethod
    def _search_roots():
        home = Path.home()
        roots = [home]
        if os.name == "nt":
            for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
                drive = Path(f"{letter}:\\")
                if drive.exists():
                    roots.append(drive)
        return roots

    CYR2LAT = {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z",
               "и": "i", "й": "i", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "ө": "u", "п": "p",
               "р": "r", "с": "s", "т": "t", "у": "u", "ү": "u", "ф": "f", "х": "h", "ц": "ts", "ч": "ch",
               "ш": "sh", "щ": "sh", "ъ": "", "ы": "i", "ь": "", "э": "e", "ю": "yu", "я": "ya"}

    @classmethod
    def _canon(cls, text):
        """Латин/кирилл, o/u/ö/ü холилдсон бичлэгийг нэг хэлбэрт оруулна: төсөв, tusuv, tosov → tusuv."""
        t = "".join(cls.CYR2LAT.get(ch, ch) for ch in text.lower())
        t = t.replace("ö", "u").replace("ü", "u").replace("kh", "h").replace("w", "v")
        return t.replace("o", "u")

    @classmethod
    def _similar(cls, query, name):
        q = query.lower()
        n = name.lower()
        variants = {q, "".join(cls.CYR2LAT.get(ch, ch) for ch in q)}  # "Вьетнам" -> "vietnam"
        cq, cn = cls._canon(q), cls._canon(n)
        if cq and cq in cn:
            return True
        tokens = [t for t in re.split(r"[\s_\-.()\[\]]+", n) if t]
        tokens += [cls._canon(t) for t in tokens]
        variants.add(cq)
        for v in variants:
            if v and v in n:
                return True
            # Бичгийн алдааг зөвшөөрнө (жишээ: veitnam ≈ Vietnam)
            for token in tokens:
                if abs(len(token) - len(v)) <= 2 and difflib.SequenceMatcher(None, v, token).ratio() >= 0.8:
                    return True
        return False

    def search_computer(self, name, roots=None, limit=40, time_limit=90):
        self.reply(f"\"{name}\" нэртэй хавтас, файлыг компьютер дээрээс хайж байна. Түр хүлээнэ үү...")
        self.ui(lambda: self.set_hud("thinking"))
        roots = roots or self._search_roots()

        def worker():
            folders, files, seen = [], [], set()
            started = time.time()
            home = str(Path.home()).lower()
            for root in roots:
                for base, dirs, filenames in os.walk(root):
                    if time.time() - started > time_limit or len(folders) + len(files) >= limit:
                        break
                    base_l = base.lower()
                    if base_l in seen:
                        dirs[:] = []
                        continue
                    seen.add(base_l)
                    keep = []
                    for d in dirs:
                        full = os.path.join(base, d)
                        if d.lower() in self.SKIP_DIRS or d.startswith(".") or (root != roots[0] and full.lower() == home):
                            continue
                        keep.append(d)
                        if self._similar(name, d):
                            folders.append(full)
                    dirs[:] = keep
                    for f in filenames:
                        if self._similar(name, f):
                            files.append(os.path.join(base, f))
            elapsed = int(time.time() - started)
            self.ui(lambda: self._show_search_results(name, folders, files, elapsed))

        threading.Thread(target=worker, daemon=True).start()

    def _show_search_results(self, name, folders, files, elapsed):
        self.set_hud("idle")
        if not folders and not files:
            self.reply(f"\"{name}\" нэртэй хавтас, файл олдсонгүй ({elapsed} сек хайлаа).")
            return
        self.reply(f"{len(folders)} хавтас, {len(files)} файл оллоо. Эхнийхийг нээж байна.")
        self.file_candidates = (folders + files)[:9]
        self.last_found = self.file_candidates[0]
        lines = [f"📁 {p}" for p in folders[:20]] + [f"📄 {p}" for p in files[:20]]
        self._append("\n".join(lines))
        try:
            if folders:
                os.startfile(folders[0])
            else:
                subprocess.Popen(["explorer", "/select,", files[0]])
        except Exception as e:
            log(f"Open result error: {e}")

    def _confirm_power(self, action):
        if action == "shutdown":
            if self.ask_yes_no("JARVIS - Баталгаажуулалт", "Компьютерийг унтраах уу?"):
                subprocess.Popen(["shutdown", "/s", "/t", "10"])
                self.reply("Компьютер 10 секундын дараа унтарна. Цуцлах бол shutdown /a ажиллуулна уу.")
            else:
                self.reply("Унтраах үйлдлийг цуцаллаа.")
        else:
            if self.ask_yes_no("JARVIS - Баталгаажуулалт", "Компьютерийг дахин асаах уу?"):
                subprocess.Popen(["shutdown", "/r", "/t", "10"])
                self.reply("Компьютер 10 секундын дараа дахин асна. Цуцлах бол shutdown /a ажиллуулна уу.")
            else:
                self.reply("Дахин асаах үйлдлийг цуцаллаа.")

    # Чатын товчлол, хар ярианы үгсийг бүтэн хэлбэрт оруулна (латин + кирилл)
    SLANG = {
        "bn": "baina", "bna": "baina", "bnu": "baina uu", "bnuu": "baina uu", "bnaa": "baina", "bnadaa": "baina daa",
        "bga": "baigaa", "bgaa": "baigaa", "bgag": "baigaag", "bsn": "baisan", "bsan": "baisan", "bdg": "baidag",
        "bhgu": "baihgui", "bhq": "baihgui", "bhgui": "baihgui", "bh": "baih", "bgaarai": "baigaarai",
        "ygd": "yagaad", "yagd": "yagaad", "yg": "yag", "ymr": "yamar", "ym": "yum", "ymu": "yum uu", "ymaa": "yumaa",
        "mdku": "medehgui", "mdkue": "medehgui", "mdq": "medehgui", "mdehgu": "medehgui", "mdehgui": "medehgui",
        "medku": "medehgui", "mdn": "medne", "zgr": "zugeer", "zugr": "zugeer", "tgd": "tegeed", "tgeed": "tegeed",
        "tgheer": "tegeheer", "tgeheer": "tegeheer", "tgvl": "tegvel", "tgwel": "tegvel", "tegwel": "tegvel",
        "tgye": "tegye", "odo": "odoo", "sn": "sain", "chin": "chi", "chamtai": "chamtai", "snu": "sain uu", "snuu": "sain uu", "sainu": "sain uu",
        "hiiq": "hiihgui", "hiiku": "hiihgui", "chdku": "chadahgui", "chdq": "chadahgui", "chadku": "chadahgui",
        "bolku": "bolohgui", "bolq": "bolohgui", "olq": "olohgui", "hrn": "harin", "dr": "deer", "dtr": "dotor",
        "jaal": "jaahan", "jaahn": "jaahan", "mrgsh": "margaash", "unuudr": "unuudur", "onoodor": "unuudur",
        "hamgin": "hamgiin", "ydag": "yadag", "ynzln": "yanz bur", "nzd": "naiz", "nz": "naiz", "uuchlrai": "uuchlaarai",
        "bayrlla": "bayarlalaa", "bayrllaa": "bayarlalaa", "bayrlalaa": "bayarlalaa", "baylalaa": "bayarlalaa",
        "hoosn": "hooson", "gsn": "gesen", "gsen": "gesen", "gdg": "gedeg", "gdgee": "gedgee", "gheed": "geed",
        "ghed": "gehed", "gj": "gej", "hn": "hun", "hvn": "hun", "uguu": "ugui", "ugu": "ugui",
        "tim": "tiim", "tiimu": "tiim uu", "tiimuu": "tiim uu", "ok": "za", "oki": "za", "okey": "za",
        # кирилл товчлол
        "бн": "байна", "бнуу": "байна уу", "бга": "байгаа", "бгаа": "байгаа", "бсн": "байсан", "бдг": "байдаг",
        "бхгүй": "байхгүй", "ягд": "яагаад", "мдку": "мэдэхгүй", "мэдку": "мэдэхгүй", "згр": "зүгээр",
        "тгд": "тэгээд", "тгвл": "тэгвэл", "тгхээр": "тэгэхээр", "сну": "сайн уу", "бярлалаа": "баярлалаа",
    }

    def normalize_slang(self, text):
        """'ygd hoosn irev' -> 'yagaad hooson irev'. Ойлголтыг сайжруулна."""
        def repl(m):
            w = m.group(0)
            return self.SLANG.get(w.lower(), w)
        return re.sub(r"\w+", repl, text)

    # ---------- Хэл таних ----------
    MN_LATIN_WORDS = {
        "uu", "vv", "yu", "yuu", "ve", "be", "bn", "bnuu", "baina", "bainaa", "sain", "saina", "chi", "chamd", "chamaig",
        "bi", "minii", "nadad", "nadtai", "namaig", "bid", "ta", "tanii", "tand", "yaj", "yaaj", "yagaad", "ygd", "yaagaad",
        "hed", "heden", "hezee", "haana", "hen", "yamar", "tiim", "tiimee", "ugui", "ugu", "zaa", "za", "medehgui",
        "medne", "bolno", "bolohgui", "boloh", "hiih", "hii", "hiij", "nee", "hai", "bich", "zaaj", "zaa", "chadah",
        "chadna", "yariltsdag", "yariltsah", "yarih", "yarina", "angli", "hel", "mongol", "hicheel", "surah", "surmaar",
        "bayarlalaa", "bayrlalaa", "uuchlaarai", "hoosn", "hooson", "irev", "irlee", "ochij", "ireh", "duu", "sanal",
        "bolgo", "namuuhan", "gej", "gesen", "gsn", "shig", "yum", "yumaa", "ene", "ter", "eniig", "teriig", "deer",
        "dotor", "hamt", "odoo", "margaash", "unuudur", "uchigdur", "tsag", "ajil", "ger", "nom", "hun", "huuhed",
        "tuslah", "tusal", "tuslaach", "saihan", "muu", "sonin", "hesegtee", "hereg", "heregtei", "uzeh", "uzii",
    }
    _FOLD = str.maketrans({"ө": "о", "ү": "у", "ё": "е", "Ө": "О", "Ү": "У", "Ё": "Е", "ö": "о", "ü": "у"})
    _L2C = [("ö", "ө"), ("ü", "ү"), ("ø", "ө"), ("shch", "щ"), ("kh", "х"), ("sh", "ш"), ("ch", "ч"), ("ts", "ц"), ("ya", "я"), ("yu", "ю"),
            ("ye", "е"), ("yo", "ё"), ("ai", "ай"), ("ii", "ий"), ("ei", "эй"), ("oi", "ой"), ("ui", "уй"),
            ("a", "а"), ("b", "б"), ("v", "в"), ("w", "в"), ("g", "г"), ("d", "д"), ("e", "э"), ("j", "ж"),
            ("z", "з"), ("i", "и"), ("k", "к"), ("l", "л"), ("m", "м"), ("n", "н"), ("o", "о"), ("p", "п"),
            ("r", "р"), ("s", "с"), ("t", "т"), ("u", "у"), ("f", "ф"), ("h", "х"), ("c", "ц"), ("y", "ы"),
            ("q", "к"), ("x", "х")]

    def _is_mongolian(self, text):
        low = text.lower()
        if re.search(r"[а-яёөү]", low):
            return True
        words = re.findall(r"[a-z]+", low)
        hits = sum(1 for w in words if w in self.MN_LATIN_WORDS)
        return hits >= 1 and (hits >= 2 or len(words) <= 3)

    def _latin_to_cyr(self, text):
        out, low, i = [], text.lower(), 0
        while i < len(low):
            for lat, cyr in self._L2C:
                if low.startswith(lat, i):
                    out.append(cyr)
                    i += len(lat)
                    break
            else:
                out.append(low[i])
                i += 1
        return "".join(out)

    @staticmethod
    def _is_cyrillic_reply(text, threshold=0.5):
        letters = re.findall(r"[^\W\d_]", re.sub(r"```.*?```", " ", text, flags=re.S))
        if not letters:
            return False
        cyr = sum(1 for ch in letters if "\u0400" <= ch <= "\u04ff")
        return cyr / len(letters) >= threshold

    class EmptyReply(Exception):
        pass

    def _chat_call(self, provider, base, key, model, messages, temperature=0.6, effort="low"):
        """OpenAI-тэй ижил форматтай /chat/completions дуудлага (NVIDIA болон Gemini хоёуланд)."""
        def post(payload):
            req = urllib.request.Request(
                base + "/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                         "Accept": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=300 if self.mode == "code" else 120) as resp:
                return json.loads(resp.read().decode("utf-8"))

        def read_body(err):
            try:
                return err.read().decode("utf-8", "replace")[:400]
            except Exception:
                return ""

        payload = {"model": model, "messages": messages, "temperature": temperature}
        if provider == "gemini":
            # Gemini-ийн "бодох" токен хариуны хязгаарт тооцогддог тул илүү зай өгч, бодолтыг багасгана
            payload["max_tokens"] = 32768 if self.mode == "code" else 16384 if effort != "low" else 8192
            payload["reasoning_effort"] = effort
            optional = "reasoning_effort"
        else:
            # Nemotron зэрэг загварууд анхдагчаар "бодох" горимтой бөгөөд токеноо бодолд зарцуулаад
            # хариуг хоосон буцаадаг. Бодох горимыг унтраана.
            payload["max_tokens"] = 16384 if self.mode == "code" else 4096
            payload["chat_template_kwargs"] = {"enable_thinking": False}
            optional = "chat_template_kwargs"
        try:
            data = post(payload)
        except urllib.error.HTTPError as e:
            body = read_body(e)
            e.jarvis_body = body
            low = body.lower()
            # 400 нь нэмэлт параметрийг дэмжихгүйгээс болсон байж болно (DEGRADED, API key алдаа биш бол дахин оролдоно)
            if e.code in (400, 422) and "degraded" not in low and "api key" not in low and "api_key" not in low:
                payload.pop(optional, None)
                try:
                    data = post(payload)
                except urllib.error.HTTPError as e2:
                    e2.jarvis_body = read_body(e2)
                    raise e2
            else:
                raise
        if isinstance(data, list):
            data = data[0] if data else {}
        msg = (data.get("choices") or [{}])[0].get("message", {}) or {}
        text = msg.get("content") or ""
        if isinstance(text, list):
            text = "".join(part.get("text", "") for part in text if isinstance(part, dict))
        # Бодлын хэсгийг (<think>...</think>, эсвэл дуусаагүй <think>...) хасна
        text = re.sub(r"(?s)<think>.*?(</think>|$)", "", text).strip()
        if not text:
            raise self.EmptyReply(model)
        return text

    def _ai_attempts(self, mongolian):
        """(provider, base, key, model) жагсаалт: Gemini эхэнд (монгол хэлэнд хамгийн сайн), NVIDIA нөөц."""
        gem_key = (CONFIG.get("gemini_api_key", "") or os.environ.get("GEMINI_API_KEY", "")).strip()
        nv_key = (CONFIG.get("nvidia_api_key", "") or os.environ.get("NVIDIA_API_KEY", "")).strip()
        if nv_key.startswith("sk-"):
            nv_key = ""
        gem, nv = [], []
        if gem_key:
            first = CONFIG.get("gemini_model") or DEFAULT_CONFIG["gemini_model"]
            for m in [first] + GEMINI_MODELS:
                gem.append(("gemini", GEMINI_BASE_URL, gem_key, m))
        if nv_key:
            base = (CONFIG.get("nvidia_base_url") or DEFAULT_CONFIG["nvidia_base_url"]).rstrip("/")
            configured = CONFIG.get("nvidia_model") or DEFAULT_CONFIG["nvidia_model"]
            order = [configured] + FALLBACK_MODELS
            if mongolian:
                mn_first = CONFIG.get("nvidia_mn_model") or DEFAULT_CONFIG["nvidia_mn_model"]
                order = [mn_first] + MONGOLIAN_MODELS + order
            for m in order:
                nv.append(("nvidia", base, nv_key, m))
        provider = CONFIG.get("ai_provider", "gemini")
        attempts = (nv + gem) if provider == "nvidia" else (gem + nv)
        seen, result = set(), []
        for a in attempts:
            if (a[0], a[3]) not in seen:
                seen.add((a[0], a[3]))
                result.append(a)
        # Энэ удаад алдаа өгсөн загваруудыг ард нь тавина
        return [a for a in result if (a[0], a[3]) not in self.bad_models] + \
               [a for a in result if (a[0], a[3]) in self.bad_models]

    # ---------- Claude (jarvis_claude): түлхүүр, зөвшөөрөлгүй бол огт оролцохгүй ----------
    def _claude_ready(self, use):
        """use: "page" захиалагчийн хариу, "chat" дизайны, төвөгтэй асуулт, "draw" план, рендер, "draw?" зурах ажлын зөвшөөрөл асуух боломжтой эсэх. Файл, код, хүүхдийн яриаг явуулахгүй."""
        key = str(CONFIG.get("claude_api_key") or "").strip()
        if not use or not key or jarvis_claude.key_problem(key) or use != "draw" and CONFIG.get("claude_ok") is not True:      # зурах ажил тусдаа зөвшөөрөлтэй
            return False
        if use == "page":
            return jarvis_claude.scope_of(CONFIG.get("claude_scope")) == "all" and bool(CONFIG.get("claude_page", True))
        if use.startswith("draw"):
            return self.persona != "kiti" and (CONFIG.get("claude_draw_ok") is True if use == "draw" else CONFIG.get("claude_draw_ok") is None)
        return self.mode == "chat" and self.persona != "kiti" and not self.file_context

    def _claude_draw(self, command):
        """План, рендерийг Claude-аар хийлгэх эсэх. Зургаа илгээх зөвшөөрлийг нэг удаа асууна; "нууц" ажлыг явуулахгүй."""
        if self._secret_job(command):
            return False
        if self._claude_ready("draw?"):
            CONFIG["claude_draw_ok"] = bool(self.ask_yes_no("JARVIS - Claude", "План, рендерээ Claude-аар сайжруулах уу?\n\n" + jarvis_claude.DRAW_CONSENT +
                                                            "\n\nҮгүй гэвэл Gemini хэвээр хийнэ. Дахин асуухгүй, Тохиргоонд өөрчилж болно."))
            save_config()
        return self._claude_ready("draw")

    def _claude_failed(self, e):
        """Claude бүтэлгүйтсэнийг нэг удаа хэлээд ажлыг Gemini-д үлдээнэ."""
        log(f"Claude: {e.reason}")
        if e.reason == "credit":
            self.claude_meter.mark(out=True)
            self._claude_badge()
        if e.reason != "empty":
            self._claude_tell(e.reason, str(e) + (" Gemini-ээр үргэлжлүүлж байна." if self._ai_attempts(False) else ""))
        return e

    def _claude_call(self, use, messages):
        ask = [m for m in messages if not isinstance(m["content"], str) or m["content"] not in self._file_talk]
        if ask and CONFIG.get("claude_memory") is not True and self.memory.prompt():      # санамжийг тусад нь зөвшөөрөөгүй бол явуулахгүй
            ask[0] = dict(ask[0], content=ask[0]["content"].replace(self.memory.prompt(), ""))
        limit = jarvis_claude.month_limit(CONFIG.get("claude_month_usd", jarvis_claude.MONTH_USD))
        text = jarvis_claude.ask(CONFIG["claude_api_key"].strip(), jarvis_claude.model_of(CONFIG.get("claude_model")), ask, self.claude_meter, limit,
                                 "low" if use == "page" else "medium", _ssl_context(),
                                 tokens=jarvis_claude.PLAN_TOKENS if use == "draw" and isinstance(ask[-1]["content"], str) else jarvis_claude.MAX_TOKENS)
        if limit and self.claude_meter.month()["usd"] >= 0.8 * limit:
            self._claude_tell("80", "Claude-ийн сарын хязгаарын 80% хэрэглэгдлээ. " + self.claude_meter.text(limit))
        meter = self.claude_meter
        if meter.revive():
            self._claude_told = {t for t in self._claude_told if t[1] not in ("credit", "low")}
            self._append("🟢 Claude дахин ажиллаж байна. " + meter.left_text())
        elif meter.state() == "low":
            self._claude_tell("low", meter.left_text())
        elif not meter.state() and not meter.asked():
            meter.mark(asked=True)
            self._append("🟠 " + meter.left_text())
        self._claude_badge()
        return text

    def _claude_on(self):
        return bool(str(CONFIG.get("claude_api_key") or "").strip()) and (CONFIG.get("claude_ok") is True or CONFIG.get("claude_draw_ok") is True)

    def _claude_badge(self):
        """Дээд мөрөнд Claude-ийн ойролцоо үлдэгдэл; цэнэглэх цаг болбол улбар шар, дуусвал улаан. Дарвал цэнэглэх хуудас нээнэ."""
        lbl = getattr(self, "claude_label", None)
        if lbl is None:
            return

        def do():
            if not self._claude_on():
                lbl.pack_forget()
                return
            state, left = self.claude_meter.state(), self.claude_meter.left()
            text, fg = {"out": ("● Claude: үлдэгдэл дууссан, цэнэглэх", "#ff7b7b"), "low": (f"● Claude: ~${left or 0:.2f}, цэнэглэх", "#ffb37a"),
                        "ok": (f"● Claude: ~${left or 0:.2f}", "#5df2b0")}.get(state, ("● Claude: үлдэгдэл?", "#a9c8d4"))
            lbl.config(text=text, fg=fg)
            lbl.pack(side="left", padx=6)
        self.ui(do)

    def claude_topup(self):
        webbrowser.open(jarvis_claude.BILLING)
        self.reply("Claude-ийн цэнэглэх хуудсыг нээлээ. Тэнд харагдаж буй үлдэгдлээ \"claude uldegdel 5\" гэж бичээрэй. Цэнэглэсэн бол \"claude 10$ tseneglelee\" гэж бичвэл нэмж тооцно.")

    def _claude_tell(self, reason, text):
        month = f"{datetime.now():%Y-%m}"
        if (month, reason) not in self._claude_told:
            self._claude_told.add((month, reason))
            self._append("🟠 " + text)

    def claude_command(self, want):
        limit = jarvis_claude.month_limit(CONFIG.get("claude_month_usd", jarvis_claude.MONTH_USD))
        if want["do"] == "cost":
            self.reply(self.claude_meter.text(limit) + " Энэ нь JARVIS-ийн тооцоо, яг дүн нь Claude Console-ын Usage хэсэгт бий.")
        elif want["do"] == "left":
            self.reply(self.claude_meter.left_text() + (" Энэ нь JARVIS-ийн тооцоо." if self.claude_meter.state() in ("ok", "low") else ""))
        elif want["do"] == "topup":
            self.claude_topup()
        elif want["do"] in ("set", "paid"):
            if want["usd"] is None or want["do"] == "paid" and not want["usd"]:
                self.reply("Дүнгээ доллараар бичээрэй, жишээ нь \"claude uldegdel 5\" эсвэл \"claude 10$ tseneglelee\".")
                return
            self.claude_meter.set_left(want["usd"], add=want["do"] == "paid")
            self._claude_told = {t for t in self._claude_told if t[1] not in ("credit", "low")}
            self._claude_badge()
            self.reply("Тэмдэглэлээ. " + self.claude_meter.left_text())
        elif self.file_context:
            self.reply("Одоо файлын тухай ярьж байна. Файлын агуулгыг Claude руу явуулдаггүй тул эхлээд \"fail haa\" гээд дахин асуугаарай.")
        elif not self._claude_ready("chat"):
            self.reply("Claude холбогдоогүй байна. ⚙ Тохиргоо → Claude хэсэгт түлхүүрээ оруулж, зөвшөөрлийг чагтална. Түүнгүйгээр JARVIS Gemini-ээрээ хэвийн ажиллана.")
        else:
            self._claude_told.clear()                       # өөрөө асуусан хүнд бүтэлгүйтвэл шалтгааныг нь заавал хэлнэ
            self.chat_reply(want["text"], claude="chat")

    def ask_ai(self, prompt, system=None, chat=False, claude=""):
        use_claude = self._claude_ready(claude)
        deep = chat and claude == "chat" and self._agent_on()                     # хүнд асуулт: илүү бодож, дэлгэрэнгүй хариулна
        if not use_claude and not self._ai_attempts(False):
            return ("Энэ командыг ойлгосонгүй. Чөлөөт ярилцахын тулд Тохиргоо хэсэгт Gemini (aistudio.google.com-оос "
                    "үнэгүй) эсвэл NVIDIA API түлхүүрээ оруулна уу. Файл хайх, програм нээх зэрэг командууд API-гүйгээр ажиллана.")
        if chat and system is None:
            system = {"tutor": TUTOR_PROMPT, "homework": HOMEWORK_PROMPT}.get(self.mode, ASSISTANT_PROMPT)
            if self.persona == "kiti":
                system = KITI_PROMPT
            system += self.corrections.prompt()
            if self.mode == "chat" and self.persona != "kiti":
                system += ACTION_PROMPT
                learned = self.skills.all()
                if learned:
                    system += "\nLearned skills: " + "; ".join(
                        f"{k['slug']} = {k.get('description', '')}" for k in learned[:30])
            if self.file_context and self.mode == "chat":
                fc = self.file_context
                note = " (too long, only the beginning is shown)" if fc["truncated"] else ""
                system += FILE_PROMPT.format(path=fc["path"], note=note, text=fc["text"])
        if chat:
            system += HISTORY_RULE
            agent = self._agent_on() and system.startswith(ASSISTANT_PROMPT)
            if self.persona != "kiti":
                system += "" if agent else NO_OFFER_RULE
                if self.mode == "chat" and self._has(prompt.lower(), jarvis_arch.ARCH_WORDS):
                    system += jarvis_arch.ARCH_PROMPT
                if self.last_app:
                    system += MODE_RULE.format(app=self.MODE_NAMES.get(self.last_app, self.last_app))
            if agent:
                system += jarvis_agent.PROMPT + self._ai_state() + f"\nToday is {datetime.now():%Y-%m-%d, %A}." + self.memory.prompt()
            if deep:
                system += jarvis_agent.DEEP
        mongolian = chat and self.mode != "tutor" and self._is_mongolian(prompt)
        messages = [{"role": "system", "content": system or ASSISTANT_PROMPT}]
        user_content = prompt
        if mongolian:
            # Жишээ өгч, латин бичвэрийг кирилл рүү ойролцоогоор хөрвүүлж өгнө
            messages += MN_EXAMPLES
            if not re.search(r"[а-яёөү]", prompt.lower()):
                user_content = (f"{prompt}\n\n[Хэрэглэгч монголоор латин үсгээр, ярианы хэлээр бичсэн. Ойролцоо кирилл: "
                                f"\"{self._latin_to_cyr(prompt)}\". Зөвхөн зөв, цэвэр кирилл монголоор хариул.]")
        if chat:
            messages += self.history[-(20 if self.mode == "code" else 12):]
        messages.append({"role": "user", "content": user_content})

        last_error, non_cyrillic_answer, dead_providers = None, None, set()
        first = [("claude", "", "", "")] if use_claude else []
        for provider, base, key, model in first + self._ai_attempts(mongolian):
            if provider in dead_providers:
                continue
            try:
                text = self._claude_call(claude, messages) if provider == "claude" else self._chat_call(provider, base, key, model, messages, effort="medium" if deep or jarvis_agent.BACK in messages[0]["content"] or jarvis_agent.STATE in messages[0]["content"] else "low")
            except jarvis_claude.Error as e:            # Gemini рүү үргэлжилнэ
                last_error = (-3, str(self._claude_failed(e)))
                continue
            except self.EmptyReply:
                log(f"AI empty reply ({provider}/{model})")
                last_error = (0, f"{model} хоосон хариу буцаалаа")
                continue
            except urllib.error.HTTPError as e:
                body = getattr(e, "jarvis_body", "")
                log(f"AI HTTP error {e.code} ({provider}/{model}): {body}")
                last_error = (e.code, f"[{provider}] {body or e.reason}")
                low = body.lower()
                if e.code in (401, 403) or "api key" in low or "api_key" in low:
                    dead_providers.add(provider)  # түлхүүрийн асуудал: энэ үйлчилгээний бусад загварыг алгасна
                    last_error = (401, f"[{provider}] {body or e.reason}")
                    continue
                # 404/410 (хаагдсан), 400 DEGRADED, 429 (хязгаар), 5xx (сервер завгүй) → дараагийн загвар
                self.bad_models.add((provider, model))
                continue
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                log(f"AI connection error ({provider}): {e}")
                last_error = (-1, str(e))
                continue
            except Exception as e:
                log(f"AI error: {type(e).__name__}: {e}")
                last_error = (-2, f"{type(e).__name__}: {e}")
                continue
            if mongolian and not self.ACTION_RE.search(text) and not self._is_cyrillic_reply(text, 0.25 if (self.file_context or self.mode == "code") else 0.5):
                log(f"Non-Cyrillic reply from {provider}/{model}: {text[:80]}")
                non_cyrillic_answer = non_cyrillic_answer or text
                continue
            # Ажилласан загварыг санана
            key_name = "gemini_model" if provider == "gemini" else ("nvidia_mn_model" if mongolian else "nvidia_model")
            if provider != "claude" and CONFIG.get(key_name) != model:
                CONFIG[key_name] = model
                save_config()
                log(f"Model remembered: {key_name} = {model}")
            if chat:
                t = getattr(self, "_turn", None)
                self.history.append({"role": "user", "content": prompt})
                self.history.append({"role": "assistant", "content": text})
                if t:
                    t["logged"], t["skip"] = True, True
                self.history = self.history[-(20 if self.mode == "code" else 16):]
            return text

        if non_cyrillic_answer:
            return non_cyrillic_answer
        code, body = last_error or (0, "")
        if code == -1:
            return f"AI алдаа: Интернет холболт эсвэл firewall/proxy-г шалгана уу.\nДэлгэрэнгүй: {body}"
        if code == 0:
            return "AI хоосон хариу буцаалаа. Дахин асууж үзнэ үү.\nДэлгэрэнгүй: " + body
        hints = {
            401: "API түлхүүр буруу байна. Тохиргоо хэсэгт Gemini (aistudio.google.com) эсвэл NVIDIA түлхүүрээ шалгана уу.",
            429: "Хүсэлтийн хязгаарт хүрсэн байна. Түр хүлээгээд дахин оролдоно уу.",
        }
        hint = hints.get(code, "AI үйлчилгээнүүд одоогоор хариулахгүй байна. Хэдэн минутын дараа дахин оролдоно уу.")
        self.note_gap("ai_error", f"код {code}: {str(body)[:300]}", prompt)
        return f"AI алдаа (код {code}): {hint}\nДэлгэрэнгүй: {body}"

    def search_web(self):
        from tkinter.simpledialog import askstring
        q = askstring("Интернэт хайлт", "Юу хайх вэ?")
        if q:
            webbrowser.open("https://www.google.com/search?q=" + urllib.parse.quote(q))
            self.reply("Хайлтын үр дүнг браузер дээр нээлээ.")

    def find_file(self):
        from tkinter.simpledialog import askstring
        query = askstring("Файл хайх", "Файлын нэр эсвэл хэсгийг оруулна уу:")
        if not query:
            return
        folder = filedialog.askdirectory(title="Хайх үндсэн хавтсаа сонгоно уу")
        if not folder:
            return
        self._append(f"JARVIS: {folder} дотроос хайж байна...")
        def worker():
            matches = []
            for base, dirs, files in os.walk(folder):
                dirs[:] = [d for d in dirs if d not in ["$RECYCLE.BIN", "System Volume Information"]]
                for name in files:
                    if query.lower() in name.lower():
                        matches.append(str(Path(base) / name))
                        if len(matches) >= 100:
                            break
                if len(matches) >= 100:
                    break
            def show():
                if matches:
                    self.reply(f"{len(matches)} файл оллоо. Эхний файлын байршлыг нээж байна.")
                    os.startfile(str(Path(matches[0]).parent))
                    self._append("\n".join(matches[:30]))
                else:
                    self.reply("Тохирох файл олдсонгүй.")
            self.ui(show)
        threading.Thread(target=worker, daemon=True).start()

    def organize_folder(self):
        folder = filedialog.askdirectory(title="Цэгцлэх хавтсаа сонгоно уу")
        if not folder:
            return
        if not messagebox.askyesno("Баталгаажуулалт", f"{folder} доторх файлуудыг төрлөөр нь дэд хавтас болгон ангилах уу?\nФайлууд устахгүй, зөвхөн зөөгдөнө."):
            return
        categories = {
            "Images": {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"},
            "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".xls", ".xlsx", ".ppt", ".pptx"},
            "Videos": {".mp4", ".mov", ".avi", ".mkv"},
            "Audio": {".mp3", ".wav", ".m4a", ".flac"},
            "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"}
        }
        moved = 0
        try:
            for item in Path(folder).iterdir():
                if not item.is_file():
                    continue
                ext = item.suffix.lower()
                category = next((name for name, exts in categories.items() if ext in exts), "Other")
                dest_dir = Path(folder) / category
                dest_dir.mkdir(exist_ok=True)
                dest = dest_dir / item.name
                if dest.exists():
                    dest = dest_dir / f"{item.stem}_{int(time.time())}{item.suffix}"
                shutil.move(str(item), str(dest))
                moved += 1
            self.reply(f"Хавтас цэгцэрлээ. {moved} файл ангилсан.")
        except Exception as e:
            self.reply("Файл ангилахад алдаа гарлаа: " + str(e))

    def open_program_dialog(self):
        path = filedialog.askopenfilename(title="Программын .exe файлыг сонгоно уу",
                                          filetypes=[("Windows program", "*.exe"), ("All files", "*.*")])
        if path:
            try:
                os.startfile(path)
                self.reply("Программ нээлээ.")
            except Exception as e:
                self.reply("Программ нээж чадсангүй: " + str(e))

    # ---------- Blender ----------
    BLENDER_SHAPES = {
        "sphere":   (["бөөрөнхий", "бөмбөг", "бөмбөлөг", "шар бөмбөг", "booronhii", "buurunhii", "boorunhii",
                      "bombog", "bumbug", "sphere", "ball", "сфер", "sfer"],
                     "bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=loc)", True),
        "cube":     (["куб", "kub", "cube", "box", "хайрцаг", "hairtsag", "дөрвөлжин", "durvuljin", "dorvoljin"],
                     "bpy.ops.mesh.primitive_cube_add(size=2, location=loc)", False),
        "cylinder": (["цилиндр", "tsilindr", "cilindr", "cylinder", "булуу", "baganа", "багана", "bagana"],
                     "bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=2, location=loc)", True),
        "cone":     (["конус", "konus", "cone", "шовгор", "shovgor"],
                     "bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=1, depth=2, location=loc)", True),
        "torus":    (["torus", "тор", "цагираг", "tsagirag", "donut", "бублик", "bublik"],
                     "bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.35, location=loc)", True),
        "plane":    (["хавтгай", "havtgai", "plane", "шал", "floor"],
                     "bpy.ops.mesh.primitive_plane_add(size=4, location=loc)", False),
        "monkey":   (["monkey", "suzanne", "сармагчин", "sarmagchin", "мич", "mich"],
                     "bpy.ops.mesh.primitive_monkey_add(size=2, location=loc)", True),
    }
    BLENDER_COLORS = {
        (0.85, 0.08, 0.08): ["улаан", "ulaan", "red"],
        (0.08, 0.25, 0.9): ["цэнхэр", "tsenher", "blue", "хөх", "huh"],
        (0.1, 0.7, 0.2): ["ногоон", "nogoon", "green"],
        (0.95, 0.8, 0.1): ["шар!", "shar!", "yellow"],
        (0.95, 0.95, 0.95): ["цагаан", "tsagaan", "white"],
        (0.03, 0.03, 0.03): ["хар!", "har!", "black"],
        (0.95, 0.45, 0.05): ["улбар шар", "ulbar shar", "orange"],
        (0.55, 0.15, 0.8): ["ягаан", "yagaan", "purple", "violet"],
        (0.6, 0.6, 0.6): ["саарал", "saaral", "gray", "grey"],
    }
    BLENDER_ACTION = ["зур", "zur!", "zurj", "zurah", "zuraach", "zuraarai", "zurna", "хий", "hii!", "hiij", "hiih",
                      "hiigeerei", "hiigeech", "үүсгэ", "uusge", "uusgeh", "nem", "нэм", "make", "create", "add",
                      "draw", "build", "model", "загварчил", "zagvarchil", "байрлуул", "bairluul", "render"]

    @staticmethod
    def _find_program(name):
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        local = os.environ.get("LOCALAPPDATA", "")
        # * нь ямар ч хувилбарын дугаарыг таана (жишээ нь Blender 4.2, AutoCAD 2025)
        patterns = {
            "chrome": [pf + r"\Google\Chrome\Application\chrome.exe",
                       pf86 + r"\Google\Chrome\Application\chrome.exe",
                       local + r"\Google\Chrome\Application\chrome.exe"],
            "blender": [pf + r"\Blender Foundation\Blender*\blender.exe",
                        pf86 + r"\Steam\steamapps\common\Blender\blender.exe",
                        pf + r"\Steam\steamapps\common\Blender\blender.exe"],
            "sketchup": [pf + r"\SketchUp\SketchUp *\SketchUp.exe"],
            "autocad": [pf + r"\Autodesk\AutoCAD *\acad.exe"],
            "photoshop": [pf + r"\Adobe\Adobe Photoshop *\Photoshop.exe"]
        }
        custom = CONFIG.get(name + "_path", "")
        if custom and Path(custom).exists():
            return custom
        found = []
        for pattern in patterns.get(name, []):
            found.extend(sorted(glob.glob(pattern), reverse=True))
        for path in found:
            if Path(path).exists():
                return path
        return shutil.which(name)

    def open_known_program(self, name, force_new=False):
        self.last_app = name
        if not force_new and jarvis_system.is_running(name):
            jarvis_system.focus_program(name)
            self.reply(name.capitalize() + " аль хэдийн нээлттэй байсан тул тэр цонхыг урд гаргалаа. Шинээр нээх бол \"shineer nee\" гэж хэлээрэй.")
            return
        path = self._find_program(name)
        if path:
            os.startfile(path)
            self.reply(name.capitalize() + " нээлээ.")
        else:
            self.reply(name.capitalize() + " програмын замыг олсонгүй. Программын .exe файлыг сонгож нээнэ үү.")

    BLENDER_RENDER_WORDS = ["render", "рендер", "zurag!", "zurgiig!", "zurgaar!", "зураг", "зургийг", "зургаар",
                            "png", "image", "picture", "poster", "постер", "wallpaper"]
    BLENDER_ANIME_WORDS = ["anime", "аниме", "toon", "cartoon", "мульт", "mult", "multfilm", "chibi", "чиби", "manga", "манга"]
    BLENDER_BLOCKED = re.compile(
        r"(__import__|\beval\s*\(|\bexec\s*\(|\bopen\s*\(|\bcompile\s*\(|quit_blender|save_as_mainfile|"
        r"\bimport\s+(?!(?:bpy|math|random|bmesh|mathutils)\b)\w+|from\s+(?!(?:bpy|math|random|bmesh|mathutils)\b)\w+\s+import|"
        r"\bos\.|\bsys\.|subprocess|shutil|socket|ctypes|urllib|requests)")
    HELPERS_FILE = RESOURCE_DIR / "blender" / "jarvis_bpy_helpers.py"
    BRIDGE_FILE = RESOURCE_DIR / "blender" / "jarvis_bridge.py"
    BLENDER_INBOX = Path(os.environ.get("APPDATA", str(Path.home()))) / "JARVIS" / "blender_inbox"
    NEW_WINDOW_WORDS = ["шинэ цонх", "shine tsonh", "шинээр", "shineer", "new window", "дахин нээ", "dahin nee", "өөр цонх", "uur tsonh"]
    BLENDER_AI_PROMPT = """You are an expert Blender technical artist. Write the SCENE BODY of a Python script for Blender 4.2+ / 5.x.
The user's request may be in Mongolian (Cyrillic or Latin letters) or English.
A helper library is already loaded; bpy, math, Vector are already imported. Available helpers:
- clear_scene()
- anime_style(freestyle=True)            # EEVEE, cel-shading look, Freestyle lines
- cinematic_style()                      # Cycles, AgX/Filmic, realistic
- set_world(color=(r,g,b), strength=1.0)
- add_ground(size=30, color=(r,g,b), toon=False)
- pbr_material(name, color=(r,g,b), roughness=0.5, metallic=0.0, emission=None, emission_strength=1.0, alpha=1.0)
- toon_material(name, color=(r,g,b), shadow=0.55, steps=2)
- apply_material(obj, mat)
- add_outline(obj, thickness=0.02)       # anime-style black outline
- smooth(obj, subdivision=0)
- add_light(kind="AREA"|"SUN"|"POINT"|"SPOT", location=(x,y,z), energy=500, color=(r,g,b), size=3, target=(x,y,z))
- three_point_lighting(target=(x,y,z), strength=1.0)
- studio(target=(x,y,z), size=8.0, color=(r,g,b))   # realistic object/furniture/product shots: seamless curved backdrop + soft warm lights + world. size = width of the subject in metres. Use INSTEAD of add_ground, set_world and three_point_lighting
- sky(sun_elevation=28, sun_rotation=215, strength=1.0)   # realistic outdoor scenes: physical sky + sun. Use INSTEAD of set_world and three_point_lighting
- add_camera(location=(x,y,z), target=(x,y,z), lens=50)   # sets scene camera
- look_at(obj, target)
- set_render(res_x=1920, res_y=1080, samples=64, transparent=False)
Rules:
- Start with clear_scene(), then a style call: anime_style() for anime/cartoon/toon requests, otherwise cinematic_style().
- Build a complete, good-looking composition: ground or backdrop, all requested objects modelled with primitives,
  modifiers (bevel, subdivision, array, mirror) and bmesh where useful, proper scale in metres, named objects,
  materials on every mesh (toon_material + add_outline for anime), lighting, and a camera that frames the subject.
- Characters: build stylised characters from primitives (head, eyes, hair, body, limbs), scaled and placed carefully.
- Call set_render(...) at the end. Do NOT render, save files, quit Blender, or import anything except bpy, math, random, bmesh, mathutils.
- Do not use open(), os, sys, subprocess, eval or exec.
- Output ONLY the code in one ```python block, at most about 250 lines."""

    def ask_yes_no(self, title, message):
        """Ажлын thread-ээс ч дуудаж болох баталгаажуулалт. Утаснаас өгсөн командынхыг утсан дээр асууна."""
        job = jarvis_phone.current()
        if job is not None:
            return job.ask(title, message)
        if threading.current_thread() is threading.main_thread():
            return messagebox.askyesno(title, message)
        done, result = threading.Event(), {}

        def ask():
            result["ok"] = messagebox.askyesno(title, message)
            done.set()
        self.ui(ask)
        done.wait()
        return result.get("ok", False)

    def blender_build_script(self, command, anime=False, render=False):
        """Энгийн дүрсийг AI-гүйгээр бэлэн загвараар бүтээнэ. Таньсангүй бол None."""
        c = command.lower()
        shapes = [key for key, (kws, _, _) in self.BLENDER_SHAPES.items() if self._has(c, kws)]
        if not shapes:
            return None
        color = (0.85, 0.85, 0.85)
        for rgb, kws in self.BLENDER_COLORS.items():
            if self._has(c, kws):
                color = rgb
                break
        m = re.search(r"(\d+)", c)
        count = max(1, min(int(m.group(1)), 20)) if m else 1
        total = count * len(shapes)
        lines = []
        if render:
            lines += ["clear_scene()"] + (["anime_style()", "set_world((0.75, 0.85, 1.0), 1.0)", "add_ground(40, (0.85, 0.85, 0.85), toon=True)"] if anime else ["cinematic_style()"])
        else:
            lines += ["if bpy.context.object and bpy.context.object.mode != 'OBJECT':",
                      "    bpy.ops.object.mode_set(mode='OBJECT')",
                      "cube = bpy.data.objects.get('Cube')",
                      "if cube and len(bpy.data.objects) <= 3:",
                      "    bpy.data.objects.remove(cube, do_unlink=True)"]
            if anime:
                lines.append("anime_style()")
        if anime:
            lines.append(f"mat = toon_material('JARVIS_Toon', {color})")
        else:
            lines.append(f"mat = pbr_material('JARVIS_Color', {color}, roughness=0.35)")
        lines.append("i = 0")
        for shape in shapes:
            _, op, smooth_it = self.BLENDER_SHAPES[shape]
            lines += [f"for n in range({count}):",
                      f"    loc = ((i - ({total} - 1) / 2) * 2.6, 0, 1)",
                      f"    {op}",
                      "    obj = bpy.context.active_object",
                      f"    obj.name = 'JARVIS_{shape}'",
                      "    apply_material(obj, mat)"]
            if smooth_it:
                lines.append("    smooth(obj)")
            if anime:
                lines.append("    add_outline(obj, 0.03)")
            lines.append("    i += 1")
        if render:
            width = total * 2.6
            dist = max(8.0, width * 1.3)
            lines += ["three_point_lighting((0, 0, 1))" if anime else f"studio((0, 0, 1), {max(4.5, width * 1.2):.1f})",
                      f"add_camera((0, -{dist:.1f}, {dist * 0.45:.1f}), (0, 0, 1), 50)",
                      "set_render(1920, 1080, 64)"]
        return "\n".join(lines) + "\n"

    @staticmethod
    def _extract_code(answer):
        m = re.search(r"```(?:python|py)?\s*\n(.*?)```", answer, re.S)
        return (m.group(1) if m else answer).strip() + "\n"

    def _check_ai_code(self, code):
        try:
            compile(code, "jarvis_scene.py", "exec")
        except SyntaxError as e:
            return f"SyntaxError: {e.msg} (line {e.lineno})"
        bad = self.BLENDER_BLOCKED.search(code)
        if bad:
            return f"Forbidden code: {bad.group(0)}"
        return None

    def blender_ai_script(self, command, anime=False, previous=None, error=None):
        request = command
        if anime:
            request += "\n(Style: anime / cel-shaded.)"
        if previous and error:
            request = (f"Original request: {command}\n\nYour previous script failed in Blender:\n```python\n{previous}```\n"
                       f"Error output:\n{error[-1800:]}\n\nFix the script. Output the full corrected scene body.")
        answer = self.ask_ai(request, system=self.BLENDER_AI_PROMPT)
        if answer.startswith("AI алдаа") or answer.startswith("Энэ "):
            return None, answer
        code = self._extract_code(answer)
        problem = self._check_ai_code(code)
        if problem and problem.startswith("Forbidden"):
            return None, "AI бичсэн скриптэд аюултай код байсан тул ажиллуулсангүй: " + problem
        if problem:
            return code, problem  # синтаксын алдааг дараагийн оролдлогоор засуулна
        return code, None

    def _assemble_script(self, body, mode, png, blend, new_scene=False):
        helpers = self.HELPERS_FILE.read_text(encoding="utf-8")
        tail = ("\n# ==== JARVIS: төгсгөл ====\n"
                "if JARVIS_MODE == 'render':\n"
                "    if bpy.context.scene.camera is None:\n"
                "        add_camera()\n"
                "    save_blend(JARVIS_BLEND)\n"
                "    render_to(JARVIS_OUTPUT)\n")
        return (helpers + "\n\n# ==== JARVIS: тохиргоо ====\n"
                f"JARVIS_MODE = {mode!r}\nJARVIS_OUTPUT = {str(png)!r}\nJARVIS_BLEND = {str(blend)!r}\n"
                f"JARVIS_NEW_SCENE = {bool(new_scene)}\nJARVIS_LIB = {str(RESOURCE_DIR / 'blender')!r}\n"
                "# ==== JARVIS: сцен ====\n" + body + tail)

    def _install_blender_bridge(self, blender):
        """Хэрэглэгч Blender-ийг өөрөө нээсэн ч JARVIS-тэй холбогдохын тулд startup хавтсанд холбоосыг хуулна."""
        base = Path(os.environ.get("APPDATA", str(Path.home()))) / "Blender Foundation" / "Blender"
        versions = set()
        if base.exists():
            versions.update(p.name for p in base.iterdir() if p.is_dir() and re.match(r"^\d+\.\d+$", p.name))
        m = re.search(r"Blender\s*(\d+\.\d+)", str(blender))
        if m:
            versions.add(m.group(1))
        for v in versions:
            try:
                target = base / v / "scripts" / "startup"
                target.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(self.BRIDGE_FILE, target / "jarvis_bridge.py")
            except Exception as e:
                log(f"Bridge install error ({v}): {e}")

    def _bridge_alive(self):
        hb = self.BLENDER_INBOX / "heartbeat.txt"
        return hb.exists() and time.time() - hb.stat().st_mtime < 5

    def _blender_open_or_send(self, blender, body, path, png, blend, from_ai, force_new):
        """Blender нээлттэй бол түүн дээр ажиллана, үгүй бол шинээр нээнэ."""
        self.BLENDER_INBOX.mkdir(parents=True, exist_ok=True)
        self._install_blender_bridge(blender)
        running = jarvis_system.is_running("blender")
        if running and not force_new:
            if not self._bridge_alive():
                jarvis_system.focus_program("blender")
                self.reply("Blender аль хэдийн нээлттэй байна, гэхдээ JARVIS-тэй хараахан холбогдоогүй байна. "
                           "Холбоосыг суулгалаа: Blender-ээ хадгалаад нэг удаа хааж дахин нээвэл дараагийн удаа шууд "
                           "тэр цонхон дээр ажиллана. Одоо шинэ цонхонд нээх бол \"shineer\" гэж нэмж хэлээрэй.")
                return
            # AI-ийн бүтэн сцен бол хэрэглэгчийн ажлыг хадгалж шинэ сцен үүсгэнэ, энгийн дүрс бол одоогийн сцен дээр нэмнэ
            script = self._assemble_script(body, "open", png, blend, new_scene=from_ai)
            job = self.BLENDER_INBOX / f"{path.stem}.py"
            tmp = job.with_suffix(".tmp")
            tmp.write_text(script, encoding="utf-8")
            os.replace(tmp, job)
            jarvis_system.focus_program("blender")
            done = job.with_suffix(".done")
            for _ in range(120):
                if done.exists():
                    break
                time.sleep(0.5)
            if not done.exists():
                self.reply("Скриптийг нээлттэй Blender руу илгээлээ, гэхдээ хариу ирсэнгүй. Blender завгүй байж магадгүй.")
                return
            result = done.read_text(encoding="utf-8", errors="replace")
            done.unlink(missing_ok=True)
            if result.strip() == "ok":
                self.reply("Нээлттэй байсан Blender дээр ажиллалаа." + (" (Таны ажлыг хадгалж шинэ сцен үүсгэсэн.)" if from_ai else ""))
            else:
                self.reply("Blender дээр алдаа гарлаа:\n" + result[-400:])
            return
        subprocess.Popen([blender, "--python", str(self.BRIDGE_FILE), "--python", str(path)])
        self.reply("Blender-ийг нээж, сценийг үүсгэж байна. Скрипт: " + path.name)

    def _blender_test(self, blender, path):
        """Скриптийг Blender-ийн арын горимд туршиж, алдаа гарвал текстийг буцаана."""
        env = dict(os.environ, JARVIS_TEST="1")
        try:
            proc = subprocess.run([blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(path)],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace",
                                  timeout=240, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            return "Timeout: script took longer than 240 seconds."
        if proc.returncode != 0 or "Traceback" in (proc.stderr or ""):
            out = (proc.stdout or "") + "\n" + (proc.stderr or "")
            i = out.find("Traceback")
            return out[i:] if i >= 0 else out[-1800:]
        return None

    def blender_task(self, command):
        self.last_app = "blender"
        c = command.lower()
        anime = self._has(c, self.BLENDER_ANIME_WORDS)
        render = self._has(c, self.BLENDER_RENDER_WORDS)
        mode = "render" if render else "open"
        blender = self._find_program("blender")
        words = len(re.findall(r"\w+", c))
        body = None
        key_set = bool(self._ai_attempts(False))
        if words <= 9 or not key_set:
            body = self.blender_build_script(command, anime, render)
        from_ai = body is None
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        sdir, rdir = DATA_DIR / "blender_scripts", DATA_DIR / "blender_renders"
        sdir.mkdir(exist_ok=True)
        rdir.mkdir(exist_ok=True)
        path = sdir / f"jarvis_{stamp}.py"
        png, blend = rdir / f"jarvis_{stamp}.png", rdir / f"jarvis_{stamp}.blend"

        if from_ai:
            if not key_set:
                self.reply("Энэ хүсэлтийг AI-аар Blender скрипт болгоно. Тохиргоо хэсэгт Gemini эсвэл NVIDIA API түлхүүрээ оруулна уу.")
                return
            self.ui(lambda: self.set_hud("thinking"))
            self.reply("Blender сценийг AI-аар бичүүлж байна. Нарийн сцен 1-2 минут болж магадгүй...")
            body, err = self.blender_ai_script(command, anime)
            if body is None:
                self.ui(lambda: self.set_hud("idle"))
                self.reply(err)
                return
            preview = body if len(body) < 1500 else body[:1500] + "\n..."
            if not self.ask_yes_no("JARVIS - Blender скрипт",
                                   "AI дараах Blender скриптийг бичлээ. Ажиллуулах уу?\n"
                                   "(Алдаа гарвал JARVIS өөрөө засаад дахин туршина.)\n\n" + preview):
                self.ui(lambda: self.set_hud("idle"))
                self.reply("Цуцаллаа.")
                return
            # Арын горимд туршаад, алдаа гарвал AI-аар 2 хүртэл удаа засуулна
            for attempt in range(3):
                problem = self._check_ai_code(body)
                if problem and problem.startswith("Forbidden"):
                    self.ui(lambda: self.set_hud("idle"))
                    self.reply("AI бичсэн скриптэд аюултай код байсан тул ажиллуулсангүй: " + problem)
                    return
                if not problem:
                    path.write_text(self._assemble_script(body, mode, png, blend), encoding="utf-8")
                    problem = self._blender_test(blender, path) if blender else None
                if not problem:
                    break
                log(f"Blender script error (attempt {attempt + 1}): {problem[-500:]}")
                if attempt == 2:
                    self.ui(lambda: self.set_hud("idle"))
                    self.reply(f"Скриптийг 3 удаа засах гэж оролдсон ч алдаа гарсаар байна. Скрипт: {path}\n{problem[-400:]}")
                    return
                self.reply(f"Скриптэд алдаа гарлаа, AI-аар засуулж байна ({attempt + 1}/2)...")
                fixed, err = self.blender_ai_script(command, anime, previous=body, error=problem)
                if fixed is None:
                    self.ui(lambda: self.set_hud("idle"))
                    self.reply(err)
                    return
                body = fixed
        else:
            path.write_text(self._assemble_script(body, mode, png, blend), encoding="utf-8")

        if not blender:
            self.ui(lambda: self.set_hud("idle"))
            self.reply(f"Blender олдсонгүй. Скриптийг хадгаллаа: {path}. Тохиргоо хэсэгт Blender-ийн замыг оруулж болно.")
            return
        if mode == "open":
            self.ui(lambda: self.set_hud("idle"))
            self._blender_open_or_send(blender, body, path, png, blend, from_ai, self._has(c, self.NEW_WINDOW_WORDS))
            return
        self.reply("Рендер хийж байна (Blender арын горимд). Компьютерээс хамааран хэдэн минут болно...")
        try:
            proc = subprocess.run([blender, "-b", "--python-exit-code", "1", "--python", str(path)],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            ok = proc.returncode == 0 and png.exists()
        except subprocess.TimeoutExpired:
            ok = False
            proc = None
        self.ui(lambda: self.set_hud("idle"))
        if not ok:
            detail = ((proc.stderr or proc.stdout or "")[-400:]) if proc else "30 минутаас удсан."
            self.reply(f"Рендер амжилтгүй боллоо. Скрипт: {path}\n{detail}")
            return
        self.reply(f"Рендер дууслаа! Зураг: {png}\nBlender файл: {blend}")
        try:
            os.startfile(str(png))
        except Exception as e:
            log(f"Open render error: {e}")

    def _phone_settings(self, win):
        """Тохиргооны утас холбох хэсэг. Холбох, салгах товч нь шууд хадгална."""
        P, bg, phone = jarvis_phone, "#0b2030", self.phone
        box = tk.LabelFrame(win, text=" 📱 Утаснаас удирдах (Telegram, үнэгүй) ", fg="#6fd3ff", bg=bg, padx=10, pady=8)
        box.pack(fill="x", padx=18, pady=(16, 4))
        tk.Label(box, text=P.STEPS, fg="#c6e8f3", bg=bg, wraplength=590, justify="left").pack(anchor="w", pady=(2, 6))
        row = tk.Frame(box, bg=bg)
        row.pack(fill="x")
        key, info = tk.StringVar(value=CONFIG.get("telegram_token", "")), tk.StringVar()
        ttk.Button(row, text="Салгах", command=lambda: (phone.unpair(), key.set(""), shown.update(text="Салгалаа. Утаснаас команд авахгүй."))).pack(side="right")
        ttk.Button(row, text="Холбох", command=lambda: pair()).pack(side="right", padx=6)
        ttk.Entry(row, textvariable=key, show="*").pack(side="left", fill="x", expand=True)
        tk.Label(box, textvariable=info, fg="#ffd27a", bg=bg, wraplength=590, justify="left", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=6)
        voice = tk.BooleanVar(value=CONFIG.get("telegram_voice", False))
        ttk.Checkbutton(box, text="Дуут командад дуугаар бас хариулах", variable=voice,
                        command=lambda: (CONFIG.__setitem__("telegram_voice", voice.get()), save_config())).pack(anchor="w")
        tk.Label(box, text="Зөвхөн таны холбосон бүртгэлээс команд авна. Команд, зураг, PDF Telegram-ын серверээр, дуут мессеж Google-ийн дуу таних үйлчилгээгээр дамжина.",
                 fg="#9ab7c5", bg=bg, wraplength=590, justify="left").pack(anchor="w", pady=(4, 0))
        shown = {"text": "", "name": ""}

        def pair():
            token = "".join(key.get().split())
            shown["text"] = "Шалгаж байна..."

            def work():
                try:
                    shown["name"], _ = phone.pair(token)
                    shown["text"] = ""
                except P.PhoneError as e:
                    shown["text"] = str(e)
                except Exception as e:
                    log(f"phone pair: {type(e).__name__}")
                    shown["text"] = "Холбож чадсангүй. Дахин оролдоно уу."
            threading.Thread(target=work, daemon=True).start()

        def tick():
            if not box.winfo_exists():
                return
            left = int(phone.code_until - time.time())
            if shown["text"]:
                text = shown["text"]
            elif phone.code and phone.tries <= 0:
                text = "Код олон удаа буруу орлоо. \"Холбох\" дахин дарж шинэ код аваарай."
            elif phone.code and left > 0:
                text = f"Утаснаасаа @{shown['name']} ботод энэ кодыг явуулна уу: {phone.code}   ({left // 60}:{left % 60:02d})"
            elif phone.owner():
                text = f"Холбогдсон ✓ {CONFIG['telegram_owner'].get('name', '')}" + (f"\n{phone.status}" if phone.status not in ("", "ok") else "")
            else:
                text = "Холбогдоогүй байна."
            info.set(text)
            box.after(700, tick)
        tick()

    def _claude_settings(self, win):
        """Тохиргооны Claude хэсэг. Буцаах функц нь CONFIG-д хадгалж, асуудалтай бол бичвэр буцаана."""
        C, bg = jarvis_claude, "#0b2030"
        box = tk.LabelFrame(win, text=" Claude AI (заавал биш, төлбөртэй) ", fg="#ffb37a", bg=bg, padx=10, pady=8)
        box.pack(fill="x", padx=18, pady=(16, 4))
        say = lambda t, fg="#9ab7c5": tk.Label(box, text=t, fg=fg, bg=bg, wraplength=590, justify="left").pack(anchor="w", pady=(4, 2))
        say("Хоосон орхивол JARVIS Gemini-ээрээ хэвээр ажиллана. Түлхүүр оруулбал доор сонгосон ажлыг Claude, бусдыг нь Gemini хийнэ. Claude хариулахгүй бол Gemini үргэлжлүүлнэ.", "#c6e8f3")
        row = tk.Frame(box, bg=bg)
        row.pack(fill="x")
        key = tk.StringVar(value=CONFIG.get("claude_api_key", ""))
        ttk.Button(row, text="Түлхүүр авах", command=lambda: webbrowser.open(C.CONSOLE)).pack(side="right")
        ttk.Button(row, text="Түлхүүр шалгах", command=lambda: test()).pack(side="right", padx=6)
        ttk.Entry(row, textvariable=key, show="*").pack(side="left", fill="x", expand=True)
        row = tk.Frame(box, bg=bg)
        row.pack(fill="x", pady=6)
        model = tk.StringVar(value=C.label(C.model_of(CONFIG.get("claude_model"))))
        ttk.Combobox(row, textvariable=model, values=[C.label(m) for m in C.MODELS], state="readonly", width=48).pack(side="left")
        tk.Label(row, text="Сарын хязгаар $", fg="#c6e8f3", bg=bg).pack(side="left", padx=(12, 4))
        cap = tk.StringVar(value=f"{C.month_limit(CONFIG.get('claude_month_usd', C.MONTH_USD)):g}")
        ttk.Entry(row, textvariable=cap, width=6).pack(side="left")
        row = tk.Frame(box, bg=bg)
        row.pack(fill="x", pady=(0, 6))
        tk.Label(row, text="Console-ын үлдэгдэл $", fg="#c6e8f3", bg=bg).pack(side="left", padx=(0, 4))
        shown = "" if self.claude_meter.left() is None else f"{self.claude_meter.left():.2f}"
        left = tk.StringVar(value=shown)
        ttk.Entry(row, textvariable=left, width=8).pack(side="left")
        tk.Label(row, text="Дуусахаас өмнө сануулна (ойролцоо тооцоо)", fg="#9ab7c5", bg=bg).pack(side="left", padx=8)
        ttk.Button(row, text="Цэнэглэх", command=lambda: webbrowser.open(C.BILLING)).pack(side="right")
        row = tk.Frame(box, bg=bg)
        row.pack(fill="x", pady=(0, 6))
        tk.Label(row, text="Claude юу хийх вэ:", fg="#c6e8f3", bg=bg).pack(side="left")
        scope = tk.StringVar(value=C.SCOPES[C.scope_of(CONFIG.get("claude_scope"))])
        ttk.Combobox(row, textvariable=scope, values=list(C.SCOPES.values()), state="readonly", width=54).pack(side="left", padx=8)
        ok = tk.BooleanVar(value=CONFIG.get("claude_ok") is True)
        ttk.Checkbutton(box, text="Claude руу доорх мэдээллийг илгээхийг зөвшөөрч байна", variable=ok).pack(anchor="w")
        say(C.CONSENT)
        draw = tk.BooleanVar(value=CONFIG.get("claude_draw_ok") is True)
        ttk.Checkbutton(box, text="План, рендерийн зургаа Claude руу илгээхийг зөвшөөрч байна", variable=draw).pack(anchor="w")
        say(C.DRAW_CONSENT)
        page = tk.BooleanVar(value=CONFIG.get("claude_page", True))
        ttk.Checkbutton(box, text="Захиалагчийн хариуг ч Claude бичнэ (\"Зураг + ...\" сонгосон үед)", variable=page).pack(anchor="w")
        mem = tk.BooleanVar(value=CONFIG.get("claude_memory") is True)
        ttk.Checkbutton(box, text="Таны тухай JARVIS-ийн санамжийг (\"sanamjaa haruul\") ч Claude-д өгөх", variable=mem).pack(anchor="w")
        info = tk.StringVar(value=self.claude_meter.text(C.month_limit(cap.get())) if self.claude_meter.month()["calls"] else "")
        tk.Label(box, textvariable=info, fg="#ffb37a", bg=bg, wraplength=590, justify="left").pack(anchor="w")
        clean = lambda: "".join(key.get().split())

        def test():
            k, m = clean(), C.by_label(model.get())
            if not k:
                info.set("Эхлээд түлхүүрээ оруулна уу.")
                return
            info.set("Шалгаж байна...")

            def work():
                try:
                    text = C.key_problem(k) or C.install()
                    if not text:
                        C.check(k, m, _ssl_context())
                        text = "Түлхүүр ажиллаж байна ✓ Хадгалах дарна уу."
                except C.Error as e:
                    text = str(e)
                except Exception as e:
                    log(f"claude check: {type(e).__name__}")
                    text = "Шалгаж чадсангүй. Дахин оролдоно уу."
                self.ui(lambda: info.set(text) if box.winfo_exists() else None)
            threading.Thread(target=work, daemon=True).start()

        def get():
            k, asked = clean(), False
            if k and C.key_problem(k):
                return C.key_problem(k)
            if left.get().strip() and C.dollars(left.get()) is None:
                return "Claude Console-ын үлдэгдлийг доллараар, тоогоор бичнэ үү."
            if k and k != CONFIG.get("claude_api_key") and not (ok.get() and draw.get()):
                yes = messagebox.askyesno("JARVIS - Claude", C.CONSENT + "\n\n" + C.DRAW_CONSENT + "\n\nЗөвшөөрөх үү? Үгүй бол JARVIS зөвхөн Gemini, NVIDIA-аар ажиллана." if not ok.get() else C.DRAW_CONSENT + "\n\nЗөвшөөрөх үү?", parent=box)
                ok.set(ok.get() or yes)
                draw.set(yes)
                asked = True
            CONFIG["claude_api_key"], CONFIG["claude_ok"], CONFIG["claude_page"] = k, ok.get(), page.get()
            CONFIG["claude_memory"] = mem.get()
            CONFIG["claude_scope"] = next(n for n, t in C.SCOPES.items() if t == scope.get())
            if draw.get() or CONFIG.get("claude_draw_ok") or k and ok.get() and asked:          # хэзээ ч асуугаагүй бол None хэвээр: эхний зургийн үед асууна
                CONFIG["claude_draw_ok"] = draw.get()
            CONFIG["claude_model"], CONFIG["claude_month_usd"] = C.by_label(model.get()), C.month_limit(cap.get())
            if left.get().strip() and left.get().strip() != shown:
                self.claude_meter.set_left(C.dollars(left.get()))
            self._claude_told.clear()
            self._claude_badge()
            if k and (ok.get() or draw.get()):
                threading.Thread(target=lambda: (lambda e: e and self._append("🟠 " + e))(C.install()), daemon=True).start()
            return ""
        return get

    def settings(self, phone_first=False):
        top = tk.Toplevel(self.root)
        top.title("JARVIS тохиргоо")
        top.configure(bg="#0b2030")
        h = max(420, min(840, top.winfo_screenheight() - 110))  # 768 px дэлгэц, Windows томруулалтад ч багтана
        scale = max(1.0, float(top.tk.call("tk", "scaling")) / (96 / 72))
        w = min(int(680 * scale), top.winfo_screenwidth() - 40)
        top.geometry(f"{w}x{h}+20+20")
        bottom = tk.Frame(top, bg="#0d2638")
        bottom.pack(side="bottom", fill="x")  # "Хадгалах" товч үргэлж харагдана
        outer, win = scroll_frame(top, "#0b2030")
        outer.pack(fill="both", expand=True)
        if phone_first:
            self._phone_settings(win)
        tk.Label(win, text="Үндсэн AI (Gemini монгол хэлэнд хамгийн сайн)", fg="#c6e8f3",
                 bg="#0b2030").pack(anchor="w", padx=18, pady=(18, 5))
        provider_var = tk.StringVar(value=CONFIG.get("ai_provider", "gemini"))
        ttk.Combobox(win, textvariable=provider_var, values=["gemini", "nvidia"], state="readonly",
                     width=20).pack(anchor="w", padx=18)
        tk.Label(win, text="Gemini API түлхүүр (AIza..., aistudio.google.com/apikey-ээс үнэгүй авна)", fg="#c6e8f3",
                 bg="#0b2030").pack(anchor="w", padx=18, pady=(12, 5))
        gem_var = tk.StringVar(value=CONFIG.get("gemini_api_key", ""))
        ttk.Entry(win, textvariable=gem_var, show="*", width=65).pack(fill="x", padx=18)
        tk.Label(win, text="Gemini загвар", fg="#c6e8f3", bg="#0b2030").pack(anchor="w", padx=18, pady=(12, 5))
        gem_model_var = tk.StringVar(value=CONFIG.get("gemini_model", DEFAULT_CONFIG["gemini_model"]))
        ttk.Combobox(win, textvariable=gem_model_var, values=GEMINI_MODELS, width=40).pack(anchor="w", padx=18)
        tk.Label(win, text="NVIDIA API түлхүүр (nvapi-..., нөөц AI)", fg="#c6e8f3",
                 bg="#0b2030").pack(anchor="w", padx=18, pady=(12, 5))
        key_var = tk.StringVar(value=CONFIG.get("nvidia_api_key", ""))
        entry = ttk.Entry(win, textvariable=key_var, show="*", width=65)
        entry.pack(fill="x", padx=18)
        tk.Label(win, text="NVIDIA загвар", fg="#c6e8f3",
                 bg="#0b2030").pack(anchor="w", padx=18, pady=(12, 5))
        model_var = tk.StringVar(value=CONFIG.get("nvidia_model", DEFAULT_CONFIG["nvidia_model"]))
        ttk.Entry(win, textvariable=model_var, width=65).pack(fill="x", padx=18)
        claude_get = self._claude_settings(win)
        if not phone_first:
            self._phone_settings(win)
        tk.Label(win, text="Facebook пэйжийн түлхүүр (Page token). Пэйжийн чатын мессежийг татаж, таны зөвшөөрсөн хариуг илгээнэ", fg="#c6e8f3",
                 bg="#0b2030").pack(anchor="w", padx=18, pady=(12, 5))
        fb_var = tk.StringVar(value=CONFIG.get("fb_page_token", ""))
        ttk.Entry(win, textvariable=fb_var, show="*", width=65).pack(fill="x", padx=18)
        tk.Label(win, text="Пэйжийн тухай: юу хийдэг, утас, хаяг, ажлын цаг (чатын хариунд ашиглана)", fg="#c6e8f3",
                 bg="#0b2030").pack(anchor="w", padx=18, pady=(12, 5))
        info_box = tk.Text(win, height=4, bg="#06131e", fg="#c6e8f3", insertbackground="white", relief="flat", wrap="word", font=("Segoe UI", 10))
        info_box.insert("1.0", CONFIG.get("page_info", ""))
        info_box.pack(fill="x", padx=18)
        page_ai_var = tk.BooleanVar(value=CONFIG.get("page_ai", True))
        ttk.Checkbutton(win, text="Чатын хариуг AI-аар найруулуулах (мессежийг утас, имэйлгүйгээр, зургийг зөвшөөрсөн бол AI руу илгээнэ)", variable=page_ai_var).pack(anchor="w", padx=18, pady=4)
        speak_var = tk.BooleanVar(value=CONFIG.get("speak_replies", True))
        ttk.Checkbutton(win, text="Хариуг дуугаар унших", variable=speak_var).pack(anchor="w", padx=18, pady=(12, 4))
        voice_names = {"Есүй — монгол эмэгтэй хоолой (онлайн)": "mn-MN-YesuiNeural",
                       "Батаа — монгол эрэгтэй хоолой (онлайн)": "mn-MN-BataaNeural",
                       "Windows хоолой (интернетгүй, монгол муу)": "windows"}
        current = next((k for k, v in voice_names.items() if v == CONFIG.get("tts_voice", "mn-MN-YesuiNeural")),
                       list(voice_names)[0])
        voice_var = tk.StringVar(value=current)
        row_v = tk.Frame(win, bg="#0b2030")
        row_v.pack(anchor="w", padx=18, pady=4)
        tk.Label(row_v, text="Хоолой:", fg="#c6e8f3", bg="#0b2030").pack(side="left")
        ttk.Combobox(row_v, textvariable=voice_var, values=list(voice_names), state="readonly", width=42).pack(side="left", padx=8)
        ttk.Button(row_v, text="▶ Сонсох", command=lambda: (CONFIG.__setitem__("tts_voice", voice_names[voice_var.get()]),
                                                           self._speak("Сайн байна уу! Би JARVIS. Hello, nice to meet you!"))).pack(side="left")
        wake_var = tk.BooleanVar(value=CONFIG.get("wake_word_enabled", True))
        ttk.Checkbutton(win, text="\"Jarvis\" гэж дуудахад сонсох (микрофон байнга сонсоно)",
                        variable=wake_var).pack(anchor="w", padx=18, pady=4)
        row_q = tk.Frame(win, bg="#0b2030")
        row_q.pack(anchor="w", padx=18, pady=4)
        tk.Label(row_q, text="Сонсохгүй цаг (жишээ 09:00-18:00, хоосон = үргэлж сонсоно):", fg="#c6e8f3",
                 bg="#0b2030").pack(side="left")
        quiet_var = tk.StringVar(value=CONFIG.get("wake_quiet_hours", ""))
        ttk.Entry(row_q, textvariable=quiet_var, width=14).pack(side="left", padx=8)
        row_u = tk.Frame(win, bg="#0b2030")
        row_u.pack(anchor="w", padx=18, pady=4)
        tk.Label(row_u, text="Шинэчлэлтийн GitHub репо (owner/name):", fg="#c6e8f3", bg="#0b2030").pack(side="left")
        repo_var = tk.StringVar(value=CONFIG.get("update_repo", ""))
        ttk.Entry(row_u, textvariable=repo_var, width=26).pack(side="left", padx=8)
        auto_var = tk.BooleanVar(value=get_autostart())
        ttk.Checkbutton(win, text="Компьютер асахад JARVIS нуугдмал (tray-д) асна", variable=auto_var).pack(
            anchor="w", padx=18, pady=(4, 0))
        tk.Label(win, text="   " + autostart_status_text(), fg="#9ab7c5", bg="#0b2030", font=("Segoe UI", 9),
                 wraplength=600, justify="left").pack(anchor="w", padx=18, pady=(0, 4))
        min_var = tk.BooleanVar(value=CONFIG.get("start_minimized", False))
        ttk.Checkbutton(win, text="Асахдаа жижигрэж, зөвхөн цагираг гаргах", variable=min_var).pack(anchor="w", padx=18, pady=4)
        fsend_var = tk.BooleanVar(value=CONFIG.get("confirm_file_send", True))
        ttk.Checkbutton(win, text="Файлыг AI руу илгээхийн өмнө надаас асуух", variable=fsend_var).pack(anchor="w", padx=18, pady=4)
        check_var = tk.BooleanVar(value=CONFIG.get("check_ai", True))
        ttk.Checkbutton(win, text="Хянагч AI: зургийн хуудсуудыг Google Gemini руу илгээж шалгуулах", variable=check_var).pack(
            anchor="w", padx=18, pady=4)
        health_var = tk.BooleanVar(value=CONFIG.get("auto_health_check", True))
        ttk.Checkbutton(win, text="Шинэчлэлт бүрийн дараа AutoCAD, Blender хэсгээ өөрөө шалгах", variable=health_var).pack(anchor="w", padx=18, pady=4)
        update_var = tk.BooleanVar(value=CONFIG.get("auto_update_check", True) and CONFIG.get("auto_update_install", True))
        ttk.Checkbutton(win, text="Шинэ хувилбарыг сул үедээ өөрөө татаж суулгах (унтраавал асахдаа асууна)", variable=update_var).pack(anchor="w", padx=18, pady=4)
        tk.Label(win, text="Blender-ийн зам (олдохгүй бол blender.exe-ийн бүтэн зам)", fg="#c6e8f3",
                 bg="#0b2030").pack(anchor="w", padx=18, pady=(10, 5))
        blender_var = tk.StringVar(value=CONFIG.get("blender_path", ""))
        ttk.Entry(win, textvariable=blender_var, width=65).pack(fill="x", padx=18)
        tk.Label(win, text="Тайлбар: API түлхүүрийг зөвхөн өөрийн төхөөрөмжид хадгална.\nДуу танихад интернет холболт шаардлагатай.",
                 fg="#9ab7c5", bg="#0b2030", justify="left").pack(anchor="w", padx=18, pady=8)
        def save():
            problem = claude_get()
            if problem:
                messagebox.showwarning("JARVIS - Claude", problem, parent=top)
                return
            CONFIG["nvidia_api_key"] = key_var.get().strip()
            CONFIG["gemini_api_key"] = gem_var.get().strip()
            CONFIG["gemini_model"] = gem_model_var.get().strip() or DEFAULT_CONFIG["gemini_model"]
            CONFIG["ai_provider"] = provider_var.get() or "gemini"
            self.bad_models.clear()
            CONFIG["nvidia_model"] = model_var.get().strip() or DEFAULT_CONFIG["nvidia_model"]
            CONFIG.pop("openai_api_key", None)
            CONFIG["fb_page_token"] = "".join(fb_var.get().split())
            CONFIG["page_info"] = info_box.get("1.0", "end").strip()[:2000]
            CONFIG["page_ai"] = page_ai_var.get()
            CONFIG["speak_replies"] = speak_var.get()
            CONFIG["tts_voice"] = voice_names[voice_var.get()]
            CONFIG["wake_word_enabled"] = wake_var.get()
            CONFIG["wake_quiet_hours"] = quiet_var.get().strip()
            CONFIG["update_repo"] = repo_var.get().strip().strip("/")
            self._refresh_wake_button()
            CONFIG["start_minimized"] = min_var.get()
            if auto_var.get() != get_autostart():
                try:
                    set_autostart(auto_var.get())
                except Exception as e:
                    self.reply(f"Автоматаар асах тохиргоог хийж чадсангүй: {e}")
            CONFIG["confirm_file_send"] = fsend_var.get()
            if check_var.get() != CONFIG.get("check_ai", True):
                CONFIG["check_ai"] = CONFIG["check_ai_ok"] = check_var.get()
            CONFIG["auto_health_check"] = health_var.get()
            CONFIG["auto_update_install"] = update_var.get()
            if update_var.get():
                CONFIG["auto_update_check"] = True
            CONFIG["blender_path"] = blender_var.get().strip().strip('"')
            save_config()
            top.destroy()
            self.reply("Тохиргоо хадгаллаа.")
            if CONFIG["wake_word_enabled"]:
                self._ensure_voice_loop()
        ttk.Button(bottom, text="Хадгалах", command=save).pack(side="right", padx=14, pady=10)
        ttk.Button(bottom, text="Хаах", command=top.destroy).pack(side="right", pady=10)

    def on_close(self):
        self.quit_app()

def startup_log(message):
    """Нуугдмал асалтын тэмдэглэл: data/startup.log (асаагүй бол шалтгааныг эндээс харна)."""
    try:
        DATA_DIR.mkdir(exist_ok=True)
        with open(DATA_DIR / "startup.log", "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}\n")
    except OSError:
        pass


# ---------- Нэг л JARVIS ажиллана; хоёр дахь асалт байгааг нь харуулна ----------
INSTANCE_PORT = 47653


def _just_updated():
    """Шинэчлэлт дөнгөж суугаад (2 минутын дотор) дахин асаж байна уу."""
    m = DATA_DIR / getattr(jarvis_update, "MARKER", "update_pending.json")
    try:
        return m.exists() and time.time() - m.stat().st_mtime < 120
    except OSError:
        return False


def restart_jarvis(mode):
    """Шинэчлэлтийн дараа JARVIS-ийг дахин асаана. Launcher энэ процесс дуустал хүлээж, шинэ сан суулгаад асаана."""
    starter = BASE_DIR / "jarvis_start.pyw"
    py = Path(sys.executable)
    pyw = py.with_name("pythonw.exe") if py.name.lower() == "python.exe" else py
    if not pyw.exists():
        pyw = py
    try:
        if starter.exists() and not getattr(sys, "frozen", False):
            args = [str(pyw), str(starter), "--wait-pid", str(os.getpid())]
            if mode == "visible":
                args.append("--visible")
            flags = 0x00000008 | 0x00000200 if os.name == "nt" else 0  # DETACHED_PROCESS | NEW_PROCESS_GROUP
            subprocess.Popen(args, cwd=str(BASE_DIR), creationflags=flags, close_fds=True)
            startup_log(f"restart launcher started ({mode})")
            return
        bat = BASE_DIR / "run_jarvis.bat"
        if bat.exists():
            os.startfile(str(bat))
            startup_log("restart via run_jarvis.bat")
    except Exception as e:
        startup_log(f"restart failed: {e!r}")


def claim_single_instance(hidden):
    """Анхны JARVIS бол сонсох socket буцаана. Аль хэдийн ажиллаж байвал түүнийг харуулахыг хүсээд None."""
    import socket
    after_update = _just_updated()
    for i in range(20 if after_update else 1):  # шинэчлэлтийн дараа хуучин JARVIS хаагдтал 20 с хүлээнэ
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if os.name != "nt":
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            srv.bind(("127.0.0.1", INSTANCE_PORT))
            srv.listen(2)
            if i:
                startup_log(f"instance port free after {i}s")
            return srv
        except OSError:
            srv.close()
            if after_update:
                time.sleep(1)
    try:
        # Гараар дахин асаасан бол ажиллаж байгаа JARVIS-ийг үргэлж харуулна (нуугдмал асалт ч гэсэн)
        with socket.create_connection(("127.0.0.1", INSTANCE_PORT), timeout=3) as c:
            c.sendall(b"show")
            c.settimeout(4)
            ack = c.recv(8)
        if ack.startswith(b"ok2") or (ack.startswith(b"ok") and not after_update):
            return None
        if ack.startswith(b"ok"):
            startup_log("old JARVIS still holds the port after update; starting anyway")
        else:
            startup_log("running JARVIS did not answer; starting a new one")
    except OSError as e:
        startup_log(f"instance port busy but no answer ({e}); starting a new one")
    return "unknown"  # хуучин JARVIS гацсан эсвэл порт өөр программынх: ердийнхөөрөө асаана


AUTOSTART_NAME = "JARVIS"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def autostart_command():
    """Windows асахад ажиллах тушаал. VBScript (Windows 11-д байхгүй байж болно) биш, .venv-ийн pythonw-г шууд дуудна."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --hidden'
    pyw = BASE_DIR / ".venv" / "Scripts" / "pythonw.exe"
    if not pyw.exists():
        cand = Path(sys.executable).with_name("pythonw.exe")
        pyw = cand if cand.exists() else None
    if pyw is not None:
        return f'"{pyw}" "{BASE_DIR / "jarvis_start.pyw"}"'
    return f'wscript.exe "{BASE_DIR / "run_hidden.vbs"}"'


def get_autostart():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            return bool(winreg.QueryValueEx(k, AUTOSTART_NAME)[0])
    except Exception:
        return False


APPROVED_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"


def autostart_status():
    """(бүртгэлтэй эсэх, Windows зөвшөөрсөн эсэх, зам зөв эсэх) — Task Manager-т унтраасан бол зөвшөөрөөгүй."""
    try:
        import winreg
    except ImportError:
        return False, False, False
    value = None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            value = winreg.QueryValueEx(k, AUTOSTART_NAME)[0]
    except OSError:
        return False, False, False
    allowed = True
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APPROVED_KEY) as k:
            data = winreg.QueryValueEx(k, AUTOSTART_NAME)[0]
            allowed = not (data and data[0] & 1)  # 03... = Task Manager-т "Disabled"
    except OSError:
        pass
    return True, allowed, value == autostart_command()


def autostart_status_text():
    reg, allowed, right = autostart_status()
    if not reg:
        return "Windows-ийн startup-д бүртгэлгүй."
    if not allowed:
        return "Бүртгэлтэй боловч Task Manager → Startup дээр унтраасан байна (Enable болгох хэрэгтэй)."
    if not right:
        return "Бүртгэлтэй боловч өөр хавтас руу заасан байна. Тохиргоог дахин хадгална уу."
    return "Windows асахад нуугдмал асахаар бүртгэлтэй, зөвшөөрөгдсөн."


def set_autostart(on):
    """Хэрэглэгчийн өөрийн Startup (HKCU\\...\\Run) — админ эрх хэрэггүй."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, AUTOSTART_NAME, 0, winreg.REG_SZ, autostart_command())
            try:  # өмнө нь Task Manager-т унтраасан бол дахин зөвшөөрнө (хэрэглэгч өөрөө асаалаа)
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, APPROVED_KEY, 0, winreg.KEY_SET_VALUE) as a:
                    winreg.SetValueEx(a, AUTOSTART_NAME, 0, winreg.REG_BINARY, bytes([2] + [0] * 11))
            except OSError:
                pass
        else:
            try:
                winreg.DeleteValue(k, AUTOSTART_NAME)
            except FileNotFoundError:
                pass


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        # Шинэчлэлтийн шалгалт: бүх модуль импорт хийгдэж, гол классууд байгаа эсэх
        assert jarvis_fileops.parse("буцаа") and jarvis_screen.parse("ok дээр дар") and jarvis_gold.describe(None) and jarvis_gold.TRIGGERS
        assert jarvis_catalog.question("b2b-f.mn ene sitnaas havtan tatan avch baigaa yu", lambda ws: "havtan" in ws)["site"] == "b2b-f.mn" and jarvis_fronts.ROLES
        rows = jarvis_catalog.parse_list('<a href="/mn/product/a">3 суудалтай буйдан</a><p>+9,999 ₮</p><p>Бонус</p><p>40,000 ₮</p><p>Сарын төлөлт</p><p>1,199,900 ₮</p><p>999,900 ₮</p>', "https://next.mn/mn/s")
        assert rows[0]["price"] == 999900 and [jarvis_catalog.shop_kind(x) for x in ("Булангийн буйдан", "Хоолны ширээ", "Хоолны ширээний сандал", "Оффисын сандал", "Кофе ширээ")] == ["sofa", "dtable", "dchair", "chair", ""]
        assert jarvis_palette.request("gal togoog travertin, tsars mod, huren gantig zohitsoloor hii")["parts"]["top"]["m"] == "emperador" and jarvis_palettewin.Window
        idea = lambda t: (jarvis_gallery.open_request(t, lambda ws: JarvisApp._has(t, ws)), jarvis_gallery.read_request(t, lambda ws: JarvisApp._has(t, ws)))
        assert idea("idea havtas nee")[0] and idea("data dotor idea gsn folder neechii")[0] and idea("idea havtasaa uz") == (False, True) and idea("pinterest har") == (False, False) == idea("facebook nee") and all(idea(t)[0] for t in ("idea hawtas neeh", "idea folder open", "idea nee"))
        pack = lambda t: jarvis_bundle.request(t, lambda ws: JarvisApp._has(t, ws))
        assert pack("захиалагчид өгөх багц гарга")["parts"] == set(jarvis_bundle.NAMES) and "dwg" not in pack("zahialagchid ogoh bagts garga dwg-gui")["parts"] and not pack("pdf garga")
        join = lambda t: jarvis_joinery.request(t, lambda ws: JarvisApp._has(t, ws))
        assert all(join(t) == {"zones": z, "cad": False} for t, z in (("buh oroond baih tavilgan ii hemjeest zurgiig gargah uu 18mm hemjeetei havtangaar goltsuu hiine 1mm irmeg naalt tootsno nugas bas bodno", []),
                                                                      ("бүх өрөөний тавилгын хэмжээст зураг гарга", []), ("untlagiin oroonii shuugeenii esgelt garga", ["bed"])))
        assert not any(join(t) for t in ("gal togoonii hemjeest 3d zurag zur", "gal togoonii tavilgiin hemjeest zurag zur", "12x10 baishin tavilgatai hemjeest zurag zur", "tavilgiin ongiig soli", "zochnii oroonii tavilga render hii", "fasadiin metal havtangiin zurag gargaa"))
        import jarvis_cutlist
        box = jarvis_cutlist.cab("т", 600, 860, 600, [("doors", 1, None)], shelves=[461], kick=100, top="rails")
        assert next(p["cut"] for p in box["parts"] if p["name"] == "Хаалга") == (755, 595) and [jarvis_cutlist.hinges(500, h) for h in (700, 1500, 1900, 2300)] == [2, 3, 4, 5] and all(r[0] == "pass" for r in jarvis_cutlist.verify([box]))
        assert set(jarvis_scheme.SOFA) == {k[0] for k in jarvis_models.SOFAS} and all(v[0] in jarvis_ceiling.TYPES for v in jarvis_scheme.CEILINGS.values())
        from PIL import Image
        assert len(jarvis_gallery.split(Image.new("RGB", (400, 300), "white"))) == 1       # зураг хуваахад нэмэлт сан шаардахгүй
        assert {v[0] for v in jarvis_gallery.SOFAS.values()} <= {k[0] if isinstance(k, tuple) else k for k in jarvis_models.SOFAS} and len(jarvis_tvwall.RECIPES) >= 10
        W, say = jarvis_wardrobe, lambda c: jarvis_wardrobe.request(c, lambda ws: JarvisApp._has(c, ws))
        for L_, H_ in ((900, 2500), (2000, 2700), (3000, 3000), (2400, 2300)):      # таазанд тулсан шүүгээ: хэсгүүд нийлээд яг урт, таазны өндөр
            q = W.kit(L_, H_)
            assert q["top"] + W.FILL == H_ and q["bays"][-1]["b"] == L_ and all(0 <= p[0] < p[1] <= L_ and p[4] < p[5] <= H_ for p in W.panels(q)) and W.flip(W.flip(q)) == q
            assert abs(sum((c - a) * (d - b) for a, b, c, d, _ in W.faces(q)) - L_ * (q["top"] - W.KICK)) < 1 and all(450 <= s["b"] - s["a"] <= 940 for s in q["bays"])
        assert W.kit(2400, 2200) is None and say("shuugeeg taaz hurtel bolgo") == {"do": "tall"} and say("shuugeeg namhan bolgo") == {"do": "low"}
        assert say("shuugeeg neelttei render hii") == {"do": "render", "open": [True]} and say("huvtsasnii shuugeenii hemjeest zurag zur")["do"] == "draw"
        assert not any(say(c) for c in ("gal togoonii shuugeeg taaz hurtel bolgo", "taaziig oor bolgo", "12x10 baishin zur, huvtsasnii shuugeetei", "untlagiin oroog render hii", "shuugee hed ve", "huvtsasnii shuugeenii esgelt, nugasnii hemjeest zurag zur"))
        assert jarvis_rules.FIELDS.keys() == jarvis_rules.ROOMS.keys() and jarvis_rules.clean({"use": {"metal": "brass"}})
        assert JarvisApp and jarvis_veneer.WOODS and jarvis_parquet.split("herring/120x600/oak/wood") and set(jarvis_parquet.CYCLE) <= set(jarvis_parquet.WOODS) and all(jarvis_carpet.split(f"50x50/one/one/loop/{c}") for q in jarvis_carpet.POOL.values() for v in q for c in v.split("+")) and SkillAPI and jarvis_files and jarvis_skills and jarvis_venue.WORDS and jarvis_shopsign.brand('"Bella" nertei butik') == "BELLA" and jarvis_shopsign.posters and jarvis_check.WORDS and jarvis_trend.IDEAS and jarvis_styles.LIBRARY and jarvis_ideas.ROOMS and jarvis_housepic.FEATURES and jarvis_hint.WORDS and jarvis_walls.TYPES and set(jarvis_wallpaper.POOL) <= set(jarvis_interior.FINISH) and all(map(jarvis_wallpaper.split, sum(jarvis_wallpaper.POOL.values(), ()))) and jarvis_models.PICK and jarvis_models.INDEX.exists() and jarvis_screens.ALL and jarvis_lamps.STYLE.keys() >= jarvis_styles.BUILTIN.keys() and jarvis_ceiling.POOL.keys() >= jarvis_interior.FINISH.keys() and jarvis_cost.MONEY and jarvis_furnish.SIZED and jarvis_render3d.PALETTE.keys() >= jarvis_interior.FINISH.keys() and jarvis_code and jarvis_office and jarvis_tts and jarvis_house.is_full({}) and jarvis_house.SHEETS and jarvis_planner.CRITERIA and jarvis_layout.CRITERIA and jarvis_condo.request("3 oroo condo zur")["beds"] == 2 and jarvis_homes.request("penthouse zur")["kind"] == "pent" and jarvis_homes.villa_like({"floors": 2, "roof": "hip", "win": {"type": "arch"}, "feat": ["balcony"]}, (16.4, 12.6)) and not jarvis_homes.villa_like({"floors": 1, "roof": "hip", "win": {"type": "arch"}, "feat": ["balcony"]}) and jarvis_homes.request("12x10 zooritoi baishin zur")["base"] and jarvis_window.TYPES and set(jarvis_sconce.POOL) == set(jarvis_ceiling.POOL) and jarvis_kitchen3d.request("gal togoo 3d", lambda ws: "3d" in ws or "gal togoo" in ws) and all((jarvis_web3d.WEB / n).exists() for n in ("viewer.html", "tower.html", "tower.js", "rooms.js", "land.js", "real.js", "three.min.js", "onest.css")) and jarvis_web3d.request("shilen fasadtai web 3d", lambda ws: any(w in "shilen fasadtai web 3d" for w in ws))["glass"] and jarvis_tower.request("9 davhar 15x45 oron suuts web 3d", lambda ws: "oron suuts" in ws or "3d" in ws or "web" in ws)["floors"] == 9
        assert JarvisApp._clean_request("ene zasvar hiilgeheer text davhtsaj baina") and not JarvisApp._clean_request("2 davhar baishin zur") and jarvis_cad3d.request("plan.dwg-g 9 davhar bolgoj 3d bosgo", lambda ws: "3d" in ws or "bosgo" in ws)["file"] == "plan.dwg" and jarvis_cad3d.jarvis_cadroom.kind_of("Гал тогоо") == "kitchen"
        assert jarvis_health.request("autocad blender shalga")["parts"] == list(jarvis_health.PARTS) and not jarvis_health.request("autocad shalga") and jarvis_health.checks(["draw"])
        assert jarvis_cladding.request("fasadiin metal havtangiin zurag gargaa", JarvisApp._has) and not jarvis_cladding.request("fasadiig metal havtan bolgo", JarvisApp._has)
        assert jarvis_cladding.request("fasadiin tehnikiin zurag garga", JarvisApp._has) == {"do": "draw"} and jarvis_cladding.changes("hanaig beton bolgo", JarvisApp._has) == {"wall": "conc"}
        assert not jarvis_cladding.request("24x12x6 aguulahiin sendvich havtangiin zurag zur", JarvisApp._has)
        assert jarvis_metal.request("24x12x6 aguulahiin sendvich havtangiin zurag zur", JarvisApp._has)["do"] == "draw" and not jarvis_metal.request("12x10 sendvich hanatai baishin zur", JarvisApp._has)
        ask = lambda t, *a: (jarvis_roofing.request(t, JarvisApp._has, *a) or {}).get("do")
        assert all(ask(t) == "draw" for t in ("deevriin tehnikiin zurag garga", "12x10 dorvon naluu deeveriin tomor zur", "дээврийн бүтээц задаргаа зураг гаргаж өг", "9x7 a frame deeveriin tomriin zurag gargaa"))
        assert not any(ask(t) for t in ("12x10 dorvon naluu deevertei baishin zur", "deeveriig ulaan bolgo", "deeveriig dekra bolgo", "fasadiin tehnikiin zurag garga", "24x12x6 aguulahiin sendvich havtangiin zurag zur"))
        assert jarvis_roofing.request("deeveriin helber haruul", JarvisApp._has) == {"do": "show", "what": "shape"} and ask("3-r helberiig songo", False, True) == "pick" and ask("deeveriig falts bolgo", True) == "edit"
        assert jarvis_facade.request("deeveriig dekra bolgo", JarvisApp._has) == {"do": "edit", "set": {"cover": "decra"}}
        assert jarvis_page.request("pagiin chat: 5*8 baishin barina") == {"do": "open", "text": "5*8 baishin barina"} and jarvis_page.request("пэйжийн чат нээ") and not jarvis_page.request("5*8 baishin zur")
        assert jarvis_page.facts("5*8 baishin barina", JarvisApp._has)["w"] == 8 and "Унтлагын өрөө" in jarvis_page.compose("5*8 baishin barina", JarvisApp._has)[0]
        assert jarvis_claude.request("claude-aas asuu: 20 m2 zochnii uruug yaj tomruulah ve")["do"] == "ask" and jarvis_claude.request("claude zardal") == {"do": "cost"} and not jarvis_claude.request("claude gej yu ve")
        assert jarvis_claude.hard("zochnii uruund dizain sanal bolgooch", JarvisApp._has, "draw") and not jarvis_claude.hard("altnii une yagaad ossoniig tailbarlaj zuvluguu og", JarvisApp._has, "draw")
        assert jarvis_claude.hard("zochnii uruund dizain sanal bolgooch", JarvisApp._has) and not jarvis_claude.hard("sain uu yu baina", JarvisApp._has)
        A = jarvis_agent
        assert A.steps("За, байшинг зурна.\n[[do: autocad deer 12x9 baishin zur]]\n[[do: render hii]]") == ("За, байшинг зурна.", ["autocad deer 12x9 baishin zur", "render hii"])
        assert A.web_query("[[web: алтны ханш]]") == "алтны ханш" and A.remembered("За.\n[[remember: Дулаан өнгөнд дуртай.]]") == ["Дулаан өнгөнд дуртай."]
        assert all(A.failed([t]) for t in ("За, зурсангүй.", "Рендер болсонгүй: x", "За, юу ч хийсэнгүй.")) and not A.failed(["Зураг бэлэн боллоо.", "Код шалгалт: 15/15 тэнцсэн."]) and not A.failed([])
        assert A.harmless("sanaanuudaa haruul") and not any(A.harmless(t) for t in ("render hii", "tailan.pdf ustgaad zurgiig haruul", "buh failiig Documents ruu zoogood tailan haruul"))
        assert all((A.request(t) or {}).get("do") == d for t, d in (("sanaj av: bi dulaan ongond durtai", "add"), ("Санаж аваарай, манай компани Дархан хотод", "add"), ("sanamjaa haruul", "list"),
                                                                    ("namaig yu medeh ve", "list"), ("миний тухай юу мэдэх вэ?", "list"), ("2-r sanamjiig mart", "drop"), ("buh sanamjaa mart", "clear"), ("yariagaa mart", "forget")))
        assert not any(A.request(t) for t in ("sanaanuudaa haruul", "gal togoonii sanaa hai", "sain uu yu baina", "render hii", "autocad deer 12x9 baishin zur", "duremuudee haruul", "chi yu medeh ve", "5-r sanaagaar gal togoog hii"))
        job = jarvis_page.picture_job("4*6 zochnii oroo, 3 mdf havtan tavilga", JarvisApp._has)
        assert len(job["styles"]) == 3 and jarvis_page.picture_job("oroogoo goyo bolgoh", JarvisApp._has).get("ask") and jarvis_page.strange("Таван МДФ", "3 mdf") and not jarvis_page.strange("3 МДФ", "3 mdf")
        kind = lambda t: jarvis_page.facts(t, JarvisApp._has)["kind"]
        assert kind("baishin zasvar hiilgeh") == "repair" and kind("шинээр байшин барих") == "new" and kind("угаалгын өрөө засах") == "repair" and kind("zochnii oroonii interior") == "interior" and kind("sain bnuu") == "ask"
        tech = lambda t: (jarvis_buildtech.request(t, JarvisApp._has) or {}).get("do")
        assert tech("12x10 2 davhar sip hiitsiin zurag zur") == "draw" and tech("hanaa icf bolgo") == "edit" and tech("hibrid baishin haruul") == "show" and not tech("gal togoonii metal havtan zur") and not tech("24x12 metal karkastai aguulah zur")
        assert jarvis_buildtech.wants_house("12x10 sip baishin zur", JarvisApp._has) == "sip" and jarvis_buildtech.wants_house("12x10 2 davhar hibrid baishin zur", JarvisApp._has) == "concframe" and not jarvis_buildtech.wants_house("12x10 baishin zur", JarvisApp._has)
        frame = lambda t, *a: (jarvis_frame.request(t, JarvisApp._has, *a) or {}).get("do")
        assert all(frame(t) == "draw" for t in ("14x10 3 davhar metal karkas baishin zur", "tomor karkaz baishin 20x12 zur", "18x14 г хэлбэртэй метал каркас байшин зур", "metal karkasiin zurag gargaa")) and frame("metal karkasiin zagvar haruul") == "show"
        assert frame("14x10 metal karkas baishin render hii") == "render" and frame("render hii", True) == "render" and frame("tsuhuiltiig 2 m bolgo", True) == "edit" and not frame("render hii") and not frame("2 davhar bolgo")
        assert not any(frame(t, live) for live in (False, True) for t in ("24x12 metal karkastai aguulah zur", "12x10 2 davhar hibrid metal sip hiitsiin zurag zur", "12x10 modon karkas baishin zur", "zochnii oroonii render hii", "fasadiin metal havtangiin zurag gargaa", "12x10 dorvon naluu deeveriin tomor zur"))
        assert jarvis_frame.changes("bulangiin radius 2.5 m, tsuhuilt 1800 mm, 5 dugui nuh, davhriin undur 3.6 bolgo", JarvisApp._has) == {"r": 2500.0, "over": 1800.0, "holes": 5, "H": 3600.0}
        assert all(frame(t, True) == "edit" for t in ("dugui bish dorjoljin", "dorvoljin bolgo", "16x12 bolgo", "дугуй биш дөрвөлжин", "zuuvan")) and not any(frame(t, True) for t in ("tsonhiig dorvoljin bolgo", "8x6 oroo bolgo", "dugui bish yu"))
        kar = jarvis_frame.parse("14x10 3 davhar metal karkas baishin zur", JarvisApp._has)
        for t, L, k in (("dugui helbertei bolgo", 14000, "oval"), ("dugui bish dorjoljin", 14000, "box"), ("12x12 dugui helbertei bolgo", 12000, "round")):
            kar = jarvis_frame.change(kar, jarvis_frame.changes(t, JarvisApp._has))
            assert (kar["L"], kar["kind"], kar["n"]) == (L, k, 3), (t, kar)
        lgs = lambda t, *a: (jarvis_lgs.request(t, JarvisApp._has, *a) or {}).get("do")
        assert all(lgs(t) == "draw" for t in ("14x11 hungun gan karkas baishin zur", "12x8 dorvoljin lgs baishin zur", "хөнгөн ган каркастай 10х8 байшин зур", "lgs baishin zur")) and lgs("lgs zagvar haruul") == "show" and lgs("lgs baishin 12x9 render hii") == "render"
        assert not any(lgs(t, live) for live in (False, True) for t in ("14x10 3 davhar metal karkas baishin zur", "12x10 baishin zur", "12x10 modon karkas baishin zur", "24x12x6 aguulahiin sendvich havtangiin zurag zur", "zochnii oroonii render hii", "deeveriig dekra bolgo"))
        assert all(lgs(t, True) == "edit" for t in ("dulaalgiig huvun bolgo", "2 davhar bolgo", "dorvoljin bolgo", "naluu 35 gradus bolgo", "alham 400 bolgo", "16x12 bolgo")) and not lgs("dulaalgiig huvun bolgo") and not lgs("2 davhar bolgo")
        lg = jarvis_lgs.parse("14x11 hungun gan karkas baishin zur", JarvisApp._has)
        for t, L, k in (("dorvoljin bolgo", 14000, "box"), ("16x9 dorvon naluu bolgo", 16000, "hip")):
            lg = jarvis_lgs.change(lg, jarvis_lgs.changes(t, JarvisApp._has))
            assert (lg["L"], lg["kind"]) == (L, k), (t, lg)
        wall = lambda t: [m for m, _ in jarvis_lgs.W_.rows(jarvis_lgs.change(lg, jarvis_lgs.changes(t, JarvisApp._has))["wall"], 100, 600)]
        assert wall("2 davhar bolgo")[:6] == ["stone", "render", "eps", "wrb", "osb", "stud"] and "wool" in wall("dulaalgiig huvun bolgo") and "eps" not in wall("modon ongolgoo bolgo")
        assert set(jarvis_technews.GUIDES) >= set(jarvis_buildtech.TECH) | set(jarvis_hybrid.TECH) and jarvis_technews.request("shine tehnologi haruul", JarvisApp._has) == {"do": "news"}
        assert jarvis_buildheat.request("-40 gradust heden kvt halaalt heregtei", JarvisApp._has) and jarvis_buildheat.cold("sip baishin -40 gradust", JarvisApp._has) and not jarvis_buildheat.cold("12x40 baishin", JarvisApp._has)
        room = lambda t, saved=False: (jarvis_myroom.request(t, saved) or {}).get("do")
        assert all(room(t) == "new" for t in ("minii zochnii uruu 5.2x3.8, haalga urd, tsonh ard 1.8x1.5", "манай гал тогоо 3.5х3 м тохижуулаад өг", "zochnii uruu 5x4 render hii"))
        assert not any(room(t, s) for s in (False, True) for t in ("autocad deer 6x4 uruu zur", "12x10 baishin interior, 3 untlagiin oroo", "22x8 offis interior", "zochnii oroonii render hii", "minii untlagiin uruunii budgiig nogoon bolgo"))
        assert room("2-r huvilbariig songo", True) == "pick" and not room("2-r huvilbariig songo") and room("oor 3 huvilbar", True) == "more" and room("minii uruunii tsonhiig baruun hanand 2.1 bolgo", True) == "edit"
        room = jarvis_myroom.parse("minii zochnii uruu 5.2x3.8, undur 2.6, haalga urd, tsonh ard 1.8x1.5")
        assert (room["w"], room["d"], room["h"]) == (5.2, 3.8, 2.6) and [(o["side"], o["w"]) for o in room["openings"]] == [("front", 0.9), ("back", 1.8)]
        assert all(jarvis_update.request(t) == "off" for t in ("avtomat shinechleltiig boli", "өөрөө шинэчлэгдэхээ боль", "ooroo update hiihee zogsoo"))
        assert jarvis_update.request("avtomat shinechleltiig asaa") == "on" and not any(jarvis_update.request(t) for t in ("shinechle", "ooroo shinechlegdeh uu", "shinechleltiin daraa shalgahaa boli", "avtomat haalga zur"))
        merged = ["Merge pull request #3 from a/b\n\nТааз (v26.7)\n\nx", "v26.7: давхар", "Merge pull request #2 from a/c\n\nv26.6: чат", "Merge pull request #1 from a/d\n\nХуучин (v26.5)"]
        assert jarvis_update.titles_between(merged, "26.5", "26.7") == ["Тааз", "чат"] and jarvis_update.titles_between(merged, "26.6", "26.7") == ["Тааз"]
        assert jarvis_phone.request("telegram holboh") and jarvis_phone.request("утаснаас команд өгөх") and not any(jarvis_phone.request(t) for t in ("utasnii dugaar hai", "tsahilgaanii utas holboh zurag"))
        assert jarvis_phone.YES.fullmatch("за") and jarvis_phone.NO.fullmatch("Үгүй.") and not jarvis_phone.YES.fullmatch("zagvar haruul") and not jarvis_phone.key_problem("123456789:" + "a" * 35)
        F, size = jarvis_furnedit, {"w": 8, "d": 6, "floors": 1}      # хана авч нэгтгэсэн 8x6 байшин: нэг ширээ, гал тогоо хэвээр; тавилгын засвар
        ops = [{"type": "door", "side": "front", "pos": 3.5, "width": 1.2}] + [{"type": "window", "side": s_, "pos": p_, "width": 1.5} for s_ in ("front", "back") for p_ in (1, 5.5)]
        mk = lambda *rooms: jarvis_plan.normalize(dict(size, levels=[{"rooms": [dict(zip(("name", "x", "y", "w", "d"), r)) for r in rooms], "openings": ops}]))
        two, one = mk(("Зочны өрөө", 0, 0, 4.8, 6), ("Гал тогоо", 4.8, 0, 3.2, 6)), mk(("Зочны өрөө", 0, 0, 8, 6))
        tables = lambda p: sum(q["item"] == "table" for q in F.laid(p))
        joined = jarvis_plan.keep_kitchen(one, two, "goliin haniig ustga")[1]
        assert tables(one) == tables(joined) == 1 and joined["levels"][0]["rooms"][0]["name"] == jarvis_planner.OPEN and not jarvis_plan.keep_kitchen(one, two, "gal togoog has")[0]
        room = lambda t: (jarvis_oneroom.request(t) or {}).get("name")
        assert [room(t) for t in ("8*6 hemjeetei oroond gal togoo zochnii oroo 2 negdsen baidlaar zur", "8х6 хэмжээтэй өрөөнд гал тогоо зочны өрөө 2 нэгдсэн байдлаар зур", "5x4 untlagiin oroo zur", "8*6 hemjeetei oroo zur")] == [
            jarvis_planner.OPEN] * 2 + ["Унтлагын өрөө", "Өрөө"]
        assert not any(room(t) for t in ("8x6 baishin zur gal togoo zochnii oroo negdsen", "10x8 2 untlagiin oroo, gal togoo zochnii oroo negtgesen", "12x10 3 oroo zur", "untlagiin uruutei bair zur", "18x8 office interior zur"))
        q = jarvis_oneroom.build(jarvis_oneroom.request("8*6 oroond gal togoo zochnii oroo negdsen zur"))
        assert jarvis_oneroom.inner(q) == (8, 6) and {o["side"] for o in q["levels"][0]["openings"] if o["type"] == "window"} == {"back"} and tables(dict(q, isle=True, roomy=True)) == 1
        R1, sides = jarvis_oneroom, lambda p, typ: {o["side"] for o in p["levels"][0]["openings"] if o["type"] == typ}
        assert q["adj"] == ["front", "left", "right"] and sides(q, "door") == {"front"} and jarvis_acadpro.side_t(q, "front") < jarvis_acadpro.side_t(q, "back")      # хаалга зэргэлдээ өрөө рүү, нимгэн хана
        assert [room(t) for t in ("oroo zur", "8x6 oroo zur, ugaalga, aguulah hereggui", "6x5 зочны өрөө зур, угаалгын өрөө хэрэггүй", "6x5 zochnii oroo zur, baruun tald n koridor")] == ["Өрөө"] * 2 + ["Зочны өрөө"] * 2
        for t, wins, door, adj in (("zuun hana gadna hana", {"back"}, {"front"}, ["front", "right"]), ("zuun tald tsonh nem", {"back", "left"}, {"front"}, ["front", "right"]),
                                   ("haalgiig baruun hanand zoo", {"back"}, {"right"}, ["front", "left", "right"]), ("hoid tald oor oroo baigaa", {"left"}, {"front"}, ["front", "back", "right"])):
            e = R1.edit(t, q)[0]
            assert (sides(e, "window"), sides(e, "door"), e["adj"], R1.inner(e)) == (wins, door, adj, (8, 6)), t
        assert R1.edit("urd tald tsonh nem", q)[0] is None and R1.edit("goliin haniig ustga", q) is None and R1.inner(R1.edit("7x5 bolgo", q)[0]) == (7, 5)
        W_ = jarvis_check.wishes("autocad deer 5x4 untlagiin oroo zur", lambda t, ws: False)
        assert W_["size"] == (5, 4) and "bedrooms" not in W_ and jarvis_check.asked_rows(R1.build(R1.request("5x4 untlagiin oroo zur")), {}, W_)[0][0] == "pass"      # хянагч 4 унтлагын өрөө шаардахгүй
        big = [dict(q["levels"][0], rooms=[dict(q["levels"][0]["rooms"][0], w=5.7)] + [{"name": n, "x": 5.7, "y": y, "w": 2.5, "d": 3} for n, y in (("Угаалгын өрөө", 0), ("Агуулах", 3))])]
        assert len(R1.only(dict(q, levels=big), q, "oroog goyo bolgo")["levels"][0]["rooms"]) == 1       # AI хэлээгүй өрөө нэмбэл хасна
        assert jarvis_planner.score(one)["parts"]["wet"] == jarvis_planner.score(one)["parts"]["link"] == 0
        assert F.run(one, F.request("2 shiree ygd baigaa bilee"))[0] is None and tables(jarvis_plan.normalize(F.run(one, F.request("neg shireeg has"))[0])) == 0
        assert F.run(one, F.request("buidang zuun hana ruu zoo"))[0] and not any(F.request(t) for t in ("goliin haniig ustga", "zuun haniig tsonhgui bolgo", "oroog tomruul", "haniig ustgaad shireeg has", "butsaa"))
        print("SELFTEST OK", APP_VERSION)
        sys.exit(0)
    if "--health" in sys.argv:      # тусдаа процесс: AutoCAD, Blender хэсгийн шалгалт
        jarvis_health.child(sys.modules["__main__"], sys.argv[sys.argv.index("--health") + 1:])
        sys.exit(0)
    HIDDEN = "--hidden" in sys.argv
    if HIDDEN:
        startup_log(f"hidden start v{APP_VERSION} ({sys.executable})")

        def _hook(t, v, tb):
            import traceback
            startup_log("CRASH: " + "".join(traceback.format_exception(t, v, tb))[-1500:])
        sys.excepthook = _hook
    instance = claim_single_instance(HIDDEN)
    if instance is None:
        if HIDDEN:
            startup_log("another JARVIS is already running; exit")
        sys.exit(0)  # JARVIS аль хэдийн ажиллаж байна: түүнийг л харууллаа
    root = tk.Tk()
    jarvis_keys.install(root)  # монгол гарын ө, ү "?" болохоос сэргийлнэ
    if HIDDEN:
        root.withdraw()  # цонх огт харагдахгүй, шууд tray-д
    app = JarvisApp(root, hidden=HIDDEN)
    if instance != "unknown":
        app.instance_srv = instance
        app.listen_instances(instance)
    else:
        def _reclaim():  # хуучин JARVIS хаагдмагц портыг авч, дараагийн давхар асалтыг энэ цонх руу чиглүүлнэ
            import socket
            while not app._closing:
                time.sleep(5)
                srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                if os.name != "nt":
                    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                try:
                    srv.bind(("127.0.0.1", INSTANCE_PORT))
                    srv.listen(2)
                except OSError:
                    srv.close()
                    continue
                app.instance_srv = srv
                app.listen_instances(srv)
                startup_log("instance port reclaimed")
                return
        threading.Thread(target=_reclaim, daemon=True).start()
    try:  # хуучин (VBScript) бүртгэлийг шинэ, найдвартай тушаалаар өөрөө солино
        reg, _allowed, right = autostart_status()
        if reg and not right:
            set_autostart(True)
            startup_log("autostart entry updated to " + autostart_command())
    except Exception as e:
        startup_log(f"autostart self-repair failed: {e}")
    if HIDDEN:
        root.after(300, app.minimize_to_tray)
        root.after(5000, lambda: startup_log("running in tray" + ("" if app.tray else " (tray icon unavailable)")))
    root.after(3000, lambda: jarvis_update.confirm_started(BASE_DIR))  # шинэчлэлт амжилттай асав
    if _just_updated():
        startup_log(f"started v{APP_VERSION} after update ({'hidden' if HIDDEN else 'visible'})")
    root.mainloop()
    try:
        getattr(app, "instance_srv", None) and app.instance_srv.close()
    except Exception:
        pass
    mode = getattr(app, "restart_after_exit", None)
    if mode:
        restart_jarvis(mode)
    startup_log(f"v{APP_VERSION} exited" + (f" (restart {mode})" if mode else ""))
    os._exit(0)  # үлдсэн thread (дуу, микрофон) процессыг барьж үлдэхгүй