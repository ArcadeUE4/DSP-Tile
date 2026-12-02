from engine import GameApp


def main():
    game = GameApp(title="My Game", tile_size=128, width=768, height=640, debug=True)
    game.register_scenes_folder("scenes")
    game.switch_level("village")  
    game.run()


if __name__ == "__main__":
    main()