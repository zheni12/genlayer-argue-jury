#!/usr/bin/env python3
"""Render the 7 ArgueJury v2 demo-video scenes as 1280x720 PNG frames (PIL).
Adapted from render_frames.py (the v1 ArgueJury renderer): same dark
background, teal accent, logo badge cards, 1280x720.

ArgueJury v2 "AppealsCourt" (W1 "pulu") — an Internet Court jury for
argue.fun debate outcomes, judged on GenLayer, plus a two-stage appeal
layer. Live on Studionet (chain 61999).
Contract v2: 0xBD6c71B9A9304Ad685D484509618B1Be6cACd55a
Contract v1: 0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D (frozen, accepted)

Logos (all real, no substitutes) — same files as the v1 video:
- Internet Court + GenLayer: badge cards cropped from the W1 MemoryJury
  frames; argue.fun: claw_icon.webp from https://www.argue.fun/claw_icon.webp.
Logo files live in video-frames-argue/logos/ (internet-court folder).
"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
BG = (11, 15, 20)
CARD = (22, 30, 40)
WHITE = (245, 247, 250)
MUTED = (160, 175, 190)
GREEN = (46, 204, 113)
RED = (231, 76, 60)
TEAL = (57, 201, 177)   # GenLayer builder-wg teal accent
GOLD = (241, 196, 15)
DARK_TEXT = (20, 24, 30)

OUT = "/home/hatch/workspace/genlayer/milestone-arguejury-w1/video-frames-v2"
LOGOS = "/home/hatch/workspace/genlayer/internet-court/video-frames-argue/logos"
os.makedirs(OUT, exist_ok=True)

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

CONTRACT = "0xBD6c71B9A9304Ad685D484509618B1Be6cACd55a"
V1_CONTRACT = "0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D"
DEPLOY_TX = "0x95fb725fd8e742328bfb911e98d555c8fc4a8559a299bf8c4878b27c0de37621"
ADJUDICATE_TX = "0x810232fd02ba9c98ebc84639b571a292ae98b4c5d27b3da758c870a243031372"
APPEAL_UPHOLD_TX = "0x761017834991d538dfae548bf3f9c4a258327b157f8fa32c9042c38309d3a0ec"
ADJUDICATE3_TX = "0xc8ce64212ee2223f4d2d05a7f650eb535c89e79fd6de9e02edab589430015c11"
APPEAL_OVERTURN_TX = "0x3fab404a2e42e654d9692000edbde28c4a797445f6720ad882cb5605271801d6"
EVIDENCE_URL = "https://www.argue.fun/debate/0x22F5B02BFC1D54D8DB5F68FeC9eDab3E03416241"
WRONG_EVIDENCE_URL = "https://www.argue.fun/debate/0x334d1f649815038a103d8b4db948d10ce22c38dc"
CLAIM_DAO = ("On argue.fun, the debate \u2018DAOs should protect a proposal "
             "withdrawal window before opening binding votes.\u2019 was won by "
             "the \u2018Open binding votes immediately\u2019 side.")
GROUNDS_POOL = ("Side 1\u2019s pool was 10,000 vs side 2\u2019s 700 \u2014 re-check "
                "which side the page declares the winner.")
GROUNDS_WRONG_PAGE = ("The first verdict cited the wrong debate page "
                      "(ZachXBT). Re-judge on the correct page.")
EXPLORER = "explorer-studio.genlayer.com/address/" + CONTRACT


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap that also breaks over-long words (e.g. URLs /
    0x hashes with no spaces) character by character, so nothing can
    overflow the frame."""
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(), ""
        for w in words:
            while draw.textlength(w, font=fnt) > max_w:
                # split the long word: take the biggest fitting prefix
                n = 1
                while n < len(w) and draw.textlength(w[:n + 1], font=fnt) <= max_w:
                    n += 1
                if cur:
                    lines.append(cur)
                    cur = ""
                lines.append(w[:n])
                w = w[n:]
            t = (cur + " " + w).strip()
            if draw.textlength(t, font=fnt) <= max_w:
                cur = t
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines


def base():
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 8], fill=TEAL)
    d.rectangle([0, H - 8, W, H], fill=TEAL)
    return img, d


def argue_card(w=330, h=96):
    """White badge card for argue.fun: real claw icon + 'argue.fun' wordmark."""
    card = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(card)
    logo = Image.open(f"{LOGOS}/argue-logo.png").convert("RGBA")
    icon_h = 64
    logo = logo.resize((icon_h, icon_h), Image.LANCZOS)
    f = font(FB, 34)
    label = "argue.fun"
    tw = d.textlength(label, font=f)
    total = logo.width + 14 + int(tw)
    x = (w - total) // 2
    card.paste(logo, (x, (h - icon_h) // 2), logo)
    d.text((x + logo.width + 14, (h - 34) // 2 - 2), label, font=f, fill=DARK_TEXT)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=18, fill=255)
    out = Image.new("RGB", (w, h), BG)
    out.paste(card, (0, 0), mask)
    return out


def logo_row(img, y=470, h=96):
    bw, gap = 330, 40
    total = bw * 3 + gap * 2
    x0 = (W - total) // 2
    cards = [Image.open(f"{LOGOS}/ic-card.png").convert("RGB"),
             Image.open(f"{LOGOS}/gl-card.png").convert("RGB"),
             argue_card(bw, h)]
    for i, card in enumerate(cards):
        img.paste(card, (x0 + i * (bw + gap), y))
    d = ImageDraw.Draw(img)
    labels = ["INTERNET COURT", "GENLAYER", "ARGUE.FUN"]
    for i, lab in enumerate(labels):
        f = font(FB, 20)
        tw = d.textlength(lab, font=f)
        d.text((x0 + i * (bw + gap) + (bw - tw) / 2, y + h + 12), lab, font=f, fill=MUTED)


def title_block(d, kicker, title, sub, y=90):
    f = font(FB, 30)
    d.text((90, y), kicker, font=f, fill=TEAL)
    f = font(FB, 64)
    d.text((90, y + 44), title, font=f, fill=WHITE)
    f = font(FR, 30)
    for i, line in enumerate(wrap(d, sub, f, W - 180)):
        d.text((90, y + 140 + i * 42), line, font=f, fill=MUTED)


def scene1():
    img, d = base()
    f = font(FB, 88)
    t = "ArgueJury v2"
    d.text(((W - d.textlength(t, font=f)) / 2, 110), t, font=f, fill=WHITE)
    f = font(FR, 30)
    sub = "AppealsCourt \u2014 verdicts get a court, judged on GenLayer"
    for i, line in enumerate(wrap(d, sub, f, 1000)):
        tw = d.textlength(line, font=f)
        d.text(((W - tw) / 2, 240 + i * 42), line, font=f, fill=MUTED)
    f = font(FB, 26)
    chip = "MILESTONE ON ACCEPTED v1  \u2022  STUDIONET  \u2022  LIVE ON-CHAIN"
    tw = d.textlength(chip, font=f)
    d.text(((W - tw) / 2, 370), chip, font=f, fill=GOLD)
    logo_row(img, y=470, h=96)
    img.save(f"{OUT}/s1.png")


def scene2():
    img, d = base()
    title_block(d, "THE PROBLEM \u2014 v1", "A verdict was final.",
                "v1 judged each claim once and kept counters only. No record "
                "trail, no way to challenge a verdict \u2014 a wrong verdict "
                "stayed wrong forever.")
    f = font(FB, 34)
    d.text((90, 520), "Who judges the judge?", font=f, fill=WHITE)
    img.save(f"{OUT}/s2.png")


def scene3():
    img, d = base()
    title_block(d, "HOW IT WORKS", "Judge. Record. Appeal.",
                "Every verdict is stored on-chain, so anyone can challenge it. "
                "An appeals jury re-reads the page, the claim, the verdict "
                "under appeal, and the grounds \u2014 then rules.")
    steps = [
        ("1  JUDGE", "adjudicate(claim, evidence_url)", WHITE),
        ("2  RECORD", 'records[id] = "verdict,appeals,final"', WHITE),
        ("3  APPEAL", "appeal(id, claim, evidence_url, grounds)", WHITE),
        ("4  RULE", "UPHOLD  /  OVERTURN_SUPPORTED  /  OVERTURN_REFUTED", TEAL),
    ]
    y = 400
    for k, v, c in steps:
        d.rounded_rectangle([90, y, W - 90, y + 56], radius=12, fill=CARD)
        d.text((115, y + 14), k, font=font(FB, 24), fill=TEAL)
        d.text((330, y + 14), v, font=font(FM, 22), fill=c)
        y += 70
    img.save(f"{OUT}/s3.png")


def verdict_scene(path, kicker, title, claim, verdict, color, tx, counts,
                  evidence=EVIDENCE_URL, note=None, tx2=None):
    img, d = base()
    title_block(d, kicker, title, "")
    # Claim (long — wrapped across lines, never one line).
    # NOTE: the slow-zoom encode crops ~47px off each side at max zoom
    # (1.08x), so wrapped lines are capped to end at x<=1180, not 1280.
    f = font(FB, 26)
    d.text((90, 236), "Claim:", font=f, fill=TEAL)
    f = font(FR, 25)
    lines = wrap(d, "\u201c" + claim + "\u201d", f, 980)
    y = 236
    for line in lines:
        d.text((200, y), line, font=f, fill=WHITE)
        y += 36
    # Evidence URL (wrapped, long-word-safe)
    f = font(FB, 26)
    d.text((90, y + 14), "Evidence:", font=f, fill=TEAL)
    f = font(FM, 21)
    elines = wrap(d, evidence, f, 920)
    ey = y + 14
    for line in elines:
        d.text((240, ey), line, font=f, fill=MUTED)
        ey += 30
    # Verdict
    f = font(FB, 52)
    d.text((90, 452), "Verdict:  " + verdict, font=f, fill=color)
    # Tx + counts (mono 22 — full 66-char hashes fit on one line)
    f = font(FM, 22)
    d.text((90, 540), "tx " + tx, font=f, fill=MUTED)
    if tx2:
        d.text((90, 572), "tx " + tx2, font=f, fill=MUTED)
        d.text((90, 604), counts, font=f, fill=MUTED)
        ny = 640
    else:
        d.text((90, 580), counts, font=f, fill=MUTED)
        ny = 616
    if note:
        f = font(FR, 22)
        for line in wrap(d, note, f, 1100):
            d.text((90, ny), line, font=f, fill=MUTED)
            ny += 30
    img.save(path)


def scene4():
    verdict_scene(f"{OUT}/s4.png", "LIVE \u2014 RECORD 2", "New debate: SUPPORTED.",
                  CLAIM_DAO, "SUPPORTED  (code 1)", GREEN, ADJUDICATE_TX,
                  "records: 2  \u2022  supported: 2  \u2022  overturned: 0")


def scene5():
    verdict_scene(f"{OUT}/s5.png", "LIVE \u2014 APPEAL 2", "Appeal: UPHOLD.",
                  CLAIM_DAO, "UPHOLD \u2014 final stands", TEAL, APPEAL_UPHOLD_TX,
                  'get_record("2") = "1,1,1"  \u2022  overturned: 0',
                  note="Grounds: " + GROUNDS_POOL)


def scene6():
    verdict_scene(f"{OUT}/s6.png", "LIVE \u2014 APPEAL 3", "Appeal: OVERTURN.",
                  CLAIM_DAO, "OVERTURN_SUPPORTED", GOLD, APPEAL_OVERTURN_TX,
                  'get_record("3") = "2,1,1"  \u2022  overturned: 1',
                  note="First verdict REFUTED on the wrong page (tx " + ADJUDICATE3_TX[:18] + "\u2026). "
                       "Grounds: " + GROUNDS_WRONG_PAGE,
                  tx2=ADJUDICATE3_TX)


def scene7():
    img, d = base()
    f = font(FB, 56)
    t = "Debates get a verdict."
    d.text(((W - d.textlength(t, font=f)) / 2, 80), t, font=f, fill=WHITE)
    f = font(FR, 28)
    t2 = "Verdicts get a court."
    d.text(((W - d.textlength(t2, font=f)) / 2, 158), t2, font=f, fill=MUTED)
    logo_row(img, y=260, h=96)
    f = font(FM, 22)
    cmds = ["$ node cli.mjs record",
            "$ node cli.mjs appeal 2 \"<claim>\" \"<evidence>\" \"<grounds>\"",
            "github.com/zheni12/genlayer-argue-jury"]
    y = 420
    for c in cmds:
        tw = d.textlength(c, font=f)
        d.text(((W - tw) / 2, y), c, font=f, fill=MUTED)
        y += 34
    f = font(FM, 23)
    lines = ["contract  " + CONTRACT + "  (Studionet 61999)",
             "explorer-studio.genlayer.com/address/",
             CONTRACT]
    y = 540
    for line in lines:
        tw = d.textlength(line, font=f)
        d.text(((W - tw) / 2, y), line, font=f, fill=MUTED)
        y += 36
    img.save(f"{OUT}/s7.png")


scene1(); scene2(); scene3(); scene4(); scene5(); scene6(); scene7()
print("frames written to", OUT)
