from flask import Flask, render_template, request
from analyzer import analyser_projet

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    resultat = None
    nom_fonction = ""

    if request.method == "POST":
        # 1. Récupérer le nom de la fonction saisi dans le formulaire HTML
        nom_fonction = request.form.get("nom_fonction", "").strip()

        # 2. Récupérer la liste des fichiers uploadés
        fichiers_uploades = request.files.getlist("fichiers_py")

        # 3. Lire le contenu de chaque fichier .py et le mettre dans un dictionnaire
        fichiers_contenu = {}
        for fichier in fichiers_uploades:
            if fichier and fichier.filename.endswith(".py"):
                contenu = fichier.read().decode("utf-8", errors="ignore")
                fichiers_contenu[fichier.filename] = contenu

        # 4. Lancer l'analyse
        if not fichiers_contenu:
            resultat = {"erreur": "Veuillez déposer au moins un fichier Python (.py)."}
        elif not nom_fonction:
            resultat = {"erreur": "Veuillez entrer le nom d'une fonction à rechercher."}
        else:
            resultat = analyser_projet(fichiers_contenu, nom_fonction)

    return render_template("index.html", resultat=resultat, nom_fonction=nom_fonction)


if __name__ == "__main__":
    app.run(debug=True)