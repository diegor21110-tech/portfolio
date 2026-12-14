"""Remplit la base avec le contenu du portfolio : À PERSONNALISER.

Les données ci-dessous sont celles d'une personne FICTIVE, Camille Martin.
Remplacez-les par les vôtres (votre CV, vos vrais projets), puis :

    flask --app app init-db       # recrée des tables vides
    python remplir.py             # les remplit

Ce script efface le contenu des tables avant de les remplir : vous pouvez
le relancer autant de fois que vous voulez. Il n'efface PAS le compte
administrateur.

Fichier fourni, mais c'est VOTRE contenu : modifiez-le librement.
"""
import sqlite3

from config import Config

PROFIL = {
    "nom": "Guedes Diego",
    "titre": "Étudiant ingénieur — Génie Thermique Energetique et Environnement",
    "bio": "Je suis en 3eme année d'ecole d'ingénieur à l'INSA Strasbourg et je suis à la recherche d'un stage pour les grandes vacances",
    "email": "diegor21110@gmail.com",
    "ville": "Strasbourg et Dijon",
    "github": "https://github.com/exemple",
    "linkedin": None,
}

# (categorie, titre, organisation, lieu, debut, fin, description)
EXPERIENCES = [
    ("pro", "Stage de BTS — assistant chargé d'affaire", "CSI",
     "Dijon", "2025-07", "2025-08",
     "Dimensionnement de réseau aérolique et hydraulique pour l'hotel du département à Dijon,"),
    ("pro", "Alternance - Assistant responsable d'affaire", "Eiffage Energie Systemes - Clévia Centre Est",
     "Dijon", "2026-09", None,
     "Aide les différents Responsable d'affaire sur leur chantier"),
    ("formation", "Cycle ingénieur", "INSA Strasbourg", "Strasbourg",
     "2026-09", None, "Génie Thermique énergetique et environnement"),
    ("formation", "Baccalauréat général", "Lycée Prieur de la côte d'Or", "Auxonne",
     "2021-09", "2024-06", "Spécialités Physique Chimie et SVT avec option math complémentaire"),
]

# (nom, categorie, niveau de 1 à 5)
COMPETENCES = [
    ("Métrés, chiffrage & analyse de CCTP", "Génie climatique & Énergétique", 4),
    ("Dimensionnement CVC & réseaux hydrauliques", "Génie climatique & Énergétique", 3), 
    ("Calculs thermiques & déperditions (EN 12831)", "Génie climatique & Énergétique", 3),
    ("Excel avancé (modélisation énergétique, TCD)", "Logiciels & BIM", 3), 
    ("Revit / BIM (maquettes fluides, nomenclatures)", "Logiciels & BIM", 3), 
    ("Outils bureautiques & automatisation (Forms, Power Automate)", "Logiciels & BIM", 2),
    ("Anglais", "Langues", 4), ("Allemand", "Langues", 1),
]

# (titre, slug, resume, description, technologies, lien_code, lien_demo, date)
PROJETS = [
    ("Calculateur dynamique de déperditions thermiques (EN 12831)", "calculateur-deperditions-thermiques-en12831",
     "Outil Excel automatisé de dimensionnement thermique pièce par pièce conforme aux normes EN 12831 et EN ISO 10077-1.",
     "Conception d'un classeur Excel dynamique destiné au calcul des déperditions "
     "thermiques réglementaires (norme EN 12831) pour des logements collectifs, "
     "depuis l'enveloppe globale jusqu'au bilan pièce par pièce.",
     "Excel, Thermique du bâtiment, EN 12831, CVC", None, None, "2026-12"),
    ("Étude énergétique et financière d'un chauffage de bassins extérieurs", 
     "etude-energetique-financiere-solaire-thermique",
     "Comparaison multi-scénarios (gaz, hybride et solaire thermique) avec calcul de rentabilité sur le cycle de vie.",
     "Développement d'un modèle de simulation énergétique et financière pour évaluer plusieurs "
     "variantes de production thermique destinées à des bassins extérieurs en "
     "exploitation saisonnière (mai à septembre).",
     "Excel, Énergies renouvelables, Modélisation financière, Thermodynamique",None, None, "2026-03"),
    ("Système automatisé de suivi de flotte de véhicules", "suivi-flotte-vehicules-qr-code",
     "Solution combinant QR Codes, Microsoft Forms et Power Automate pour centraliser l'état d'un parc automobile.",
     "Mise en place d'un workflow numérique complet pour remplacer les carnets de bord papier "
     "et fiabiliser le suivi d'utilisation d'une flotte de véhicules d'entreprise.",
     "Power Automate, Microsoft Forms, Excel, OneDrive", None, None, "2026-05"),
    ("Plans d'exécution CVC et plomberie d'un bâtiment administratif", 
     "plans-execution-cvc-plomberie-batiment-administratif",
     "Réalisation des plans techniques sous AutoCAD pour les réseaux de ventilation "
     "et de plomberie sanitaire d'un immeuble de bureaux.",
     "Élaboration des plans d'exécution (EXE) sous AutoCAD pour les lots ventilation "
     "et plomberie d'un bâtiment administratif sur plusieurs niveaux, incluant les bureaux,"
     " les salles de réunion et les blocs sanitaires. ",
     "AutoCAD, Ventilation, Plomberie sanitaire, CVC, Métrés", None, None, "2025-12"),
]

# (titre, slug, contenu, publie, cree_le)
ARTICLES = [
    ("Pourquoi un portfolio ?", "pourquoi-un-portfolio",
     "Un CV classique tient sur une page et se résume souvent à une liste de formations, "
     "de postes et de compétences. C'est utile pour donner une vue d'ensemble rapide, mais cela ne "
     "montre pas concrètement comment on aborde un problème ni ce que l'on sait réellement produire sur "
     "le terrain ou en bureau d'études.", 1, "2026-10-20 18:30"),
    ("L'alternance : relier la théorie au terrain", "l-alternance-relier-la-theorie-au-terrain",
     "Le rythme de deux semaines à l'école et deux semaines en entreprise crée une vraie "
     "continuité. D'un côté, on approfondit les méthodes de calcul et le dimensionnement énergétique "
     "; de l'autre, on apprend à gérer les contraintes réelles d'une affaire : analyse de CCTP, tracé "
     "de réseaux CVC et plomberie, métrés, chiffrage et échanges avec les équipes "
     "techniques.", 1, "2026-10-27 09:15"),
    ("Brouillon : mon stage", "brouillon-stage",
     "Article pas encore terminé.", 0, "2026-11-02 10:00"),
]


def remplir(chemin_bdd):
    bdd = sqlite3.connect(chemin_bdd)
    for table in ("profil", "experiences", "competences", "projets"):
        bdd.execute(f"DELETE FROM {table}")
    bdd.execute(
        "INSERT INTO profil (id, nom, titre, bio, email, ville, github, linkedin) "
        "VALUES (1, :nom, :titre, :bio, :email, :ville, :github, :linkedin)", PROFIL)
    bdd.executemany(
        "INSERT INTO experiences (categorie, titre, organisation, lieu, debut, fin, description) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)", EXPERIENCES)
    bdd.executemany("INSERT INTO competences (nom, categorie, niveau) VALUES (?, ?, ?)",
                    COMPETENCES)
    bdd.executemany(
        "INSERT INTO projets (titre, slug, resume, description, technologies, lien_code, "
        "lien_demo, date) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", PROJETS)
    try:
        bdd.execute("DELETE FROM articles")
        bdd.executemany(
            "INSERT INTO articles (titre, slug, contenu, publie, cree_le) VALUES (?, ?, ?, ?, ?)",
            ARTICLES)
    except sqlite3.OperationalError:
        print("Table articles absente (étape 2, schema.sql) : articles non insérés.")
    bdd.commit()
    bdd.close()


if __name__ == "__main__":
    remplir(Config.BASE_DE_DONNEES)
    print(f"Base remplie : {Config.BASE_DE_DONNEES}")
