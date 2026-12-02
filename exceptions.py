class DSLError(Exception):
    """Базовый класс для ошибок DSL"""
    pass

class DSLFileNotFoundError(DSLError, FileNotFoundError):
    """Ошибка при отсутствии файла DSL"""
    def __init__(self, file_path):
        super().__init__(f"Файл '{file_path}' не найден.")
        self.filepath = file_path

class DSLEmptyScriptError(DSLError):
    """Ошибка при пустом скрипте DSL"""
    def __init__(self, filepath):
        super().__init__("Скрипт не содержит исполняемых команд.")
        self.filepath = filepath

class DSLSyntaxError(DSLError):
    """Синтаксическая ошибка с указанием номера строки"""
    def __init__(self, line_num, message):
        super().__init__(f"Синтаксическая ошибка в строке {line_num}: {message}")
        self.line_num = line_num
        self.message = message

class DSLResourceNotFoundError(DSLError):
    """Текстура или файл ресурса, объявленный в скрипте, не найден."""
    def __init__(self, line_num, tile_id, path):
        super().__init__(f"Строка {line_num}: Текстура для тайла '{tile_id}' не найдена по пути: '{path}'")
        self.tile_id = tile_id
        self.path = path


class DSLDimensionMismatchError(DSLSyntaxError):
    """Несоответствие заявленных размеров сетки"""
    def __init__(self, line_num, expected, actual, is_row=True):
        unit = "строк" if is_row else "колонок"
        msg = f"Несоответствие размерности сетки. Ожидалось {expected} {unit}, получено {actual}."
        super().__init__(line_num, msg)
        self.expected = expected
        self.actual = actual


class DSLUndefinedTileError(DSLError):
    """В сетке уровня используется ID тайла, который не был объявлен в блоке tiles."""
    def __init__(self, tile_id: str | int, row: int, col: int):
        super().__init__(f"Неопределённый тайл '{tile_id}' в сетке на позиции [{row}, {col}].")
        self.tile_id = tile_id
        self.position = (row, col)

