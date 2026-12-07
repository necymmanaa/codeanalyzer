import ast


def extraire_nom_appel(node_call):
    """Récupère le nom propre d'une fonction appelée (ex: 'ma_func' ou 'objet.ma_func')."""
    if isinstance(node_call.func, ast.Name):
        return node_call.func.id
    elif isinstance(node_call.func, ast.Attribute):
        return node_call.func.attr
    return None


def analyser_projet(fichiers_contenu, fonction_cible):
    """Analyse un dictionnaire de fichiers Python pour trouver les infos d'une fonction.

    Args:
        fichiers_contenu (dict): {'nom_fichier.py': 'code source en str', ...}
        fonction_cible (str): Le nom de la fonction recherchée.

    Returns:
        dict: Toutes les informations trouvées (définition, filles, utilisations).
    """
    definitions = {}  # Stocke où chaque fonction est définie
    appels_globaux = []  # Stocke tous les appels trouvés dans tous les fichiers

    # --- PASSE 1 : Parcourir chaque fichier et construire l'arbre AST ---
    for nom_fichier, code_source in fichiers_contenu.items():
        try:
            arbre = ast.parse(code_source, filename=nom_fichier)
        except SyntaxError as e:
            return {"erreur": f"Erreur de syntaxe dans {nom_fichier} (ligne {e.lineno})"}

        # On parcourt tous les nœuds de l'arbre
        for node in ast.walk(arbre):
            # 1. Si le nœud est une définition de fonction (def ...)
            if isinstance(node, ast.FunctionDef):
                fonctions_filles = []

                # On cherche tous les appels situés À L'INTÉRIEUR de cette fonction
                for sous_node in ast.walk(node):
                    if isinstance(sous_node, ast.Call):
                        nom_fille = extraire_nom_appel(sous_node)
                        if nom_fille:
                            fonctions_filles.append({
                                "nom": nom_fille,
                                "ligne_appel": sous_node.lineno,
                            })

                definitions[node.name] = {
                    "fichier": nom_fichier,
                    "ligne": node.lineno,
                    "filles_brutes": fonctions_filles,
                }

            # 2. Si le nœud est un appel de fonction n'importe où dans le fichier
            elif isinstance(node, ast.Call):
                nom_appele = extraire_nom_appel(node)
                if nom_appele:
                    appels_globaux.append({
                        "nom": nom_appele,
                        "fichier": nom_fichier,
                        "ligne": node.lineno,
                    })

    # --- PASSE 2 : Assembler les résultats pour la fonction cible ---
    if fonction_cible not in definitions:
        return {"trouve": False, "message": f"La fonction '{fonction_cible}' n'est définie dans aucun fichier déposé."}

    info_cible = definitions[fonction_cible]

    # Enrichir les fonctions filles avec leur propre emplacement (fichier + ligne de définition)
    fonctions_filles_detaillees = []
    for fille in info_cible["filles_brutes"]:
        nom_f = fille["nom"]
        if nom_f in definitions:
            # La fonction fille est définie dans un des fichiers déposés
            fonctions_filles_detaillees.append({
                "nom": nom_f,
                "fichier_definition": definitions[nom_f]["fichier"],
                "ligne_definition": definitions[nom_f]["ligne"],
                "appelee_a_la_ligne": fille["ligne_appel"],
            })
        else:
            # C'est une fonction native Python (print, len...) ou importée d'une librairie externe
            fonctions_filles_detaillees.append({
                "nom": nom_f,
                "fichier_definition": "Externe / Native Python",
                "ligne_definition": "-",
                "appelee_a_la_ligne": fille["ligne_appel"],
            })

    # Filtrer tous les endroits où la fonction cible est utilisée
    utilisations = [
        {"fichier": appel["fichier"], "ligne": appel["ligne"]}
        for appel in appels_globaux
        if appel["nom"] == fonction_cible
    ]

    return {
        "trouve": True,
        "nom": fonction_cible,
        "fichier": info_cible["fichier"],
        "ligne": info_cible["ligne"],
        "nombre_utilisations": len(utilisations),
        "lieux_utilisation": utilisations,
        "fonctions_filles": fonctions_filles_detaillees,
    }