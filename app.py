import streamlit as st
from PIL import Image, ImageDraw, ImageFont
import math, random
import io

# ─────────────────────────────────────────────
# WEB APP CONFIG & UI
# ─────────────────────────────────────────────
st.set_page_config(page_title="Klaus IQS Podium Generator", page_icon="🏆", layout="wide")
st.title("🏆 Klaus IQS Podium Generator")
st.write("Enter the weekly data below to dynamically generate your animated podium GIF (supporting standard and tiebreaker modes).")

# High-level configurations
col_config1, col_config2 = st.columns([2, 1])
with col_config1:
    WEEK_LABEL = st.text_input("Week Label", value="Week of May 26, 2026")
with col_config2:
    st.write("") # vertical spacing
    st.write("")
    TIEBREAKER = st.checkbox("⚡ Enable Tiebreaker Mode", value=True, 
                             help="When checked, creates a multi-pass animation showing tied scores first, dropping down, and revealing final rankings.")

st.markdown("---")
st.markdown("### 📊 Phase 1: Initial Round Scores")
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
    p2_score = st.text_input("Score", value="100.0", key="p2_s")

with col3:
    st.subheader("🥉 3rd Place (Right)")
    p3_name = st.text_input("Name", value="Maria", key="p3_n")
    p3_ini  = st.text_input("Initials", value="MC", max_chars=3, key="p3_i")
    p3_score = st.text_input("Score", value="100.0", key="p3_s")

# Construct Initial Podium array (ordered by final intended place medal 1, 2, 3)
PODIUM = [
    {"ini": p1_ini, "name": p1_name, "score": p1_score, "medal": 1},
    {"ini": p2_ini, "name": p2_name, "score": p2_score, "medal": 2},
    {"ini": p3_ini, "name": p3_name, "score": p3_score, "medal": 3},
]

# Conditional Tiebreaker UI Inputs
PODIUM_TIEBREAKER = []
if TIEBREAKER:
    st.markdown("---")
    st.markdown("### 🏆 Phase 2: Tiebreaker / Weighted Scores")
    st.caption("Names and initials are automatically brought down. Just enter the final breaking scores below:")
    tb_col1, tb_col2, tb_col3 = st.columns(3)
    
    with tb_col1:
        p1_tb_score = st.text_input("Jessica's Weighted Score", value="97.4", key="p1_tb_s")
    with tb_col2:
        p2_tb_score = st.text_input("Igor's Weighted Score", value="95.2", key="p2_tb_s")
    with tb_col3:
        p3_tb_score = st.text_input("Maria's Weighted Score", value="93.1", key="p3_tb_s")
        
    PODIUM_TIEBREAKER = [
        {"ini": p1_ini, "name": p1_name, "score": p1_tb_score, "medal": 1},
        {"ini": p2_ini, "name": p2_name, "score": p2_tb_score, "medal": 2},
        {"ini": p3_ini, "name": p3_name, "score": p3_tb_score, "medal": 3},
    ]

st.markdown("---")

# ─────────────────────────────────────────────
# GRAPHICS ENGINE (Constants & Helper Logic)
# ─────────────────────────────────────────────
W, H = 680, 380
NAVY     = (13,  28,  58)
NAVY2    = (26,  46,  90)
NAVY3    = (36,  56, 112)
ORANGE   = (244, 96,  12)
GOLD     = (255, 215,  0)
SILVER   = (192, 192, 192)
BRONZE   = (205, 127,  50)
WHITE    = (255, 255, 255)
LIGHT_BG = (250, 250, 252)
MUTED    = (136, 136, 136)

FONT_REG  = "arial.ttf"
FONT_BOLD = "arialbd.ttf"

def font(size, bold=False):
    try:    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)
    except: return ImageFont.load_default()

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
    draw.ellipse([cx-r,    cy-r,    cx+r,    cy+r   ], fill=bg)
    f  = font(int(r*0.55), bold=True)
    bb = draw.textbbox((0,0), initials, font=f)
    draw.text((cx-(bb[2]-bb[0])//2, cy-(bb[3]-bb[1])//2-1), initials, font=f, fill=text_col)

def draw_medal(draw, cx, cy, r, num, bg, fg):
    draw.ellipse([cx-r-2, cy-r-2, cx+r+2, cy+r+2], fill=WHITE)
    draw.ellipse([cx-r,   cy-r,   cx+r,   cy+r  ], fill=bg)
    f  = font(int(r*0.9), bold=True)
    bb = draw.textbbox((0,0), str(num), font=f)
    draw.text((cx-(bb[2]-bb[0])//2, cy-(bb[3]-bb[1])//2-1), str(num), font=f, fill=fg)

def draw_header(draw, week_label, subtitle=None):
    label = "KLAUS IQS PODIUM"
    fl    = font(11, bold=True)
    bb    = draw.textbbox((0,0), label, font=fl)
    lw    = bb[2]-bb[0]; lx = W//2 - lw//2
    for dx in [-20, lw+20]:
        draw.ellipse([lx+dx-5, 13, lx+dx+5, 23], fill=ORANGE)
    draw.text((lx, 12), label, font=fl, fill=ORANGE)
    ft  = font(19, bold=True)
    bb2 = draw.textbbox((0,0), week_label, font=ft)
    draw.text(((W-(bb2[2]-bb2[0]))//2, 32), week_label, font=ft, fill=NAVY)
    sub = subtitle if subtitle else "Support Team · Quality Scores"
    fw  = font(12)
    bb3 = draw.textbbox((0,0), sub, font=fw)
    draw.text(((W-(bb3[2]-bb3[0]))//2, 58), sub, font=fw, fill=MUTED)

SLOT_W        = 160
PODIUM_Y_BASE = 340
BLOCK_HEIGHTS = {1: 130, 2: 100, 3: 75}
BLOCK_COLORS  = {1: NAVY,  2: NAVY2,  3: NAVY3}
BORDER_COLORS = {1: GOLD,  2: ORANGE, 3: ORANGE}
MEDAL_COLORS  = {1: (GOLD,(122,96,0)), 2: (SILVER,(85,85,85)), 3: (BRONZE,(92,54,0))}
SLOT_ORDER    = [2, 1, 3]

def slot_x(final_place):
    idx = SLOT_ORDER.index(final_place)
    return W//2 - SLOT_W//2 + (idx-1)*(SLOT_W+12)

def ease_out(t):      return 1-(1-t)**3
def ease_out_back(t):
    c1=1.70158; c3=c1+1
    return 1+c3*(t-1)**3+c1*(t-1)**2

CONFETTI_COLORS = [ORANGE, GOLD, WHITE, NAVY, (255,157,108)]
random.seed(42)
particles = [{"x":random.randint(200,480),"vy":random.uniform(3.5,7.0),
              "vx":random.uniform(-2,2),"color":random.choice(CONFETTI_COLORS),
              "size":random.randint(3,7),"shape":random.randint(0,1),
              "y":random.randint(-20,10)} for _ in range(35)]

def compute_tied_medals(podium):
    sorted_p = sorted(podium, key=lambda x: float(x["score"]), reverse=True)
    tied_rank = {}
    current_rank = 1
    for i, p in enumerate(sorted_p):
        if i == 0:
            tied_rank[p["medal"]] = current_rank
        else:
            if float(p["score"]) == float(sorted_p[i-1]["score"]):
                tied_rank[p["medal"]] = tied_rank[sorted_p[i-1]["medal"]]
            else:
                current_rank = i + 1
                tied_rank[p["medal"]] = current_rank
    return tied_rank

RISE_WINDOWS = {
    1: (0.05, 0.40),
    2: (0.30, 0.65),
    3: (0.55, 0.90),
}

def rise_prog(t, win_start, win_end):
    if t < win_start: return 0.0
    if t > win_end:   return 1.0
    return (t - win_start) / (win_end - win_start)

TOTAL_FRAMES   = 90
HOLD_FRAMES    = 40
DROP_FRAMES    = 18
CONFETTI_START = 0.60

def make_frame(t, podium_data, tied_medals, bar_heights, confetti_on=False, subtitle=None):
    img  = Image.new("RGB",(W,H),LIGHT_BG)
    draw = ImageDraw.Draw(img)
    draw_header(draw, WEEK_LABEL, subtitle)

    for person in podium_data:
        final_m = person["medal"]
        tied_m  = tied_medals[final_m]

        ws, we  = RISE_WINDOWS[tied_m]
        prog    = rise_prog(t, ws, we)

        target_h = bar_heights[tied_m]
        bh       = int(target_h * ease_out(min(prog, 1.0)))
        cx       = slot_x(final_m) + SLOT_W//2
        bt       = PODIUM_Y_BASE - bh

        if bh > 0:
            draw_rounded_rect(draw,
                (slot_x(final_m), bt, slot_x(final_m)+SLOT_W, PODIUM_Y_BASE),
                8, BLOCK_COLORS[final_m])

        ap = max(0.0, (prog-0.7)/0.3)
        if ap > 0:
            r  = 36 if tied_m == 1 else 30
            cy = bt - r - 46
            draw_circle_avatar(draw, cx, cy, r,
                               person["ini"],
                               BLOCK_COLORS[final_m], ORANGE,
                               BORDER_COLORS[final_m],
                               bw=4 if tied_m==1 else 3)
            draw_medal(draw, cx+r-2, cy+r-2, 10,
                       tied_m,
                       *MEDAL_COLORS[tied_m])
            nf = font(12, bold=True)
            nb = draw.textbbox((0,0), person["name"], font=nf)
            draw.text((cx-(nb[2]-nb[0])//2, cy+r+10), person["name"], font=nf, fill=NAVY)
            sf = font(17, bold=True)
            sb = draw.textbbox((0,0), person["score"], font=sf)
            draw.text((cx-(sb[2]-sb[0])//2, cy+r+26), person["score"], font=sf, fill=ORANGE)

    if confetti_on and t > CONFETTI_START:
        ct = (t - CONFETTI_START) / (1.0 - CONFETTI_START)
        for p in particles:
            py2 = p["y"] + p["vy"] * ct * 60
            px2 = p["x"] + p["vx"] * ct * 30
            if py2 < H - 50:
                if p["shape"]==0: draw.ellipse([px2-p["size"],py2-p["size"],px2+p["size"],py2+p["size"]],fill=p["color"])
                else:             draw.rectangle([px2-p["size"],py2-p["size"]//2,px2+p["size"],py2+p["size"]//2],fill=p["color"])

    return img

def make_drop_frame(drop_t, podium_data, tied_medals, bar_heights, subtitle=None):
    img  = Image.new("RGB",(W,H),LIGHT_BG)
    draw = ImageDraw.Draw(img)
    draw_header(draw, WEEK_LABEL, subtitle)
    prog = 1.0 - ease_out(drop_t)
    for person in podium_data:
        final_m  = person["medal"]
        tied_m   = tied_medals[final_m]
        target_h = bar_heights[tied_m]
        bh       = int(target_h * prog)
        if bh > 0:
            bt = PODIUM_Y_BASE - bh
            draw_rounded_rect(draw,
                (slot_x(final_m), bt, slot_x(final_m)+SLOT_W, PODIUM_Y_BASE),
                8, BLOCK_COLORS[final_m])
        if prog > 0.5:
            r  = 36 if tied_m == 1 else 30
            bt2 = PODIUM_Y_BASE - int(target_h * prog)
            cy  = bt2 - r - 46
            draw_circle_avatar(draw, slot_x(final_m)+SLOT_W//2, cy, r,
                               person["ini"], BLOCK_COLORS[final_m], ORANGE,
                               BORDER_COLORS[final_m], bw=4 if tied_m==1 else 3)
            draw_medal(draw, slot_x(final_m)+SLOT_W//2+r-2, cy+r-2, 10,
                       tied_m, *MEDAL_COLORS[tied_m])
    return img

# ─────────────────────────────────────────────
# RENDER TRIGGER
# ─────────────────────────────────────────────
if st.button("✨ Generate Podium GIF", type="primary"):
    with st.spinner("Compiling high-fidelity animation sequences... please hold..."):
        all_frames = []
        all_delays = []

        if not TIEBREAKER:
            # Standard Mode Sequence
            tied = {p["medal"]: p["medal"] for p in PODIUM}
            for f in range(TOTAL_FRAMES):
                t = f / (TOTAL_FRAMES - 1)
                all_frames.append(make_frame(t, PODIUM, tied, BLOCK_HEIGHTS,
                                             confetti_on=True, subtitle=None))
            all_delays = [40] * (TOTAL_FRAMES - 1) + [300]

        else:
            # Tiebreaker Animation Logic (Multi-Pass Sequential Compile)
            tied_p1 = compute_tied_medals(PODIUM)
            unique_tied = set(tied_p1.values())
            p1_bar_heights = {}
            for final_m, tied_m in tied_p1.items():
                p1_bar_heights[tied_m] = BLOCK_HEIGHTS[tied_m]
            
            min_tied_rank = min(unique_tied)
            shared_height = BLOCK_HEIGHTS[min_tied_rank]
            for tm in unique_tied:
                p1_bar_heights[tm] = shared_height

            # 1. Pass 1 Animation
            for f in range(TOTAL_FRAMES):
                t = f / (TOTAL_FRAMES - 1)
                all_frames.append(make_frame(t, PODIUM, tied_p1, p1_bar_heights,
                                             confetti_on=False,
                                             subtitle="📊 Tiebreaker — Initial Scores"))
            all_delays += [40] * TOTAL_FRAMES

            # 2. Frame Freeze Hold
            for _ in range(HOLD_FRAMES):
                all_frames.append(all_frames[-1])
            all_delays += [80] * HOLD_FRAMES

            # 3. Drop Transition Down
            for f in range(DROP_FRAMES):
                dt = f / (DROP_FRAMES - 1)
                all_frames.append(make_drop_frame(dt, PODIUM, tied_p1, p1_bar_heights,
                                                  subtitle="📊 Tiebreaker — Initial Scores"))
            all_delays += [25] * DROP_FRAMES

            # 4. Pass 2 Final Reveals Animation
            tied_p2 = {p["medal"]: p["medal"] for p in PODIUM_TIEBREAKER}
            for f in range(TOTAL_FRAMES):
                t = f / (TOTAL_FRAMES - 1)
                all_frames.append(make_frame(t, PODIUM_TIEBREAKER, tied_p2, BLOCK_HEIGHTS,
                                             confetti_on=True,
                                             subtitle="🏆 Tiebreaker — Weighted Scores"))
            all_delays += [40] * (TOTAL_FRAMES - 1) + [400]

        # ─────────────────────────────────────────────
        # COMPILE TO IN-MEMORY BUFFER & RENDER UI
        # ─────────────────────────────────────────────
        gif_buffer = io.BytesIO()
        all_frames[0].save(
            gif_buffer, format="GIF", save_all=True, append_images=all_frames[1:],
            loop=0, duration=all_delays, optimize=False
        )
        gif_buffer.seek(0)
        
        st.success(f"Successfully processed {len(all_frames)} frames!")
        st.image(gif_buffer, caption="Generated Preview Loop")
        
        # Download handler
        clean_filename = f"klaus_podium_{WEEK_LABEL.replace(' ', '_')}.gif"
        st.download_button(
            label="💾 Download GIF File",
            data=gif_buffer,
            file_name=clean_filename,
            mime="image/gif"
        )
