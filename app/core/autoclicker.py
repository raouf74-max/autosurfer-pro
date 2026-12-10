"""Auto-clicker : clique à intervalle régulier dans un thread séparé."""
import threading
import time


class AutoClicker:
    def __init__(self, log=None):
        self._stop = threading.Event()
        self._thread = None
        self._log = log or (lambda msg: None)
        self.clicks = 0

    @property
    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self, interval=1.0, count=0, button="left"):
        if self.running:
            self._log("Déjà en cours d'exécution")
            return False
        self._stop.clear()
        self.clicks = 0
        self._thread = threading.Thread(
            target=self._run, args=(interval, count, button), daemon=True)
        self._thread.start()
        self._log(f"Auto-clicker démarré (intervalle {interval}s, "
                  f"{count if count > 0 else 'infini'} clics)")
        return True

    def stop(self):
        self._stop.set()
        self._log(f"Auto-clicker arrêté après {self.clicks} clic(s)")

    def _run(self, interval, count, button):
        try:
            import pyautogui
        except Exception:
            self._log("pyautogui non installé : clics simulés "
                      "(pip install pyautogui)")
            pyautogui = None
        while not self._stop.is_set():
            if count > 0 and self.clicks >= count:
                break
            if pyautogui is not None:
                try:
                    pyautogui.click(button=button)
                except Exception as exc:
                    self._log(f"Échec du clic : {exc}")
                    break
            self.clicks += 1
            self._stop.wait(max(interval, 0.05))
        self._log("Auto-clicker terminé")
