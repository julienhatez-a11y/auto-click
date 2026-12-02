"""
Auto Clicker — application avec fenêtre, intervalle aléatoire entre chaque clic.

Installation :  pip install pynput
Lancement   :  python autoclicker_app.py
Créer un .exe / une app :  pip install pyinstaller
                           pyinstaller --onefile --windowed --name AutoClicker autoclicker_app.py
"""

import random
import threading
import time
import tkinter as tk
from tkinter import ttk

from pynput.mouse import Button, Controller

try:
    from pynput.keyboard import Key, Listener
    RACCOURCIS_DISPO = True
except Exception:
    RACCOURCIS_DISPO = False

BOUTONS = {"Gauche": Button.left, "Droit": Button.right, "Milieu": Button.middle}


class AutoClickerApp:
    def __init__(self, root):
        self.root = root
        self.souris = Controller()
        self.actif = False
        self.en_marche = True
        self.nb_clics = 0
        self.prochain_delai = 0.0
        self.limite = 0

        root.title("Auto Clicker")
        root.resizable(False, False)
        root.attributes("-topmost", True)

        cadre = ttk.Frame(root, padding=16)
        cadre.grid()

        # --- Réglages ---
        reglages = ttk.LabelFrame(cadre, text="Intervalle aléatoire (secondes)", padding=10)
        reglages.grid(row=0, column=0, columnspan=2, sticky="ew")

        ttk.Label(reglages, text="Minimum :").grid(row=0, column=0, sticky="w")
        self.var_min = tk.StringVar(value="0.5")
        ttk.Spinbox(reglages, from_=0, to=3600, increment=0.1, width=8,
                    textvariable=self.var_min).grid(row=0, column=1, padx=6, pady=3)

        ttk.Label(reglages, text="Maximum :").grid(row=1, column=0, sticky="w")
        self.var_max = tk.StringVar(value="2.0")
        ttk.Spinbox(reglages, from_=0, to=3600, increment=0.1, width=8,
                    textvariable=self.var_max).grid(row=1, column=1, padx=6, pady=3)

        options = ttk.LabelFrame(cadre, text="Options", padding=10)
        options.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))

        ttk.Label(options, text="Bouton :").grid(row=0, column=0, sticky="w")
        self.var_bouton = tk.StringVar(value="Gauche")
        ttk.Combobox(options, values=list(BOUTONS), textvariable=self.var_bouton,
                     state="readonly", width=8).grid(row=0, column=1, padx=6, pady=3)

        ttk.Label(options, text="Nb de clics (0 = infini) :").grid(row=1, column=0, sticky="w")
        self.var_limite = tk.StringVar(value="0")
        ttk.Spinbox(options, from_=0, to=1_000_000, width=8,
                    textvariable=self.var_limite).grid(row=1, column=1, padx=6, pady=3)

        self.var_double = tk.BooleanVar(value=False)
        ttk.Checkbutton(options, text="Double-clic",
                        variable=self.var_double).grid(row=2, column=0, columnspan=2, sticky="w")

        # --- Boutons ---
        self.btn_start = ttk.Button(cadre, text="▶ Démarrer (F6)", command=self.basculer)
        self.btn_start.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(14, 4), ipady=6)

        ttk.Button(cadre, text="Remettre le compteur à zéro",
                   command=self.reset).grid(row=3, column=0, columnspan=2, sticky="ew")

        # --- Statut ---
        self.lbl_etat = tk.Label(cadre, text="● En pause", fg="#b33", font=("Segoe UI", 11, "bold"))
        self.lbl_etat.grid(row=4, column=0, columnspan=2, pady=(12, 0))
        self.lbl_info = ttk.Label(cadre, text="Clics : 0")
        self.lbl_info.grid(row=5, column=0, columnspan=2)

        aide = "F6 : démarrer / pause" if RACCOURCIS_DISPO else "Raccourcis clavier indisponibles"
        ttk.Label(cadre, text=aide, foreground="gray").grid(row=6, column=0, columnspan=2, pady=(8, 0))

        threading.Thread(target=self.boucle_clics, daemon=True).start()
        if RACCOURCIS_DISPO:
            self.ecouteur = Listener(on_press=self.touche)
            self.ecouteur.daemon = True
            self.ecouteur.start()

        root.protocol("WM_DELETE_WINDOW", self.quitter)
        self.rafraichir()

    # ----- logique -----
    def lire_reglages(self):
        try:
            mn = max(0.0, float(self.var_min.get().replace(",", ".")))
            mx = max(0.0, float(self.var_max.get().replace(",", ".")))
        except ValueError:
            mn, mx = 0.5, 2.0
        if mx < mn:
            mn, mx = mx, mn
        try:
            limite = max(0, int(self.var_limite.get()))
        except ValueError:
            limite = 0
        return mn, mx, limite

    def basculer(self):
        if not self.actif:
            _, _, self.limite = self.lire_reglages()
            self.depart_session = self.nb_clics
        self.actif = not self.actif

    def reset(self):
        self.nb_clics = 0
        self.depart_session = 0

    def touche(self, k):
        if k == Key.f6:
            self.root.after(0, self.basculer)

    def boucle_clics(self):
        while self.en_marche:
            if not self.actif:
                time.sleep(0.05)
                continue
            mn, mx, _ = self.lire_reglages()
            bouton = BOUTONS.get(self.var_bouton.get(), Button.left)
            self.souris.click(bouton, 2 if self.var_double.get() else 1)
            self.nb_clics += 1

            if self.limite and self.nb_clics - self.depart_session >= self.limite:
                self.actif = False
                continue

            self.prochain_delai = random.uniform(mn, mx)
            fin = time.time() + self.prochain_delai
            while self.actif and self.en_marche and time.time() < fin:
                time.sleep(0.01)

    def rafraichir(self):
        if self.actif:
            self.lbl_etat.config(text="● Actif", fg="#2a2")
            self.btn_start.config(text="⏸ Pause (F6)")
            self.lbl_info.config(text=f"Clics : {self.nb_clics}   |   dernier délai : {self.prochain_delai:.2f} s")
        else:
            self.lbl_etat.config(text="● En pause", fg="#b33")
            self.btn_start.config(text="▶ Démarrer (F6)")
            self.lbl_info.config(text=f"Clics : {self.nb_clics}")
        self.root.after(100, self.rafraichir)

    def quitter(self):
        self.actif = False
        self.en_marche = False
        self.root.destroy()


if __name__ == "__main__":
    fenetre = tk.Tk()
    AutoClickerApp(fenetre)
    fenetre.mainloop()
