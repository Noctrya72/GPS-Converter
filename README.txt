GPS CONVERTER — VERSION AMÉLIORÉE
=================================

Fonctions
---------
- Conversion des coordonnées Google Earth au format DMS.
- Conversion de coordonnées en degrés décimaux.
- Latitude et longitude copiables séparément.
- Copie des deux coordonnées en une fois.
- Historique avec nom facultatif de la station.
- Historique conservé après fermeture du logiciel.
- Double-clic sur une entrée pour la recharger.
- Clic droit sur une entrée : copier latitude, longitude ou les deux, ou supprimer.
- Ouverture du point dans Google Maps.
- Raccourci Ctrl+V pour coller et convertir.
- Touche Entrée pour convertir.

Emplacement de l'historique
---------------------------
%APPDATA%\GPS Converter\history.json

Créer le .exe sur GitHub
------------------------
1. Envoyer les fichiers du projet dans le dépôt GitHub GPS-Converter.
2. Faire un commit et un push sur la branche main.
3. Ouvrir l'onglet Actions.
4. Ouvrir le workflow "Build GPS Converter".
5. Une fois terminé, télécharger l'artifact "GPS-Converter-Windows".
6. Décompresser le ZIP pour récupérer GPS-Converter.exe.

L'artifact GitHub est temporaire (30 jours). Le code source reste dans le dépôt.

Compilation locale facultative
------------------------------
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed --name "GPS-Converter" app.py

Note de sécurité
----------------
Le fichier .exe est généré sans signature numérique. Windows peut afficher un avertissement
ou le bloquer avec certaines protections. Un installateur ou un changement d'outil de
compilation ne garantit pas de contourner Smart App Control. Ne désactive pas une protection
Windows uniquement pour lancer un programme dont tu ne peux pas vérifier la provenance.
