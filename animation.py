import os
from exceptions import (
    DSLFileNotFoundError,
    DSLEmptyScriptError,
    DSLSyntaxError,
    DSLResourceNotFoundError,
)


class SpriteAnimation:
    """Управление спрайтами"""

    def __init__(
        self,
        texture_id: int,
        frame_count: int = 1,
        rows: int = 1,
        cols: int = 1,
        frame_duration: float = 0.1,
        looping: bool = True,
        width: int = 128,
        height: int = 128,
        scale: float = 1.0,
        name: str = "default",
        start_row: int = 0,
        start_col: int = 0,
    ):
        """Инициализация анимации"""
        if frame_count < 1:
            raise ValueError("Количество кадров должно быть больше 1")

        self.name = name
        self.texture_id = texture_id
        self.frame_count = frame_count
        self.rows = max(1, rows)
        self.cols = max(1, cols)
        self.start_row = max(0, start_row)
        self.start_col = max(0, start_col)

        self.frames_duration = frame_duration
        self.looping = looping
        self.width = width
        self.height = height
        self.scale = scale

        self.current_frame_index = 0
        self.timer = 0.0
        self.is_finished = False

    def update(self, dt: float):
        """Обновляет кадр анимации
        """
        if self.is_finished or self.frame_count <= 1:
            return

        self.timer += dt
        while self.timer >= self.frames_duration:
            self.timer -= self.frames_duration

            if self.looping:
                self.current_frame_index = (self.current_frame_index + 1) % self.frame_count
            else:
                self.current_frame_index += 1
                if self.current_frame_index >= self.frame_count:
                    self.current_frame_index = self.frame_count - 1
                    self.is_finished = True
                    break

    def get_current_texture(self):
        """Возвращает идентификатор единой текстуры спрайт-листа."""
        return self.texture_id

    def get_current_uv(self):
        """Вычисляет UV-координаты текущего кадра с учётом начальной ячейки."""
        base_index = self.start_row * self.cols + self.start_col + self.current_frame_index
        col = base_index % self.cols
        row = base_index // self.cols

        cell_w = 1.0 / self.cols
        cell_h = 1.0 / self.rows

        u0 = col * cell_w
        u1 = u0 + cell_w

        v1 = 1.0 - row * cell_h
        v0 = v1 - cell_h

        return (u0, v0, u1, v1)

    def reset(self):
        self.current_frame_index = 0
        self.timer = 0.0
        self.is_finished = False

    @staticmethod
    def load(file_path: str, renderer):
        """Загрузка конфигурации анимации"""
        if not os.path.exists(file_path):
            raise DSLFileNotFoundError(file_path)

        base_dir = os.path.dirname(os.path.abspath(file_path))
        raw_lines = []
        with open(file_path, "r", encoding="utf-8") as f:
            for idx, line in enumerate(f, start=1):
                clean = line.strip()
                if clean and not clean.startswith("#"):
                    raw_lines.append((idx, clean))

        if not raw_lines:
            raise DSLEmptyScriptError(file_path)

        line_num, line = raw_lines[0]
        tokens = line.split()
        if tokens[0].lower() != "animation" or len(tokens) < 6:
            raise DSLSyntaxError(
                line_num,
                "Анимация должна начинаться с: 'animation <name> <duration> <looping: true/false> <width> <height> <scale>'.",
            )

        try:
            name = tokens[1]
            duration = float(tokens[2])
            looping = tokens[3].lower() in ("true", "1", "yes")
            width = int(tokens[4])
            height = int(tokens[5])
            scale = float(tokens[6]) if len(tokens) > 6 else 1.0
        except ValueError:
            raise DSLSyntaxError(line_num, "Некорректные параметры заголовка анимации.")

        if len(raw_lines) < 2:
            raise DSLSyntaxError(line_num, "Отсутствует директива 'spritesheet <path> <frame_count> [rows] [cols]'.")

        s_line_num, s_line = raw_lines[1]
        s_tokens = s_line.split()
        if s_tokens[0].lower() != "spritesheet" or len(s_tokens) < 3:
            raise DSLSyntaxError(
                s_line_num,
                "Ожидалась 'spritesheet <path> <frame_count> [rows] [cols] [start_row] [start_col]'.",
            )

        sheet_rel_path = s_tokens[1]
        try:
            frame_count = int(s_tokens[2])
            rows = int(s_tokens[3]) if len(s_tokens) >= 4 else 1
            cols = int(s_tokens[4]) if len(s_tokens) >= 5 else frame_count
            start_row = int(s_tokens[5]) if len(s_tokens) >= 6 else 0
            start_col = int(s_tokens[6]) if len(s_tokens) >= 7 else 0
        except ValueError:
            raise DSLSyntaxError(s_line_num, "Количество кадров, строк, столбцов и смещение должны быть целыми числами.")

        full_sheet_path = (
            sheet_rel_path
            if os.path.isabs(sheet_rel_path)
            else os.path.normpath(os.path.join(base_dir, sheet_rel_path))
        )

        if not os.path.exists(full_sheet_path):
            raise DSLResourceNotFoundError(s_line_num, "spritesheet", full_sheet_path)

        sheet_tex_id = f"sheet_{full_sheet_path}"
        tex_id = renderer.load_texture(sheet_tex_id, full_sheet_path)

        return SpriteAnimation(
            texture_id=tex_id,
            frame_count=frame_count,
            rows=rows,
            cols=cols,
            frame_duration=duration,
            looping=looping,
            width=width,
            height=height,
            scale=scale,
            name=name,
            start_row=start_row,
            start_col=start_col,
        )