import pygame
import sys
import math

# ── Configuración ──────────────────────────────────────────────────────────────
W, H = 980, 560
FPS  = 60

BG        = (13,  13,  20)
PANEL     = (22,  22,  35)
BORDER    = (45,  45,  70)
ACCENT    = (80, 200, 255)
ACCENT2   = (255, 100, 180)
NEUTRAL   = (60,  60,  90)
WHITE     = (220, 220, 240)
GRAY      = (120, 120, 150)
GREEN     = (60,  220, 120)
RED       = (255,  70,  70)
YELLOW    = (255, 210,  60)
GRAYH     = (20, 20, 20)

STATE_IDLE = 0        # esperando
STATE_READY = 1       # ventana F1
STATE_RECORDING = 2   # grabando inputs
STATE_REPLAY = 3      # usuario replica
STATE_RESULT = 4      # resultado final

# ── Helpers ────────────────────────────────────────────────────────────────────
def draw_panel(surf, rect, radius=14):
    s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.rect(s, (*PANEL, 230), (0, 0, rect.w, rect.h), border_radius=radius)
    pygame.draw.rect(s, (*BORDER, 180), (0, 0, rect.w, rect.h), 2, border_radius=radius)
    surf.blit(s, rect.topleft)


def draw_stick(surf, cx, cy, r, sx, sy, color=ACCENT):
    """Dibuja el pad circular y la posición del stick."""
    # fondo del pad
    pygame.draw.circle(surf, NEUTRAL, (cx, cy), r)
    pygame.draw.circle(surf, BORDER,  (cx, cy), r, 2)
    # cruz guía
    pygame.draw.line(surf, BORDER, (cx - r, cy), (cx + r, cy), 1)
    pygame.draw.line(surf, BORDER, (cx, cy - r), (cx, cy + r), 1)
    # zona muerta
    pygame.draw.circle(surf, BORDER, (cx, cy), 8, 1)
    # punto del stick
    dot_x = int(cx + sx * (r - 12))
    dot_y = int(cy + sy * (r - 12))
    # línea desde el centro al punto
    pygame.draw.line(surf, (*color, 140), (cx, cy), (dot_x, dot_y), 3)
    pygame.draw.circle(surf, color, (dot_x, dot_y), 11)
    pygame.draw.circle(surf, WHITE, (dot_x, dot_y), 11, 2)


def draw_trigger(surf, x, y, w, h, value, label, color=ACCENT):
    """Barra vertical para trigger (0.0 → 1.0)."""
    pygame.draw.rect(surf, NEUTRAL, (x, y, w, h), border_radius=6)
    fill = int(value * h)
    if fill > 0:
        pygame.draw.rect(surf, color, (x, y + h - fill, w, fill), border_radius=6)
    pygame.draw.rect(surf, BORDER, (x, y, w, h), 2, border_radius=6)
    font_s = pygame.font.SysFont("consolas", 13)
    lbl = font_s.render(label, True, GRAY)
    surf.blit(lbl, (x + w // 2 - lbl.get_width() // 2, y + h + 6))
    pct = font_s.render(f"{int(value*100)}%", True, WHITE)
    surf.blit(pct, (x + w // 2 - pct.get_width() // 2, y - 18))

def draw_rounded_button(surf, cx, cy, ancho, alto, pressed, label, color=ACCENT2):
    # Calcular rectángulo desde el centro
    x = cx - ancho // 2
    y = cy - alto // 2
    rect = (x, y, ancho, alto)
    
    # Color según estado (igual que draw_button)
    c = color if pressed else NEUTRAL
    
    # Dibujar rectángulo relleno con esquinas redondeadas
    pygame.draw.rect(surf, c, rect, border_radius=8)
    
    # Dibujar borde (igual que draw_button: si presionado borde blanco, si no gris)
    pygame.draw.rect(surf, BORDER if not pressed else WHITE, rect, 2, border_radius=8)
    
    # Renderizar texto (igual que draw_button)
    font_s = pygame.font.SysFont("consolas", 14, bold=True)
    lbl = font_s.render(label, True, WHITE if pressed else GRAY)
    
    # Centrar texto en el botón
    surf.blit(lbl, (cx - lbl.get_width() // 2, cy - lbl.get_height() // 2))

def draw_button(surf, cx, cy, r, pressed, label, color=ACCENT2):
    c = color if pressed else NEUTRAL
    pygame.draw.circle(surf, c, (cx, cy), r)
    pygame.draw.circle(surf, BORDER if not pressed else WHITE, (cx, cy), r, 2)
    font_s = pygame.font.SysFont("consolas", 14, bold=True)
    lbl = font_s.render(label, True, WHITE if pressed else GRAY)
    surf.blit(lbl, (cx - lbl.get_width() // 2, cy - lbl.get_height() // 2))


def draw_dpad(surf, cx, cy, size, hat):
    hx, hy = hat
    arrows = {
        "▲": (0,  1), "▼": (0, -1),
        "◀": (-1, 0), "▶": (1,  0),
    }
    positions = {
        "▲": (cx,        cy - size),
        "▼": (cx,        cy + size),
        "◀": (cx - size, cy),
        "▶": (cx + size, cy),
    }
    for sym, (dx, dy) in arrows.items():
        pressed = (hx == dx and hy == dy)
        bx, by = positions[sym]
        s2 = size // 2 - 2
        col = ACCENT if pressed else NEUTRAL
        pygame.draw.rect(surf, col, (bx - s2, by - s2, s2*2, s2*2), border_radius=5)
        pygame.draw.rect(surf, BORDER, (bx - s2, by - s2, s2*2, s2*2), 2, border_radius=5)
        font_s = pygame.font.SysFont("segoe ui symbol", 14)
        t = font_s.render(sym, True, WHITE if pressed else GRAY)
        surf.blit(t, (bx - t.get_width()//2, by - t.get_height()//2))
    # centro
    pygame.draw.rect(surf, BORDER, (cx - size//2 + 1, cy - size//2 + 1,
                                     size - 2, size - 2), border_radius=3)


def label(surf, text, x, y, color=GRAY, size=13, bold=False):
    f = pygame.font.SysFont("consolas", size, bold=bold)
    t = f.render(text, True, color)
    surf.blit(t, (x, y))

def draw_overlay(screen, text_lines):
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))

    box = pygame.Rect(W//2 - 260, H//2 - 100, 520, 200)
    pygame.draw.rect(screen, PANEL, box, border_radius=12)
    pygame.draw.rect(screen, BORDER, box, 2, border_radius=12)

    start_y = box.y + 50

    for i, line in enumerate(text_lines):
        x_offset = 0

        # calcular ancho total para centrar
        total_width = 0
        rendered_parts = []

        for text, color, bold in line:
            font = pygame.font.SysFont("consolas", 20, bold=bold)
            surf = font.render(text, True, color)
            rendered_parts.append(surf)
            total_width += surf.get_width()

        x = box.centerx - total_width // 2
        y = start_y + i * 40

        # dibujar cada segmento
        for surf in rendered_parts:
            screen.blit(surf, (x, y))
            x += surf.get_width()

# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    pygame.init()
    pygame.joystick.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Input Trainer")
    clock  = pygame.time.Clock()
    btn_pressed = False

    joy = None

    btn_rect = pygame.Rect(50, 475, 76, 30)

    state = STATE_IDLE
    recorded_inputs = []
    player_inputs = []

    font_title = pygame.font.SysFont("consolas", 22, bold=True)
    font_info  = pygame.font.SysFont("consolas", 14)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                pygame.quit(); sys.exit()
            if event.type == pygame.JOYDEVICEADDED:
                joy = pygame.joystick.Joystick(event.device_index)
            if event.type == pygame.JOYDEVICEREMOVED:
                joy = None
            if event.type == pygame.MOUSEBUTTONDOWN:
                if btn_rect.collidepoint(event.pos):
                    print("funciona")
                    state = STATE_READY
                    btn_pressed = True
            if event.type == pygame.KEYDOWN:
                if state == STATE_READY and event.key == pygame.K_F1:
                    recorded_inputs = []
                    state = STATE_RECORDING

                elif state == STATE_RECORDING and event.key == pygame.K_F2:
                    player_inputs = []
                    state = STATE_REPLAY

                elif state == STATE_REPLAY and event.key == pygame.K_F12:
                    state = STATE_RESULT

        # Si no hay joystick todavía, intentar conectar
        if joy is None and pygame.joystick.get_count() > 0:
            joy = pygame.joystick.Joystick(0)

        screen.fill(BG)

        # ── Header ────────────────────────────────────────────────────────────
        title = font_title.render("INPUT TRAINER", True, ACCENT)
        screen.blit(title, (W//2 - title.get_width()//2, 16))

        if joy is None:
            msg = font_info.render("No se detectó ningún joystick. Conecta uno.\n Si no se visualiza reinicia el programa.", True, YELLOW)
            screen.blit(msg, (W//2 - msg.get_width()//2, H//2))
            pygame.display.flip()
            clock.tick(FPS)
            continue

        # ── Leer ejes ─────────────────────────────────────────────────────────
        num_axes    = joy.get_numaxes()
        num_buttons = joy.get_numbuttons()
        num_hats    = joy.get_numhats()

        lx = joy.get_axis(0) if num_axes > 0 else 0.0
        ly = joy.get_axis(1) if num_axes > 1 else 0.0
        rx = joy.get_axis(2) if num_axes > 2 else 0.0
        ry = joy.get_axis(3) if num_axes > 3 else 0.0

        # Triggers: eje 4 (LT) y 5 (RT) suelen ir de -1 a 1 → normalizamos
        lt_raw = joy.get_axis(4) if num_axes > 4 else -1.0
        rt_raw = joy.get_axis(5) if num_axes > 5 else -1.0
        lt = (lt_raw + 1) / 2   # 0.0 → 1.0
        rt = (rt_raw + 1) / 2

        hat = joy.get_hat(0) if num_hats > 0 else (0, 0)
        btns = [joy.get_button(i) for i in range(min(num_buttons, 14))]

        current_input = tuple(btns)
        if state == STATE_RECORDING:
            recorded_inputs.append(current_input)
        elif state == STATE_REPLAY:
            player_inputs.append(current_input)

        # ─── Panel izquierdo: stick izquierdo + LT ────────────────────────────
        left_rect = pygame.Rect(30, 55, 260, 280)
        L_rect = pygame.Rect(360, 55, 260, 280)
        draw_panel(screen, left_rect)
        label(screen, "STICK IZQUIERDO", left_rect.x + 10, left_rect.y + 10, ACCENT, 13, True)
        draw_stick(screen, left_rect.centerx + 20, left_rect.centery + 20, 90, lx, ly, ACCENT)
        label(screen, f"X: {lx:+.3f}", left_rect.x + 14, left_rect.bottom - 55, WHITE, 13)
        label(screen, f"Y: {ly:+.3f}", left_rect.x + 14, left_rect.bottom - 36, WHITE, 13)
        
        for idx, sym, bx, by in [(8, "L3", L_rect.x-100, L_rect.y+30)]:
            pressed = btns[idx] if idx < len(btns) else False
            draw_button(screen, bx, by, 18, pressed, sym, ACCENT)

        draw_trigger(screen, left_rect.right + 10, 80, 36, 200, lt, "LT", ACCENT)

        # ─── Panel central: botones de cara + D-pad ───────────────────────────
        mid_rect = pygame.Rect(360, 55, 260, 280)
        draw_panel(screen, mid_rect)
        label(screen, "BOTONES", mid_rect.x + 10, mid_rect.y + 10, ACCENT2, 13, True)

        # Botones ABXY (índices 0-3 en Xbox) o Cruz/Círculo/Cuadrado/Triángulo
        btn_defs = [
            (0, "A",  GREEN,   mid_rect.centerx + 0, mid_rect.y + 120),
            (1, "B",  RED,     mid_rect.centerx + 35, mid_rect.y +  85),
            (2, "X",  ACCENT,  mid_rect.centerx - 35, mid_rect.y +  85),
            (3, "Y",  YELLOW,  mid_rect.centerx + 0, mid_rect.y +  50),
        ]
        for idx, sym, col, bx, by in btn_defs:
            pressed = btns[idx] if idx < len(btns) else False
            draw_button(screen, bx, by, 20, pressed, sym, col)

        # Botones de hombro LB / RB (4, 5)
        for idx, sym, bx, by in [(4, "LB", mid_rect.x+40, mid_rect.y+55),
                                   (5, "RB", mid_rect.x + 225, mid_rect.y+55)]:
            pressed = btns[idx] if idx < len(btns) else False
            draw_button(screen, bx, by, 18, pressed, sym, ACCENT2)

        # Select / Start / Home (6, 7, 10)
        for idx, sym, bx, by in [(6, "SEL/-", mid_rect.x+70, mid_rect.y+160),
                                   (7, "STA/+", mid_rect.x+70, mid_rect.y+230),
                                   (10, "HOME",   mid_rect.x+70,    mid_rect.y+195)]:
            pressed = btns[idx] if idx < len(btns) else False
            draw_rounded_button(screen, bx, by, 60, 28, pressed, sym, GRAY)

        # D-pad
        draw_dpad(screen, mid_rect.centerx + 60, mid_rect.y + 200, 30, hat)
        label(screen, "D-PAD", mid_rect.x + 34, mid_rect.y + 258, GRAY, 12)

        # ─── Panel derecho: stick derecho + RT ───────────────────────────────
        r_rect = pygame.Rect(360, 55, 260, 280)
        right_rect = pygame.Rect(690, 55, 260, 280)
        draw_panel(screen, right_rect)
        label(screen, "STICK DERECHO", right_rect.x + 10, right_rect.y + 10, ACCENT, 13, True)
        draw_stick(screen, right_rect.centerx + 20, right_rect.centery + 20, 90, rx, ry, ACCENT)
        label(screen, f"X: {rx:+.3f}", right_rect.x + 14, right_rect.bottom - 55, WHITE, 13)
        label(screen, f"Y: {ry:+.3f}", right_rect.x + 14, right_rect.bottom - 36, WHITE, 13)

        for idx, sym, bx, by in [(9, "R3", r_rect.x+560, r_rect.y+30)]:
            pressed = btns[idx] if idx < len(btns) else False
            draw_button(screen, bx, by, 18, pressed, sym, ACCENT2)

        draw_trigger(screen, right_rect.x-45, 80, 36, 200, rt, "RT", ACCENT2)

        # ─── Panel inferior: todos los ejes raw + botones extra ───────────────
        bottom_rect = pygame.Rect(30, 355, 920, 80)
        draw_panel(screen, bottom_rect)
        label(screen, "EJES RAW", bottom_rect.x + 12, bottom_rect.y + 10, ACCENT, 13, True)

        bar_w, bar_h = 120, 14
        for i in range(min(num_axes, 8)):
            val = joy.get_axis(i)
            bx  = bottom_rect.x + 16 + i * (bar_w + 16)
            by  = bottom_rect.y + 35
            # fondo
            pygame.draw.rect(screen, NEUTRAL, (bx, by, bar_w, bar_h), border_radius=4)
            # relleno desde el centro
            mid_x = bx + bar_w // 2
            fill  = int(val * (bar_w // 2))
            if fill > 0:
                pygame.draw.rect(screen, ACCENT,  (mid_x, by, fill, bar_h), border_radius=4)
            elif fill < 0:
                pygame.draw.rect(screen, ACCENT2, (mid_x + fill, by, -fill, bar_h), border_radius=4)
            pygame.draw.line(screen, WHITE, (mid_x, by), (mid_x, by + bar_h), 1)
            pygame.draw.rect(screen, BORDER, (bx, by, bar_w, bar_h), 1, border_radius=4)
            label(screen, f"A{i}: {val:+.2f}", bx, by + bar_h + 4, GRAY, 11)

        # ─── HUD: Botones para iniciar el training ───────────────
        btm_HUD_rect = pygame.Rect(30, 445, 920, 80)
        draw_panel(screen, btm_HUD_rect)
        label(screen, "PRUEBA", btm_HUD_rect.x + 12, btm_HUD_rect.y + 10, ACCENT, 13, True)

        # Botón iniciar
        btn_rect = pygame.Rect(btm_HUD_rect.x + 20, btm_HUD_rect.y + 30, 84, 30)

        color_btn = (160,160,180) if btn_pressed else GRAY
        pygame.draw.rect(screen, color_btn, btn_rect, border_radius=6)
        pygame.draw.rect(screen, BORDER, btn_rect, 2, border_radius=6)

        if state == STATE_RECORDING:
            btn_text = "TRACKING"
            label(screen, btn_text, btn_rect.x + 10, btn_rect.y + 7, GRAYH, 15, True)
        else:
            btn_text = "INICIAR"
            label(screen, btn_text, btn_rect.x + 15, btn_rect.y + 7, GRAYH, 15, True)

        


        # ── Info del dispositivo ──────────────────────────────────────────────
        info_txt = f"  {joy.get_name()}   |   Ejes: {num_axes}   Botones: {num_buttons}   Hats: {num_hats}   |   ESC para salir"
        info = font_info.render(info_txt, True, GRAY)
        screen.blit(info, (W//2 - info.get_width()//2, H - 22))

        if state == STATE_READY:
            draw_overlay(screen, [
                [("Presiona ", WHITE, False), ("F1", GREEN, True), (" para empezar a leer", WHITE, False)],
                [("Una vez terminado, presiona ", WHITE, False), ("F2", RED, True)]
            ])

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()