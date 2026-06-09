import streamlit as st
from PIL import Image, ImageDraw, ImageFont
import math, random
import io

# ─────────────────────────────────────────────
# WEB APP CONFIG & UI
# ─────────────────────────────────────────────
st.set_page_config(page_title="Klaus IQS Podium Generator", page_icon="🏆")
st.title("🏆 Klaus IQS Podium Generator")
st.write("Enter the weekly data below to dynamically generate your animated podium GIF.")

# Input for Week Label
WEEK_LABEL = st.text_input("Week Label", value="Week of May 26, 2026")

st.markdown("### Enter Podium Standings")
col1, col2, col3 = st.columns(3)

with col1:
    st.subheader("🥇 1st Place (Center)")
    p1_name = st.text_input("Name", value="Jessica Almonte", key="p1_n")
    p1_ini  = st.text_input("Initials", value="JA", max_chars=3, key="p1_i")
    p1_score = st.text_input("Score", value="100.0", key="p1_s")

with col2:
    st.subheader("🥈 2nd Place (Left)")
    p2_name = st.text_input("Name", value="Igor", key="p2_n")
    p2_ini  = st.text_input("Initials", value="IG", max_chars=3, key="p2_i")
    p2_score = st.text_input("Score", value="98.1", key="p2_s")

with col3:
    st.subheader("🥉 3rd Place (Right)")
    p3_name = st.text_input("Name", value="Maria", key="p3_n")
    p3_ini  = st.text_input("Initials", value="MC", max_chars=3, key="p3_i")
    p3_score = st.text_input("Score", value="96.7", key="p3_s")

# Reconstruct the PODIUM data array dynamically from user inputs
PODIUM = [
    {"ini": p2_ini, "name": p2_name, "score": p2_score, "medal": 2}, # 2nd
    {"ini": p1_ini, "name": p1_name, "score": p1_score, "medal": 1}, # 1st
    {"ini": p3_ini, "name": p3_name, "score": p3_score, "medal": 3}, # 3rd
]

# ─────────────────────────────────────────────
# GRAPHICS ENGINE (Your Original Logic)
# ─────────────────────────────────────────────
W, H = 680, 380
NAVY   = (13, 28, 58)
NAVY2  = (26, 46, 90)
NAVY3  = (36, 56, 112)
ORANGE = (244, 96, 12)
GOLD   = (255, 215, 0)
SILVER = (192, 192, 192)
BRONZE = (205, 127, 50)
WHITE  = (255, 255, 255)
LIGHT_BG = (250, 250, 252)
MUTED  = (136, 136, 136)

# Uses local folder font file if present, drops back to system Arial, or default basic font
def font(size, bold=False):
    font_name = "arialbd.ttf" if bold else "arial.ttf"
    try:
        return ImageFont.truetype(font_name, size)
    except OSError:
        return ImageFont.load_default()

def draw_rounded_rect(draw, xy, radius, fill):
    x0, y0, x1, y1 = xy
    if y1 - y0 < radius * 2:
        draw.rectangle([x0, y0, x1, y1], fill=fill); return
    draw.rectangle([x0+radius, y0, x1-radius, y1], fill=fill)
    draw.rectangle([x0, y0+radius, x1, y1-radius], fill=fill)
    for ex, ey in [(x0,y0),(x1-radius*2,y0),(x0,y1-radius*2),(x1-radius*2,y1-radius*2)]:
        draw.ellipse([ex, ey, ex+radius*2, ey+radius*2], fill=fill)

def draw_circle_avatar(draw, cx, cy, r, initials, bg, text_col, border_col, bw=3):
    draw.ellipse([cx-r-bw, cy-r-bw, cx+r+bw, cy+r+bw], fill=border_col)
    draw.ellipse([cx-r, cy-r, cx+r, cy+r], fill=bg)
    f = font(int(r*0.55), bold=True)
    bb = draw.textbbox((0,0), initials, font=f)
    draw.text((cx-(bb[2]-bb[0])//2, cy-(bb[3]-bb[1])//2-1), initials, font=f, fill=text_col)

def draw_medal(draw, cx, cy, r, num, bg, fg):
    draw.ellipse([cx-r-2, cy-r-2, cx+r+2, cy+r+2], fill=WHITE)
    draw.ellipse([cx-r, cy-r, cx+r, cy+r], fill=bg)
    f = font(int(r*0.9), bold=True)
    bb = draw.textbbox((0,0), str(num), font=f)
    draw.text((cx-(bb[2]-bb[0])//2, cy-(bb[3]-bb[1])//2-1), str(num), font=f, fill=fg)

def draw_header(draw, week_label):
    label = "KLAUS IQS PODIUM"
    fl = font(11, bold=True)
    bb = draw.textbbox((0,0), label, font=fl)
    lw = bb[2]-bb[0]; lx = W//2 - lw//2
    for dx in [-20, lw+20]:
        draw.ellipse([lx+dx-5, 13, lx+dx+5, 23], fill=ORANGE)
    draw.text((lx, 12), label, font=fl, fill=ORANGE)
    ft = font(19, bold=True)
    bb2 = draw.textbbox((0,0), week_label, font=ft)
    draw.text(((W-(bb2[2]-bb2[0]))//2, 32), week_label, font=ft, fill=NAVY)
    fw = font(12)
    bb3 = draw.textbbox((0,0), "Support Team · Quality Scores", font=fw)
    draw.text(((W-(bb3[2]-bb3[0]))//2, 58), "Support Team · Quality Scores", font=fw, fill=MUTED)

SLOT_W = 160
PODIUM_Y_BASE = 340
BLOCK_HEIGHTS = {1: 130, 2: 100, 3: 75}
BLOCK_COLORS  = {1: NAVY,  2: NAVY2, 3: NAVY3}
BORDER_COLORS = {1: GOLD,  2: ORANGE, 3: ORANGE}
MEDAL_COLORS  = {1: (GOLD,(122,96,0)), 2: (SILVER,(85,85,85)), 3: (BRONZE,(92,54,0))}
SLOT_ORDER    = [2, 1, 3]

def slot_x(pos):
    idx = SLOT_ORDER.index(pos)
    return W//2 - SLOT_W//2 + (idx-1)*(SLOT_W+12)

def ease_out(t):     return 1-(1-t)**3
def ease_out_back(t):
    c1=1.70158; c3=c1+1
    return 1+c3*(t-1)**3+c1*(t-1)**2

CONFETTI_COLORS = [ORANGE, GOLD, WHITE, NAVY, (255,157,108)]
random.seed(42)
particles = [{"x":random.randint(200,480),"vy":random.uniform(3.5,7.0),"vx":random.uniform(-2,2),
              "color":random.choice(CONFETTI_COLORS),"size":random.randint(3,7),
              "shape":random.randint(0,1),"y":random.randint(-20,10)} for _ in range(35)]

def make_frame(progs, confetti=None):
    img  = Image.new("RGB",(W,H),LIGHT_BG)
    draw = ImageDraw.Draw(img)
    draw_header(draw, WEEK_LABEL)
    for slot_data, prog in zip([PODIUM[0], PODIUM[1], PODIUM[2]], progs):
        medal = slot_data["medal"]
        cx = slot_x(medal) + SLOT_W//2
        bh = int(BLOCK_HEIGHTS[medal] * ease_out(min(prog,1.0)))
        bt = PODIUM_Y_BASE - bh
        if bh > 0:
            draw_rounded_rect(draw,(slot_x(medal), bt, slot_x(medal)+SLOT_W, PODIUM_Y_BASE),8,BLOCK_COLORS[medal])
        ap = max(0.0,(prog-0.7)/0.3)
        if ap > 0:
            ep = ease_out_back(min(ap,1.0))
            r  = 36 if medal==1 else 30
            cy = bt - r - 46
            draw_circle_avatar(draw, cx, cy, r, slot_data["ini"], BLOCK_COLORS[medal], ORANGE, BORDER_COLORS[medal], bw=4 if medal==1 else 3)
            draw_medal(draw, cx+r-2, cy+r-2, 10, medal, *MEDAL_COLORS[medal])
            nf = font(12, bold=True)
            nb = draw.textbbox((0,0), slot_data["name"], font=nf)
            draw.text((cx-(nb[2]-nb[0])//2, cy+r+10), slot_data["name"], font=nf, fill=NAVY)
            sf = font(17, bold=True)
            sb = draw.textbbox((0,0), slot_data["score"], font=sf)
            draw.text((cx-(sb[2]-sb[0])//2, cy+r+26), slot_data["score"], font=sf, fill=ORANGE)
    if confetti:
        for px,py,col,sz,sh in confetti:
            if sh==0: draw.ellipse([px-sz,py-sz,px+sz,py+sz],fill=col)
            else:     draw.rectangle([px-sz,py-sz//2,px+sz,py+sz//2],fill=col)
    return img

# ─────────────────────────────────────────────
# GENERATION LOGIC TRIGGER
# ─────────────────────────────────────────────
if st.button("✨ Generate Podium GIF", type="primary"):
    with st.spinner("Compiling frames... hangs tight..."):
        TOTAL = 72
        frames = []
        for f in range(TOTAL):
            t = f/(TOTAL-1)
            p2 = min(1.0, t/0.22)
            p1 = min(1.0, max(0.0,(t-0.36)/0.28))
            p3 = min(1.0, max(0.0,(t-0.18)/0.22))
            conf = None
            if t > 0.55:
                ct = (t-0.55)/0.45
                conf = []
                for p in particles:
                    py2 = p["y"]+p["vy"]*ct*60; px2 = p["x"]+p["vx"]*ct*30
                    if py2 < H-50: conf.append((int(px2),int(py2),p["color"],p["size"],p["shape"]))
            frames.append(make_frame([p2,p1,p3], confetti=conf))

        delays = [4]*(TOTAL-1) + [300]
        
        # Save into an in-memory byte buffer instead of physical drive path
        gif_buffer = io.BytesIO()
        frames[0].save(gif_buffer, format="GIF", save_all=True, append_images=frames[1:], loop=0, duration=delays, optimize=False)
        gif_buffer.seek(0)
        
        # Display preview in browser
        st.success("Ready!")
        st.image(gif_buffer, caption="Generated Preview")
        
        # Provide browser download button
        st.download_button(
            label="💾 Download GIF File",
            data=gif_buffer,
            file_name=f"klaus_podium_{WEEK_LABEL.replace(' ', '_')}.gif",
            mime="image/gif"
        )