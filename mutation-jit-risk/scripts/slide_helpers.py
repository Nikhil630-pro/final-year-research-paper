"""Shared slide-drawing helpers (title bar, bullet slide, picture slide, flow diagram)."""
from __future__ import annotations

from pathlib import Path

from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
BLUE = RGBColor(0x2E, 0x75, 0xB6)
GREEN = RGBColor(0x37, 0x86, 0x3C)
ORANGE = RGBColor(0xC5, 0x5A, 0x11)
GREY = RGBColor(0x59, 0x59, 0x59)
LIGHT = RGBColor(0xEE, 0xF3, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def _title(s, text, prs):
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.0))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    tf = bar.text_frame
    tf.text = text
    p = tf.paragraphs[0]
    p.font.size, p.font.bold, p.font.color.rgb = Pt(26 if len(text) <= 48 else 21), True, WHITE
    tf.margin_left = Inches(0.4)


def _footer(s, prs, text):
    tb = s.shapes.add_textbox(Inches(0.4), prs.slide_height - Inches(0.45), Inches(9.2), Inches(0.35))
    tb.text_frame.text = text
    p = tb.text_frame.paragraphs[0]
    p.font.size, p.font.color.rgb = Pt(10), GREY


def _blank(prs, title, footer=""):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    _title(s, title, prs)
    if footer:
        _footer(s, prs, footer)
    return s


def bullets(prs, title, items, size=20, footer="", note=""):
    """items: str, or (bold_lead, text) tuples. Optional coloured 'In simple words' note box."""
    s = _blank(prs, title, footer)
    h = Inches(4.3) if note else Inches(5.6)
    tb = s.shapes.add_textbox(Inches(0.5), Inches(1.25), Inches(9.0), h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(8)
        lead, body = it if isinstance(it, tuple) else ("", it)
        r0 = p.add_run()
        r0.text = "\u25B8 "
        r0.font.color.rgb = BLUE
        r0.font.size = Pt(size)
        if lead:
            r = p.add_run()
            r.text = lead
            r.font.bold, r.font.size, r.font.color.rgb = True, Pt(size), NAVY
        r = p.add_run()
        r.text = body
        r.font.size = Pt(size)
    if note:
        box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.5), Inches(5.65),
                                 Inches(9.0), Inches(1.1))
        box.fill.solid()
        box.fill.fore_color.rgb = LIGHT
        box.line.color.rgb = BLUE
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = "In simple words: "
        r.font.bold, r.font.size, r.font.color.rgb = True, Pt(15), BLUE
        r = p.add_run()
        r.text = note
        r.font.size, r.font.color.rgb = Pt(15), RGBColor(0x20, 0x20, 0x20)
    return s


def picture(prs, title, img: Path, how_to_read: str = "", footer="",
            box_title: str = "How to read this chart"):
    s = _blank(prs, title, footer)
    if img.exists():
        # fit inside the area left of the explanation box, keeping the aspect ratio
        pic = s.shapes.add_picture(str(img), Inches(0.4), Inches(1.2), height=Inches(5.3))
        max_w = Inches(5.7) if how_to_read else Inches(9.2)
        if pic.width > max_w:
            ratio = max_w / pic.width
            pic.width, pic.height = int(max_w), int(pic.height * ratio)
            pic.top = int(Inches(1.2) + (Inches(5.3) - pic.height) / 2)
    if how_to_read:
        box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.3), Inches(1.4),
                                 Inches(3.4), Inches(4.9))
        box.fill.solid()
        box.fill.fore_color.rgb = LIGHT
        box.line.color.rgb = BLUE
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = f"{box_title}\n"
        r.font.bold, r.font.size, r.font.color.rgb = True, Pt(15), BLUE
        r = p.add_run()
        r.text = how_to_read
        r.font.size, r.font.color.rgb = Pt(13), RGBColor(0x20, 0x20, 0x20)
        tf.margin_left = tf.margin_right = Inches(0.15)
    return s


def flow(prs, title, steps, footer="", note=""):
    """Left-to-right pipeline diagram of coloured boxes with arrows."""
    s = _blank(prs, title, footer)
    n = len(steps)
    w, gap, top = Inches(1.36), Inches(0.24), Inches(1.7)
    left0 = (prs.slide_width - (w * n + gap * (n - 1))) // 2
    colours = [BLUE, BLUE, ORANGE, GREEN, GREEN, NAVY]
    for i, (head, body) in enumerate(steps):
        x = left0 + i * (w + gap)
        b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, top, w, Inches(2.6))
        b.fill.solid()
        b.fill.fore_color.rgb = colours[i % len(colours)]
        b.line.fill.background()
        tf = b.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = f"{i + 1}. {head}\n"
        r.font.bold, r.font.size, r.font.color.rgb = True, Pt(13), WHITE
        r = p.add_run()
        r.text = body
        r.font.size, r.font.color.rgb = Pt(10.5), WHITE
        if i < n - 1:
            a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x + w + Inches(0.03), top + Inches(1.1),
                                   gap - Inches(0.06), Inches(0.4))
            a.fill.solid()
            a.fill.fore_color.rgb = GREY
            a.line.fill.background()
    if note:
        tb = s.shapes.add_textbox(Inches(0.6), Inches(4.9), Inches(8.8), Inches(1.5))
        tb.text_frame.word_wrap = True
        tb.text_frame.text = note
        tb.text_frame.paragraphs[0].font.size = Pt(15)
    return s


