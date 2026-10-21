import os
from exceptions import (
    DSLFileNotFoundError,
    DSLEmptyScriptError,
    DSLSyntaxError,
    DSLResourceNotFoundError
)


class SpriteAnimation:
    "Управление спрайтами"

    def __init__(self, frames, frame_duration=0.1, looping=True, width=128, height=128):
        """Иницилизация анимации"""
        
        if not frames:
            raise ValueError("Список кадров не может быть пустым")

        self.frames = frames
        self.frames_duration = frame_duration
        self.looping = looping
        self.width = width
        self.height = height

        self.current_frame_index = 0
        self.timer = 0.0
        self.is_finished = False


    def update(self, dt: float):
        """Обновляет кадр анимании"""
        if self.is_finished:
            return

        if len (self.frames) <= 1:
            return

        self.timer += dt

        while self.timer >= self.frame_duration:
            self.timer -= self.frame_duration
            self.current_frame_index += 1

            if self.current_frame_index >= len(self.frames):
                self.current_frame_index = 0
            else:
                self.current_frame_index = len(self.frames) - 1
                self.is_finished = True
                break

    def get_current_texture(self):
        """Возращет индефикатор текущий активности текстуры OpenGL."""
        return self.frames[self.current_frame_index]

    def reset(self):
        self.current_frame_index = 0
        self.timer = 0.0
        self.is_finished = False


    @staticmethod
    def load(file_path: str, renderer):
        """Загрузка конфигурации анимации из файла .anim."""
        if not os.path.exists(file_path):
            raise DSLFileNotFoundError(file_path)

        base_dir = os.path.dirname(os.path.abspath(file_path))
        raw_lines = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for idx, line in enumerate(f, start=1):
                clean = line.strip()
                if clean and not clean.startswith('#'):
                    raw_lines.append((idx, clean))

        if not raw_lines:
            raise DSLEmptyScriptError(file_path)

        # Строка 1: animation <name> <duration> <looping> <width> <height>
        line_num, line = raw_lines[0]
        tokens = line.split()
        if tokens[0].lower() != 'animation' or len(tokens) < 6:
            raise DSLSyntaxError(
                line_num, 
                "Анимация должна начинаться с: 'animation <name> <duration> <looping: true/false> <width> <height>'."
            )

        try:
            duration = float(tokens[2])
            looping = tokens[3].lower() in ('true', '1', 'yes')
            width = int(tokens[4])
            height = int(tokens[5])
        except ValueError:
            raise DSLSyntaxError(line_num, "Некорректные параметры заголовка анимации.")

        # Строка 2: frames <count>
        if len(raw_lines) < 2:
            raise DSLSyntaxError(line_num, "Отсутствует секция 'frames <count>'.")

        f_line_num, f_line = raw_lines[1]
        f_tokens = f_line.split()
        if f_tokens[0].lower() != 'frames' or len(f_tokens) < 2:
            raise DSLSyntaxError(f_line_num, "Ожидалась директива 'frames <count>'.")

        try:
            frame_count = int(f_tokens[1])
        except ValueError:
            raise DSLSyntaxError(f_line_num, f"Количество кадров должно быть числом: '{f_tokens[1]}'")

        if len(raw_lines) - 2 < frame_count:
            raise DSLSyntaxError(
                f_line_num, 
                f"Ожидалось кадров: {frame_count}, найдено: {len(raw_lines) - 2}"
            )

        # Чтение путей к кадрам и загрузка их в OpenGL через renderer
        tex_ids = []
        for i in range(2, 2 + frame_count):
            p_line_num, p_line = raw_lines[i]
            frame_rel_path = p_line.strip()
            full_frame_path = (
                frame_rel_path if os.path.isabs(frame_rel_path) 
                else os.path.normpath(os.path.join(base_dir, frame_rel_path))
            )

            if not os.path.exists(full_frame_path):
                raise DSLResourceNotFoundError(p_line_num, f"frame_{i-2}", full_frame_path)

            # Генерируем уникальный ID для текстуры кадра в кэше рендерера
            frame_tex_id = f"{file_path}_frame_{i-2}"
            tex_id = renderer.load_texture(frame_tex_id, full_frame_path)
            tex_ids.append(tex_id)

        return SpriteAnimation(
            frames=tex_ids,
            frame_duration=duration,
            looping=looping,
            width=width,
            height=height
        )