"""
Chartarum — Jogo top-down pixelado 32-bit em Python + Arcade
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from enum import Enum
from typing import Optional

import arcade
from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Constantes Globais
# ---------------------------------------------------------------------------
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 760
SCREEN_TITLE = "Chartarum — A Vila das Cartas"

TILE_SIZE = 32
MAP_COLS = 44
MAP_ROWS = 34
WORLD_WIDTH = MAP_COLS * TILE_SIZE
WORLD_HEIGHT = MAP_ROWS * TILE_SIZE

INDOOR_COLS = 14
INDOOR_ROWS = 10

PLAYER_SPEED = 175.0
INTERACT_DISTANCE = 56.0

# Cores principais (32-bit RGBA)
C_BG_DARK = (18, 22, 30, 255)
C_PANEL = (24, 28, 40, 238)
C_PANEL_BORDER = (212, 175, 95, 255)
C_TEXT_LIGHT = (245, 240, 225, 255)
C_TEXT_MUTED = (180, 178, 170, 255)
C_GOLD = (245, 205, 85, 255)
C_GREEN = (72, 188, 108, 255)
C_RED = (218, 74, 74, 255)
C_BLUE = (80, 165, 240, 255)
C_PURPLE = (178, 112, 238, 255)


# ---------------------------------------------------------------------------
# Cache de Texto para Arcade 3.x (evita recriar objetos Text por frame)
# ---------------------------------------------------------------------------
class TextCache:
    def __init__(self, max_entries: int = 400) -> None:
        self._cache: dict[tuple, arcade.Text] = {}
        self._max = max_entries

    def draw(
        self,
        text: str,
        x: float,
        y: float,
        color: tuple[int, ...] = C_TEXT_LIGHT,
        font_size: float = 14,
        bold: bool = False,
        anchor_x: str = "left",
        anchor_y: str = "baseline",
        width: Optional[int] = None,
        multiline: bool = False,
        align: str = "left",
    ) -> None:
        key = (
            text,
            round(x, 1),
            round(y, 1),
            color,
            font_size,
            bold,
            anchor_x,
            anchor_y,
            width,
            multiline,
            align,
        )
        obj = self._cache.get(key)
        if obj is None:
            if len(self._cache) >= self._max:
                self._cache.clear()
            obj = arcade.Text(
                text,
                x,
                y,
                color,
                font_size=font_size,
                bold=bold,
                anchor_x=anchor_x,
                anchor_y=anchor_y,
                width=width,
                multiline=multiline,
                align=align,
                font_name=("DejaVu Sans", "Liberation Sans", "arial"),
            )
            self._cache[key] = obj
        obj.draw()


TEXT = TextCache()


# ---------------------------------------------------------------------------
# Fábrica Procedural de Pixel Art 32-bit (PIL RGBA -> arcade.Texture)
# ---------------------------------------------------------------------------
class PixelArtFactory:
    """Gera todas as texturas pixeladas em runtime sem assets externos."""

    def __init__(self) -> None:
        self._cache: dict[str, arcade.Texture] = {}

    @staticmethod
    def _to_texture(img: Image.Image, name: str) -> arcade.Texture:
        return arcade.Texture(img, hash=name)

    def get_grass(self, variant: int = 0) -> arcade.Texture:
        key = f"grass_{variant}"
        if key in self._cache:
            return self._cache[key]
        img = Image.new("RGBA", (16, 16), (76, 148, 66, 255))
        px = img.load()
        rng = random.Random(100 + variant)
        shades = [(68, 138, 60, 255), (86, 160, 74, 255), (96, 170, 82, 255)]
        for _ in range(28):
            x, y = rng.randint(0, 15), rng.randint(0, 15)
            px[x, y] = rng.choice(shades)
        if variant == 2:
            # Pequenas flores
            for fx, fy, fc in [
                (4, 5, (240, 215, 70, 255)),
                (11, 10, (235, 95, 110, 255)),
                (7, 13, (245, 245, 250, 255)),
            ]:
                px[fx, fy] = fc
        tex = self._to_texture(img, key)
        self._cache[key] = tex
        return tex

    def get_dirt(self, variant: int = 0) -> arcade.Texture:
        key = f"dirt_{variant}"
        if key in self._cache:
            return self._cache[key]
        img = Image.new("RGBA", (16, 16), (174, 138, 92, 255))
        px = img.load()
        rng = random.Random(200 + variant)
        shades = [(158, 122, 78, 255), (188, 154, 108, 255), (144, 110, 70, 255)]
        for _ in range(32):
            px[rng.randint(0, 15), rng.randint(0, 15)] = rng.choice(shades)
        tex = self._to_texture(img, key)
        self._cache[key] = tex
        return tex

    def get_cobble(self) -> arcade.Texture:
        key = "cobble"
        if key in self._cache:
            return self._cache[key]
        img = Image.new("RGBA", (16, 16), (138, 142, 150, 255))
        d = ImageDraw.Draw(img)
        stones = [
            (1, 1, 6, 6, (158, 162, 170, 255)),
            (8, 1, 14, 6, (148, 152, 160, 255)),
            (1, 8, 9, 14, (152, 156, 164, 255)),
            (11, 8, 14, 14, (162, 166, 174, 255)),
        ]
        for x0, y0, x1, y1, col in stones:
            d.rectangle([x0, y0, x1, y1], fill=col, outline=(105, 108, 116, 255))
        tex = self._to_texture(img, key)
        self._cache[key] = tex
        return tex

    def get_water(self, frame: int = 0) -> arcade.Texture:
        key = f"water_{frame}"
        if key in self._cache:
            return self._cache[key]
        img = Image.new("RGBA", (16, 16), (48, 118, 186, 255))
        d = ImageDraw.Draw(img)
        off = (frame * 3) % 16
        d.line([(off, 4), ((off + 4) % 16, 4)], fill=(120, 192, 240, 255))
        d.line([((off + 7) % 16, 11), ((off + 11) % 16, 11)], fill=(96, 170, 226, 255))
        tex = self._to_texture(img, key)
        self._cache[key] = tex
        return tex

    def get_tree(self) -> arcade.Texture:
        key = "tree"
        if key in self._cache:
            return self._cache[key]
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        # Sombra
        d.ellipse([2, 11, 13, 15], fill=(35, 78, 34, 160))
        # Tronco
        d.rectangle([6, 9, 9, 14], fill=(108, 72, 42, 255))
        d.rectangle([7, 9, 8, 14], fill=(128, 86, 52, 255))
        # Copa em camadas
        d.ellipse([1, 1, 14, 11], fill=(34, 96, 44, 255))
        d.ellipse([2, 1, 13, 9], fill=(48, 128, 56, 255))
        d.ellipse([4, 2, 11, 7], fill=(72, 156, 70, 255))
        tex = self._to_texture(img, key)
        self._cache[key] = tex
        return tex

    def get_well(self) -> arcade.Texture:
        key = "well"
        if key in self._cache:
            return self._cache[key]
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.ellipse([2, 6, 13, 14], fill=(120, 124, 132, 255), outline=(72, 76, 82, 255))
        d.ellipse([4, 8, 11, 12], fill=(44, 110, 175, 255))
        d.rectangle([3, 3, 4, 9], fill=(116, 78, 46, 255))
        d.rectangle([11, 3, 12, 9], fill=(116, 78, 46, 255))
        d.polygon([(1, 4), (8, 0), (14, 4)], fill=(166, 68, 54, 255))
        tex = self._to_texture(img, key)
        self._cache[key] = tex
        return tex

    def get_wood_floor(self, warm: bool = True) -> arcade.Texture:
        key = f"wood_floor_{warm}"
        if key in self._cache:
            return self._cache[key]
        base = (146, 104, 68, 255) if warm else (112, 116, 126, 255)
        line = (118, 82, 52, 255) if warm else (88, 92, 102, 255)
        img = Image.new("RGBA", (16, 16), base)
        d = ImageDraw.Draw(img)
        for y in (0, 4, 8, 12):
            d.line([(0, y), (15, y)], fill=line)
        d.line([(6, 0), (6, 4)], fill=line)
        d.line([(12, 4), (12, 8)], fill=line)
        d.line([(4, 8), (4, 12)], fill=line)
        d.line([(10, 12), (10, 15)], fill=line)
        tex = self._to_texture(img, key)
        self._cache[key] = tex
        return tex

    def get_indoor_wall(self, stone: bool = False) -> arcade.Texture:
        key = f"indoor_wall_{stone}"
        if key in self._cache:
            return self._cache[key]
        base = (82, 86, 98, 255) if stone else (92, 62, 44, 255)
        trim = (56, 60, 70, 255) if stone else (64, 42, 28, 255)
        img = Image.new("RGBA", (16, 16), base)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, 15, 15], outline=trim)
        d.line([(0, 8), (15, 8)], fill=trim)
        d.line([(8, 0), (8, 8)], fill=trim)
        d.line([(4, 8), (4, 15)], fill=trim)
        tex = self._to_texture(img, key)
        self._cache[key] = tex
        return tex

    def get_rug(self) -> arcade.Texture:
        key = "rug"
        if key in self._cache:
            return self._cache[key]
        img = Image.new("RGBA", (16, 16), (172, 48, 52, 255))
        d = ImageDraw.Draw(img)
        d.rectangle([1, 1, 14, 14], outline=(232, 192, 84, 255))
        d.rectangle([4, 4, 11, 11], fill=(142, 36, 42, 255))
        tex = self._to_texture(img, key)
        self._cache[key] = tex
        return tex

    def get_furniture(self, kind: str) -> arcade.Texture:
        key = f"furn_{kind}"
        if key in self._cache:
            return self._cache[key]
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if kind == "table":
            d.rectangle([1, 3, 14, 13], fill=(128, 82, 44, 255), outline=(74, 46, 24, 255))
            d.rectangle([3, 5, 12, 11], fill=(56, 122, 68, 255))  # Feltro de cartas
            d.rectangle([5, 6, 7, 9], fill=(242, 236, 214, 255))
            d.rectangle([9, 7, 11, 10], fill=(242, 236, 214, 255))
        elif kind == "bookshelf":
            d.rectangle([1, 1, 14, 14], fill=(104, 66, 38, 255), outline=(62, 38, 20, 255))
            colors = [(190, 56, 56, 255), (60, 120, 190, 255), (72, 160, 86, 255), (218, 178, 68, 255)]
            for row_y in (3, 9):
                for i, col in enumerate(colors):
                    d.rectangle([2 + i * 3, row_y, 4 + i * 3, row_y + 3], fill=col)
        elif kind == "barrel":
            d.ellipse([3, 2, 12, 14], fill=(134, 88, 52, 255), outline=(70, 44, 24, 255))
            d.line([(3, 6), (12, 6)], fill=(86, 90, 98, 255))
            d.line([(3, 10), (12, 10)], fill=(86, 90, 98, 255))
        else:  # counter / anvil
            d.rectangle([1, 4, 14, 12], fill=(110, 114, 124, 255), outline=(62, 66, 74, 255))
            d.rectangle([3, 6, 12, 10], fill=(144, 148, 160, 255))
        tex = self._to_texture(img, key)
        self._cache[key] = tex
        return tex

    def get_building_texture(
        self,
        width_tiles: int,
        height_tiles: int,
        roof_color: tuple[int, int, int],
        wall_color: tuple[int, int, int],
        door_col_offset: int,
        key: str,
    ) -> arcade.Texture:
        if key in self._cache:
            return self._cache[key]
        pw = width_tiles * 16
        ph = height_tiles * 16
        img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        roof_h = int(ph * 0.48)
        r_dark = (max(0, roof_color[0] - 32), max(0, roof_color[1] - 32), max(0, roof_color[2] - 32), 255)
        r_light = (min(255, roof_color[0] + 24), min(255, roof_color[1] + 24), min(255, roof_color[2] + 24), 255)
        w_dark = (max(0, wall_color[0] - 28), max(0, wall_color[1] - 28), max(0, wall_color[2] - 28), 255)

        # Paredes
        d.rectangle([2, roof_h - 2, pw - 3, ph - 2], fill=(*wall_color, 255), outline=w_dark)
        # Rodapé de pedra
        d.rectangle([2, ph - 6, pw - 3, ph - 2], fill=(108, 110, 118, 255))

        # Telhado com telhas pixeladas
        d.rectangle([0, 2, pw - 1, roof_h], fill=(*roof_color, 255), outline=r_dark)
        d.line([(2, 3), (pw - 3, 3)], fill=r_light)
        for ty in range(6, roof_h, 4):
            d.line([(1, ty), (pw - 2, ty)], fill=r_dark)
            for tx in range(4 + (ty % 8), pw - 3, 8):
                d.point((tx, ty - 2), fill=r_light)

        # Porta destacada na base (alinhada ao tile da porta)
        door_x0 = door_col_offset * 16 + 3
        door_x1 = door_x0 + 9
        d.rectangle([door_x0 - 1, ph - 14, door_x1 + 1, ph - 2], fill=(64, 40, 22, 255))
        d.rectangle([door_x0, ph - 13, door_x1, ph - 2], fill=(124, 78, 42, 255))
        d.point((door_x1 - 2, ph - 7), fill=(242, 206, 86, 255))  # Maçaneta dourada

        # Janelas com brilho quente
        for col in range(width_tiles):
            if col == door_col_offset:
                continue
            wx = col * 16 + 4
            wy = roof_h + 4
            if wy + 7 < ph - 4:
                d.rectangle([wx - 1, wy - 1, wx + 8, wy + 7], fill=(66, 46, 30, 255))
                d.rectangle([wx, wy, wx + 7, wy + 6], fill=(248, 222, 134, 255))
                d.line([(wx + 3, wy), (wx + 3, wy + 6)], fill=(66, 46, 30, 255))
                d.line([(wx, wy + 3), (wx + 7, wy + 3)], fill=(66, 46, 30, 255))

        tex = self._to_texture(img, key)
        self._cache[key] = tex
        return tex

    def get_character_frames(
        self,
        char_id: str,
        hair_color: tuple[int, int, int],
        tunic_color: tuple[int, int, int],
        pants_color: tuple[int, int, int],
        skin_color: tuple[int, int, int] = (238, 198, 162),
        hat_color: Optional[tuple[int, int, int]] = None,
        beard: bool = False,
    ) -> dict[str, list[arcade.Texture]]:
        """Gera sprites 16x16 (escalados para 32x32) nas 4 direções com 3 frames cada."""
        frames: dict[str, list[arcade.Texture]] = {}
        for direction in ("down", "up", "left", "right"):
            dir_frames: list[arcade.Texture] = []
            for step in (0, 1, 2):
                key = f"char_{char_id}_{direction}_{step}"
                if key in self._cache:
                    dir_frames.append(self._cache[key])
                    continue
                img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
                d = ImageDraw.Draw(img)

                # Sombra no chão
                d.ellipse([3, 13, 12, 15], fill=(0, 0, 0, 85))

                # Pernas / Botas com animação de passo
                left_leg_y = 12 if step == 1 else 13
                right_leg_y = 12 if step == 2 else 13
                d.rectangle([5, 11, 7, left_leg_y], fill=(*pants_color, 255))
                d.rectangle([8, 11, 10, right_leg_y], fill=(*pants_color, 255))
                d.rectangle([5, left_leg_y, 7, min(14, left_leg_y + 1)], fill=(64, 42, 28, 255))
                d.rectangle([8, right_leg_y, 10, min(14, right_leg_y + 1)], fill=(64, 42, 28, 255))

                # Tronco / Túnica
                d.rectangle([4, 7, 11, 11], fill=(*tunic_color, 255))
                # Cinto
                d.line([(4, 10), (11, 10)], fill=(76, 50, 30, 255))
                d.point((7, 10), fill=(235, 195, 76, 255))

                # Braços
                arm_off = 1 if step == 1 else (-1 if step == 2 else 0)
                d.rectangle([3, 7, 3, 10 + max(0, arm_off)], fill=(*tunic_color, 255))
                d.rectangle([12, 7, 12, 10 + max(0, -arm_off)], fill=(*tunic_color, 255))
                d.point((3, 11), fill=(*skin_color, 255))
                d.point((12, 11), fill=(*skin_color, 255))

                # Cabeça
                d.rectangle([5, 2, 10, 6], fill=(*skin_color, 255))
                # Cabelo / Chapéu
                if direction == "up":
                    d.rectangle([4, 1, 11, 6], fill=(*hair_color, 255))
                else:
                    d.rectangle([4, 1, 11, 3], fill=(*hair_color, 255))
                    d.point((4, 4), fill=(*hair_color, 255))
                    d.point((11, 4), fill=(*hair_color, 255))

                if hat_color is not None:
                    d.rectangle([3, 1, 12, 2], fill=(*hat_color, 255))
                    d.rectangle([5, 0, 10, 1], fill=(*hat_color, 255))

                # Olhos conforme direção
                if direction == "down":
                    d.point((6, 4), fill=(24, 24, 32, 255))
                    d.point((9, 4), fill=(24, 24, 32, 255))
                    if beard:
                        d.rectangle([5, 5, 10, 6], fill=(*hair_color, 255))
                elif direction == "left":
                    d.point((6, 4), fill=(24, 24, 32, 255))
                elif direction == "right":
                    d.point((9, 4), fill=(24, 24, 32, 255))

                tex = self._to_texture(img, key)
                self._cache[key] = tex
                dir_frames.append(tex)
            frames[direction] = dir_frames
        return frames


# ---------------------------------------------------------------------------
# Modelos de Dados: Edifícios, NPCs e Cartas
# ---------------------------------------------------------------------------
@dataclass
class Building:
    id: str
    name: str
    col: int
    row: int
    width: int
    height: int
    door_offset: int
    roof_color: tuple[int, int, int]
    wall_color: tuple[int, int, int]
    indoor_theme: str = "wood"  # "wood" ou "stone"
    description: str = ""

    @property
    def door_col(self) -> int:
        return self.col + self.door_offset

    @property
    def door_row(self) -> int:
        return self.row

    @property
    def door_world_pos(self) -> tuple[float, float]:
        # Posição imediatamente à frente da porta (lado externo sul)
        return ((self.door_col + 0.5) * TILE_SIZE, (self.door_row - 0.5) * TILE_SIZE)


@dataclass
class NPCData:
    id: str
    name: str
    title: str
    location: str  # "world" ou building.id
    col: int
    row: int
    hair_color: tuple[int, int, int]
    tunic_color: tuple[int, int, int]
    pants_color: tuple[int, int, int]
    dialogue: list[str]
    hat_color: Optional[tuple[int, int, int]] = None
    beard: bool = False
    ai_skill: float = 0.65  # 0.5 (casual) a 0.95 (mestre)
    wins_against: int = 0


class CardEffect(Enum):
    NONE = "none"
    DRAW_2 = "draw2"
    DESTROY_STRONGEST = "destroy"
    BUFF_ROW = "buff_row"
    DOUBLE_ROW = "double_row"


@dataclass
class Card:
    name: str
    base_value: int
    value: int
    effect: CardEffect = CardEffect.NONE
    uid: int = 0

    @property
    def is_special(self) -> bool:
        return self.effect != CardEffect.NONE

    @property
    def short_tag(self) -> str:
        if self.effect == CardEffect.DRAW_2:
            return "+2 CARTAS"
        if self.effect == CardEffect.DESTROY_STRONGEST:
            return "DESTRUIR"
        if self.effect == CardEffect.BUFF_ROW:
            return "+1 FILEIRA"
        if self.effect == CardEffect.DOUBLE_ROW:
            return "x2 FILEIRA"
        return str(self.value)

    @property
    def description(self) -> str:
        if self.effect == CardEffect.DRAW_2:
            return "Especial: Compra 2 cartas do seu baralho para a mão."
        if self.effect == CardEffect.DESTROY_STRONGEST:
            return "Especial: Destrói a carta mais forte do adversário no tabuleiro."
        if self.effect == CardEffect.BUFF_ROW:
            return "Especial: Aumenta em +1 o valor de todas as cartas já jogadas na fileira escolhida."
        if self.effect == CardEffect.DOUBLE_ROW:
            return "Especial: Duplica (x2) o valor de todas as cartas já jogadas na fileira escolhida."
        return f"Carta de Força {self.value} (soma {self.value} pontos na fileira)."


def create_deck(seed_offset: int = 0) -> list[Card]:
    """Cria um baralho de exatamente 25 cartas: 17 numéricas (1..15) + 8 especiais (2 de cada efeito)."""
    deck: list[Card] = []
    uid = seed_offset * 100
    normal_names = [
        "Escudeiro", "Arqueiro", "Lanceiro", "Batedor", "Guardião",
        "Cavaleiro", "Alabardeiro", "Vigia", "Sentinela", "Paladino",
        "Duelista", "Mercenário", "Campeão", "Golem", "Dragão",
    ]
    for _ in range(17):
        uid += 1
        val = random.randint(1, 15)
        deck.append(Card(name=normal_names[val - 1], base_value=val, value=val, effect=CardEffect.NONE, uid=uid))

    specials = [
        ("Tomo Arcano", CardEffect.DRAW_2),
        ("Tomo Arcano", CardEffect.DRAW_2),
        ("Raio Rubro", CardEffect.DESTROY_STRONGEST),
        ("Raio Rubro", CardEffect.DESTROY_STRONGEST),
        ("Grito de Guerra", CardEffect.BUFF_ROW),
        ("Grito de Guerra", CardEffect.BUFF_ROW),
        ("Corneta Real", CardEffect.DOUBLE_ROW),
        ("Corneta Real", CardEffect.DOUBLE_ROW),
    ]
    for name, eff in specials:
        uid += 1
        deck.append(Card(name=name, base_value=0, value=0, effect=eff, uid=uid))

    random.shuffle(deck)
    return deck


# ---------------------------------------------------------------------------
# Definição da Vila: 12 Edifícios Entráveis e 15 NPCs Interativos
# ---------------------------------------------------------------------------
def build_village_buildings() -> list[Building]:
    return [
        Building("castelo", "Castelo", 19, 28, 6, 4, 2, (118, 62, 134), (176, 178, 186), "stone", "Sede do Rei Artur."),
        Building("prefeitura", "Prefeitura", 6, 28, 5, 4, 2, (58, 98, 148), (214, 206, 188), "stone", "Administração da vila."),
        Building("biblioteca", "Biblioteca", 30, 28, 5, 4, 2, (74, 124, 96), (208, 194, 168), "wood", "Acervo de tomos e cartas."),
        Building("mercado", "Mercado", 4, 19, 5, 4, 2, (194, 92, 52), (222, 204, 172), "wood", "Comércio local."),
        Building("guilda", "Guilda das Cartas", 12, 19, 5, 4, 2, (176, 132, 42), (196, 184, 162), "wood", "Clube dos duelistas."),
        Building("taberna", "Taberna", 27, 19, 5, 4, 2, (158, 54, 48), (198, 168, 132), "wood", "Bebidas, músicas e baralhos."),
        Building("forja", "Forja", 35, 19, 5, 4, 2, (86, 84, 90), (156, 148, 142), "stone", "Bigorna e aço quente."),
        Building("casa_padeiro", "Casa do Padeiro", 4, 10, 4, 3, 1, (186, 118, 64), (226, 212, 184), "wood", "Cheiro de pão fresco."),
        Building("casa_carpinteiro", "Casa do Carpinteiro", 11, 10, 4, 3, 1, (132, 88, 54), (212, 192, 160), "wood", "Madeira entalhada."),
        Building("casa_tecela", "Casa da Tecelã", 27, 10, 4, 3, 1, (148, 76, 128), (224, 214, 204), "wood", "Tapetes e sedas."),
        Building("casa_alquimista", "Casa do Alquimista", 6, 3, 4, 3, 1, (64, 116, 138), (198, 202, 210), "stone", "Poções e mistérios."),
        Building("casa_pescador", "Casa do Pescador", 25, 3, 4, 3, 1, (62, 110, 152), (206, 194, 170), "wood", "Redes à beira do lago."),
    ]


def build_village_npcs() -> list[NPCData]:
    return [
        # --- 7 NPCs na Vila (mundo aberto) ---
        NPCData(
            "npc_aldo", "Aldo", "Bardo da Praça", "world", 19, 16,
            (132, 76, 42), (168, 58, 86), (62, 54, 72),
            ["A praça de Chartarum nunca dorme! Cada verso meu celebra um grande duelo de cartas."],
            hat_color=(168, 58, 86), ai_skill=0.60,
        ),
        NPCData(
            "npc_bento", "Bento", "Fazendeiro", "world", 10, 17,
            (168, 134, 62), (96, 136, 68), (82, 64, 46),
            ["Depois da colheita, nada melhor que uma partida de cartas para descansar as mãos."],
            hat_color=(204, 172, 92), ai_skill=0.55,
        ),
        NPCData(
            "npc_clara", "Clara", "Viajante", "world", 17, 26,
            (64, 42, 34), (66, 128, 156), (52, 58, 72),
            ["Viajei por três reinos só para testar meu baralho contra os moradores desta vila."],
            ai_skill=0.72,
        ),
        NPCData(
            "npc_dario", "Dario", "Guarda Real", "world", 23, 26,
            (46, 44, 48), (112, 122, 138), (64, 68, 78),
            ["O Castelo está de portas abertas hoje. Mas antes de entrar, que tal um duelo rápido?"],
            hat_color=(148, 156, 170), beard=True, ai_skill=0.75,
        ),
        NPCData(
            "npc_elena", "Elena", "Florista", "world", 18, 12,
            (192, 98, 58), (196, 118, 146), (76, 62, 82),
            ["As flores da vila trazem sorte. Quer descobrir se a sorte está ao seu lado hoje?"],
            ai_skill=0.58,
        ),
        NPCData(
            "npc_fabio", "Fábio", "Lenhador", "world", 33, 17,
            (92, 56, 36), (164, 64, 52), (56, 72, 94),
            ["Corto lenha de manhã e empilho vitórias nas cartas à tarde!"],
            beard=True, ai_skill=0.66,
        ),
        NPCData(
            "npc_gina", "Gina", "Pescadora", "world", 30, 7,
            (48, 54, 72), (56, 122, 168), (58, 66, 76),
            ["A paciência da pesca é igual à das cartas: espere o momento certo para duplicar sua fileira!"],
            ai_skill=0.70,
        ),
        # --- 8 NPCs dentro de 8 edifícios ---
        NPCData(
            "npc_valerio", "Mestre Valério", "Líder da Guilda", "guilda", 7, 6,
            (210, 210, 218), (146, 108, 38), (52, 44, 42),
            ["Bem-vindo à Guilda das Cartas! Aqui separamos aprendizes de verdadeiros estrategistas."],
            beard=True, ai_skill=0.92,
        ),
        NPCData(
            "npc_bruno", "Bruno", "Taverneiro", "taberna", 6, 7,
            (108, 64, 38), (156, 68, 48), (64, 52, 44),
            ["Sente-se! A mesa de feltro está pronta e o baralho acabou de ser embaralhado."],
            beard=True, ai_skill=0.68,
        ),
        NPCData(
            "npc_otavio", "Otávio", "Ferreiro", "forja", 8, 6,
            (54, 46, 44), (92, 88, 96), (54, 48, 46),
            ["Minhas cartas são tão pesadas quanto meu martelo. Vamos ver se aguenta o impacto!"],
            beard=True, ai_skill=0.76,
        ),
        NPCData(
            "npc_sofia", "Sofia", "Bibliotecária", "biblioteca", 7, 6,
            (74, 46, 68), (62, 118, 96), (58, 52, 66),
            ["Estudei todas as combinações de 25 cartas. Duas rodadas bastam para provar a teoria."],
            ai_skill=0.84,
        ),
        NPCData(
            "npc_henrique", "Henrique", "Prefeito", "prefeitura", 7, 7,
            (184, 184, 192), (58, 86, 146), (48, 52, 68),
            ["Como prefeito de Chartarum, incentivo todo cidadão a dominar o nobre jogo de cartas."],
            hat_color=(46, 56, 86), beard=True, ai_skill=0.78,
        ),
        NPCData(
            "npc_artur", "Rei Artur", "Soberano da Vila", "castelo", 7, 7,
            (218, 178, 72), (126, 52, 146), (58, 42, 68),
            ["Poucos ousam desafiar a coroa no tabuleiro! Mostre o valor do seu baralho."],
            hat_color=(242, 202, 68), beard=True, ai_skill=0.95,
        ),
        NPCData(
            "npc_mateus", "Mateus", "Mercador", "mercado", 6, 6,
            (116, 78, 46), (192, 114, 46), (68, 58, 48),
            ["Troco especiarias por vitórias — ou melhor, vamos jogar cartas só pela emoção!"],
            ai_skill=0.65,
        ),
        NPCData(
            "npc_lucia", "Lúcia", "Alquimista", "casa_alquimista", 7, 6,
            (158, 78, 192), (62, 128, 142), (56, 48, 72),
            ["Destruir a carta mais forte do rival é quase tão divertido quanto transmutar ouro!"],
            ai_skill=0.82,
        ),
    ]


# ---------------------------------------------------------------------------
# Mapa do Mundo (Vila 44x34) e Interiores (14x10)
# ---------------------------------------------------------------------------
class VillageWorld:
    def __init__(self, art: PixelArtFactory, buildings: list[Building]) -> None:
        self.art = art
        self.buildings = buildings
        self.ground_grid: list[list[str]] = [["grass" for _ in range(MAP_COLS)] for _ in range(MAP_ROWS)]
        self.blocked: set[tuple[int, int]] = set()
        self.ground_sprites = arcade.SpriteList(use_spatial_hash=True)
        self.water_sprites = arcade.SpriteList(use_spatial_hash=True)
        self.prop_sprites = arcade.SpriteList(use_spatial_hash=True)
        self.building_sprites = arcade.SpriteList(use_spatial_hash=True)
        self.water_anim_timer = 0.0
        self.water_frame = 0

        self._generate_terrain()
        self._build_sprites()

    def _generate_terrain(self) -> None:
        # Estradas horizontais e verticais
        for x in range(2, MAP_COLS - 2):
            for y in (16, 17, 26, 8):
                self.ground_grid[y][x] = "dirt"
        for y in range(2, MAP_ROWS - 2):
            for x in (21, 22):
                self.ground_grid[y][x] = "dirt"
        # Ramais secundários
        for y in range(2, 29):
            self.ground_grid[y][8] = "dirt"
            self.ground_grid[y][28] = "dirt"
        for y in range(16, 29):
            self.ground_grid[y][32] = "dirt"
            self.ground_grid[y][37] = "dirt"
            self.ground_grid[y][14] = "dirt"
            self.ground_grid[y][6] = "dirt"
        for y in range(2, 17):
            self.ground_grid[y][12] = "dirt"
            self.ground_grid[y][5] = "dirt"
            self.ground_grid[y][26] = "dirt"

        # Praça central de paralelepípedos
        for y in range(14, 19):
            for x in range(19, 25):
                self.ground_grid[y][x] = "cobble"

        # Lago no sudeste
        for y in range(3, 9):
            for x in range(32, 41):
                if (x == 32 and y in (3, 8)) or (x == 40 and y in (3, 8)):
                    continue
                self.ground_grid[y][x] = "water"
                self.blocked.add((x, y))

        # Colisão dos 12 edifícios (e caminho limpo na frente de cada porta)
        for b in self.buildings:
            for by in range(b.row, b.row + b.height):
                for bx in range(b.col, b.col + b.width):
                    self.blocked.add((bx, by))
            if b.door_row - 1 >= 1:
                self.ground_grid[b.door_row - 1][b.door_col] = "dirt"
                self.blocked.discard((b.door_col, b.door_row - 1))

        # Poço no centro da praça
        self.well_tile = (21, 16)
        self.blocked.add(self.well_tile)

        # Árvores na borda + algumas árvores decorativas internas
        self.tree_tiles: set[tuple[int, int]] = set()
        for x in range(MAP_COLS):
            for y in (0, MAP_ROWS - 1):
                self.tree_tiles.add((x, y))
                self.blocked.add((x, y))
        for y in range(MAP_ROWS):
            for x in (0, MAP_COLS - 1):
                self.tree_tiles.add((x, y))
                self.blocked.add((x, y))

        rng = random.Random(42)
        for _ in range(55):
            tx = rng.randint(2, MAP_COLS - 3)
            ty = rng.randint(2, MAP_ROWS - 3)
            if (tx, ty) in self.blocked:
                continue
            if self.ground_grid[ty][tx] != "grass":
                continue
            # Não bloquear áreas próximas a portas
            near_door = any(abs(tx - b.door_col) <= 1 and abs(ty - (b.door_row - 1)) <= 1 for b in self.buildings)
            if near_door:
                continue
            self.tree_tiles.add((tx, ty))
            self.blocked.add((tx, ty))

    def _build_sprites(self) -> None:
        rng = random.Random(77)
        for y in range(MAP_ROWS):
            for x in range(MAP_COLS):
                kind = self.ground_grid[y][x]
                cx = (x + 0.5) * TILE_SIZE
                cy = (y + 0.5) * TILE_SIZE
                if kind == "water":
                    sp = arcade.Sprite(self.art.get_water(0), scale=2.0, center_x=cx, center_y=cy)
                    self.water_sprites.append(sp)
                    continue
                if kind == "dirt":
                    tex = self.art.get_dirt(rng.randint(0, 2))
                elif kind == "cobble":
                    tex = self.art.get_cobble()
                else:
                    tex = self.art.get_grass(2 if rng.random() < 0.14 else rng.randint(0, 1))
                sp = arcade.Sprite(tex, scale=2.0, center_x=cx, center_y=cy)
                self.ground_sprites.append(sp)

        # Árvores
        tree_tex = self.art.get_tree()
        for tx, ty in sorted(self.tree_tiles, key=lambda t: -t[1]):
            sp = arcade.Sprite(tree_tex, scale=2.0, center_x=(tx + 0.5) * TILE_SIZE, center_y=(ty + 0.5) * TILE_SIZE)
            self.prop_sprites.append(sp)

        # Poço
        wx, wy = self.well_tile
        self.prop_sprites.append(
            arcade.Sprite(self.art.get_well(), scale=2.0, center_x=(wx + 0.5) * TILE_SIZE, center_y=(wy + 0.5) * TILE_SIZE)
        )

        # 12 Edifícios
        for b in self.buildings:
            tex = self.art.get_building_texture(b.width, b.height, b.roof_color, b.wall_color, b.door_offset, f"bld_{b.id}")
            cx = (b.col + b.width / 2.0) * TILE_SIZE
            cy = (b.row + b.height / 2.0) * TILE_SIZE
            sp = arcade.Sprite(tex, scale=2.0, center_x=cx, center_y=cy)
            self.building_sprites.append(sp)

    def update(self, dt: float) -> None:
        self.water_anim_timer += dt
        if self.water_anim_timer >= 0.45:
            self.water_anim_timer = 0.0
            self.water_frame = (self.water_frame + 1) % 4
            tex = self.art.get_water(self.water_frame)
            for sp in self.water_sprites:
                sp.texture = tex

    def is_blocked_pixel(self, px: float, py: float, radius: float = 10.0) -> bool:
        for dx, dy in ((-radius, -radius), (radius, -radius), (-radius, radius), (radius, radius)):
            col = int((px + dx) // TILE_SIZE)
            row = int((py + dy) // TILE_SIZE)
            if col < 0 or col >= MAP_COLS or row < 0 or row >= MAP_ROWS:
                return True
            if (col, row) in self.blocked:
                return True
        return False


class IndoorRoom:
    def __init__(self, art: PixelArtFactory, building: Building) -> None:
        self.art = art
        self.building = building
        self.blocked: set[tuple[int, int]] = set()
        self.floor_sprites = arcade.SpriteList()
        self.wall_sprites = arcade.SpriteList()
        self.furniture_sprites = arcade.SpriteList()
        self.exit_col = INDOOR_COLS // 2
        self.exit_row = 1
        self._build()

    def _build(self) -> None:
        warm = self.building.indoor_theme == "wood"
        floor_tex = self.art.get_wood_floor(warm)
        wall_tex = self.art.get_indoor_wall(not warm)
        rug_tex = self.art.get_rug()

        for y in range(INDOOR_ROWS):
            for x in range(INDOOR_COLS):
                cx = (x + 0.5) * TILE_SIZE
                cy = (y + 0.5) * TILE_SIZE
                is_wall = x == 0 or x == INDOOR_COLS - 1 or y == 0 or y == INDOOR_ROWS - 1
                if is_wall:
                    if y == 0 and x == self.exit_col:
                        self.floor_sprites.append(arcade.Sprite(rug_tex, scale=2.0, center_x=cx, center_y=cy))
                    else:
                        self.wall_sprites.append(arcade.Sprite(wall_tex, scale=2.0, center_x=cx, center_y=cy))
                        self.blocked.add((x, y))
                else:
                    self.floor_sprites.append(arcade.Sprite(floor_tex, scale=2.0, center_x=cx, center_y=cy))

        # Tapete de saída
        self.floor_sprites.append(
            arcade.Sprite(
                rug_tex,
                scale=2.0,
                center_x=(self.exit_col + 0.5) * TILE_SIZE,
                center_y=(self.exit_row + 0.5) * TILE_SIZE,
            )
        )

        # Móveis temáticos
        furn_layout: list[tuple[int, int, str]] = [
            (2, 7, "bookshelf"),
            (3, 7, "bookshelf"),
            (10, 7, "barrel"),
            (11, 7, "barrel"),
            (3, 4, "table"),
            (10, 4, "table"),
        ]
        if self.building.id == "forja":
            furn_layout.extend([(5, 7, "anvil"), (9, 7, "anvil")])
        elif self.building.id == "biblioteca":
            furn_layout.extend([(5, 8, "bookshelf"), (8, 8, "bookshelf"), (9, 8, "bookshelf")])
        elif self.building.id == "taberna":
            furn_layout.extend([(5, 4, "table"), (8, 4, "table")])

        for fx, fy, kind in furn_layout:
            tex = self.art.get_furniture(kind)
            self.furniture_sprites.append(
                arcade.Sprite(tex, scale=2.0, center_x=(fx + 0.5) * TILE_SIZE, center_y=(fy + 0.5) * TILE_SIZE)
            )
            self.blocked.add((fx, fy))

    def is_blocked_pixel(self, px: float, py: float, radius: float = 10.0) -> bool:
        for dx, dy in ((-radius, -radius), (radius, -radius), (-radius, radius), (radius, radius)):
            col = int((px + dx) // TILE_SIZE)
            row = int((py + dy) // TILE_SIZE)
            if col < 0 or col >= INDOOR_COLS or row < 0 or row >= INDOOR_ROWS:
                return True
            if (col, row) in self.blocked:
                return True
        return False


# ---------------------------------------------------------------------------
# Minimapa em Tempo Real (Canto Superior Direito)
# ---------------------------------------------------------------------------
class MiniMap:
    def __init__(self, width: int = 216, height: int = 152) -> None:
        self.width = width
        self.height = height
        self.margin = 12
        self.blink_timer = 0.0

    def _frame(self) -> tuple[float, float, float, float, float]:
        """Retorna (map_left, map_bottom, panel_left, panel_bottom, title_y)."""
        panel_w = self.width + 8
        panel_h = self.height + 30
        panel_left = SCREEN_WIDTH - panel_w - self.margin
        panel_bottom = SCREEN_HEIGHT - panel_h - self.margin
        return panel_left + 4, panel_bottom + 4, panel_left, panel_bottom, panel_bottom + self.height + 12

    def _panel(self, title: str) -> tuple[float, float]:
        left, bottom, panel_left, panel_bottom, title_y = self._frame()
        arcade.draw_lbwh_rectangle_filled(
            panel_left, panel_bottom, self.width + 8, self.height + 30, (16, 20, 28, 228)
        )
        arcade.draw_lbwh_rectangle_outline(
            panel_left, panel_bottom, self.width + 8, self.height + 30, C_PANEL_BORDER, 2
        )
        TEXT.draw(title, panel_left + 6, title_y, C_GOLD, font_size=10, bold=True)
        return left, bottom

    def update(self, dt: float) -> None:
        self.blink_timer += dt

    def draw_world(
        self,
        world: VillageWorld,
        player_x: float,
        player_y: float,
        npcs: list[tuple[NPCData, arcade.Sprite]],
        near_building: Optional[Building],
    ) -> None:
        left, bottom = self._panel("MINI-MAPA: VILA")

        sx = self.width / MAP_COLS
        sy = self.height / MAP_ROWS

        # Fundo grama
        arcade.draw_lbwh_rectangle_filled(left, bottom, self.width, self.height, (68, 134, 58, 255))

        # Estradas, praça e lago
        for y in range(MAP_ROWS):
            for x in range(MAP_COLS):
                k = world.ground_grid[y][x]
                if k == "dirt":
                    arcade.draw_lbwh_rectangle_filled(left + x * sx, bottom + y * sy, sx + 0.5, sy + 0.5, (168, 132, 86, 255))
                elif k == "cobble":
                    arcade.draw_lbwh_rectangle_filled(left + x * sx, bottom + y * sy, sx + 0.5, sy + 0.5, (148, 152, 162, 255))
                elif k == "water":
                    arcade.draw_lbwh_rectangle_filled(left + x * sx, bottom + y * sy, sx + 0.5, sy + 0.5, (48, 118, 192, 255))

        # 12 Edifícios
        for b in world.buildings:
            bx = left + b.col * sx
            by = bottom + b.row * sy
            bw = b.width * sx
            bh = b.height * sy
            arcade.draw_lbwh_rectangle_filled(bx, by, bw, bh, (*b.roof_color, 255))
            border = C_GOLD if (near_building and near_building.id == b.id) else (30, 26, 24, 255)
            arcade.draw_lbwh_rectangle_outline(bx, by, bw, bh, border, 1.5 if border == C_GOLD else 1)

        # NPCs externos
        for npc_data, sp in npcs:
            if npc_data.location != "world":
                continue
            nx = left + (sp.center_x / TILE_SIZE) * sx
            ny = bottom + (sp.center_y / TILE_SIZE) * sy
            arcade.draw_circle_filled(nx, ny, 2.8, (105, 224, 255, 255))

        # Jogador (ponto piscante que acompanha em tempo real)
        px = left + (player_x / TILE_SIZE) * sx
        py = bottom + (player_y / TILE_SIZE) * sy
        pulse = 3.5 + 1.5 * math.sin(self.blink_timer * 7.0)
        arcade.draw_circle_filled(px, py, pulse + 1.5, (255, 255, 255, 180))
        arcade.draw_circle_filled(px, py, 3.4, (245, 72, 72, 255))

    def draw_indoor(
        self,
        room: IndoorRoom,
        player_x: float,
        player_y: float,
        npcs: list[tuple[NPCData, arcade.Sprite]],
    ) -> None:
        left, bottom = self._panel(f"INTERIOR: {room.building.name.upper()}"[:24])

        sx = self.width / INDOOR_COLS
        sy = self.height / INDOOR_ROWS

        arcade.draw_lbwh_rectangle_filled(left, bottom, self.width, self.height, (124, 92, 62, 255))
        for bx, by in room.blocked:
            arcade.draw_lbwh_rectangle_filled(left + bx * sx, bottom + by * sy, sx, sy, (68, 52, 42, 255))

        # Saída
        arcade.draw_lbwh_rectangle_filled(
            left + room.exit_col * sx, bottom + room.exit_row * sy, sx, sy, (186, 54, 54, 255)
        )

        # NPC interno
        for npc_data, sp in npcs:
            if npc_data.location != room.building.id:
                continue
            nx = left + (sp.center_x / TILE_SIZE) * sx
            ny = bottom + (sp.center_y / TILE_SIZE) * sy
            arcade.draw_circle_filled(nx, ny, 4.0, (105, 224, 255, 255))

        # Jogador
        px = left + (player_x / TILE_SIZE) * sx
        py = bottom + (player_y / TILE_SIZE) * sy
        pulse = 4.0 + 1.5 * math.sin(self.blink_timer * 7.0)
        arcade.draw_circle_filled(px, py, pulse + 1.5, (255, 255, 255, 180))
        arcade.draw_circle_filled(px, py, 4.0, (245, 72, 72, 255))


# ---------------------------------------------------------------------------
# Overlay de Diálogo com NPC
# ---------------------------------------------------------------------------
class DialogueBox:
    def __init__(self) -> None:
        self.active = False
        self.npc: Optional[NPCData] = None
        self.full_text = ""
        self.shown_chars = 0.0
        self.choice_index = 0  # 0 = Sim (Jogar), 1 = Não (Sair)

    def open(self, npc: NPCData) -> None:
        self.active = True
        self.npc = npc
        self.full_text = random.choice(npc.dialogue)
        self.shown_chars = 0.0
        self.choice_index = 0

    def close(self) -> None:
        self.active = False
        self.npc = None

    @property
    def text_finished(self) -> bool:
        return int(self.shown_chars) >= len(self.full_text)

    def update(self, dt: float) -> None:
        if self.active and not self.text_finished:
            self.shown_chars = min(len(self.full_text), self.shown_chars + dt * 55.0)

    def draw(self) -> None:
        if not self.active or self.npc is None:
            return
        w, h = 900, 236
        left = (SCREEN_WIDTH - w) / 2
        bottom = 22

        arcade.draw_lbwh_rectangle_filled(left, bottom, w, h, C_PANEL)
        arcade.draw_lbwh_rectangle_outline(left, bottom, w, h, C_PANEL_BORDER, 3)

        # Nome e título do NPC
        header = f"{self.npc.name} — {self.npc.title}"
        if self.npc.wins_against > 0:
            header += f"  (Vitórias suas: {self.npc.wins_against})"
        TEXT.draw(header, left + 22, bottom + h - 30, C_GOLD, font_size=16, bold=True)

        # Fala digitada
        visible = self.full_text[: int(self.shown_chars)]
        TEXT.draw(
            visible,
            left + 22,
            bottom + h - 66,
            C_TEXT_LIGHT,
            font_size=14,
            width=int(w - 44),
            multiline=True,
            anchor_y="top",
        )

        # Opção de jogar cartas
        if self.text_finished:
            TEXT.draw("Deseja jogar uma partida de cartas?", left + 22, bottom + 96, C_GOLD, font_size=14, bold=True)
            yes_rect = (left + 420, bottom + 80, 190, 40)
            no_rect = (left + 630, bottom + 80, 190, 40)
            for idx, (rx, ry, rw, rh, label) in enumerate(
                [(*yes_rect, "SIM — Jogar"), (*no_rect, "NÃO — Sair")]
            ):
                selected = self.choice_index == idx
                bg = (58, 128, 76, 255) if (selected and idx == 0) else (
                    (148, 56, 56, 255) if (selected and idx == 1) else (44, 50, 66, 255)
                )
                arcade.draw_lbwh_rectangle_filled(rx, ry, rw, rh, bg)
                arcade.draw_lbwh_rectangle_outline(rx, ry, rw, rh, C_GOLD if selected else (110, 114, 128, 255), 2)
                TEXT.draw(label, rx + rw / 2, ry + rh / 2, C_TEXT_LIGHT, font_size=13, bold=selected, anchor_x="center", anchor_y="center")
            TEXT.draw("Setas / A-D para escolher  •  ENTER / E para confirmar  •  ESC para fechar", left + 22, bottom + 26, C_TEXT_MUTED, font_size=11)
        else:
            TEXT.draw("Pressione E ou ENTER para avançar...", left + 22, bottom + 26, C_TEXT_MUTED, font_size=11)


# ---------------------------------------------------------------------------
# Minijogo de Cartas (4 Fileiras, 25 Cartas, Mão de 7, 1-15 + 4 Especiais, Melhor de 3)
# ---------------------------------------------------------------------------
MAX_CARDS_PER_ROW = 5


@dataclass
class RectButton:
    x: float
    y: float
    w: float
    h: float
    label: str

    def contains(self, px: float, py: float) -> bool:
        return self.x <= px <= self.x + self.w and self.y <= py <= self.y + self.h


class CardGameScene:
    """Tela completa do minijogo de cartas."""

    def __init__(self, npc: NPCData, on_finish) -> None:
        self.npc = npc
        self.on_finish = on_finish  # callback(player_won: bool, forfeited: bool)

        # Baralhos de 25 cartas
        self.player_deck: list[Card] = create_deck(seed_offset=1)
        self.enemy_deck: list[Card] = create_deck(seed_offset=2)

        # Mãos iniciais de 7 cartas aleatórias
        self.player_hand: list[Card] = [self.player_deck.pop() for _ in range(7)]
        self.enemy_hand: list[Card] = [self.enemy_deck.pop() for _ in range(7)]

        # Tabuleiro: 4 fileiras (2 do adversário, 2 do jogador)
        self.enemy_rows: list[list[Card]] = [[], []]
        self.player_rows: list[list[Card]] = [[], []]

        # Estado da partida (melhor de 3 rodadas — vence quem ganhar 2)
        self.round_number = 1
        self.player_round_wins = 0
        self.enemy_round_wins = 0
        self.player_passed = False
        self.enemy_passed = False
        self.turn = "player"  # "player" ou "enemy"
        self.ai_think_timer = 0.0

        # Interação
        self.selected_hand_idx: Optional[int] = None
        self.hover_hand_idx: Optional[int] = None
        self.hover_row_idx: Optional[int] = None
        self.log_message = f"Duelo iniciado contra {npc.name}! Selecione uma carta e clique em uma de suas fileiras."

        # Modais: None, "round_end", "forfeit_confirm", "match_end"
        self.modal: Optional[str] = None
        self.round_result_text = ""
        self.match_won = False
        self.match_forfeited = False

        # Botões fixos
        self.btn_pass = RectButton(30, 215, 195, 44, "Passar Rodada (P)")
        self.btn_forfeit = RectButton(30, 155, 195, 44, "Desistir (ESC)")

        # Botões de modais
        self.btn_modal_primary = RectButton(SCREEN_WIDTH / 2 - 190, SCREEN_HEIGHT / 2 - 78, 175, 46, "Continuar")
        self.btn_modal_secondary = RectButton(SCREEN_WIDTH / 2 + 15, SCREEN_HEIGHT / 2 - 78, 175, 46, "Desistir")
        self.btn_modal_return = RectButton(SCREEN_WIDTH / 2 - 120, SCREEN_HEIGHT / 2 - 82, 240, 48, "Voltar à Vila (ENTER)")

        # Geometria das 4 fileiras (à direita do painel de placar)
        self.board_x = 260
        self.board_w = 980
        self.row_h = 104
        # De cima para baixo: enemy_row 1 (Retaguarda), enemy_row 0 (Vanguarda), player_row 0 (Vanguarda), player_row 1 (Retaguarda)
        self.enemy_row_rects = [
            (self.board_x, 462, self.board_w, self.row_h),  # enemy row 0 (frente)
            (self.board_x, 578, self.board_w, self.row_h),  # enemy row 1 (fundo)
        ]
        self.player_row_rects = [
            (self.board_x, 326, self.board_w, self.row_h),  # player row 0 (frente)
            (self.board_x, 210, self.board_w, self.row_h),  # player row 1 (fundo)
        ]

    # --- Cálculo de Forças ---
    @staticmethod
    def row_strength(row: list[Card]) -> int:
        return sum(c.value for c in row)

    @property
    def player_strength(self) -> int:
        return self.row_strength(self.player_rows[0]) + self.row_strength(self.player_rows[1])

    @property
    def enemy_strength(self) -> int:
        return self.row_strength(self.enemy_rows[0]) + self.row_strength(self.enemy_rows[1])

    def _has_player_space(self) -> bool:
        return len(self.player_rows[0]) < MAX_CARDS_PER_ROW or len(self.player_rows[1]) < MAX_CARDS_PER_ROW

    def _has_enemy_space(self) -> bool:
        return len(self.enemy_rows[0]) < MAX_CARDS_PER_ROW or len(self.enemy_rows[1]) < MAX_CARDS_PER_ROW

    # --- Aplicação de Cartas e Efeitos Especiais ---
    def _play_card(self, side: str, hand_idx: int, row_idx: int) -> bool:
        is_player = side == "player"
        hand = self.player_hand if is_player else self.enemy_hand
        deck = self.player_deck if is_player else self.enemy_deck
        my_rows = self.player_rows if is_player else self.enemy_rows
        opp_rows = self.enemy_rows if is_player else self.player_rows
        actor = "Você" if is_player else self.npc.name

        if not (0 <= hand_idx < len(hand)):
            return False
        card = hand[hand_idx]

        # Cartas normais precisam de espaço na fileira
        if not card.is_special and len(my_rows[row_idx]) >= MAX_CARDS_PER_ROW:
            if is_player:
                self.log_message = "Esta fileira já está cheia (máx. 5 cartas)! Escolha a outra fileira."
            return False

        hand.pop(hand_idx)

        if card.effect == CardEffect.NONE:
            my_rows[row_idx].append(card)
            self.log_message = f"{actor} jogou {card.name} (Força {card.value}) na Fileira {row_idx + 1}."

        elif card.effect == CardEffect.DRAW_2:
            drawn = 0
            for _ in range(2):
                if deck:
                    hand.append(deck.pop())
                    drawn += 1
            self.log_message = f"{actor} usou {card.name}: comprou {drawn} carta(s)!"

        elif card.effect == CardEffect.DESTROY_STRONGEST:
            best_val = -1
            best_target: Optional[tuple[int, int]] = None
            for r_i, r in enumerate(opp_rows):
                for c_i, c in enumerate(r):
                    if c.value > best_val:
                        best_val = c.value
                        best_target = (r_i, c_i)
            if best_target is not None:
                destroyed = opp_rows[best_target[0]].pop(best_target[1])
                self.log_message = f"{actor} usou {card.name}: destruiu {destroyed.name} (Força {destroyed.value})!"
            else:
                self.log_message = f"{actor} usou {card.name}, mas o adversário não tinha cartas no tabuleiro."

        elif card.effect == CardEffect.BUFF_ROW:
            target_row = my_rows[row_idx]
            if target_row:
                for c in target_row:
                    c.value += 1
                self.log_message = f"{actor} usou {card.name}: +1 em {len(target_row)} carta(s) da Fileira {row_idx + 1}!"
            else:
                self.log_message = f"{actor} usou {card.name} na Fileira {row_idx + 1} (vazia)."

        elif card.effect == CardEffect.DOUBLE_ROW:
            target_row = my_rows[row_idx]
            if target_row:
                for c in target_row:
                    c.value *= 2
                self.log_message = f"{actor} usou {card.name}: duplicou a força da Fileira {row_idx + 1}!"
            else:
                self.log_message = f"{actor} usou {card.name} na Fileira {row_idx + 1} (vazia)."

        return True

    def _advance_turn(self) -> None:
        # Auto-passa se não houver cartas ou se só houver cartas normais sem espaço
        if not self.player_passed:
            can_play_p = bool(self.player_hand) and (
                self._has_player_space() or any(c.is_special for c in self.player_hand)
            )
            if not can_play_p:
                self.player_passed = True

        if not self.enemy_passed:
            can_play_e = bool(self.enemy_hand) and (
                self._has_enemy_space() or any(c.is_special for c in self.enemy_hand)
            )
            if not can_play_e:
                self.enemy_passed = True

        if self.player_passed and self.enemy_passed:
            self._finish_round()
            return

        if self.turn == "player":
            if not self.enemy_passed:
                self.turn = "enemy"
                self.ai_think_timer = 0.65
            else:
                self.turn = "player"
        else:
            if not self.player_passed:
                self.turn = "player"
            else:
                self.turn = "enemy"
                self.ai_think_timer = 0.55

    def _finish_round(self) -> None:
        ps = self.player_strength
        es = self.enemy_strength
        if ps > es:
            self.player_round_wins += 1
            winner_msg = f"Você venceu a Rodada {self.round_number}! ({ps} vs {es})"
        elif es > ps:
            self.enemy_round_wins += 1
            winner_msg = f"{self.npc.name} venceu a Rodada {self.round_number}! ({es} vs {ps})"
        else:
            # Empate na rodada: se for a 3ª rodada e estiver 1x1, decide por quem tem mais cartas; caso contrário ninguém pontua
            if self.round_number >= 3 and self.player_round_wins == self.enemy_round_wins:
                if len(self.player_hand) >= len(self.enemy_hand):
                    self.player_round_wins += 1
                    winner_msg = f"Empate ({ps} vs {es})! Desempate por mão: Você venceu a rodada!"
                else:
                    self.enemy_round_wins += 1
                    winner_msg = f"Empate ({ps} vs {es})! Desempate por mão: {self.npc.name} venceu!"
            else:
                winner_msg = f"Rodada {self.round_number} empatada! ({ps} vs {es})"

        self.round_result_text = winner_msg

        # Verifica se alguém já venceu 2 rodadas (melhor de 3)
        if self.player_round_wins >= 2:
            self.match_won = True
            self.modal = "match_end"
        elif self.enemy_round_wins >= 2:
            self.match_won = False
            self.modal = "match_end"
        elif self.round_number >= 3:
            self.match_won = self.player_round_wins >= self.enemy_round_wins
            self.modal = "match_end"
        else:
            self.modal = "round_end"

    def _start_next_round(self) -> None:
        self.round_number += 1
        self.enemy_rows = [[], []]
        self.player_rows = [[], []]
        self.player_passed = False
        self.enemy_passed = False
        self.selected_hand_idx = None
        self.modal = None

        # Cada jogador compra até 3 cartas do baralho de 25 para a nova rodada
        for _ in range(3):
            if self.player_deck and len(self.player_hand) < 10:
                self.player_hand.append(self.player_deck.pop())
            if self.enemy_deck and len(self.enemy_hand) < 10:
                self.enemy_hand.append(self.enemy_deck.pop())

        self.turn = "player"
        self.log_message = f"Rodada {self.round_number} iniciada! Sua vez de jogar."

    # --- IA do Adversário ---
    def _run_ai_turn(self) -> None:
        if not self.enemy_hand:
            self.enemy_passed = True
            self.log_message = f"{self.npc.name} passou a rodada."
            self._advance_turn()
            return

        # Se o jogador já passou e a IA já está ganhando, passa para economizar cartas!
        if self.player_passed and self.enemy_strength > self.player_strength:
            self.enemy_passed = True
            self.log_message = f"{self.npc.name} passou a rodada (já está em vantagem)."
            self._advance_turn()
            return

        # Se a IA estiver perdendo por muito e ainda tiver rodadas pela frente, pode passar taticamente
        if (
            self.enemy_round_wins == 0
            and self.player_round_wins == 0
            and self.player_strength - self.enemy_strength > 24
            and len(self.enemy_hand) <= 4
            and random.random() < self.npc.ai_skill
        ):
            self.enemy_passed = True
            self.log_message = f"{self.npc.name} passou a rodada para guardar cartas."
            self._advance_turn()
            return

        best_move: Optional[tuple[float, int, int]] = None  # (score, hand_idx, row_idx)
        opp_max = max((c.value for r in self.player_rows for c in r), default=0)

        for idx, card in enumerate(self.enemy_hand):
            if card.effect == CardEffect.DESTROY_STRONGEST:
                if opp_max >= 7:
                    score = opp_max * 1.4
                    if best_move is None or score > best_move[0]:
                        best_move = (score, idx, 0)
            elif card.effect == CardEffect.DOUBLE_ROW:
                for r_i in (0, 1):
                    rs = self.row_strength(self.enemy_rows[r_i])
                    if rs >= 8:
                        score = rs * 1.25
                        if best_move is None or score > best_move[0]:
                            best_move = (score, idx, r_i)
            elif card.effect == CardEffect.BUFF_ROW:
                for r_i in (0, 1):
                    cnt = len(self.enemy_rows[r_i])
                    if cnt >= 2:
                        score = cnt * 2.5
                        if best_move is None or score > best_move[0]:
                            best_move = (score, idx, r_i)
            elif card.effect == CardEffect.DRAW_2:
                if len(self.enemy_deck) >= 1 and len(self.enemy_hand) <= 6:
                    score = 11.0
                    if best_move is None or score > best_move[0]:
                        best_move = (score, idx, 0)
            else:
                # Carta numérica: escolhe fileira com espaço
                valid_rows = [r_i for r_i in (0, 1) if len(self.enemy_rows[r_i]) < MAX_CARDS_PER_ROW]
                if valid_rows:
                    # Prefere agrupar cartas na mesma fileira para sinergia com +1 / x2
                    target_r = max(valid_rows, key=lambda r_i: len(self.enemy_rows[r_i]))
                    noise = random.uniform(-2.0, 2.0) * (1.0 - self.npc.ai_skill)
                    score = card.value + noise
                    if best_move is None or score > best_move[0]:
                        best_move = (score, idx, target_r)

        if best_move is None:
            # Tenta qualquer carta especial restante ou passa
            if self.enemy_hand and self.enemy_hand[0].is_special:
                self._play_card("enemy", 0, 0)
            else:
                self.enemy_passed = True
                self.log_message = f"{self.npc.name} passou a rodada."
        else:
            _, h_idx, r_idx = best_move
            self._play_card("enemy", h_idx, r_idx)

        self._advance_turn()

    # --- Loop & Entrada ---
    def update(self, dt: float) -> None:
        if self.modal is not None:
            return
        if self.turn == "enemy":
            self.ai_think_timer -= dt
            if self.ai_think_timer <= 0:
                self._run_ai_turn()

    def _hand_card_rects(self) -> list[tuple[float, float, float, float]]:
        n = len(self.player_hand)
        if n == 0:
            return []
        card_w, card_h = 104, 134
        gap = min(14, max(4, (self.board_w - n * card_w) / max(1, n - 1)))
        total_w = n * card_w + max(0, n - 1) * gap
        start_x = self.board_x + (self.board_w - total_w) / 2
        y = 32
        rects = []
        for i in range(n):
            lift = 16 if (i == self.selected_hand_idx or i == self.hover_hand_idx) else 0
            rects.append((start_x + i * (card_w + gap), y + lift, card_w, card_h))
        return rects

    def on_mouse_motion(self, x: float, y: float) -> None:
        if self.modal is not None:
            return
        self.hover_hand_idx = None
        for i, (cx, cy, cw, ch) in enumerate(self._hand_card_rects()):
            if cx <= x <= cx + cw and cy <= y <= cy + ch:
                self.hover_hand_idx = i
                break

        self.hover_row_idx = None
        for r_i, (rx, ry, rw, rh) in enumerate(self.player_row_rects):
            if rx <= x <= rx + rw and ry <= y <= ry + rh:
                self.hover_row_idx = r_i
                break

    def on_mouse_press(self, x: float, y: float) -> None:
        if self.modal == "round_end":
            if self.btn_modal_primary.contains(x, y):
                self._start_next_round()
            elif self.btn_modal_secondary.contains(x, y):
                self.modal = "forfeit_confirm"
            return

        if self.modal == "forfeit_confirm":
            if self.btn_modal_primary.contains(x, y):
                self.modal = None
            elif self.btn_modal_secondary.contains(x, y):
                self.match_won = False
                self.match_forfeited = True
                self.modal = "match_end"
            return

        if self.modal == "match_end":
            if self.btn_modal_return.contains(x, y):
                self.on_finish(self.match_won, self.match_forfeited)
            return

        # Botão Desistir sempre acessível
        if self.btn_forfeit.contains(x, y):
            self.modal = "forfeit_confirm"
            return

        if self.turn != "player" or self.player_passed:
            return

        # Botão Passar Rodada
        if self.btn_pass.contains(x, y):
            self.player_passed = True
            self.selected_hand_idx = None
            self.log_message = "Você passou a rodada."
            self._advance_turn()
            return

        # Seleção de carta na mão
        for i, (cx, cy, cw, ch) in enumerate(self._hand_card_rects()):
            if cx <= x <= cx + cw and cy <= y <= cy + ch:
                self.selected_hand_idx = i if self.selected_hand_idx != i else None
                return

        # Clique em uma das 2 fileiras do jogador para jogar a carta selecionada
        if self.selected_hand_idx is not None:
            for r_i, (rx, ry, rw, rh) in enumerate(self.player_row_rects):
                if rx <= x <= rx + rw and ry <= y <= ry + rh:
                    if self._play_card("player", self.selected_hand_idx, r_i):
                        self.selected_hand_idx = None
                        self._advance_turn()
                    return

    def on_key_press(self, symbol: int) -> None:
        if self.modal == "round_end":
            if symbol in (arcade.key.ENTER, arcade.key.SPACE):
                self._start_next_round()
            elif symbol == arcade.key.ESCAPE:
                self.modal = "forfeit_confirm"
            return

        if self.modal == "forfeit_confirm":
            if symbol == arcade.key.ESCAPE:
                self.modal = None
            elif symbol == arcade.key.ENTER:
                self.match_won = False
                self.match_forfeited = True
                self.modal = "match_end"
            return

        if self.modal == "match_end":
            if symbol in (arcade.key.ENTER, arcade.key.SPACE, arcade.key.ESCAPE):
                self.on_finish(self.match_won, self.match_forfeited)
            return

        if symbol == arcade.key.ESCAPE:
            self.modal = "forfeit_confirm"
        elif symbol == arcade.key.P and self.turn == "player" and not self.player_passed:
            self.player_passed = True
            self.selected_hand_idx = None
            self.log_message = "Você passou a rodada."
            self._advance_turn()

    # --- Desenho ---
    def _draw_card(
        self,
        card: Card,
        x: float,
        y: float,
        w: float,
        h: float,
        selected: bool = False,
        hovered: bool = False,
        compact: bool = False,
    ) -> None:
        if card.effect == CardEffect.DRAW_2:
            bg = (42, 92, 152, 255)
            accent = (138, 206, 255, 255)
        elif card.effect == CardEffect.DESTROY_STRONGEST:
            bg = (148, 42, 48, 255)
            accent = (255, 162, 154, 255)
        elif card.effect == CardEffect.BUFF_ROW:
            bg = (44, 122, 72, 255)
            accent = (152, 242, 178, 255)
        elif card.effect == CardEffect.DOUBLE_ROW:
            bg = (112, 54, 152, 255)
            accent = (242, 204, 96, 255)
        else:
            bg = (232, 220, 192, 255)
            accent = (54, 42, 30, 255)

        border = C_GOLD if selected else ((255, 245, 200, 255) if hovered else (62, 50, 38, 255))
        bw = 3 if (selected or hovered) else 2

        arcade.draw_lbwh_rectangle_filled(x, y, w, h, bg)
        arcade.draw_lbwh_rectangle_outline(x, y, w, h, border, bw)
        # Moldura interna pixelada
        arcade.draw_lbwh_rectangle_outline(x + 4, y + 4, w - 8, h - 8, (255, 255, 255, 45), 1)

        if card.is_special:
            TEXT.draw("ESPECIAL", x + w / 2, y + h - 18, accent, font_size=8 if compact else 9, bold=True, anchor_x="center")
            TEXT.draw(card.short_tag, x + w / 2, y + h / 2 + 4, (255, 255, 255, 255), font_size=10 if compact else 11, bold=True, anchor_x="center", anchor_y="center")
            TEXT.draw(card.name[:13], x + w / 2, y + 14, accent, font_size=8 if compact else 9, anchor_x="center")
        else:
            # Círculo de poder
            cx, cy = x + w / 2, y + h / 2 + (8 if not compact else 6)
            r = 22 if not compact else 18
            circle_col = (46, 134, 72, 255) if card.value > card.base_value else (52, 42, 34, 255)
            arcade.draw_circle_filled(cx, cy, r, circle_col)
            arcade.draw_circle_outline(cx, cy, r, C_GOLD, 2)
            TEXT.draw(str(card.value), cx, cy, (255, 248, 224, 255), font_size=18 if not compact else 15, bold=True, anchor_x="center", anchor_y="center")
            TEXT.draw(card.name[:12], x + w / 2, y + 12, accent, font_size=9 if not compact else 8, bold=True, anchor_x="center")

    def draw(self) -> None:
        # Mesa de feltro verde-escuro com borda de madeira
        arcade.draw_lbwh_rectangle_filled(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, (20, 48, 36, 255))
        arcade.draw_lbwh_rectangle_outline(8, 8, SCREEN_WIDTH - 16, SCREEN_HEIGHT - 16, (108, 72, 40, 255), 6)

        # Barra superior (título + log de ação)
        arcade.draw_lbwh_rectangle_filled(16, SCREEN_HEIGHT - 58, SCREEN_WIDTH - 32, 42, (18, 24, 32, 235))
        arcade.draw_lbwh_rectangle_outline(16, SCREEN_HEIGHT - 58, SCREEN_WIDTH - 32, 42, C_PANEL_BORDER, 2)
        TEXT.draw(f"DUELO DE CARTAS  •  RODADA {self.round_number}/3", 28, SCREEN_HEIGHT - 44, C_GOLD, font_size=13, bold=True)
        TEXT.draw(self.log_message, 520, SCREEN_HEIGHT - 44, C_TEXT_LIGHT, font_size=12)

        # Painel Esquerdo: Placar de Forças e Rodadas
        px, py, pw, ph = 20, 28, 220, SCREEN_HEIGHT - 100
        arcade.draw_lbwh_rectangle_filled(px, py, pw, ph, (20, 26, 36, 238))
        arcade.draw_lbwh_rectangle_outline(px, py, pw, ph, C_PANEL_BORDER, 2)

        # Bloco Adversário
        TEXT.draw(self.npc.name.upper(), px + pw / 2, py + ph - 32, C_RED, font_size=14, bold=True, anchor_x="center")
        TEXT.draw(f"FORÇA: {self.enemy_strength}", px + pw / 2, py + ph - 66, C_TEXT_LIGHT, font_size=22, bold=True, anchor_x="center")
        TEXT.draw(f"Mão: {len(self.enemy_hand)}  |  Baralho: {len(self.enemy_deck)}", px + pw / 2, py + ph - 94, C_TEXT_MUTED, font_size=11, anchor_x="center")
        # Gemas de rodadas vencidas (Adversário)
        TEXT.draw("Rodadas:", px + 18, py + ph - 124, C_TEXT_MUTED, font_size=11)
        for g in range(2):
            col = C_RED if g < self.enemy_round_wins else (58, 62, 74, 255)
            arcade.draw_circle_filled(px + 118 + g * 30, py + ph - 120, 9, col)
            arcade.draw_circle_outline(px + 118 + g * 30, py + ph - 120, 9, C_GOLD, 1.5)
        if self.enemy_passed:
            TEXT.draw("PASSOU", px + pw / 2, py + ph - 150, C_GOLD, font_size=12, bold=True, anchor_x="center")

        # Divisor central do placar
        arcade.draw_line(px + 16, py + ph - 175, px + pw - 16, py + ph - 175, C_PANEL_BORDER, 2)
        turn_txt = "SUA VEZ" if self.turn == "player" else f"VEZ DE {self.npc.name.upper()}"
        turn_col = C_GREEN if self.turn == "player" else C_GOLD
        TEXT.draw(turn_txt, px + pw / 2, py + ph - 205, turn_col, font_size=13, bold=True, anchor_x="center")
        arcade.draw_line(px + 16, py + ph - 224, px + pw - 16, py + ph - 224, C_PANEL_BORDER, 2)

        # Bloco Jogador
        TEXT.draw("VOCÊ", px + pw / 2, py + ph - 256, C_GREEN, font_size=14, bold=True, anchor_x="center")
        TEXT.draw(f"FORÇA: {self.player_strength}", px + pw / 2, py + ph - 290, C_TEXT_LIGHT, font_size=22, bold=True, anchor_x="center")
        TEXT.draw(f"Mão: {len(self.player_hand)}  |  Baralho: {len(self.player_deck)}", px + pw / 2, py + ph - 318, C_TEXT_MUTED, font_size=11, anchor_x="center")
        TEXT.draw("Rodadas:", px + 18, py + ph - 348, C_TEXT_MUTED, font_size=11)
        for g in range(2):
            col = C_GREEN if g < self.player_round_wins else (58, 62, 74, 255)
            arcade.draw_circle_filled(px + 118 + g * 30, py + ph - 344, 9, col)
            arcade.draw_circle_outline(px + 118 + g * 30, py + ph - 344, 9, C_GOLD, 1.5)
        if self.player_passed:
            TEXT.draw("VOCÊ PASSOU", px + pw / 2, py + ph - 374, C_GOLD, font_size=12, bold=True, anchor_x="center")

        # Botões Passar e Desistir
        for btn, bg in (
            (self.btn_pass, (52, 112, 78, 255) if (self.turn == "player" and not self.player_passed) else (58, 62, 70, 255)),
            (self.btn_forfeit, (142, 48, 48, 255)),
        ):
            arcade.draw_lbwh_rectangle_filled(btn.x, btn.y, btn.w, btn.h, bg)
            arcade.draw_lbwh_rectangle_outline(btn.x, btn.y, btn.w, btn.h, C_PANEL_BORDER, 2)
            TEXT.draw(btn.label, btn.x + btn.w / 2, btn.y + btn.h / 2, C_TEXT_LIGHT, font_size=12, bold=True, anchor_x="center", anchor_y="center")

        # Dica de carta selecionada/hover
        inspect_idx = self.selected_hand_idx if self.selected_hand_idx is not None else self.hover_hand_idx
        if inspect_idx is not None and 0 <= inspect_idx < len(self.player_hand):
            c = self.player_hand[inspect_idx]
            TEXT.draw(c.name, px + 14, py + 96, C_GOLD, font_size=12, bold=True)
            TEXT.draw(c.description, px + 14, py + 82, C_TEXT_LIGHT, font_size=10, width=int(pw - 28), multiline=True, anchor_y="top")
        else:
            TEXT.draw("Clique numa carta da mão e depois em uma das suas 2 fileiras.", px + 14, py + 86, C_TEXT_MUTED, font_size=10, width=int(pw - 28), multiline=True, anchor_y="top")

        # --- Tabuleiro: 4 Fileiras (2 do Adversário + 2 do Jogador) ---
        # Linha divisória entre os lados
        arcade.draw_line(self.board_x, 446, self.board_x + self.board_w, 446, C_GOLD, 2)

        row_defs = [
            (self.enemy_row_rects[1], self.enemy_rows[1], "ADV. FILEIRA 2", False, 1),
            (self.enemy_row_rects[0], self.enemy_rows[0], "ADV. FILEIRA 1", False, 0),
            (self.player_row_rects[0], self.player_rows[0], "SUA FILEIRA 1", True, 0),
            (self.player_row_rects[1], self.player_rows[1], "SUA FILEIRA 2", True, 1),
        ]

        for (rx, ry, rw, rh), cards, label, is_player_row, r_idx in row_defs:
            highlight = is_player_row and self.selected_hand_idx is not None and self.turn == "player"
            hovered = highlight and self.hover_row_idx == r_idx
            bg = (42, 92, 66, 230) if hovered else ((30, 70, 52, 220) if is_player_row else (46, 36, 42, 220))
            border = C_GOLD if hovered else ((120, 210, 140, 255) if highlight else (96, 118, 104, 255))
            arcade.draw_lbwh_rectangle_filled(rx, ry, rw, rh, bg)
            arcade.draw_lbwh_rectangle_outline(rx, ry, rw, rh, border, 3 if hovered else 2)

            # Placar individual da fileira
            arcade.draw_lbwh_rectangle_filled(rx + 6, ry + 6, 108, rh - 12, (16, 22, 28, 210))
            TEXT.draw(label, rx + 60, ry + rh - 26, C_TEXT_MUTED, font_size=9, bold=True, anchor_x="center")
            TEXT.draw(str(self.row_strength(cards)), rx + 60, ry + 34, C_GOLD, font_size=22, bold=True, anchor_x="center", anchor_y="center")

            # Espaços de cartas (5 slots)
            slot_w, slot_h = 132, 88
            avail = rw - 152
            gap = (avail - MAX_CARDS_PER_ROW * slot_w) / (MAX_CARDS_PER_ROW - 1)
            start_x = rx + 140
            for s in range(MAX_CARDS_PER_ROW):
                sx = start_x + s * (slot_w + gap)
                sy = ry + (rh - slot_h) / 2
                if s < len(cards):
                    self._draw_card(cards[s], sx, sy, slot_w, slot_h, compact=True)
                else:
                    arcade.draw_lbwh_rectangle_outline(sx, sy, slot_w, slot_h, (255, 255, 255, 35), 1)

        # --- Mão do Jogador ---
        TEXT.draw("SUA MÃO", self.board_x, 180, C_GOLD, font_size=11, bold=True)
        for i, (cx, cy, cw, ch) in enumerate(self._hand_card_rects()):
            self._draw_card(
                self.player_hand[i],
                cx,
                cy,
                cw,
                ch,
                selected=(i == self.selected_hand_idx),
                hovered=(i == self.hover_hand_idx),
            )

        # --- Modais ---
        if self.modal is not None:
            arcade.draw_lbwh_rectangle_filled(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, (0, 0, 0, 165))
            mw, mh = 520, 250
            mx, my = (SCREEN_WIDTH - mw) / 2, (SCREEN_HEIGHT - mh) / 2
            arcade.draw_lbwh_rectangle_filled(mx, my, mw, mh, C_PANEL)
            arcade.draw_lbwh_rectangle_outline(mx, my, mw, mh, C_PANEL_BORDER, 3)

            if self.modal == "round_end":
                TEXT.draw(f"FIM DA RODADA {self.round_number}", SCREEN_WIDTH / 2, my + mh - 48, C_GOLD, font_size=20, bold=True, anchor_x="center")
                TEXT.draw(self.round_result_text, SCREEN_WIDTH / 2, my + mh - 96, C_TEXT_LIGHT, font_size=14, anchor_x="center")
                TEXT.draw(f"Placar de Rodadas: VOCÊ {self.player_round_wins} x {self.enemy_round_wins} {self.npc.name}", SCREEN_WIDTH / 2, my + mh - 128, C_GOLD, font_size=13, bold=True, anchor_x="center")
                for btn, lbl, bg in (
                    (self.btn_modal_primary, "Continuar (ENTER)", (52, 132, 78, 255)),
                    (self.btn_modal_secondary, "Desistir (ESC)", (152, 54, 54, 255)),
                ):
                    arcade.draw_lbwh_rectangle_filled(btn.x, btn.y, btn.w, btn.h, bg)
                    arcade.draw_lbwh_rectangle_outline(btn.x, btn.y, btn.w, btn.h, C_GOLD, 2)
                    TEXT.draw(lbl, btn.x + btn.w / 2, btn.y + btn.h / 2, C_TEXT_LIGHT, font_size=13, bold=True, anchor_x="center", anchor_y="center")

            elif self.modal == "forfeit_confirm":
                TEXT.draw("DESISTIR DA PARTIDA?", SCREEN_WIDTH / 2, my + mh - 52, C_RED, font_size=20, bold=True, anchor_x="center")
                TEXT.draw("Se desistir agora, a vitória será concedida ao adversário.", SCREEN_WIDTH / 2, my + mh - 102, C_TEXT_LIGHT, font_size=13, anchor_x="center")
                for btn, lbl, bg in (
                    (self.btn_modal_primary, "Continuar Jogando", (52, 132, 78, 255)),
                    (self.btn_modal_secondary, "Sim, Desistir", (158, 48, 48, 255)),
                ):
                    arcade.draw_lbwh_rectangle_filled(btn.x, btn.y, btn.w, btn.h, bg)
                    arcade.draw_lbwh_rectangle_outline(btn.x, btn.y, btn.w, btn.h, C_GOLD, 2)
                    TEXT.draw(lbl, btn.x + btn.w / 2, btn.y + btn.h / 2, C_TEXT_LIGHT, font_size=13, bold=True, anchor_x="center", anchor_y="center")

            elif self.modal == "match_end":
                title = "VOCÊ VENCEU A PARTIDA!" if self.match_won else "VOCÊ PERDEU A PARTIDA!"
                tcol = C_GREEN if self.match_won else C_RED
                TEXT.draw(title, SCREEN_WIDTH / 2, my + mh - 54, tcol, font_size=22, bold=True, anchor_x="center")
                sub = (
                    "Você desistiu do duelo."
                    if self.match_forfeited
                    else f"Placar final de rodadas: VOCÊ {self.player_round_wins} x {self.enemy_round_wins} {self.npc.name}"
                )
                TEXT.draw(sub, SCREEN_WIDTH / 2, my + mh - 106, C_TEXT_LIGHT, font_size=14, anchor_x="center")
                btn = self.btn_modal_return
                arcade.draw_lbwh_rectangle_filled(btn.x, btn.y, btn.w, btn.h, (58, 118, 178, 255))
                arcade.draw_lbwh_rectangle_outline(btn.x, btn.y, btn.w, btn.h, C_GOLD, 2)
                TEXT.draw(btn.label, btn.x + btn.w / 2, btn.y + btn.h / 2, C_TEXT_LIGHT, font_size=14, bold=True, anchor_x="center", anchor_y="center")


# ---------------------------------------------------------------------------
# Janela Principal do Jogo (Máquina de Cenas: world / indoor / cards)
# ---------------------------------------------------------------------------
class ChartarumWindow(arcade.Window):
    def __init__(self) -> None:
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE, resizable=False)
        arcade.set_background_color(C_BG_DARK)

        self.art = PixelArtFactory()
        self.buildings = build_village_buildings()
        self.building_map = {b.id: b for b in self.buildings}
        self.world = VillageWorld(self.art, self.buildings)
        self.indoor_rooms: dict[str, IndoorRoom] = {b.id: IndoorRoom(self.art, b) for b in self.buildings}

        # Câmeras
        self.world_camera = arcade.Camera2D()
        self.gui_camera = arcade.Camera2D()

        # Jogador masculino pixelado
        self.player_frames = self.art.get_character_frames(
            "hero_male",
            hair_color=(72, 46, 28),
            tunic_color=(48, 108, 186),
            pants_color=(52, 56, 72),
        )
        self.player_dir = "down"
        self.player_anim_timer = 0.0
        self.player_frame_idx = 0
        self.player_sprite = arcade.Sprite(
            self.player_frames["down"][0],
            scale=2.0,
            center_x=22.5 * TILE_SIZE,
            center_y=15.5 * TILE_SIZE,
        )
        self.player_list = arcade.SpriteList()
        self.player_list.append(self.player_sprite)
        self.saved_world_pos = (self.player_sprite.center_x, self.player_sprite.center_y)

        # 15 NPCs (sprites organizados por localização)
        self.npcs_data = build_village_npcs()
        self.npc_entries: list[tuple[NPCData, arcade.Sprite]] = []
        self.world_npc_sprites = arcade.SpriteList()
        self.indoor_npc_sprites: dict[str, arcade.SpriteList] = {b.id: arcade.SpriteList() for b in self.buildings}
        for npc in self.npcs_data:
            frames = self.art.get_character_frames(
                npc.id,
                hair_color=npc.hair_color,
                tunic_color=npc.tunic_color,
                pants_color=npc.pants_color,
                hat_color=npc.hat_color,
                beard=npc.beard,
            )
            sp = arcade.Sprite(
                frames["down"][0],
                scale=2.0,
                center_x=(npc.col + 0.5) * TILE_SIZE,
                center_y=(npc.row + 0.5) * TILE_SIZE,
            )
            self.npc_entries.append((npc, sp))
            if npc.location == "world":
                self.world_npc_sprites.append(sp)
            elif npc.location in self.indoor_npc_sprites:
                self.indoor_npc_sprites[npc.location].append(sp)

        # Estado da cena
        self.scene = "world"  # "world", "indoor", "cards"
        self.current_building: Optional[Building] = None
        self.previous_scene_before_cards = "world"
        self.card_game: Optional[CardGameScene] = None

        # UI / Sistemas
        self.minimap = MiniMap()
        self.dialogue = DialogueBox()
        self.keys_held: set[int] = set()
        self.total_wins = 0
        self.total_losses = 0
        self.toast_text = "Bem-vindo a Chartarum! Use WASD/Setas para andar e E para interagir."
        self.toast_timer = 6.0

        self._update_camera()

    # --- Auxiliares de proximidade ---
    def _nearest_npc(self) -> Optional[tuple[NPCData, arcade.Sprite]]:
        loc = "world" if self.scene == "world" else (self.current_building.id if self.current_building else "")
        best: Optional[tuple[float, NPCData, arcade.Sprite]] = None
        for npc, sp in self.npc_entries:
            if npc.location != loc:
                continue
            dist = math.hypot(sp.center_x - self.player_sprite.center_x, sp.center_y - self.player_sprite.center_y)
            if dist <= INTERACT_DISTANCE and (best is None or dist < best[0]):
                best = (dist, npc, sp)
        return (best[1], best[2]) if best else None

    def _nearest_door_building(self) -> Optional[Building]:
        if self.scene != "world":
            return None
        best: Optional[tuple[float, Building]] = None
        for b in self.buildings:
            dx, dy = b.door_world_pos
            dist = math.hypot(dx - self.player_sprite.center_x, dy - self.player_sprite.center_y)
            if dist <= 44.0 and (best is None or dist < best[0]):
                best = (dist, b)
        return best[1] if best else None

    def _near_indoor_exit(self) -> bool:
        if self.scene != "indoor" or self.current_building is None:
            return False
        room = self.indoor_rooms[self.current_building.id]
        ex = (room.exit_col + 0.5) * TILE_SIZE
        ey = (room.exit_row + 0.5) * TILE_SIZE
        return math.hypot(ex - self.player_sprite.center_x, ey - self.player_sprite.center_y) <= 44.0

    # --- Transições de Cena ---
    def _enter_building(self, building: Building) -> None:
        self.saved_world_pos = (self.player_sprite.center_x, self.player_sprite.center_y)
        self.current_building = building
        self.scene = "indoor"
        room = self.indoor_rooms[building.id]
        self.player_sprite.center_x = (room.exit_col + 0.5) * TILE_SIZE
        self.player_sprite.center_y = (room.exit_row + 1.1) * TILE_SIZE
        self.player_dir = "up"
        self.toast_text = f"Você entrou em: {building.name}. {building.description}"
        self.toast_timer = 4.0
        self._update_camera()

    def _exit_building(self) -> None:
        self.scene = "world"
        self.current_building = None
        self.player_sprite.center_x, self.player_sprite.center_y = self.saved_world_pos
        self.player_dir = "down"
        self.toast_text = "Você voltou para a vila."
        self.toast_timer = 2.5
        self._update_camera()

    def _start_card_game(self, npc: NPCData) -> None:
        self.previous_scene_before_cards = self.scene
        self.dialogue.close()
        self.keys_held.clear()
        self.card_game = CardGameScene(npc, on_finish=self._on_card_game_finished)
        self.scene = "cards"

    def _on_card_game_finished(self, player_won: bool, forfeited: bool) -> None:
        npc = self.card_game.npc if self.card_game else None
        if player_won:
            self.total_wins += 1
            if npc:
                npc.wins_against += 1
                self.toast_text = f"Vitória! Você derrotou {npc.name} no jogo de cartas!"
        else:
            self.total_losses += 1
            if npc:
                self.toast_text = (
                    f"Você desistiu da partida contra {npc.name}."
                    if forfeited
                    else f"{npc.name} venceu desta vez. Tente uma revanche!"
                )
        self.toast_timer = 5.0
        self.card_game = None
        self.scene = self.previous_scene_before_cards
        self._update_camera()

    # --- Câmera ---
    def _update_camera(self) -> None:
        if self.scene == "world":
            self.world_camera.zoom = 1.0
            half_w = SCREEN_WIDTH / 2
            half_h = SCREEN_HEIGHT / 2
            cx = max(half_w, min(WORLD_WIDTH - half_w, self.player_sprite.center_x))
            cy = max(half_h, min(WORLD_HEIGHT - half_h, self.player_sprite.center_y))
            self.world_camera.position = (cx, cy)
        elif self.scene == "indoor":
            # Aproxima a câmera para preencher a tela com o interior
            self.world_camera.zoom = min(
                SCREEN_WIDTH / (INDOOR_COLS * TILE_SIZE),
                SCREEN_HEIGHT / (INDOOR_ROWS * TILE_SIZE),
            ) * 0.92
            self.world_camera.position = (INDOOR_COLS * TILE_SIZE / 2, INDOOR_ROWS * TILE_SIZE / 2)

    # --- Atualização ---
    def on_update(self, delta_time: float) -> None:
        dt = min(delta_time, 0.05)
        self.minimap.update(dt)
        if self.toast_timer > 0:
            self.toast_timer = max(0.0, self.toast_timer - dt)

        if self.scene == "cards" and self.card_game is not None:
            self.card_game.update(dt)
            return

        if self.scene == "world":
            self.world.update(dt)

        if self.dialogue.active:
            self.dialogue.update(dt)
            return

        # Movimento do jogador (WASD / Setas)
        vx = 0.0
        vy = 0.0
        if arcade.key.W in self.keys_held or arcade.key.UP in self.keys_held:
            vy += 1.0
        if arcade.key.S in self.keys_held or arcade.key.DOWN in self.keys_held:
            vy -= 1.0
        if arcade.key.A in self.keys_held or arcade.key.LEFT in self.keys_held:
            vx -= 1.0
        if arcade.key.D in self.keys_held or arcade.key.RIGHT in self.keys_held:
            vx += 1.0

        if vx != 0.0 or vy != 0.0:
            length = math.hypot(vx, vy)
            vx /= length
            vy /= length

            if abs(vx) > abs(vy):
                self.player_dir = "right" if vx > 0 else "left"
            else:
                self.player_dir = "up" if vy > 0 else "down"

            dx = vx * PLAYER_SPEED * dt
            dy = vy * PLAYER_SPEED * dt

            collider = (
                self.world.is_blocked_pixel
                if self.scene == "world"
                else self.indoor_rooms[self.current_building.id].is_blocked_pixel
            )

            # Colisão separada por eixo (deslize suave)
            nx = self.player_sprite.center_x + dx
            if not collider(nx, self.player_sprite.center_y):
                self.player_sprite.center_x = nx
            ny = self.player_sprite.center_y + dy
            if not collider(self.player_sprite.center_x, ny):
                self.player_sprite.center_y = ny

            self.player_anim_timer += dt
            if self.player_anim_timer >= 0.14:
                self.player_anim_timer = 0.0
                self.player_frame_idx = (self.player_frame_idx + 1) % 3
            self.player_sprite.texture = self.player_frames[self.player_dir][self.player_frame_idx]
        else:
            self.player_frame_idx = 0
            self.player_sprite.texture = self.player_frames[self.player_dir][0]

        self._update_camera()

    # --- Desenho ---
    def on_draw(self) -> None:
        self.clear()

        if self.scene == "cards" and self.card_game is not None:
            self.gui_camera.use()
            self.card_game.draw()
            return

        # Cena do Mundo ou Interior
        self.world_camera.use()
        near_building = self._nearest_door_building()
        near_npc = self._nearest_npc()

        if self.scene == "world":
            self.world.ground_sprites.draw(pixelated=True)
            self.world.water_sprites.draw(pixelated=True)
            self.world.prop_sprites.draw(pixelated=True)
            self.world.building_sprites.draw(pixelated=True)
            self.world_npc_sprites.draw(pixelated=True)
            self.player_list.draw(pixelated=True)

            # Rótulos dos 12 edifícios
            for b in self.buildings:
                lx = (b.col + b.width / 2.0) * TILE_SIZE
                ly = (b.row + b.height) * TILE_SIZE + 6
                TEXT.draw(b.name, lx, ly, (255, 245, 210, 235), font_size=10, bold=True, anchor_x="center")

            # Prompt contextual na porta
            if near_building and not self.dialogue.active:
                dx, dy = near_building.door_world_pos
                arcade.draw_lbwh_rectangle_filled(dx - 78, dy + 22, 156, 22, (18, 22, 30, 220))
                arcade.draw_lbwh_rectangle_outline(dx - 78, dy + 22, 156, 22, C_GOLD, 1.5)
                TEXT.draw(f"[E] Entrar: {near_building.name}", dx, dy + 27, C_GOLD, font_size=10, bold=True, anchor_x="center")

        elif self.scene == "indoor" and self.current_building is not None:
            room = self.indoor_rooms[self.current_building.id]
            room.floor_sprites.draw(pixelated=True)
            room.wall_sprites.draw(pixelated=True)
            room.furniture_sprites.draw(pixelated=True)
            self.indoor_npc_sprites[self.current_building.id].draw(pixelated=True)
            self.player_list.draw(pixelated=True)

            if self._near_indoor_exit() and not self.dialogue.active:
                ex = (room.exit_col + 0.5) * TILE_SIZE
                ey = (room.exit_row + 0.5) * TILE_SIZE
                arcade.draw_lbwh_rectangle_filled(ex - 64, ey + 20, 128, 22, (18, 22, 30, 220))
                arcade.draw_lbwh_rectangle_outline(ex - 64, ey + 20, 128, 22, C_GOLD, 1.5)
                TEXT.draw("[E] Sair para a Vila", ex, ey + 25, C_GOLD, font_size=10, bold=True, anchor_x="center")

        # Prompt contextual sobre NPC próximo
        if near_npc and not self.dialogue.active:
            npc_data, sp = near_npc
            arcade.draw_lbwh_rectangle_filled(sp.center_x - 68, sp.center_y + 20, 136, 22, (18, 22, 30, 220))
            arcade.draw_lbwh_rectangle_outline(sp.center_x - 68, sp.center_y + 20, 136, 22, C_GOLD, 1.5)
            TEXT.draw(f"[E] {npc_data.name}", sp.center_x, sp.center_y + 25, C_GOLD, font_size=10, bold=True, anchor_x="center")

        # HUD + Minimapa + Diálogo (câmera de interface)
        self.gui_camera.use()
        self._draw_hud()

        if self.scene == "world":
            self.minimap.draw_world(
                self.world,
                self.player_sprite.center_x,
                self.player_sprite.center_y,
                self.npc_entries,
                near_building,
            )
        elif self.scene == "indoor" and self.current_building is not None:
            self.minimap.draw_indoor(
                self.indoor_rooms[self.current_building.id],
                self.player_sprite.center_x,
                self.player_sprite.center_y,
                self.npc_entries,
            )

        self.dialogue.draw()

    def _draw_hud(self) -> None:
        # Painel superior esquerdo
        arcade.draw_lbwh_rectangle_filled(14, SCREEN_HEIGHT - 84, 330, 70, (16, 20, 28, 220))
        arcade.draw_lbwh_rectangle_outline(14, SCREEN_HEIGHT - 84, 330, 70, C_PANEL_BORDER, 2)
        loc_name = "Vila de Chartarum" if self.scene == "world" else f"Interior: {self.current_building.name}"
        TEXT.draw(loc_name, 26, SCREEN_HEIGHT - 36, C_GOLD, font_size=14, bold=True)
        TEXT.draw(
            f"Cartas — Vitórias: {self.total_wins}  |  Derrotas: {self.total_losses}",
            26,
            SCREEN_HEIGHT - 58,
            C_TEXT_LIGHT,
            font_size=11,
        )
        TEXT.draw("WASD/Setas: Mover  •  E: Interagir/Entrar", 26, SCREEN_HEIGHT - 76, C_TEXT_MUTED, font_size=10)

        # Toast informativo
        if self.toast_timer > 0 and not self.dialogue.active:
            tw = min(1120, max(320, len(self.toast_text) * 8 + 48))
            tx = (SCREEN_WIDTH - tw) / 2
            arcade.draw_lbwh_rectangle_filled(tx, 22, tw, 36, (18, 24, 34, 225))
            arcade.draw_lbwh_rectangle_outline(tx, 22, tw, 36, C_PANEL_BORDER, 1.5)
            TEXT.draw(self.toast_text, SCREEN_WIDTH / 2, 40, C_TEXT_LIGHT, font_size=12, anchor_x="center", anchor_y="center")

    # --- Eventos de Teclado e Mouse ---
    def on_key_press(self, symbol: int, modifiers: int) -> None:
        if self.scene == "cards" and self.card_game is not None:
            self.card_game.on_key_press(symbol)
            return

        if self.dialogue.active:
            if symbol == arcade.key.ESCAPE:
                self.dialogue.close()
                return
            if not self.dialogue.text_finished:
                if symbol in (arcade.key.E, arcade.key.ENTER, arcade.key.SPACE):
                    self.dialogue.shown_chars = float(len(self.dialogue.full_text))
                return
            if symbol in (arcade.key.LEFT, arcade.key.A):
                self.dialogue.choice_index = 0
            elif symbol in (arcade.key.RIGHT, arcade.key.D):
                self.dialogue.choice_index = 1
            elif symbol in (arcade.key.ENTER, arcade.key.E, arcade.key.SPACE):
                if self.dialogue.choice_index == 0 and self.dialogue.npc is not None:
                    self._start_card_game(self.dialogue.npc)
                else:
                    self.dialogue.close()
            return

        self.keys_held.add(symbol)

        if symbol in (arcade.key.E, arcade.key.ENTER, arcade.key.SPACE):
            near_npc = self._nearest_npc()
            if near_npc is not None:
                self.keys_held.clear()
                self.dialogue.open(near_npc[0])
                return
            if self.scene == "world":
                b = self._nearest_door_building()
                if b is not None:
                    self._enter_building(b)
                    return
            elif self.scene == "indoor" and self._near_indoor_exit():
                self._exit_building()
                return
        elif symbol == arcade.key.ESCAPE and self.scene == "indoor":
            self._exit_building()

    def on_key_release(self, symbol: int, modifiers: int) -> None:
        self.keys_held.discard(symbol)

    def on_mouse_motion(self, x: float, y: float, dx: float, dy: float) -> None:
        if self.scene == "cards" and self.card_game is not None:
            self.card_game.on_mouse_motion(x, y)

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int) -> None:
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        if self.scene == "cards" and self.card_game is not None:
            self.card_game.on_mouse_press(x, y)
            return
        if self.dialogue.active and self.dialogue.text_finished:
            w = 840
            left = (SCREEN_WIDTH - w) / 2
            bottom = 22
            if left + 420 <= x <= left + 610 and bottom + 80 <= y <= bottom + 120:
                if self.dialogue.npc is not None:
                    self._start_card_game(self.dialogue.npc)
            elif left + 630 <= x <= left + 820 and bottom + 80 <= y <= bottom + 120:
                self.dialogue.close()


def main() -> None:
    window = ChartarumWindow()
    arcade.run()


if __name__ == "__main__":
    main()
