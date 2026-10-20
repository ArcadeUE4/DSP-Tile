import glfw

class Window:
    def __init__(self,width, height, title="2D Game Engine"):
       self.width = width
       self.height = height
       self.title = title
       self._window = None
       self._init_glfw()

    def _init_glfw(self):
        if not glfw.init():
            raise RuntimeError("Невозможно инициализировать GLFW")

        glfw.window_hint(glfw.RESIZABLE, glfw.FALSE)

        self._window = glfw.create_window(
            self.width, self.height, self.title, None, None
        )
        if not self._window:
            glfw.terminate()
            raise RuntimeError("Невозможно создать окно GLFW")
        
        glfw.make_context_current(self._window)
        glfw.swap_interval(1)

    def should_close(self):
        """Проверка запроса на закрытие окна."""
        if glfw.get_key(self._window, glfw.KEY_ESCAPE) == glfw.PRESS:
           return True 
        return glfw.window_should_close(self._window)
    
    def poll_events(self):
        """Обработка событий окна."""
        glfw.poll_events()

    def swap_buffers(self):
        """Обмен буферов окна."""
        glfw.swap_buffers(self._window)

    def close(self):
        """Закрытие окна и завершение работы."""
        glfw.destroy_window(self._window)
        glfw.terminate()
    