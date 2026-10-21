import sys
import os
import glfw

from exceptions import DSLError
from parser import SceneConfig
from window import Window
from render import Renderer
from animation import SpriteAnimation
from entity import Player
from scene_manager import SceneManager


def print_banner():
    print("Platformer Engine")


TILE_SIZE = 128
SCENES_DIR = "scenes"

def select_scene_intercative():
    """Поиск папки со сценами и предлагает выбор пользователю."""
    if not os.path.exists(SCENES_DIR):
        os.makedirs(SCENES_DIR, exist_ok=True)

    files = [f for f in os.listdir(SCENES_DIR) if f.endswith(".txt")]

    if not files:
        print(f"[ОШИБКА] В папке '{SCENES_DIR}' нет файлов сцен (.txt)!")
        sys.exit(1)

    print("\nДоступные экраны:")
    for idx, filename in enumerate(files, start=1):
        print(f"  [{idx}] {filename}")

    while True:
        choice = input(f"\nВыберите номер сцены (1-{len(files)}): ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(files):
            return os.path.join(SCENES_DIR, files[int(choice) - 1])
        print("Некорректный ввод. Введите номер из списка.")


def main():
    print_banner()

    if len(sys.argv) > 1:
        script_path = sys.argv[1]
    else:
        script_path = select_scene_intercative()

    if not os.path.exists(script_path):
        print(f"[ОШИБКА] Файл сценария '{script_path}' не найден!")
        sys.exit(1)

    # Парсинг
    try:
        config = SceneConfig.parse_script(script_path)
        print(f"[ИНФО] Сценарий успешно разобран!")
        print(f"Размер сетки: {config.rows}x{config.cols}")
        print(f"Загружено тайлов: {len(config.tiles)}")
    except DSLError as e:
        print(f"\n[ОШИБКА DSL] {e}\n")
        sys.exit(1)
    except Exception as e:
        print(f"\n[НЕПРЕДВИДЕННАЯ ОШИБКА] {e}\n")
        sys.exit(1)

    # Инициализация графического окна и рендерера
    try:
        print("[ИНФО] Инициализация графического контекста...")
        win_w = config.cols * TILE_SIZE
        win_h = config.rows * TILE_SIZE
        window = Window(win_w, win_h, title="DSL Tilemap Player")

        render = Renderer(tile_size=TILE_SIZE)
        render.setup_viewport(win_w, win_h)

        scene_dir = os.path.dirname(os.path.abspath(script_path))
        render.load_tileset(config.tiles)
        print("[ИНФО] Окно успешно создано. Запуск цикла рендеринга.")
    except Exception as e:
        print(f"[ОШИБКА] Ошибка графического контекста:\n{e}")
        sys.exit(1)


    frames_list = list(render.loaded_textures.values())
    test_animation = SpriteAnimation(
        frames = frames_list,
        frame_duration = 0.2,
        looping = True,
        width = TILE_SIZE,
        height = TILE_SIZE
    )

    player = Player(x=100, y=50.0, speed=300.0)
    player.set_animation(player_anim)

    floor_level = win_h

    last_time = glfw.get_time()
 

    # Основной цикл рендеринга
    while not window.should_close():
        current_time = glfw.get_get()
        dt = current_time - last_time
        last_time = current_time

        player.handle_input(window._window)
        player.update(dt, floor_y = floor_level)

        test_animation.update(dt)

        window.poll_events()

        render.begin_frame()
        render.render_grid(config.grid, config.rows, config.cols)

        window.swap_buffers()

    window.close()
    print("[ИНФО] Программа завершила работу.")


if __name__ == "__main__":
    main()