"""Үйлчилгээний газар: кофе шоп, ресторан, бар (jarvis_cafe) болон дэлгүүр, салон, спа (jarvis_shop) хоёрт ижил асуулт тавих
нэг хаалга. main.py хүсэлтийг таних, план эхлүүлэх, нэрлэх бүрдээ эндээс асууна."""
import re

import jarvis_cafe as JC
import jarvis_shop as SH

MN = {**JC.MN, **SH.MN}
GEN = {**JC.GEN, **SH.GEN}
WORDS = JC.WORDS + SH.WORDS
is_public = SH.is_public
# "Кофетой салон", "бартай спа": гол газар нь салон, спа
_WITH = re.compile(r"(?:кафе|кофе\s*шоп|кофе|кофены булан|бар|ресторан|[kc]afe|[kc]h?off?ee?\s*(?:shop)?|[kc]ofe\s*(?:shop)?|bar|restoran)\S{0,3}?-?(?:тай|тэй|той|tai|tei|toi)(?![a-zа-яёөү])")


def of(kind):
    """Төрлийг нь мэддэг модуль."""
    return SH if kind in SH.MN else JC


def detect(text):
    return JC.detect(text) or SH.detect(text)


def request(text):
    """Зурах төрөл: MN-ийн түлхүүр эсвэл None."""
    t = (text or "").lower()
    rest = _WITH.sub(" ", t)
    if rest != t and SH.request(rest):
        return SH.request(rest)
    return SH.request(t) or JC.request(t)


def count(text, kind):
    """Хэлсэн багтаамж: кафед суудал, салон, спад ажлын сандал, ор. Хэлээгүй бол 0."""
    return SH.unit_count(text) if kind in SH.MN else JC.seat_count(text)


def default_size(kind, n=0):
    return of(kind).default_size(kind, n)


def start_plan(w, d, kind, n=0):
    return SH.shop_plan(w, d, kind, n) if kind in SH.MN else JC.food_plan(w, d, kind, n)


def choices(w, d, kind, n=0):
    """[(план, оноо)]: зочны заалтай газарт хэд хэдэн өөр байрлал (jarvis_layout), дэлгүүр, салонд шалгаж сонгосон нэг."""
    if kind in JC.MN:
        return JC.food_choices(w, d, kind, n)
    p = SH.shop_plan(w, d, kind, n)
    return [(p, None)] if p else []


def extra(kind):
    """Стандарт бүрдлээс гадуурх шаардлагын үгс."""
    return of(kind).EXTRA_WORDS


def name_rooms(plan):
    return SH.name_rooms(plan) if SH.is_shop(plan) else JC.name_halls(plan)


def capacity_text(plan):
    return of(plan["purpose"]).capacity_text(plan)
