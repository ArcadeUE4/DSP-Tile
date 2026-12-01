import os
from OpenGL.GL import *
from PIL import Image

TILE_SIZE = 128


class Renderer:
    def __init__(self, tile_size=TILE_SIZE, debug_mode=True):
        self.tile_size = tile_size
        self.debug_mode = debug_mode
        self.loaded_textures = {}
        self.entities = []

    def setup_viewport(self, width, height):
        """Настройка ортографического окна для заданной области."""
        glViewport(0, 0, width, height)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()

        glOrtho(0, width, height, 0, -1, 1)

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        glEnable(GL_TEXTURE_2D)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    def load_texture(self, tile_id, image_path):
        """Загрузка текстуры в OpenGL с кэшированием.
        
        param tile_id: уникальный идентификатор тайла
        param image_path: путь к файлу изображения
        return: идентификатор текстуры OpenGL
        
        """
        if tile_id in self.loaded_textures:
            return self.loaded_textures[tile_id]

        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Файл текстуры '{image_path}' не найден.")

        img = Image.open(image_path).convert("RGBA")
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

    def load_tileset(self, tileset_dict):
        """Загрузка всех текстур из словаря.
        
        param tileset_dict: словарь {tile_id: путь_к_файлу}

        """
        for tile_id, full_path in tileset_dict.items():
            self.load_texture(tile_id, full_path)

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

    def draw_tile(self, x, y, tex_id):
        """Отрисовка одного тайла в пикселях.
        
        param x: координата X верхнего левого угла
        param y: координата Y верхнего левого угла
        param tex_id: идентификатор текстуры OpenGL
        
        """
        if tex_id is None:
            return

        glBindTexture(GL_TEXTURE_2D, tex_id)
        glColor4f(1.0, 1.0, 1.0, 1.0)

        glBegin(GL_QUADS)
        glTexCoord2f(0.0, 1.0); glVertex2f(x, y)
        glTexCoord2f(1.0, 1.0); glVertex2f(x + self.tile_size, y)
        glTexCoord2f(1.0, 0.0); glVertex2f(x + self.tile_size, y + self.tile_size)
        glTexCoord2f(0.0, 0.0); glVertex2f(x, y + self.tile_size)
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
                    self.draw_tile(c * self.tile_size, r * self.tile_size, tex_id)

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

        if not getattr(entity, "facing_right", True):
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

    def render_entities(self):
        for entity in self.entities:
            self.draw_entity(entity)
            if self.debug_mode:
                self.draw_debug_bounds(entity)