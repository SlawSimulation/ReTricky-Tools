"""Finds the player's game: ReTricky's folder, a disc image, or OpenTricky's.

ReTricky copies the disc into "game-data" when it is installed, so its own folder has all the
converter needs, and the finished map can go straight into its mods/maps.
"""
import os

from gamedisc import find_disc_from_settings

# The game's folder or disc image the person chose, for the next time.
REMEMBERED = 'game-folder.txt'


def is_retricky(folder):
    return os.path.isfile(os.path.join(folder, 'game-data', 'data', 'models', 'gari.big'))


def _folders_above(folder, count=5):
    folder = os.path.abspath(folder)
    for _ in range(count):
        yield folder
        folder = os.path.dirname(folder)


def _remembered(tool):
    try:
        with open(os.path.join(tool, REMEMBERED), encoding='utf-8') as file:
            path = file.read().strip()
    except OSError:
        return None
    return path if path and os.path.exists(path) else None


def _remember(tool, path):
    try:
        with open(os.path.join(tool, REMEMBERED), 'w', encoding='utf-8') as file:
            file.write(path + '\n')
    except OSError:
        pass                        # Asked again next time.


def ask():
    """Asks for ReTricky's folder, or else for a disc image. None if neither is chosen."""
    try:
        import tkinter
        from tkinter import filedialog, messagebox
        window = tkinter.Tk()
    except Exception:               # No tkinter, or no screen.
        return None
    window.withdraw()
    window.attributes('-topmost', True)
    try:
        folder = filedialog.askdirectory(
            title='Choose your ReTricky folder (the one with retricky.exe). Cancel to choose a disc image')
        if folder and is_retricky(folder):
            return folder
        if folder:
            messagebox.showinfo('Map converter', 'ReTricky\'s game files are not in that folder. '
                                                 'Install your disc in ReTricky\'s launcher first, '
                                                 'or choose your disc image next.')
        image = filedialog.askopenfilename(
            title='Choose your SSX Tricky (USA) Xbox disc image',
            filetypes=[('Disc images', '*.iso *.xiso'), ('All files', '*')])
        return image or None
    finally:
        window.destroy()


def find_game(tool, may_ask=True):
    """Where the game is: ReTricky's folder, a disc image or a folder of game files. None if not found."""
    for folder in _folders_above(tool):
        if is_retricky(folder):
            return folder

    found = _remembered(tool) or find_disc_from_settings(tool)
    if not found and may_ask:
        found = ask()
        if found:
            _remember(tool, found)
    return found
