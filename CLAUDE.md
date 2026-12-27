# JARVIS: ажиллах дүрэм

- **AutoCAD, Blender-ийн шинэ боломж бүр өөрийн шалгалттай байна.** JARVIS шинэчлэлт бүрийн дараа, мөн "autocad blender shalga" гэхэд `jarvis_health.py`-ийн
  жагсаалтыг жинхэнэ командаар ажиллуулдаг. Шинэ боломж нэмэхдээ `jarvis_health.py`-ийн `CHECKS`-д эсвэл өөрийн модульдаа `HEALTH = [...]` жагсаалтаар нэг мөр нэмнэ
  (бичлэгийг файлын эхэнд тайлбарласан). Хоёуланд нь ороогүй шинэ файлыг тайланд "Шалгалтгүй шинэ файл" гэж гаргадаг.
- Шалгах: `python main.py --selftest`; дараа нь `JARVIS_HEALTH_ONLY="Зигзаг|Бар" python main.py --health draw,blender out.jsonl` (хувьсагчгүй бол бүгд, `autocad` хэсэг нь Windows дээр).
- Blender скриптэд удаан тохиргоо нэмбэл `JARVIS_CHECK` орчны хувьсагчтай үед жижиг хэмжээ, цөөн түүврээр ажиллуулна.
- Хувилбар ахиулахад: `main.py`-ийн `APP_VERSION`, `README_MN.txt`, `known_files.json` (файл бүрийн шинэ hash, `jarvis_update._fhash`).
