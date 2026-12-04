"""ドパガキ仕様の電卓（横長・高視認性レイアウト）。

四則演算 + 科学関数ロジックは calculator.py、このファイルは刺激撒き散らし
つつ「見やすさ」を優先した UI 層。Run with `uv run flet run`.
"""

import asyncio
import random
import subprocess
import time

import flet as ft

from calculator import SYMBOL_TO_OP, Calculator

# macOS system sounds, fired non-blocking for maximum stimulus.
SOUND_DIR = "/System/Library/Sounds"
SOUND_PATHS = {
    "digit": f"{SOUND_DIR}/Tink.aiff",
    "operator": f"{SOUND_DIR}/Pop.aiff",
    "function": f"{SOUND_DIR}/Ping.aiff",
    "equals": f"{SOUND_DIR}/Hero.aiff",
    "clear": f"{SOUND_DIR}/Funk.aiff",
    "combo": f"{SOUND_DIR}/Glass.aiff",
}
_last_sound_at = {"t": 0.0}


def play_sound(name: str) -> None:
    """Best-effort system sound; throttled so mashing doesn't spawn a choir."""
    now = time.monotonic()
    if now - _last_sound_at["t"] < 0.07:
        return
    _last_sound_at["t"] = now
    path = SOUND_PATHS.get(name)
    if not path:
        return
    try:
        subprocess.Popen(
            ["afplay", path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass

WINDOW_W, WINDOW_H = 920, 660
COMBO_WINDOW = 1.5   # seconds between presses that still build a combo
COMBO_LINGER = 2.0   # seconds the callout stays after the last press

EMOJIS = ["🔥", "✨", "💯", "🎉", "😻", "🍌", "⚡", "🌈", "💥", "🦄", "👑", "🫧"]

PRAISES = [
    "すごい！",
    "神！",
    "エモい！",
    "脳汁ぶぅっ！",
    "天才かも",
    "それな！",
    "最高！",
    "鳥肌！",
    "ノリノリ！",
    "イケてる！",
]

# Scientific key pad, left card.
FUNC_GRID: list[tuple[list[str], list[int]]] = [
    (["MC", "MR", "M+", "M−"], [1, 1, 1, 1]),
    (["sin", "cos", "tan", "DEG"], [1, 1, 1, 1]),
    (["ln", "log", "x²", "√"], [1, 1, 1, 1]),
    (["π", "e", "^", "n!"], [1, 1, 1, 1]),
]

# Main numeric key pad, right card.
KEYPAD_GRID: list[tuple[list[str], list[int]]] = [
    (["C", "±", "%", "÷"], [1, 1, 1, 1]),
    (["7", "8", "9", "×"], [1, 1, 1, 1]),
    (["4", "5", "6", "−"], [1, 1, 1, 1]),
    (["1", "2", "3", "+"], [1, 1, 1, 1]),
    (["0", ".", "="], [2, 1, 1]),
]

GRID = KEYPAD_GRID  # kept for compatibility with tests / callers

FUNCTION_LABELS = {"sin", "cos", "tan", "ln", "log", "√", "x²", "n!", "π", "e"}

MEMORY_LABELS = {"MC", "MR", "M+", "M−"}

KEY_MAP = {
    "enter": "=",
    "+": "+",
    "-": "−",
    "*": "×",
    "/": "÷",
    "^": "^",
    ".": ".",
    "backspace": "⌫",
    "escape": "C",
}

# Category colours: high-contrast and consistent so the eye can group keys.
CATEGORY_COLORS = {
    "digit": ("#26262E", "#FFFFFF"),
    "operator": ("#FF5A1F", "#FFFFFF"),
    "function": ("#5B2EE5", "#FFFFFF"),
    "memory": ("#6A1B9A", "#FFFFFF"),
    "utility": ("#3A3A44", "#FFFFFF"),
    "clear": ("#D32F2F", "#FFFFFF"),
    "angle": ("#00897B", "#FFFFFF"),
    "equals": ("#E53888", "#FFFFFF"),
}


def hsv_hex(hue: float, saturation: float = 0.9, value: float = 1.0) -> str:
    """HSV (hue in degrees) → "#RRGGBB"."""
    hue %= 360
    chroma = value * saturation
    x = chroma * (1 - abs((hue / 60) % 2 - 1))
    m = value - chroma
    sector = int(hue // 60)
    r, g, b = [(chroma, x, 0), (x, chroma, 0), (0, chroma, x),
               (0, x, chroma), (x, 0, chroma), (chroma, 0, x)][sector]
    return "#%02X%02X%02X" % (
        int((r + m) * 255),
        int((g + m) * 255),
        int((b + m) * 255),
    )


def neon_color() -> str:
    return hsv_hex(random.random() * 360, 0.85, 1.0)


def neon_gradient(hue: float) -> ft.LinearGradient:
    return ft.LinearGradient(
        begin=ft.Alignment(-1, -1),
        end=ft.Alignment(1, 1),
        colors=[hsv_hex(hue, 0.8, 0.36), hsv_hex(hue + 70, 0.8, 0.29), hsv_hex(hue + 150, 0.8, 0.4)],
    )


def button_colors(label: str) -> tuple[str, str]:
    """(bgcolor, fgcolor) by key category — never random per button."""
    if label == "=":
        return CATEGORY_COLORS["equals"]
    if label == "C":
        return CATEGORY_COLORS["clear"]
    if label == "DEG":
        return CATEGORY_COLORS["angle"]
    if label in MEMORY_LABELS:
        return CATEGORY_COLORS["memory"]
    if label in SYMBOL_TO_OP:
        return CATEGORY_COLORS["operator"]
    if label in FUNCTION_LABELS:
        return CATEGORY_COLORS["function"]
    if label in ("±", "%"):
        return CATEGORY_COLORS["utility"]
    return CATEGORY_COLORS["digit"]


async def float_up(layer: ft.Stack, emoji: str, x: float, y: float) -> None:
    """One emoji drifting up and fading out."""
    particle = ft.Container(
        content=ft.Text(emoji, size=random.randint(20, 44)),
        left=x,
        top=y,
        opacity=1.0,
    )
    layer.controls.append(particle)
    layer.update()
    steps = random.randint(10, 16)
    rise = random.randint(16, 28)
    drift = random.choice([-1, 1]) * random.randint(4, 14)
    try:
        for _ in range(steps):
            particle.top -= rise
            particle.left += drift
            particle.opacity = max(0.0, particle.opacity - 1 / steps)
            particle.update()
            await asyncio.sleep(0.045)
    finally:
        try:
            if particle in layer.controls:
                layer.controls.remove(particle)
                layer.update()
        except Exception:
            pass


async def burst(layer: ft.Stack, count: int, power: float = 1.0) -> None:
    """Spray `count` emojis upward from the lower half of the screen."""
    await asyncio.gather(
        *[
            float_up(
                layer,
                random.choice(EMOJIS),
                random.uniform(10, WINDOW_W - 60),
                random.uniform(WINDOW_H * 0.4, WINDOW_H - 120),
            )
            for _ in range(max(1, int(count * power)))
        ]
    )


async def confetti_rain(layer: ft.Stack, count: int = 44) -> None:
    """Emoji storm for the "=" celebration."""
    parts = []
    for _ in range(count):
        part = ft.Container(
            content=ft.Text(random.choice(EMOJIS), size=random.randint(18, 40)),
            left=random.uniform(0, WINDOW_W - 50),
            top=-50 - random.uniform(0, 500),
        )
        layer.controls.append(part)
        parts.append(part)
    layer.update()
    try:
        for _ in range(48):
            for part in parts:
                part.top += random.uniform(12, 26)
                part.left += random.uniform(-5, 5)
            layer.update()
            await asyncio.sleep(0.04)
    finally:
        for part in parts:
            if part in layer.controls:
                layer.controls.remove(part)
        layer.update()


async def shake(target: ft.Control, frames: int = 8) -> None:
    """Jitter `target` to sell the impact."""
    for _ in range(frames):
        target.offset = ft.Offset(
            random.uniform(-0.02, 0.02), random.uniform(-0.012, 0.012)
        )
        target.update()
        await asyncio.sleep(0.05)
    target.offset = ft.Offset(0, 0)
    target.update()


async def hype(banner: ft.Text, message: str) -> None:
    """Pop a praise phrase at the top, then hide it."""
    banner.value = message
    banner.visible = True
    banner.scale = 0.3
    banner.animate_scale = ft.Animation(260, ft.AnimationCurve.BACK)
    banner.update()
    await asyncio.sleep(0.05)
    banner.scale = 1.15
    banner.update()
    await asyncio.sleep(1.0)
    banner.visible = False
    banner.update()


async def flash(layer: ft.Stack) -> None:
    """Full-screen white pop for clear/error moments."""
    sheet = ft.Container(expand=True, bgcolor="#FFFFFF", opacity=0.55)
    layer.controls.append(sheet)
    layer.update()
    try:
        for step in range(6):
            sheet.opacity = 0.55 * (1 - (step + 1) / 6)
            sheet.update()
            await asyncio.sleep(0.04)
    finally:
        if sheet in layer.controls:
            layer.controls.remove(sheet)
            layer.update()


async def pulse(button: ft.Button, base_color: str) -> None:
    """Flash the pressed key white, then restore its category colour."""
    button.bgcolor = "#FFFFFF"
    button.update()
    await asyncio.sleep(0.05)
    button.bgcolor = base_color
    button.update()


async def combo_drop(bar: ft.Container) -> None:
    """Yank the combo callout down from above with a bounce."""
    bar.offset = ft.Offset(0, -4)
    bar.animate_offset = ft.Animation(1, ft.AnimationCurve.LINEAR)
    bar.visible = True
    bar.update()
    await asyncio.sleep(0.03)
    bar.animate_offset = ft.Animation(420, ft.AnimationCurve.BOUNCE_OUT)
    bar.offset = ft.Offset(0, 0)
    bar.update()


def build_grid(
    grid: list[tuple[list[str], list[int]]],
    on_press,
    on_hover,
    buttons: dict[str, ft.Button],
    *,
    height: int,
    font_size: int,
) -> list[ft.Row]:
    rows: list[ft.Row] = []
    for labels, spans in grid:
        children = []
        for label, span in zip(labels, spans):
            bgcolor, color = button_colors(label)
            button = ft.Button(
                content=ft.Text(label, size=font_size, weight=ft.FontWeight.W_800),
                expand=span,
                height=height,
                bgcolor=bgcolor,
                color=color,
                style=ft.ButtonStyle(padding=ft.Padding(0, 8, 0, 8)),
                animate_scale=ft.Animation(140, ft.AnimationCurve.BOUNCE_OUT),
                on_hover=lambda event, value=label: on_hover(value),
                on_click=lambda event, value=label: on_press(value),
            )
            buttons[label] = button
            children.append(button)
        rows.append(ft.Row(children, spacing=10))
    return rows


def build_cards(on_press, on_hover, buttons: dict[str, ft.Button]) -> ft.Row:
    func_rows = build_grid(
        FUNC_GRID, on_press, on_hover, buttons, height=60, font_size=19
    )
    keypad_rows = build_grid(
        KEYPAD_GRID, on_press, on_hover, buttons, height=58, font_size=22
    )
    card_style = dict(
        bgcolor="#16161E",
        border_radius=20,
        padding=16,
        border=ft.Border(*(ft.BorderSide(1, "#FFFFFF22") for _ in range(4))),
    )
    func_card = ft.Container(
        content=ft.Column(
            func_rows,
            spacing=12,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        width=360,
        height=362,
        **card_style,
    )
    keypad_card = ft.Container(
        content=ft.Column(keypad_rows, spacing=10), width=400, **card_style
    )
    return ft.Row(
        [func_card, keypad_card],
        spacing=16,
        width=776,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )


def main(page: ft.Page) -> None:
    page.title = "ドパガキ電卓"
    page.window.width = WINDOW_W
    page.window.height = WINDOW_H
    page.bgcolor = "#0B0014"
    page.padding = ft.Padding(0, 0, 0, 0)

    calc = Calculator()
    buttons: dict[str, ft.Button] = {}
    combo = {"count": 0, "last": time.monotonic()}
    pressed = {"label": None}

    # Layers, back to front.
    bg = ft.Container(expand=True, gradient=neon_gradient(0))
    particle_layer = ft.Stack([], expand=True)
    flash_layer = ft.Stack([], expand=True)

    expression_view = ft.Text(
        value="",
        size=16,
        color="#FFFFFFAA",
        text_align=ft.TextAlign.END,
        no_wrap=True,
        width=680,
    )
    sound = {"on": True}

    def toggle_sound() -> None:
        sound["on"] = not sound["on"]
        sound_button.icon = ft.Icons.VOLUME_UP if sound["on"] else ft.Icons.VOLUME_OFF
        sound_button.update()

    sound_button = ft.IconButton(
        icon=ft.Icons.VOLUME_UP,
        icon_size=20,
        tooltip="サウンド ON/OFF",
        on_click=lambda event: toggle_sound(),
    )
    display_view = ft.Text(
        value="0",
        size=58,
        weight=ft.FontWeight.W_700,
        color="#FFFFFF",
        text_align=ft.TextAlign.END,
        no_wrap=True,
        width=728,
    )
    panel = ft.Container(
        content=ft.Column(
            [
                ft.Row([expression_view, sound_button], spacing=8),
                display_view,
            ],
            spacing=2,
        ),
        padding=ft.Padding(24, 18, 24, 18),
        border_radius=24,
        bgcolor="#15151F",
        width=776,
        border=ft.Border(*(ft.BorderSide(2, "#FF4FD8") for _ in range(4))),
        shadow=ft.BoxShadow(
            spread_radius=8, blur_radius=28, color="#FF00FF33", offset=ft.Offset(0, 0)
        ),
        animate_scale=ft.Animation(160, ft.AnimationCurve.BOUNCE_OUT),
        animate_offset=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
    )

    banner = ft.Text(
        "",
        size=32,
        weight=ft.FontWeight.W_900,
        color="#FFEE58",
        text_align=ft.TextAlign.CENTER,
        visible=False,
    )
    banner.shadow = ft.BoxShadow(
        spread_radius=2, blur_radius=12, color="#FF00AA88", offset=ft.Offset(0, 0)
    )
    banner_bar = ft.Container(
        content=banner,
        left=0,
        right=0,
        top=14,
        align=ft.Alignment(0, -1),
    )

    # Combo callout: drops in from above and lands with a "bon!".
    combo_text = ft.Text(
        "",
        size=40,
        weight=ft.FontWeight.W_900,
        color="#FFEE58",
        text_align=ft.TextAlign.CENTER,
    )
    combo_text.shadow = ft.BoxShadow(
        spread_radius=3, blur_radius=16, color="#00FFFF88", offset=ft.Offset(0, 0)
    )
    combo_sub = ft.Text(
        "",
        size=20,
        weight=ft.FontWeight.W_800,
        color="#FFFFFF",
        text_align=ft.TextAlign.CENTER,
    )
    combo_bar = ft.Container(
        content=ft.Column(
            [combo_text, combo_sub],
            spacing=0,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        left=0,
        right=0,
        top=190,
        align=ft.Alignment(0, -1),
        visible=False,
        animate_offset=ft.Animation(420, ft.AnimationCurve.BOUNCE_OUT),
    )

    def refresh() -> None:
        display_view.value = calc.display
        expression_view.value = calc.expression
        display_view.color = "#FF5555" if calc.error else "#FFFFFF"
        length = len(calc.display)
        display_view.size = 58 if length <= 9 else 44 if length <= 12 else 32
        expression_view.size = 16 if len(calc.expression) <= 40 else 12
        angle_button = buttons.get("DEG")
        if angle_button is not None:
            angle_button.content.value = calc.angle_label
        for mem_label in ("MC", "MR"):
            mem_button = buttons.get(mem_label)
            if mem_button is not None:
                mem_button.opacity = 1.0 if calc.has_memory else 0.45
        page.update()

    def recolor(label: str) -> None:
        button = buttons.get(label)
        if button is not None:
            button.scale = 1.06
            button.update()

    def press(label: str) -> None:
        now = time.monotonic()
        if now - combo["last"] < COMBO_WINDOW:
            combo["count"] += 1
        else:
            combo["count"] = 1
        combo["last"] = now

        if label == "C":
            calc.clear()
            combo["count"] = 0
            combo_bar.visible = False
            combo_bar.update()
            page.run_task(flash, flash_layer)
        elif label == "⌫":
            calc.backspace()
        elif label == "±":
            calc.toggle_sign()
        elif label == "%":
            calc.percent()
        elif label == "=":
            calc.equals()
        elif label == "DEG":
            calc.toggle_angle()
        elif label == "MC":
            calc.memory_clear()
        elif label == "MR":
            calc.memory_recall()
        elif label == "M+":
            calc.memory_add()
        elif label == "M−":
            calc.memory_subtract()
        elif label in FUNCTION_LABELS:
            calc.apply_function(label)
        elif label in SYMBOL_TO_OP:
            calc.press_operator(label)
        elif label == ".":
            calc.dot()
        else:
            calc.digit(label)

        # Dopamine delivery (without wrecking the colour code).
        if sound["on"]:
            if label == "C":
                play_sound("clear")
            elif label == "=":
                play_sound("equals")
            elif label in FUNCTION_LABELS or label in MEMORY_LABELS or label == "DEG":
                play_sound("function")
            elif label in SYMBOL_TO_OP:
                play_sound("operator")
            else:
                play_sound("digit")

        previous = buttons.get(pressed["label"])
        if previous is not None and pressed["label"] != label:
            previous.scale = 1.0
            previous.update()
        button = buttons.get(label)
        if button is not None:
            button.scale = 1.16
            button.update()
            pressed["label"] = label
            page.run_task(pulse, button, button_colors(label)[0])

        combo_power = min(combo["count"], 20) / 20
        if combo["count"] >= 2:
            combo_text.value = f"{combo['count']} COMBO!! 🔥"
            combo_text.color = neon_color()
            combo_text.size = int(min(30 + combo["count"] * 3, 64))
            combo_sub.value = random.choice(PRAISES) if combo["count"] >= 3 else ""
            combo_sub.color = neon_color()
            page.run_task(combo_drop, combo_bar)
            if sound["on"]:
                play_sound("combo")

        panel.scale = 1.0 + random.uniform(0.005, 0.02 + combo_power * 0.05)
        panel.offset = ft.Offset(
            random.uniform(-0.004, 0.004), random.uniform(-0.003, 0.003)
        )
        panel.update()
        body_wrap.offset = ft.Offset(
            random.uniform(-0.003, 0.003) - 0.002 * combo_power,
            random.uniform(-0.002, 0.002),
        )
        page.run_task(burst, particle_layer, min(2 + combo["count"], 10))

        if label == "=":
            page.run_task(hype, banner, random.choice(PRAISES))
            page.run_task(confetti_rain, particle_layer, count=70)
            page.run_task(shake, body_wrap, frames=12)
            page.run_task(flash, flash_layer)

        refresh()

    cards = build_cards(press, recolor, buttons)
    body = ft.Column(
        [
            panel,
            cards,
            ft.Text(
                "連打でコンボ！ = でお祝い 🎉",
                size=14,
                color="#FFFFFFCC",
                text_align=ft.TextAlign.CENTER,
            ),
        ],
        spacing=16,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )
    body_wrap = ft.Column(
        [body],
        expand=True,
        alignment=ft.MainAxisAlignment.CENTER,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )

    page.add(
        ft.Stack(
            [bg, particle_layer, body_wrap, flash_layer, banner_bar, combo_bar],
            expand=True,
            fit=ft.StackFit.EXPAND,
            alignment=ft.Alignment(0, 0),
        )
    )

    async def background_loop() -> None:
        hue = random.random() * 360
        while True:
            try:
                bg.gradient = neon_gradient(hue)
                bg.update()
                now = time.monotonic()
                if combo["count"] >= 2 and now - combo["last"] > COMBO_LINGER:
                    combo["count"] = 0
                    combo_bar.visible = False
                    combo_bar.update()
                # Bored? The app pings you with a sparkle instead.
                if now - combo["last"] > 2.5 and random.random() < 0.02:
                    page.run_task(burst, particle_layer, 1)
            except Exception:
                return
            hue = (hue + 3 + min(combo["count"], 30)) % 360
            await asyncio.sleep(0.06)

    def on_key(event: ft.KeyboardEvent) -> None:
        key = (event.key or "").lower()
        if key in KEY_MAP:
            press(KEY_MAP[key])
        elif len(key) == 1 and key.isdigit():
            press(key)

    page.on_keyboard_event = on_key
    page.run_task(background_loop)
    refresh()


if __name__ == "__main__":
    ft.run(main)
