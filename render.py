import os
from OpenGL.GL import *
from PIL import Image

TILE_SIZE = 128


class Renderer:
    def __init__(self, tile_size=TILE_SIZE, debug_mode=True):
        self.tile_size = tile_size
        self.debug_mode = debug_mode
        self.loaded_textures = {}
        self.tile_uvs = {}
        self.entities = []

        self.width = 800
        self.height = 600
        self.background_texture = None
        self.bg_tile_w = 128.0
        self.bg_tile_h = 128.0

    def setup_viewport(self, width, height):
        """Настройка ортографического окна для заданной области."""
        self.width = width
        self.height = height

        glViewport(0, 0, width, height)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()

        glOrtho(0, width, height, 0, -1, 1)

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    def load_texture(self, tile_id, image_path, colorkey_black=False):
        """Загрузка текстуры в OpenGL с кэшированием.
        
        param tile_id: уникальный идентификатор тайла
        param image_path: путь к файлу изображения
        param colorkey_black: делать ли чёрный фон  прозрачным
        return: идентификатор текстуры OpenGL
        
        """
        if tile_id in self.loaded_textures:
            return self.loaded_textures[tile_id]

        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Файл текстуры '{image_path}' не найден.")

        img = Image.open(image_path).convert("RGBA")

        if colorkey_black:
            pixels = img.getdata()
            new_pixels = [
                (r, g, b, 0) if (r == 0 and g == 0 and b == 0) else (r, g, b, a)
                for (r, g, b, a) in pixels
            ]
            img.putdata(new_pixels)

        img = img.transpose(Image.FLIP_TOP_BOTTOM)

        width, height = img.size
        img_data = img.tobytes("raw", "RGBA")

        tex_id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex_id)

        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)

        glTexImage2D(
            GL_TEXTURE_2D, 0, GL_RGBA, width, height, 0,
            GL_RGBA, GL_UNSIGNED_BYTE, img_data
        )

        self.loaded_textures[tile_id] = tex_id
        return tex_id

    def load_tileset(self, tileset_dict, tile_uvs=None):
        """Загрузка всех текстур из словаря с поддержкой UV-координат ячеек.
        
        param tileset_dict: словарь {tile_id: путь_к_файлу}
        param tile_uvs: словарь {tile_id: (u0, v0, u1, v1)}

        """
        self.tile_uvs = tile_uvs if tile_uvs is not None else {}
        loaded_by_path = {}
        for tile_id, full_path in tileset_dict.items():
            if not full_path:
                self.loaded_textures[tile_id] = None
                continue
            if full_path not in loaded_by_path:
                loaded_by_path[full_path] = self.load_texture(
                    f"__tilesheet__{full_path}",
                    full_path,
                    colorkey_black=True
                )
            self.loaded_textures[tile_id] = loaded_by_path[full_path]

    def add_entity(self, entity):
        if entity not in self.entities:
            self.entities.append(entity)

    def remove_entity(self, entity):
        if entity in self.entities:
            self.entities.remove(entity)

    def clear_entities(self):
        self.entities.clear()

    def begin_frame(self, r=0.2, g=0.2, b=0.2, a=1.0):
        """Очистка экрана и подготовка к отрисовке кадра.
        param r: красный канал 
        param g: зелёный канал 
        param b: синий канал 
        param a: альфа-канал 
        
        """
        glClearColor(r, g, b, a)
        glClear(GL_COLOR_BUFFER_BIT)

    def draw_tile(self, x, y, tex_id, uv=(0.0, 0.0, 1.0, 1.0)):
        """Отрисовка одного тайла в пикселях с учётом UV-координат.
        
        param x: координата X верхнего левого угла
        param y: координата Y верхнего левого угла
        param tex_id: идентификатор текстуры OpenGL
        param uv: кортеж (u0, v0, u1, v1)
        
        """
        if tex_id is None:
            return

        u0, v0, u1, v1 = uv
        glBindTexture(GL_TEXTURE_2D, tex_id)
        glColor4f(1.0, 1.0, 1.0, 1.0)

        glBegin(GL_QUADS)
        glTexCoord2f(u0, v1); glVertex2f(x, y)
        glTexCoord2f(u1, v1); glVertex2f(x + self.tile_size, y)
        glTexCoord2f(u1, v0); glVertex2f(x + self.tile_size, y + self.tile_size)
        glTexCoord2f(u0, v0); glVertex2f(x, y + self.tile_size)
        glEnd()

    def render_grid(self, grid, rows, cols):
        """Отрисовка матрицы уровня.
        
        param grid: двумерный список идентификаторов тайлов
        param rows: количество строк
        param cols: количество столбцов
        
        """
        for r in range(rows):
            for c in range(cols):
                tile_id = grid[r][c]
                tex_id = self.loaded_textures.get(tile_id)
                if tex_id:
                    uv = self.tile_uvs.get(tile_id, (0.0, 0.0, 1.0, 1.0))
                    self.draw_tile(c * self.tile_size, r * self.tile_size, tex_id, uv)

    def set_background(self, image_path: str | None, scale: float = 2.0):
        """Загружает текстуру задника и настраивает её замощение по экрану."""
        if not image_path:
            self.background_texture = None
            return

        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Файл задника '{image_path}' не найден.")

        bg_key = f"__bg__{os.path.abspath(image_path)}"
        with Image.open(image_path) as img:
            w, h = img.size

        tex_id = self.load_texture(bg_key, image_path)
        glBindTexture(GL_TEXTURE_2D, tex_id)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        glBindTexture(GL_TEXTURE_2D, 0)

        self.background_texture = tex_id
        self.bg_tile_w = float(w * scale)
        self.bg_tile_h = float(h * scale)

    def render_background(self):
        """Отрисовывает замощённый задник во весь экран."""
        if self.background_texture is None:
            return

        repeat_x = self.width / self.bg_tile_w
        repeat_y = self.height / self.bg_tile_h

        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.background_texture)
        glColor4f(1.0, 1.0, 1.0, 1.0)

        glBegin(GL_QUADS)
        glTexCoord2f(0.0, repeat_y); glVertex2f(0.0, 0.0)
        glTexCoord2f(repeat_x, repeat_y); glVertex2f(float(self.width), 0.0)
        glTexCoord2f(repeat_x, 0.0); glVertex2f(float(self.width), float(self.height))
        glTexCoord2f(0.0, 0.0); glVertex2f(0.0, float(self.height))
        glEnd()

        glBindTexture(GL_TEXTURE_2D, 0)

    def draw_entity(self, entity):
        """Отрисовка сущности с поддержкой атласа спрайтов."""
        tex_id = entity.get_current_texture()
        if tex_id is None:
            print(f"[WARN] У сущности {entity.entity_type} нет текстуры!")
            return

        glBindTexture(GL_TEXTURE_2D, tex_id)
        glColor4f(1.0, 1.0, 1.0, 1.0)

        x, y = entity.x, entity.y
        w = getattr(entity, "scaled_width", entity.width)
        h = getattr(entity, "scaled_height", entity.height)

        u0, v0, u1, v1 = entity.get_current_uv() if hasattr(entity, "get_current_uv") else (0.0, 0.0, 1.0, 1.0)

        if getattr(entity, "facing_right", True):
            u0, u1 = u1, u0

        glBegin(GL_QUADS)
        glTexCoord2f(u0, v1); glVertex2f(x, y)
        glTexCoord2f(u1, v1); glVertex2f(x + w, y)
        glTexCoord2f(u1, v0); glVertex2f(x + w, y + h)
        glTexCoord2f(u0, v0); glVertex2f(x, y + h)
        glEnd()

    def draw_debug_bounds(self, entity):
        """Отрисовка зелёной рамки коллизий вокруг сущности."""
        if hasattr(entity, "get_bounds"):
            x, y, w, h = entity.get_bounds()
        else:
            x, y, w, h = entity.x, entity.y, entity.width, entity.height

        glDisable(GL_TEXTURE_2D)
        glLineWidth(2.0)

        if getattr(entity, "is_processing", True):
            glColor4f(0.0, 1.0, 0.0, 1.0)
        else:
            glColor4f(0.3, 0.6, 0.3, 0.7)

        glBegin(GL_LINE_LOOP)
        glVertex2f(x, y)
        glVertex2f(x + w, y)
        glVertex2f(x + w, y + h)
        glVertex2f(x, y + h)
        glEnd()

        glColor4f(1.0, 1.0, 1.0, 1.0)
        glEnable(GL_TEXTURE_2D)

    def render_entities(self, behind_bg: bool | None = None):
        """
        Отрисовка сущностей с сортировкой по глубине.

        param behind_bg: Если True, отрисовываются только сущности за фоном; 
        если False - только перед фоном; если None - все сущности.

        """
        filtered = [
            e for e in self.entities
            if behind_bg is None or getattr(e, "behind_background", False) == behind_bg
        ]
        sorted_entities = sorted(filtered, key=lambda e: getattr(e, "z", 0))

        for entity in sorted_entities:
            self.draw_entity(entity)
            if self.debug_mode:
                self.draw_debug_bounds(entity)