import time

from minitel.tui.graphics import Graphics


class SceneManager:
    _scene = None
    _root = None    # scène de départ, où l'on revient quand la pile est vide
    _stack = []

    def __init__(self):
        pass
    
    @classmethod
    def run(cls, scene):
        cls._scene = scene
        cls._root = scene
        # Rendu initial
        cls._scene.render()
        while cls._scene:
            changed = cls._scene.update()
            # update() a pu quitter la dernière scène
            if changed and cls._scene:
                cls._scene.render()
                Graphics.flush()
            time.sleep(0.01)
    
    @classmethod
    def goto(cls, scene_class):
        """Direct transition to a new scene."""
        cls._scene = scene_class()

    @classmethod
    def call(cls, scene_class, *args, **kwargs):
        """Call a new scene and push the current scene onto the stack."""
        if cls._scene:
            cls._scene.on_exit()
            cls._stack.append(cls._scene)
        Graphics.flush()
        Graphics.clear()
        Graphics.clear_buffer()
        cls._scene = scene_class(*args, **kwargs)
        cls._scene.on_enter()

    @classmethod
    def switch_to(cls, scene_instance):
        """Remplace la scène courante par une nouvelle instance, vide le stack."""
        if cls._scene:
            cls._scene.on_exit()
        cls._stack.clear()
        Graphics.flush()
        Graphics.clear()
        Graphics.clear_buffer()
        cls._scene = scene_instance
        cls._scene.on_enter()

    @classmethod
    def return_to_caller(cls):
        """Return to the previous scene by popping the stack.

        If the stack is empty (scene opened with switch_to), return to the
        root scene. Leaving the root scene itself ends the main loop.
        """
        try:
            cls._scene.on_exit()
        except AttributeError as ex:
            raise ex
        
        if cls._stack or cls._scene is not cls._root:
            cls._scene = cls._stack.pop() if cls._stack else cls._root
            Graphics.flush()
            Graphics.clear()
            Graphics.clear_buffer()
            cls._scene.on_resume()
        else:
            cls._scene = None