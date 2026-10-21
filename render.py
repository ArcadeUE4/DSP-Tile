import os
from OpenGL.GL import *
from PIL import Image

TILE_SIZE = 128

class Renderer:
    def __init__(self, tile_size=TILE_SIZE):
        self.tile_size = tile_size
        self.loaded_textures = {}

        self.entities = []

    def setup_viewport(self, width, height):
        """Настройка отографического окна для заданной области"""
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
        """Загрузка текстуры в OpenGL"""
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
        """Загрузка всех текстур из словаря 
        tileset_dict {tile_id: full_path}"""
        for tile_id, full_path in tileset_dict.items():
            self.load_texture(tile_id, full_path)

    def add_enitity(self, entity):
        if entity not in self.entities:
            self.entities.append(entity)

    def remove_entity(self, entity):
        if entity in self.entities:
            self.entities.remove(entity)

    def clear_entites(self):
        self.entities.clear()

    def begin_frame(self, r=0.2, g=0.2, b=0.2, a=1.0):
        """Очиска экрана и подготовка к отрисовке кадра"""
        glClearColor(r, g, b, a)
        glClear(GL_COLOR_BUFFER_BIT)

    def draw_tile(self, x, y, tex_id):
        """Отрисовка одного тайлоа в пикселях"""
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
        """Отписовка матрицы уровня"""
        for r in range(rows):
            for c in range(cols):
                tile_id = grid[r][c]
                tex_id = self.loaded_textures.get(tile_id)
                if tex_id:
                    self.draw_tile(c * self.tile_size, r * self.tile_size, tex_id)


    def draw_entity(self, entity):
        """Отрисовка сущности"""
        tex_id = entity.get_texture()
        if tex_id is None:
            return


        glBindTexture(GL_TEXTURE_2D, tex_id)
        glColor4f(1.0, 1.0, 1.0, 1.0)

        x, y = entity.x, entity.y
        w, h = entity.width, entity.height

        glBegin(GL_QUADS)
        glTexCoord2f(0.0, 1.0); glVertex2f(x, y)
        glTexCoord2f(1.0, 1.0); glVertex2f(x + w, y)
        glTexCoord2f(1.0, 0.0); glVertex2f(x + w, y + h)
        glTexCoord2f(0.0, 0.0); glVertex2f(x, y + h)
        glEnd()

    def render_entitites(self):
        for entity in self.entities:
            self.draw_entity(entity)