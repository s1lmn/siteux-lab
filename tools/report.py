"""Produce the Russian client-facing audit PDF using captured browser evidence."""
import json
import os
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

from tools.harness import EVIDENCE

fonts = Path(os.getenv("DEJAVU_DIR", "/usr/share/fonts/truetype/dejavu"))
for label, name in (("Serif", "DejaVuSerif"),("Sans", "DejaVuSans"),("SansBold", "DejaVuSans-Bold"),("Mono","DejaVuSansMono")):
    pdfmetrics.registerFont(TTFont(label, str(fonts / (name+".ttf"))))

measured = json.loads((EVIDENCE/"measurements.json").read_text(encoding="utf-8"))
axe_results = json.loads((EVIDENCE/"axe-results.json").read_text(encoding="utf-8"))
c = canvas.Canvas(str(EVIDENCE/"client-report.pdf"), pagesize=A4)
c.setTitle("SiteUX Lab — клиентский отчёт по аудиту витрины Берег")
c.setAuthor("Егор Лошкарёв · SiteUX Lab")
W, H = A4
M = 42
BODY = W-2*M
PAPER = "#faf4e5"
INK = "#27201b"
MUTED = "#59483b"
WINE = "#702a32"
LINE = "#c5b39b"
WHITE = "#fff8ed"
PALE = "#ead8be"
GREEN = "#315740"

def color(value): return HexColor(value)
def line(x1, y1, x2, y2, stroke=LINE):
    c.setStrokeColor(color(stroke)); c.line(x1,y1,x2,y2)

def box(x,y,w,h,fill,stroke=None):
    if stroke: c.setStrokeColor(color(stroke))
    c.setFillColor(color(fill)); c.rect(x,y,w,h,stroke=int(bool(stroke)),fill=1)

def text(value,x,y,size=10,font="Sans",tone=INK):
    c.setFillColor(color(tone)); c.setFont(font,size); c.drawString(x,y,value)

def para(value,x,top,width=BODY,size=10,tone=INK,leading=None,font="Sans"):
    p = Paragraph(escape(value), ParagraphStyle("copy", fontName=font, fontSize=size, leading=leading or size*1.4, textColor=color(tone)))
    _, h = p.wrap(width, 600)
    p.drawOn(c,x,top-h)
    return top-h

def draw_img(name,x,top,max_w,max_h):
    img = ImageReader(str(EVIDENCE/name))
    iw, ih = img.getSize()
    scale = min(max_w/iw,max_h/ih)
    w, h = iw*scale, ih*scale
    c.drawImage(img,x,top-h,width=w,height=h,mask='auto')
    c.setStrokeColor(color(LINE)); c.rect(x,top-h,w,h,stroke=1,fill=0)
    return top-h

def page(no,label):
    box(0,0,W,H,PAPER)
    text("SITEUX LAB / БЕРЕГ",M,H-40,9,"Mono",WINE)
    text(label,W-205,H-40,9,"Mono",MUTED)
    line(M,H-49,W-M,H-49); line(M,42,W-M,42)
    text("Учебный проект   ·   "+measured["timestamp_utc"][:10]+" UTC",M,25,8,"Sans",MUTED)
    text(f"0{no} / 03",W-91,25,8,"Mono",WINE)

def heading(eyebrow,title,top=H-78):
    text(eyebrow,M,top,9,"Mono",WINE)
    return para(title,M,top-16,size=27,font="Serif",leading=33)

def table_row(title,before,after,top,bold=False):
    font = "SansBold" if bold else "Sans"
    text(title,M+7,top-13,9,font)
    text(before,M+337,top-13,9,font)
    text(after,M+426,top-13,9,font)
    line(M,top-22,W-M,top-22)
    return top-22

page(1,"01 / ДИАГНОЗ")
y = heading("КЛИЕНТСКИЙ ОТЧЁТ · UX/UI", "Аудит интернет-магазина кофе")
y = para("Проверили путь от витрины до подтверждения заказа. Две учебные версии используют одни товары, цены и тарифы. Сравнение показывает эффект интерфейса, а не различие ассортимента.",M,y-9,size=12)
y -= 35
box(M,y-61,BODY,61,PALE)
for i,(value,label) in enumerate([("476 → 0 px","выход за экран"),("0 → 2","поля с метками"),("4 → 3","нажатия до цены курьера")]):
    x = M+12+i*166
    text(value,x,y-24,18,"Serif",WINE)
    text(label,x,y-43,8,"Sans",MUTED)
y -= 88
text("Что изменили", M,y,18,"Serif"); y -= 18
for pr,title,desc in [
    ("P1","Навигация выходила за экран","Заменили жёсткую ширину адаптивной сеткой. На 390 px все три ссылки в шапке доступны без горизонтального скролла."),
    ("P1","Назначение полей терялось при вводе","Добавили постоянные метки, привязанные ошибки и перенос фокуса на первое незаполненное поле."),
    ("P2","Стоимость доставки видна слишком поздно","Перенесли выбор доставки, её порог и пересчёт полной цены в корзину."),
    ("P2","Кнопки и разделы не объясняли действие","Уточнили названия кнопок и разделов, добавили фильтр по способу заваривания и сообщение о добавлении в корзину."),
]:
    text(pr, M,y-11,9,"Mono",WINE)
    text(title,M+29,y-11,11,"SansBold")
    y = para(desc,M+29,y-19,BODY-29,9,tone=MUTED)-16
    line(M,y+7,W-M,y+7)
y -= 12
text("Границы оценки",M,y,12,"SansBold")
para("P1 мешает завершению задачи, P2 создаёт лишнее усилие. Не проводили платёж, пользовательские интервью или A/B-тест. Данные не являются измерением реального прироста конверсии.",M,y-10,size=9,tone=MUTED)
c.showPage()

page(2,"02 / ЭКРАНЫ")
y = heading("МОБИЛЬНАЯ ВИТРИНА · 390 × 844", "До и после на одном экране")
y = para("Скриншоты браузера при одинаковом окне, без масштабирования страницы. Слева видно, как начало страницы обрезается; справа весь сценарий читается без горизонтальной прокрутки.",M,y-9,size=10)-31
text("ДО / БАЗОВАЯ ВЕРСИЯ",M+18,y+11,9,"Mono",WINE)
text("ПОСЛЕ / НОВАЯ ВИТРИНА",M+270,y+11,9,"Mono",GREEN)
ya = draw_img("before-390.png",M+18,y,219,485)
yb = draw_img("after-390.png",M+270,y,219,485)
y = min(ya,yb)-16
para("Следующий экран: каталог → корзина → доставка и итог → тестовое подтверждение. Кнопки добавления, счётчик, пересчёт и оформление активны в обеих версиях.",M,y,BODY,9,tone=MUTED)
c.showPage()

page(3,"03 / ДАННЫЕ")
y = heading("ДОКАЗАТЕЛЬСТВА И ПЕРЕПРОВЕРКА","Что измерено, а что нет")
y = para(measured["condition"],M,y-9,size=9,tone=MUTED)-15
box(M,y-22,BODY,22,PALE)
y = table_row("Показатель","До","После",y,True)
for title,key,units in [
    ("Горизонтальный выход за экран", "overflow_px"," px"),
    ("Видимых ссылок в шапке", "fully_visible_nav"," / 3"),
    ("Поля оформления с постоянными метками","labelled_checkout_fields", " / 2"),
    ("Нажатия до цены курьера", "delivery_clicks",""),
    ("Передано ресурсов, медиана", "transfer_kib"," KiB"),
    ("Готовность DOM, медиана", "dcl_median_ms"," мс"),
]:
    y = table_row(title,*(str(measured[version][key]).replace(".",",")+units for version in ["before","after"]),y)
y -= 10
a = len(axe_results["before"]["violations"]); b = len(axe_results["after"]["violations"])
y = para(f"Доступность: axe-core {axe_results['after']['axe']}, теги WCAG 2/2.1 A/AA. Нарушений правил на проверенной поверхности: {a} → {b}. Проверка движком ограничена автоматизируемыми правилами и не сертифицирует соответствие WCAG.",M,y, size=9,tone=MUTED)-7
y = para("Число ресурсов и их объём совпадают. Разницу медиан готовности DOM нельзя переносить на пользователей и считать приростом производительности; замер не заменяет полевые LCP, INP и CLS.",M,y,size=9,tone=MUTED)-23
text("Контрольный сценарий", M,y,15,"Serif"); y-=12
y1 = draw_img("checkout-mobile.png",M,y,144,238)
y = para("1. Выберите «Северный сад» и добавьте одну пачку. 2. В корзине переключитесь на «Курьер»: доставка 290 ₽, итог 1 380 ₽.",M+160,y,BODY-160,9)-9
y = para("3. Перейдите к оформлению. Пустая форма не отправляется и подсвечивает поля. 4. Введите DEMO, выберите интервал и подтвердите. Корзина очищается, подтверждение остаётся на экране.",M+160,y,BODY-160,9)-9
para("Корзина хранится в сессии вкладки. Данные формы не сохраняются и не отправляются. Постоянной БД, реальной оплаты и интеграции с доставкой нет.",M+160,y,BODY-160,9,tone=MUTED)
c.showPage()
c.save()
