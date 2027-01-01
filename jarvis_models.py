"""JARVIS: рендерт тавих бэлэн 3D загварын сан.

Нээлттэй сангуудаас (арилжаанд ашиглаж болох лицензтэй) цаг, ханын зураг, сандал, буйдан, компьютерын хэрэгсэл зэргийг хайж, нэг удаа
татаад data/3d_library-д хадгална. Дараагийн рендерт интернэтгүй ч эндээс авна. Эх сурвалж:
  ph:  Poly Haven, CC0 (https://polyhaven.com)
  hdr: Poly Haven-ий цонхны цаадах хот, тэнгэр, CC0
  abo: Amazon Berkeley Objects, CC BY 4.0 (Amazon.com)
  gso: Google Scanned Objects, CC BY 4.0 (Google Research, Gazebo Fuel)
  my:  хэрэглэгчийн өөрийн файл: data/3d_library/minii/<төрөл>/*.glb, *.gltf, *.obj, *.blend
Интернэтгүй, санд нь байхгүй бол рендер JARVIS-ийн өөрийн зурсан загвараар үргэлжилнэ.
"""
import gzip
import hashlib
import io
import json
import re
import threading
import time
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

UA = {"User-Agent": "JARVIS-render/1.0", "Referer": "JARVIS-render"}
ABO = "https://amazon-berkeley-objects.s3.amazonaws.com/"
FUEL = "https://fuel.gazebosim.org/1.0/GoogleResearch/models/"
INDEX = Path(__file__).resolve().parent / "blender" / "models_abo.json.gz"      # [код, төрөл, нэр, өнгө, [x, y, z] м, жижиг зураг]
CREDIT = {
    "ph": "Poly Haven (polyhaven.com), CC0",
    "hdr": "Poly Haven (polyhaven.com), CC0",
    "tex": "Poly Haven (polyhaven.com), CC0",
    "abo": "Amazon Berkeley Objects, (c) Amazon.com, CC BY 4.0 (creativecommons.org/licenses/by/4.0)",
    "gso": "Google Scanned Objects, (c) Google Research, CC BY 4.0 (creativecommons.org/licenses/by/4.0)",
    "my": "Хэрэглэгчийн өөрийн файл",
}
MODELS = (".glb", ".gltf", ".obj", ".blend")
LIMIT = 150 * 1024 * 1024                    # нэг файлын дээд хэмжээ

# Төрөл: (монгол нэр, командад таних үгс, Amazon сангийн төрөл ба нэрний шүүлт)
SLOTS = {
    "clock": ("ханын цаг", ["цаг", "tsag", "clock"], r"CLOCK|HOME", r"\bclock\b"),
    "art": ("ханын зураг", ["зураг", "zurag", "картин", "kartin", "painting"], r"WALL_ART", r""),
    "boss": ("захирлын сандал", ["захирлын сандал", "zahirliin sandal", "zahiral sandal"], r"CHAIR", r"office|executive|swivel"),
    "stool": ("барын сандал", ["барын сандал", "bariin sandal", "өндөр сандал", "undur sandal", "ondor sandal", "stool"], r"STOOL_SEATING", r"\bbar|counter|stool"),
    "side": ("кофе шоп, зочны сандал", ["зочны сандал", "zochnii sandal", "кофе шопын сандал", "kofe shopiin sandal", "coffee shop sandal", "хоолны сандал", "hoolnii sandal"], r"CHAIR", r"dining|side chair|kitchen"),
    "chair": ("оффисын сандал", ["сандал", "sandal", "chair"], r"CHAIR", r"office|desk|swivel|mesh"),
    "sofa": ("буйдан", ["буйдан", "buidan", "диван", "divan", "sofa"], r"SOFA", r""),
    "lounge": ("фотель", ["фотел", "fotel", "fotol", "зөөлөн сандал", "zuulun sandal", "zoolon sandal", "armchair"], r"CHAIR", r"accent|lounge|living room chair|armchair"),
    "vase": ("ваар", ["ваар", "vaar", "vase"], r"VASE", r""),
    "plant": ("ургамал", ["ургамал", "urgamal", "цэцэг", "tsetseg", "plant"], None, r"potted_plant"),
    "books": ("ном", ["ном", "nom!", "book"], None, r"\bbook"),
    "rug": ("хивс", ["хивс", "hivs", "rug"], r"RUG", r""),
    "table": ("намхан ширээ", ["кофены ширээ", "журналын ширээ", "jurnaliin shiree", "намхан ширээ", "namhan shiree", "coffee table"], r"TABLE", r"coffee"),
    "flamp": ("шалны гэрэл", ["шалны гэрэл", "shalnii gerel", "торшер", "torsher", "floor lamp"], r"LAMP", r"floor"),
    "tlamp": ("ширээний чийдэн", ["ширээний чийдэн", "shireenii chiiden", "ширээний гэрэл", "shireenii gerel", "desk lamp"], r"LAMP", r"table|desk|task"),
    "pot": ("цэцгийн сав", ["цэцгийн сав", "tsetsgiin sav", "planter"], r"PLANTER", r""),
    "keyboard": ("гар", ["keyboard", "компьютерын гар", "computeriin gar"], None, r""),
    "mouse": ("хулгана", ["хулгана", "hulgana", "mouse"], None, r""),
    "mug": ("аяга", ["аяга", "ayga", "ayaga", "mug", "cup"], None, r"mug|cup|tea_set"),
    "bottles": ("шил", ["лонх", "lonh", "bottle"], None, r"wine_bottles"),
    "cakes": ("амттан", ["амттан", "amttan", "бялуу", "byaluu", "cake"], None, r"cake|croissant"),
}
# Хэв маягт тохируулж сонгосон загварууд. "*": бусад хэв маяг
PICK = {
    "clock": {"*": ["ph:wall_clock"], "japandi": ["abo:B07B8P1SB7"], "japanese": ["abo:B07B8P1SB7"], "hanok": ["abo:B07B8NZQF3"], "organic_modern": ["abo:B07B8NZQF3"],
              "luxury_modern": ["abo:B07B8PXJJW"], "modern_classic": ["abo:B07B8PXMRT"], "mongolian": ["abo:B07B8PXMRT"], "warm_minimal": ["abo:B07B8TGC99"], "trend_2026": ["abo:B07B8TGC99"]},
    "chair": {"*": ["abo:B0758HV5FG"], "scandinavian": ["abo:B07MDJYKXR"], "warm_minimal": ["abo:B07QF9Y248"], "japandi": ["abo:B07MDJYKXR"], "organic_modern": ["abo:B07BZQQP5G"],
              "luxury_modern": ["abo:B082BL4G1J"], "modern_classic": ["abo:B07QC84LP1"], "soft_loft": ["abo:B07QC84LP1"], "trend_2026": ["abo:B07HSL2HJZ"], "tech_gaming": ["abo:B07HJFY5KD"]},
    "boss": {"*": ["abo:B081H3Y5NW"], "mongolian": ["abo:B081H43WV2"], "modern_classic": ["abo:B081H43WV2"], "luxury_modern": ["abo:B00XBC3BF0"], "soft_loft": ["abo:B081H43WV2"]},
    "side": {"*": ["abo:B08554L38J"], "japandi": ["abo:B084T7WS8J"], "japanese": ["abo:B084T7WS8J"], "hanok": ["abo:B0857JQ3BZ"], "organic_modern": ["abo:B084RZVHD2"],
             "luxury_modern": ["abo:B07QGWNP4C"], "modern_classic": ["abo:B07MCBK6XT"], "soft_loft": ["abo:B075Z8THZJ"], "mongolian": ["abo:B07B7BDFPT"], "trend_2026": ["abo:B07QGWNJFG"],
             "tech_gaming": ["abo:B07THCD74D"]},
    "stool": {"*": ["abo:B08555TMQ8"], "luxury_modern": ["abo:B07QGWNJB3"], "modern_classic": ["abo:B07QGWNJB3"], "mongolian": ["abo:B07QFRS7Y4"], "soft_loft": ["abo:B075YMWRX5"]},
    "sofa": {"*": ["abo:B07HZ65PW3"], "warm_minimal": ["abo:B07B4MFJZT"], "japandi": ["abo:B072PZC1L3"], "japanese": ["abo:B072PZC1L3"], "hanok": ["abo:B072PZC1L3"], "luxury_modern": ["abo:B075X5VCNQ"],
             "modern_classic": ["abo:B07P8SRZS1"], "soft_loft": ["abo:B07PBZVNVK"], "mongolian": ["abo:B07P8STD8P"], "trend_2026": ["abo:B07P8SV5PV"], "tech_gaming": ["abo:B07BWJCPTC"]},
    # босоо 600x900: гурвалсан зургийн 3 хэсэг, ганц зураг эндээс ээлжилнэ
    "art_tall": {"*": ["abo:B073P13P8Z", "abo:B075HXBCL5", "abo:B073P1CJKL"], "soft_loft": ["abo:B075HWJ4K7", "abo:B073P1CJGC", "abo:B07HSJZZNY"], "tech_gaming": ["abo:B075HX5QDJ", "abo:B073P1CJGC", "abo:B075HWJ48Z"],
                 "luxury_modern": ["abo:B075HWJ4K7", "abo:B075HX5QDJ", "abo:B075HWJ48Z"], "modern_classic": ["abo:B073P13P8Z", "abo:B075HX5QDJ", "abo:B073P1CJKL"],
                 "mongolian": ["abo:B073P1BJQF", "abo:B075HWJ48Z", "abo:B073P13P8Z"], "trend_2026": ["abo:B073P1BJQF", "abo:B075HXBCL5", "abo:B075HWJ48Z"]},
    "art_wide": {"*": ["abo:B073P1RD5Z", "abo:B073P117XZ"], "soft_loft": ["abo:B073P19TDR", "abo:B073P1N45L"], "tech_gaming": ["abo:B073P1H7KQ", "abo:B073P19TDR"], "luxury_modern": ["abo:B073P1RDCZ", "abo:B073P1N45L"],
                 "mongolian": ["abo:B073P117XZ", "abo:B073P1RD5Z"], "modern_classic": ["abo:B073P1H7KQ", "abo:B073P117XZ"]},
    "vase": {"*": ["abo:B075HWDT12", "abo:B07JLBDT51", "abo:B07QD6ZV9Q"], "luxury_modern": ["abo:B07B8TGC9Z", "abo:B07QD6ZV9Q", "abo:B075HXLWT5"], "mongolian": ["abo:B07B8PXTSY", "abo:B07B8NZQ68", "abo:B07JM6GHC8"]},
    "plant": {"*": ["ph:potted_plant_04"]},
    "tree": {"*": ["ph:pachira_aquatica_01"]},
    "pot": {"*": ["abo:B07QB748ZB"], "luxury_modern": ["abo:B07QF8RJZN"], "soft_loft": ["abo:B07QF8RJZN"], "tech_gaming": ["abo:B07QF8RJZN"], "warm_minimal": ["abo:B07QC6X16K"], "mongolian": ["abo:B07QC6X16K"],
            "organic_modern": ["abo:B0831PV6X6"], "japandi": ["abo:B075HWR58K"], "japanese": ["abo:B075HWR58K"], "hanok": ["abo:B075HWR58K"]},
    "rug": {"*": ["abo:B07TS84DKQ"], "scandinavian": ["abo:B0735SFWRS"], "luxury_modern": ["abo:B072PXBV55"], "modern_classic": ["abo:B075ZDXBR4"], "mongolian": ["abo:B07HSHG86Y"], "soft_loft": ["abo:B07QB8KHWL"],
            "trend_2026": ["abo:B07B4ZQVSZ"], "tech_gaming": ["abo:B075Z9KY9D"], "japandi": ["abo:B071J4VX71"], "japanese": ["abo:B071J4VX71"]},
    "table": {"*": ["abo:B07VDD47LW"], "scandinavian": ["abo:B07QC85YG7"], "japandi": ["abo:B07QC85YG7"], "japanese": ["abo:B07QC85YG7"], "hanok": ["abo:B07QC85YG7"], "organic_modern": ["abo:B07QC85YG7"],
              "warm_minimal": ["abo:B075Z85K2F"], "luxury_modern": ["abo:B07QVRRMLK"], "modern_classic": ["abo:B07QPZJ947"]},
    "flamp": {"*": ["abo:B0742F7GT8"], "luxury_modern": ["abo:B07374SBFN"], "modern_classic": ["abo:B07HKF28GD"], "soft_loft": ["abo:B07374K536"], "tech_gaming": ["abo:B07HKGKSMM"]},
    "tlamp": {"*": ["abo:B07HK68BTZ"], "luxury_modern": ["abo:B07MF1RNW1"], "modern_classic": ["abo:B07MF1RNW1"], "soft_loft": ["abo:B075WZVRWX"]},
    "wood": {"*": ["tex:oak_veneer_01"]},
    "city": {"*": ["hdr:docklands_02"]},
    "city_evening": {"*": ["hdr:neuer_zollhof"]},
    "books": {"*": ["ph:decorative_book_set_01"]},
    "keyboard": {"*": ["gso:Kanex_MultiSync_Wireless_Keyboard"], "tech_gaming": ["gso:Razer_Blackwidow_Tournament_Edition_Keyboard"], "soft_loft": ["gso:Razer_Blackwidow_Tournament_Edition_Keyboard"]},
    "mouse": {"*": ["gso:Razer_Abyssus_Ambidextrous_Gaming_Mouse"]},
    "mug": {"*": ["gso:Threshold_Porcelain_Coffee_Mug_All_Over_Bead_White", "gso:Room_Essentials_Mug_White_Yellow"]},
    "bottles": {"*": ["ph:wine_bottles_01"]},
    "cakes": {"*": ["ph:croissant", "ph:carrot_cake", "ph:strawberry_chocolate_cake"]},
}
PICK["lounge"] = {k: ["abo:" + v] for k, v in {"*": "B0853NYVZ3", "scandinavian": "B082QDLG2M", "warm_minimal": "B0853VY3JP", "japandi": "B071J7Q9X4", "mid_century": "B07124WN69", "modern_classic": "B07124WCZY",
                  "organic_modern": "B0853VY3JP", "luxury_modern": "B075X4JB1L", "trend_2026": "B0854SBWPQ", "soft_loft": "B0853N8T7M", "mongolian": "B082VL6WKP"}.items()}
# 2 м-ээс урт буйдан: (код, өргөн м, гүн, өнгө, зохих хэв маяг зохих дарааллаар). Хэв маягийн нэг дор жагссан 1.4-1.9 м загварууд урт буйданд таардаггүй
SOFAS = (("B07K94M78Y", 2.26, 0.88, "light", ("japandi", "organic_modern", "warm_minimal", "scandinavian", "trend_2026")), ("B07HYYBHNK", 2.42, 0.97, "light", ("modern_classic", "warm_minimal", "beige_boutique")),
         ("B07K9JL76J", 2.30, 0.96, "dark", ("trend_2026", "soft_loft", "tech_gaming", "speakeasy")), ("B07QFP4ZRG", 2.29, 0.99, "light", ("modern_classic", "mid_century", "luxury_modern")),
         ("B075X4PTRL", 2.21, 0.89, "dark", ("luxury_modern", "velvet_lounge", "speakeasy", "mid_century")), ("B072C8Q9N5", 2.21, 0.87, "light", ("warm_minimal", "organic_modern", "modern_classic", "mongolian")),
         ("B07B4G5YWH", 2.24, 0.90, "light", ("organic_modern", "trend_2026", "japandi", "clay_spa")), ("B07B4MDGDF", 2.22, 0.86, "light", ("scandinavian", "luxury_modern", "japandi", "green_office")),
         ("B082QCW3NJ", 2.27, 0.96, "light", ("scandinavian", "mid_century", "japandi")), ("B072C8Q9RF", 2.31, 0.97, "dark", ("luxury_modern", "soft_loft", "tech_gaming", "neo_bar")),
         ("B07JBB5PHH", 2.58, 1.10, "warm", ("soft_loft", "trend_2026", "mongolian", "earthy_cafe")), ("B0831X3864", 2.16, 0.77, "light", ("modern_classic", "luxury_modern", "hanok")),
         ("B07JW75VPC", 2.36, 0.90, "dark", ("soft_loft", "japanese", "japandi", "scandinavian")), ("B07K8YVLGH", 2.19, 0.90, "dark", ("soft_loft", "trend_2026", "tech_gaming")),
         ("B082QDZLRC", 2.27, 0.95, "warm", ("mid_century", "soft_loft", "mongolian", "earthy_cafe")), ("B082TCF1YZ", 2.25, 1.02, "dark", ("trend_2026", "velvet_lounge", "modern_classic")))

LIKED = {}               # {код: тоо}: хэрэглэгчийн зургийн санд (jarvis_gallery) олон гарсан хэлбэр


def sofas(style, L, area=20.0, chosen=None):
    """L м урт буйданы байранд зохих загварууд, зохих дарааллаар. Жижиг өрөөнд цайвар, гүехэн нь түрүүнд."""
    if chosen and any(s[0] == chosen for s in SOFAS):        # өрөөний өнгөнд тааруулж сонгосон (jarvis_scheme)
        return ["abo:" + chosen]
    out = []
    for i, (k, w, d, tone, styles) in enumerate(SOFAS):
        if not 0.78 <= w / L <= 1.06:
            continue
        s = 6.0 - styles.index(style) if style in styles else 3.0 - styles.index(LIKE[style]) * 0.5 if LIKE.get(style) in styles else 0.0
        s += min(2.5, 1.2 * LIKED.get(k, 0)) * (1.0 if s else 0.5)
        s -= abs(1 - w / L) * 4 + (1.5 if area < 16 and tone == "dark" else 0) + (1.0 if area < 16 and d > 0.97 else 0)
        out.append((s, -i, k))
    return ["abo:" + k for s, _, k in sorted(out, reverse=True) if s > 0]


# Өөрийн сонголтгүй хэв маяг ойролцоо маягийнхаа загварыг авна
LIKE = {"speakeasy": "luxury_modern", "neo_bar": "soft_loft", "velvet_lounge": "luxury_modern", "earthy_cafe": "organic_modern", "green_office": "scandinavian", "mid_century": "organic_modern", "beige_boutique": "warm_minimal", "olive_salon": "organic_modern",
        "blush_beauty": "warm_minimal", "clay_spa": "organic_modern", "concrete": "soft_loft", "concrete_bar": "soft_loft"}
for _slot, _st, _k in (("sofa", "speakeasy", "B07DBDX446"), ("sofa", "mid_century", "B07P5LN16X"), ("sofa", "earthy_cafe", "B07B4MFJZT"), ("chair", "green_office", "B07MDJYKXR"), ("side", "earthy_cafe", "B07QGWNJFG"),
                       ("side", "velvet_lounge", "B07QFRSG35"), ("chair", "mid_century", "B07QC84LP1"), ("rug", "mid_century", "B07QC8B6R3")):
    PICK[_slot][_st] = ["abo:" + _k]
# Нэг хэв маягтай хоёр байшин ижил тавилгатай гарахгүй: иж бүрдлүүд (буйдан, сандал, намхан ширээ, хивс) ээлжилнэ. 0-р иж бүрдэл нь PICK.
SETS = {
    "scandinavian": [("B07VSV4783", "B07QTD914H", "B01M4OYBOI", "B07B4YQGHN"), ("B07JW75VPK", "B085554J7Q", "B07K7K7GR1", "B075Z9MQRC")],
    "warm_minimal": [("B07K94M78Y", "B07QJ23JZG", "B07TLDNPXW", "B07B4WH5K3"), ("B07B4L56TX", "B0853KR33B", "B07QC876Z6", "B072C5W36Q")],
    "japandi": [("B07BWMQQDR", "B084RZVHD2", "B07K7LVGKG", "B0719SX5T7"), ("B07K94M78Y", "B084S12MYC", "B07SG5G5JJ", "B0732L9718")],
    "organic_modern": [("B07DBF3L36", "B07QDNRFKJ", "B075Z8WD59", "B072FRNXQC"), ("B07B4DBBPG", "B07B7B9FH8", "B07B7GQ1J2", "B0725Z9MWX")],
    "mid_century": [("B082QCQ6Z8", "B07B7B9FH8", "B07GDYVV9M", "B07QD6YNB7"), ("B07QGSZ3CB", "B0853KTR7M", "B07B7DPKRJ", "B07MM5DHQ9")],
    "modern_classic": [("B07DBB75ZQ", "B07MJJX2KW", "B07DBF3VJY", "B072C5WNZF"), ("B07BW8PWHT", "B075YQXQJR", "B07DBGQ9DT", "B0719STLSH")],
    "trend_2026": [("B07JW72ZQ8", "B07HSKB7FP", "B07HSMYP14", "B075TZK7X2"), ("B07B4G612M", "B07HSBD6TF", "B07HSG2V2Y", "B071SHHZVC")],
    "luxury_modern": [("B082VN4F4K", "B07B7B1HCT", "B07DBFQV23", "B07MJL4ZQ9"), ("B075X33T32", "B07HSBRXD4", "B074KLRCPW", "B071SHHZVG")],
    "soft_loft": [("B071FMT3R7", "B07B7B244W", "B07DBFFFYZ", "B07HSLHG6R"), ("B07QCMB9HN", "B08568W87M", "B07B7NYQLK", "B075ZGBRBH")],
    "speakeasy": [("B07BW8PWHT", "B07HSBD6TF", "B07DBGQ9DT", "B072C5WNZF"), ("B082VN4F4K", "B08568W891", "B07DBFQV23", "B0719STLSH")],
    "neo_bar": [("B07B4G612M", "B075YN3HPQ", "B07QNWN1NZ", "B071SHHZVC"), ("B075X33T32", "B08568W87M", "B07HSMYP14", "B07HSLHG6R")],
    "velvet_lounge": [("B07DBB75ZQ", "B07HSBRXD4", "B074KLRCPW", "B07MJL4ZQ9"), ("B07B4DBBPG", "B07HSKB7FP", "B07HSG2V2Y", "B075ZGBRBH")],
    "earthy_cafe": [("B071FMT3R7", "B0853KR33B", "B07B7GQ1J2", "B075TZK7X2"), ("B07B4L56TX", "B07QDNRFKJ", "B075Z8WD59", "B072FRNXQC")],
    "green_office": [("B07VSV4783", "B07B7B9FH8", "B07TLDNPXW", "B0725Z9MWX"), ("B0831XJQMC", "B084S12MYC", "B01M4OYBOI", "B07B4YQGHN")],
}
# Мөн адил ээлжлэх оффисын сандал, барын сандал (нуруугүй: суудлынх нь өндөр зурагтай таарна), захирлын сандал
MORE = {
    "chair": {"green_office": ("B07MDJXWGN", "B082BL4G1J"), "scandinavian": ("B082BLFMRC", "B07MNYTYR4"), "japandi": ("B07B7DKRVM", "B082BL45ZV"), "soft_loft": ("B07MNYG18D", "B07B7DMMTH"),
              "warm_minimal": ("B07M66SYGT", "B082BL45ZV"), "mid_century": ("B07KXFJ12M", "B07B7DKRVM"), "organic_modern": ("B082BLFMRC", "B07M66SYGT"),
              "trend_2026": ("B07MKQT7V4", "B07MDJYKXR"), "luxury_modern": ("B07KXFDD2H", "B07MNYTYQL")},
    "stool": {"speakeasy": ("B07DBF3X2P", "B07DBFWCRH"), "neo_bar": ("B07DBDZ2PV", "B075ZBW1NL"), "soft_loft": ("B07B8445BB", "B07DBDZ2PV"), "velvet_lounge": ("B07QBQCG51", "B07QK35B88"),
              "luxury_modern": ("B07QGWMTJT", "B07QK35B88"), "earthy_cafe": ("B085565X2N", "B075ZBW1NL"), "japandi": ("B085565X2N", "B07B7B3CVQ"), "scandinavian": ("B07B7B3CVQ", "B0861TDHVX"),
              "mid_century": ("B07DBFWCRH", "B07B8445BB"), "organic_modern": ("B07QGWMTJT", "B085565X2N"), "green_office": ("B07B78M4DN", "B085565X2N"), "trend_2026": ("B07QBQCG51", "B07DBF3X2P")},
    "boss": {**{k: ("B081H44MHD", "B07KXFDD2H") for k in ("scandinavian", "japandi", "warm_minimal", "organic_modern", "green_office")},
             **{k: ("B01D7PG5EO", "B07KXFJ12M") for k in ("mid_century", "soft_loft", "trend_2026")}, "luxury_modern": ("B081HMS8YK", "B07S574Z4R")},
}
SET_SLOTS = ("sofa", "side", "table", "rug")
_lock = threading.Lock()


def get(url, timeout=60, limit=LIMIT):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("файл хэт том")
    return data


def _safe(name):
    if not re.fullmatch(r"[\w\-]+", name):
        raise ValueError(f"загварын нэр буруу: {name}")
    return name


class Library:
    """Компьютер дээрх сан: <root>/<эх>/<нэр>/... ба <root>/library.json."""

    def __init__(self, root, log=print):
        self.root, self.log = Path(root), log
        self.file = self.root / "library.json"
        try:
            self.data = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.data = {}
        self.data.setdefault("models", {})
        self.data.setdefault("pick", {})
        self._abo = None

    def save(self):
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(self.file)

    # ---------- Хайлт ----------
    def abo(self):
        if self._abo is None:
            with gzip.open(INDEX, "rt", encoding="utf-8") as f:
                self._abo = {r[0]: r for r in json.load(f)}
        return self._abo

    def search(self, slot, words="", n=12):
        """Төрлөөр (нэмэлт англи үгээр шүүж) хайна: [{'key', 'name', 'thumb'}]."""
        _, _, kinds, pat = SLOTS[slot]
        extra = [w for w in words.lower().split() if w]
        out = []
        if kinds:
            for r in self.abo().values():
                text = (r[2] + " " + r[3]).lower()
                if re.fullmatch(kinds, r[1]) and re.search(pat, text) and all(w in text for w in extra) and self._fits(slot, r[4]):
                    out.append({"key": "abo:" + r[0], "name": r[2], "thumb": ABO + "images/small/" + r[5] if r[5] else None})
        elif pat:
            for k, v in json.loads(get("https://api.polyhaven.com/assets?type=models")).items():
                text = k + " " + v.get("name", "").lower() + " " + " ".join(v.get("tags", []))
                if re.search(pat, k + " " + v.get("name", "").lower()) and all(w in text for w in extra):
                    out.append({"key": "ph:" + k, "name": v.get("name", k), "thumb": f"https://cdn.polyhaven.com/asset_img/thumbs/{k}.png?width=256&height=256"})
        if slot in ("keyboard", "mouse", "mug"):
            q = slot
            for m in json.loads(get(f"https://fuel.gazebosim.org/1.0/models?per_page=60&q={q}")):
                nm = m.get("name", "")
                if m.get("owner") == "GoogleResearch" and re.fullmatch(r"[\w\-]+", nm) and q in nm.lower() and not re.search("mat|moving", nm.lower()):
                    out.append({"key": "gso:" + nm, "name": nm.replace("_", " "), "thumb": f"{FUEL}{nm}/tip/files/thumbnails/1.jpg"})
        step = max(1, len(out) // n)                                  # олон бол тал бүрээс нь: ижил барааны өнгөнүүд дараалсан байдаг
        return out[::step][:n]

    @staticmethod
    def _fits(slot, e):
        x, y, z = e
        return {"clock": 0.25 < x < 0.6 and abs(x - y) < 0.05, "art": 0.5 < x < 1.6 and 0.4 < y < 1.6, "stool": 0.58 < y < 1.12, "side": x < 0.65 and 0.7 < y < 1.0,
                "sofa": 1.3 < x < 2.65, "lounge": 0.6 < x < 0.95 and z < 1.0,
                "rug": 1.8 < x < 3.6 and 1.2 < z < 2.8, "table": 0.7 < x < 1.5 and y < 0.55, "flamp": y > 1.2, "tlamp": 0.3 < y < 0.75, "pot": 0.24 < x < 0.42 and y > 0.25}.get(slot, True)

    # ---------- Татах ----------
    def folder(self, key):
        src, _, name = key.partition(":")
        return self.root / src / _safe(name)

    def have(self, key):
        """Санд байгаа бол үндсэн файлын зам."""
        if key.startswith("my:"):
            p = self.root / "minii" / key[3:]
            return p if p.is_file() else None
        m = self.data["models"].get(key)
        if not m:
            return None
        p = self.root / m["file"]
        ready = p.with_name("ready.blend")                            # Blender бэлдсэн жижиг хувилбар
        return ready if ready.is_file() else p if p.is_file() else None

    def fetch(self, key):
        """Санд байвал тэр файл, үгүй бол татаж хадгална. Файлын зам."""
        p = self.have(key)
        if p or key.startswith("my:"):
            return p
        src, _, name = key.partition(":")
        d = self.folder(key)
        d.mkdir(parents=True, exist_ok=True)
        main, title = getattr(self, "_get_" + src)(name, d)
        with _lock:
            self.data["models"][key] = {"file": main.relative_to(self.root).as_posix(), "name": title, "license": CREDIT[src], "added": time.strftime("%Y-%m-%d"),
                                        "size": sum(f.stat().st_size for f in d.rglob("*") if f.is_file())}
            self.save()
        return main

    def _get_abo(self, name, d):
        p = d / f"{name}.glb"
        body = get(f"{ABO}3dmodels/original/{name[-1]}/{name}.glb", 180)
        if body[:4] != b"glTF":
            raise ValueError("glb файл биш")
        self._write(p, body)
        return p, (self.abo().get(name) or [0, 0, name])[2]

    def _get_ph(self, name, d):
        info = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
        kind = "gltf" if info.get("gltf") else "blend"
        f = (info[kind].get("1k") or info[kind][sorted(info[kind])[0]])[kind]
        for rel, e in f.get("include", {}).items():
            q = (d / rel).resolve()
            if d.resolve() not in q.parents or not e["url"].startswith("https://dl.polyhaven.org/"):
                raise ValueError(f"аюултай зам: {rel}")
            q.parent.mkdir(parents=True, exist_ok=True)
            self._write(q, self._md5(get(e["url"], 180), e))
        p = d / f"{name}.{kind}"
        self._write(p, self._md5(get(f["url"], 180), f))
        return p, name.replace("_", " ")

    def _get_hdr(self, name, d):
        info = json.loads(get(f"https://api.polyhaven.com/files/{name}"))["hdri"]
        f = (info.get("4k") or info[sorted(info)[0]])["hdr"]
        p = d / f"{name}.hdr"
        self._write(p, self._md5(get(f["url"], 180), f))
        return p, name.replace("_", " ")

    def _get_tex(self, name, d):
        f = json.loads(get(f"https://api.polyhaven.com/files/{name}"))["Diffuse"]
        f = (f.get("2k") or f[sorted(f)[0]])["jpg"]
        p = d / f"{name}.jpg"
        self._write(p, self._md5(get(f["url"], 180), f))
        return p, name.replace("_", " ")

    def _get_gso(self, name, d):
        z = zipfile.ZipFile(io.BytesIO(get(f"{FUEL}{name}.zip", 180)))
        obj = tex = None
        for i in z.infolist():
            low = i.filename.lower()
            if i.file_size > LIMIT:
                raise ValueError("файл хэт том")
            if low.endswith(".obj") and obj is None:                  # замыг нь ашиглахгүй: зөвхөн агуулгыг нь өөрийн нэрээр хадгална
                obj = z.read(i)
            elif low.endswith("texture.png") or low.endswith((".png", ".jpg")) and "texture" in low and "thumb" not in low and tex is None:
                tex = z.read(i)
        if not obj:
            raise ValueError("obj файл алга")
        obj = b"\n".join(ln for ln in obj.splitlines() if not ln.startswith(b"mtllib"))
        if tex:
            self._write(d / "texture.png", tex)
        p = d / f"{name}.obj"
        self._write(p, obj)
        return p, name.replace("_", " ")

    @staticmethod
    def _md5(body, e):
        if e.get("md5") and hashlib.md5(body).hexdigest() != e["md5"]:
            raise ValueError("файл гэмтэлтэй татагдсан")
        return body

    @staticmethod
    def _write(p, body):
        t = p.with_name(p.name + ".part")
        t.write_bytes(body)
        t.replace(p)

    # ---------- Сонголт ----------
    def mine(self, slot):
        d = self.root / "minii" / slot
        return ["my:" + p.relative_to(self.root / "minii").as_posix() for p in sorted(d.rglob("*")) if p.suffix.lower() in MODELS] if d.is_dir() else []

    def keys(self, slot, style, furn=0, wide=None):
        """Энэ төрөлд тавих загварууд: өөрийн файл, хэрэглэгчийн сонголт, эсвэл хэв маягийнх нь. furn: тавилгын иж бүрдлийн дугаар."""
        base = "art" if slot.startswith("art") else slot
        own = self.mine(base) or self.data["pick"].get(base)
        if own:
            return list(own)
        if slot == "sofa" and wide:                                   # wide: (буйданы урт, өрөөний талбай) м
            rows = sofas(style, *wide)
            if rows:
                return [rows[furn % len(rows)]]
        more = [s[SET_SLOTS.index(slot)] for s in SETS.get(style, [])] if slot in SET_SLOTS else MORE.get(slot, {}).get(style, ())
        n = furn % (len(more) + 1)
        if n:
            return ["abo:" + more[n - 1]]
        t = PICK.get(slot, {})
        return t.get(style) or t.get(LIKE.get(style)) or t.get("*", [])

    def choose(self, slot, key):
        self.fetch(key)
        self.data["pick"][slot] = [key]
        self.save()

    def reset(self):
        self.data["pick"] = {}
        self.save()

    def prepare(self, slots, style, progress=None, furn=0, wide=None):
        """Рендерт хэрэгтэй загваруудыг бэлдэнэ: {төрөл: [{'key', 'file'}]}. Татаж чадаагүйг алгасна (тэр зүйл өөрийн загвараар гарна)."""
        want = {s: self.keys(s, style, furn, wide) for s in slots}
        need = list(dict.fromkeys(k for ks in want.values() for k in ks if not self.have(k)))
        if need and progress:
            progress(len(need))
        got = {}

        def one(k):
            try:
                got[k] = self.fetch(k)
            except Exception as e:
                self.log(f"3d library {k}: {e!r}")
        if need:
            with ThreadPoolExecutor(4) as ex:
                list(ex.map(one, need))
        return {s: [{"key": k, "file": str(p)} for k in ks for p in [self.have(k)] if p] for s, ks in want.items()}

    def credits(self, models):
        """Рендертэй хамт хадгалах эх сурвалжийн жагсаалт (CC BY лиценз шаарддаг)."""
        rows = []
        for k in dict.fromkeys(e["key"] for es in models.values() for e in es):
            m = self.data["models"].get(k, {})
            rows.append(f"{m.get('name', k)}  [{k}]  {m.get('license', CREDIT['my'])}")
        return "Рендерт ашигласан 3D загварууд. Хэмжээ, өнгийг тааруулж өөрчилсөн.\n\n" + "\n".join(rows) + "\n"

    def report(self):
        ms = self.data["models"]
        mine = sum(len(self.mine(s)) for s in SLOTS)
        size = sum(m.get("size", 0) for m in ms.values()) / 1e6
        head = f"3D сан: {len(ms)} загвар татсан ({size:.0f} МБ)" + (f", таны өөрийн {mine} файл" if mine else "") + f".\n{self.root}"
        picks = [f"• {SLOTS[s][0]}: {self.data['models'].get(k[0], {}).get('name', k[0])[:70]}" for s, k in self.data["pick"].items() if s in SLOTS]
        return head + ("\nТаны сонгосон:\n" + "\n".join(picks) if picks else "")


def slot_of(text, has):
    """Командад нэрлэсэн зүйлийн төрөл. Урт үгтэйгээс нь шалгана: "барын сандал" нь "сандал"-аас түрүүлнэ."""
    for s, (_, words, _, _) in SLOTS.items():
        if has(words):
            return s
    return None


TRIGGER = re.compile(r"(?<!\w)3\s*[dд]\s*-?\s*(?:загварын\s+|zagvariin\s+)?(?:san|сан)(?!d|д|t|т)")


def request(c, has):
    """None | 'list' | 'reset' | 'folder' | дугаар | төрөл ('clock' ...). "3д сан ..." гэж эхэлсэн команд л."""
    m = TRIGGER.search(c)
    if not m or has(["зур!", "zur!", "зураарай", "zuraarai", "рендер", "render", "sketchup", "скечап"]):
        return None
    n = re.search(r"(?<![\w.])(\d{1,2})(?![\w.]*[dд])", c[m.end():])
    if n:
        return int(n.group(1))
    if has(["буцаа", "butsaa", "болиул", "boliul", "анхны", "anhnii"]):
        return "reset"
    if has(["хавтас", "havtas", "нэм", "nem", "folder"]):
        return "folder"
    return slot_of(c, has) or "list"


def long_sofa(sc):
    """(хамгийн урт буйдан, түүний өрөөний талбай) м; 2 м-ээс урт буйдангүй бол None."""
    it = max((i for i in sc["items"] if i["name"] == "sofa_set" and i["L"] >= 2.0), key=lambda i: i["L"], default=None)
    r = next((r["rect"] for r in sc["rooms"] if it and r["idx"] == it["room"]), None)
    return (it["L"], (r[2] - r[0]) * (r[3] - r[1]), sc.get("sofa")) if r else None


def slots_for(sc):
    """Сценд хэрэгтэй төрлүүд."""
    names, things = {i["name"] for i in sc["items"]}, {t[0] for t in sc["things"]}
    art = [a[0] for r in sc["rooms"] for w in r["walls"] for a in w["art"]]
    out = []
    if "ХЦ-1" in art:
        out.append("clock")
    if {"ЗР-1", "ЗР-3"} & set(art):
        out.append("art_tall")
    if "ЗР-2" in art:
        out.append("art_wide")
    food = sc["purpose"] in ("cafe", "restaurant")
    out += ["wood", "city" if (sc.get("mood") or {}).get("window", "dusk" if sc["evening"] else "day") == "day" else "city_evening"]
    if sc.get("dress"):                                               # өрөөг амьд болгох ургамал, хивс (дэлгээсэд тавихгүй)
        out += ["tree", "pot", "plant"]
        if names & {"couch", "sofa_set"}:
            out += ["rug"] + ([] if (sc.get("shades") or {}).get("floor") else ["flamp"])
        if food:
            out += ["mug", "cakes"]
    if things & {"desk", "meeting"} or names & {"front_desk", "desk"}:
        out += ["chair"]
    if things & {"desk"} or names & {"front_desk", "desk", "boss_set"}:
        out += ["keyboard", "mouse", "mug", "plant"]
    if "boss_set" in names:
        out += ["boss", "tlamp"]
    if "chair" in things and food or names & {"boss_set", "round_table", "dining"}:
        out.append("side")
    if "stool" in things:
        out.append("stool")
    if names & {"couch", "sofa_set", "waitsofa"}:
        out.append("sofa")
    if "armchair" in names:
        out.append("lounge")
    if "nail" in names:
        out.append("chair")
    if "sofa_set" in names:
        out += ["table", "vase"]
    if names & {"front_desk", "round_table", "dining"}:
        out.append("vase")
    if "shelf" in names:
        out += ["books", "vase", "plant"]
    if "backbar" in names:
        out += ["mug", "bottles"]
    if "showcase" in names:
        out.append("cakes")
    return list(dict.fromkeys(out))


def thumbs(found, out):
    """Хайлтын үр дүнг дугаартай нэг зураг болгоно (хэрэглэгч дугаараар нь сонгоно)."""
    from PIL import Image, ImageDraw, ImageFont
    try:
        big, small = ImageFont.truetype("arialbd.ttf", 30), ImageFont.truetype("arial.ttf", 15)
    except OSError:
        big = small = ImageFont.load_default()

    def one(f):
        try:
            return Image.open(io.BytesIO(get(f["thumb"], 30))).convert("RGBA") if f["thumb"] else None
        except Exception:
            return None
    with ThreadPoolExecutor(6) as ex:
        ims = list(ex.map(one, found))
    c, n = 270, 4
    sheet = Image.new("RGB", (n * c + 20, (len(found) + n - 1) // n * (c + 40) + 60), "white")
    d = ImageDraw.Draw(sheet)
    for i, (f, im) in enumerate(zip(found, ims)):
        x, y = 10 + i % n * c, 10 + i // n * (c + 40)
        if im:
            im.thumbnail((c - 30, c - 30))
            sheet.paste(im, (x + (c - im.width) // 2, y + 20), im)
        d.text((x + 6, y + 2), str(i + 1), font=big, fill="#b03020")
        d.text((x + 6, y + c + 2), re.sub(r"^(Amazon ?Basics|Amazon Brand\s*[–-]*)\s*", "", f["name"])[:36], font=small, fill="#444444")
    d.text((12, sheet.height - 30), "Poly Haven (CC0), Amazon Berkeley Objects (CC BY 4.0), Google Scanned Objects (CC BY 4.0)", font=small, fill="#777777")
    sheet.save(out)
    return out
