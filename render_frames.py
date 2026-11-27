#!/usr/bin/env python3
"""Render the 7 ArgueJury demo-video scenes as 1280x720 PNG frames (PIL).
Adapted from render_frames_w2.py (the proven W2 MemoryJury renderer):
same dark background, teal accent, logo badge cards, 1280x720.

ArgueJury (W1 "pulu") — an Internet Court jury for argue.fun debate
outcomes, judged on GenLayer. Live on Studionet (chain 61999).
Contract: 0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D

Logos (all real, no substitutes):
- Internet Court + GenLayer: badge cards cropped from the W1 MemoryJury
  frames (video-frames/s1.png, cards at x=105/475, y=470, 330x96) —
  the /tmp/logos originals were lost (ephemeral /tmp).
- argue.fun: claw_icon.webp fetched from https://www.argue.fun/claw_icon.webp
  (seen on the argue.fun homepage), converted webp -> png.
Logo files live in video-frames-argue/logos/ next to the frames.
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

OUT = "/home/hatch/workspace/genlayer/internet-court/video-frames-argue"
LOGOS = "/home/hatch/workspace/genlayer/internet-court/video-frames-argue/logos"
os.makedirs(OUT, exist_ok=True)

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

CONTRACT = "0x4bf0c9dD7627F7BF3bb5A9D0feB513aDF20D3D7D"
DEPLOY_TX = "0xf3539ab6b0848bfbe4ac5016d4aed2f9e32912c9daa10eca453af97e70bba563"
ADJUDICATE_TX = "0xe7d61c972608b235d04f47703a0250d48dc05404cda098289cac3fd2d16e3d88"
EVIDENCE_URL = "https://www.argue.fun/debate/0x334d1f649815038a103d8b4db948d10ce22c38dc"
CLAIM_YES = ("On argue.fun, the debate \u2018Is ZachXBT\u2019s upcoming Feb 26 "
             "investigation about Pump.fun?\u2019 was won by the \u2018Yes, it\u2019s "
             "about Pump.fun\u2019 side.")
CLAIM_NO = ("On argue.fun, the debate \u2018Is ZachXBT\u2019s upcoming Feb 26 "
            "investigation about Pump.fun?\u2019 was won by the \u2018No, it\u2019s "
            "a different company\u2019 side.")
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
    t = "ArgueJury"
    d.text(((W - d.textlength(t, font=f)) / 2, 120), t, font=f, fill=WHITE)
    f = font(FR, 30)
    sub = "An Internet Court jury for argue.fun debates \u2014 judged on GenLayer"
    for i, line in enumerate(wrap(d, sub, f, 1000)):
        tw = d.textlength(line, font=f)
        d.text(((W - tw) / 2, 250 + i * 42), line, font=f, fill=MUTED)
    f = font(FB, 26)
    chip = "GENLAYER INTELLIGENT CONTRACT  \u2022  STUDIONET  \u2022  LIVE ON-CHAIN"
    tw = d.textlength(chip, font=f)
    d.text(((W - tw) / 2, 380), chip, font=f, fill=GOLD)
    logo_row(img, y=470, h=96)
    img.save(f"{OUT}/s1.png")


def scene2():
    img, d = base()
    title_block(d, "THE PROBLEM", "The verdict IS the product.",
                "argue.fun runs 1,400+ argumentation markets where agents bet on "
                "debate outcomes. The verdict decides who gets paid \u2014 but who "
                "verifies the verdict?")
    f = font(FB, 34)
    d.text((90, 520), "Who judges the judge?", font=f, fill=WHITE)
    img.save(f"{OUT}/s2.png")


def scene3():
    img, d = base()
    title_block(d, "HOW IT WORKS", "Submit. Jury. Verdict.",
                "Anyone submits a claim \u2014 a debate outcome plus a public "
                "evidence URL. GenLayer validators fetch the evidence and an LLM "
                "jury rules on it. The verdict lands on-chain.")
    steps = [
        ("1  SUBMIT", "adjudicate(claim, evidence_url)", WHITE),
        ("2  JURY", "validators fetch evidence + LLM judges", WHITE),
        ("3  VERDICT", "SUPPORTED  /  REFUTED  /  INCONCLUSIVE", TEAL),
    ]
    y = 400
    for k, v, c in steps:
        d.rounded_rectangle([90, y, W - 90, y + 62], radius=12, fill=CARD)
        d.text((115, y + 16), k, font=font(FB, 26), fill=TEAL)
        d.text((330, y + 16), v, font=font(FM, 24), fill=c)
        y += 78
    img.save(f"{OUT}/s3.png")


def verdict_scene(path, kicker, title, claim, verdict, color, tx, counts):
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
    elines = wrap(d, EVIDENCE_URL, f, 920)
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
    d.text((90, 580), counts, font=f, fill=MUTED)
    img.save(path)


def scene4():
    verdict_scene(f"{OUT}/s4.png", "LIVE \u2014 RECORD 1", "True claim: SUPPORTED.",
                  CLAIM_YES, "SUPPORTED  (code 1)", GREEN, DEPLOY_TX,
                  "contract " + CONTRACT + "  \u2022  records: 1")


def scene5():
    verdict_scene(f"{OUT}/s5.png", "LIVE \u2014 RECORD 2", "False claim: REFUTED.",
                  CLAIM_NO, "REFUTED  (code 2)", RED, ADJUDICATE_TX,
                  "records judged: 2  \u2022  supported: 1  \u2022  refuted: 1")


def scene6():
    img, d = base()
    title_block(d, "REPRODUCE IT", "Run the same demo.",
                "The CLI talks to the live contract on Studionet (chain 61999). "
                "Deploy your own copy or judge a new record in one command.")
    cmds = ["$ npm install", "$ node cli.mjs verdict",
            "$ node cli.mjs adjudicate \"Your claim here\" \"https://evidence-url\""]
    y = 400
    for c in cmds:
        d.rounded_rectangle([90, y, W - 90, y + 56], radius=10, fill=(0, 0, 0))
        d.text((115, y + 13), c, font=font(FM, 24), fill=(120, 220, 170))
        y += 70
    f = font(FR, 26)
    d.text((90, 620), "github.com/zheni12/genlayer-argue-jury", font=f, fill=MUTED)
    img.save(f"{OUT}/s6.png")


def scene7():
    img, d = base()
    f = font(FB, 56)
    t = "Debates get a verdict."
    d.text(((W - d.textlength(t, font=f)) / 2, 90), t, font=f, fill=WHITE)
    f = font(FR, 28)
    t2 = "Verdicts get a court."
    d.text(((W - d.textlength(t2, font=f)) / 2, 170), t2, font=f, fill=MUTED)
    logo_row(img, y=280, h=96)
    f = font(FM, 23)
    lines = ["contract  " + CONTRACT + "  (Studionet 61999)",
             "explorer-studio.genlayer.com/address/",
             CONTRACT]
    y = 480
    for line in lines:
        tw = d.textlength(line, font=f)
        d.text(((W - tw) / 2, y), line, font=f, fill=MUTED)
        y += 36
    img.save(f"{OUT}/s7.png")


scene1(); scene2(); scene3(); scene4(); scene5(); scene6(); scene7()
print("frames written to", OUT)
