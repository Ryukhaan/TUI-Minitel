"""Un choix au curseur : haut et bas pour se déplacer, ENVOI pour valider."""
from minitel.tui.core import Color, GraphicState, Rectangle
from minitel.tui.keyboard import Key
from minitel.tui.window.ops import draw_text
from minitel.tui.window.selectable import WindowSelectable

GRIS = GraphicState(fg=Color.GRAY_3)
TOUCHES = {'z': Key.UP, 's': Key.DOWN}


class Menu(WindowSelectable):
    """Des Option (regles/echange.py). Le curseur saute les impossibles."""

    def __init__(self, x, y, largeur, options, valider, index=0, hauteur=99):
        # Une option peut demander une ligne vide avant elle
        self.rangees = [y + i + sum(o.espace for o in options[:i + 1])
                        for i in range(len(options))]
        super().__init__(Rectangle(x, y, largeur, self.rangees[-1] - y + 1))
        self.items = options
        self.hauteur = hauteur        # au-delà, la liste se tourne comme une page
        self.set_handler('ok', lambda option: valider(self.index))
        self.select(min(index, len(options) - 1))
        if not self.current_item.possible:
            self._update_by(1)

    def touche(self, touche) -> bool:
        return self.handle_key(TOUCHES.get(touche, touche))

    def _update_by(self, value):
        for _ in self.items:
            self.index = (self.index + value) % len(self.items)
            if self.items[self.index].possible:
                return True
        return False

    def render(self, full=False):
        mixels = []
        largeur = self.rect.width
        debut = self.index // self.hauteur * self.hauteur
        for i, option in enumerate(self.items[debut:debut + self.hauteur], debut):
            y = self.rangees[i] - debut
            # Le choix courant est en négatif sur toute la largeur
            choisi = i == self.index and self.active and option.possible
            gris = not choisi and (option.terne or not option.possible)
            etat = GRIS if gris else GraphicState(invert=choisi)
            note = etat if choisi or option.vive or gris else GraphicState(
                fg=Color.GRAY_4)
            reste = largeur - len(option.texte) - 1
            mixels += draw_text(self.rect.x, y, f'{option.texte} ', etat)
            mixels += draw_text(self.rect.x + len(option.texte) + 1, y,
                                option.note.rjust(reste), note)
        return mixels
