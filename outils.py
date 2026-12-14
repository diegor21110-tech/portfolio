"""Étape 1 — Fonctions utilitaires « pures ».

Aucune de ces fonctions ne touche au web ni à la base de données : elles
reçoivent des valeurs et RENVOIENT un résultat (elles n'affichent rien).
On les teste donc sans lancer le site :

    python -m pytest tests/test_etape1_outils.py

Les deux premières fonctions sont écrites : elles servent de modèle.
"""
import math
import unicodedata

from a_faire import AFaire

MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
        "juil.", "août", "sept.", "oct.", "nov.", "déc."]


# --------------------------------------------------------------------------
# Écrites pour vous (modèles)
# --------------------------------------------------------------------------
def temps_de_lecture(texte, mots_par_minute=200):
    """Nombre de minutes pour lire `texte`, arrondi au-dessus, au moins 1.

    >>> temps_de_lecture("un deux trois")
    1
    >>> temps_de_lecture("mot " * 401)
    3
    """
    nb_mots = len(texte.split())
    return max(1, math.ceil(nb_mots / mots_par_minute))


def liste_technologies(chaine):
    """Découpe « Python, Flask ,  SQLite, » en ["Python", "Flask", "SQLite"].

    Les espaces autour des noms et les morceaux vides sont retirés.
    """
    return [morceau.strip() for morceau in chaine.split(",") if morceau.strip()]


# --------------------------------------------------------------------------
# À écrire
# --------------------------------------------------------------------------
def slugifier(titre):
    sans_accents = unicodedata.normalize("NFKD", titre).encode("ascii", "ignore").decode().lower()
    nettoye = "".join(c if c.isalnum() else " " for c in sans_accents)
    slug = "-".join(nettoye.split())
    return slug or "sans-titre"


def email_valide(email):
    if " " in email or email.count("@") != 1:
        return False
    avant, apres = email.split("@")
    if not avant or "." not in apres:
        return False
    if apres.startswith(".") or apres.endswith("."):
        return False
    return True

def valider_contact(formulaire):
    erreurs = {}
    nom = formulaire.get("nom", "").strip()
    email = formulaire.get("email", "").strip()
    sujet = formulaire.get("sujet", "").strip()
    message = formulaire.get("message", "").strip()

    if not (2 <= len(nom) <= 100):
        erreurs["nom"] = "Indiquez votre nom (2 à 100 caractères)."
    if not email_valide(email):
        erreurs["email"] = "Adresse électronique invalide."
    if len(sujet) > 150:
        erreurs["sujet"] = "Le sujet ne doit pas dépasser 150 caractères."
    if not (10 <= len(message) <= 2000):
        erreurs["message"] = "Le message doit faire entre 10 et 2000 caractères."

    return erreurs


def formater_periode(debut, fin):
    def formater_date(valeur):
        annee, mois = valeur.split("-")
        return f"{MOIS[int(mois) - 1]} {annee}"

    texte_fin = formater_date(fin) if fin else "aujourd'hui"
    return f"{formater_date(debut)} – {texte_fin}"

def duree(debut, fin, aujourdhui):
    annee_debut, mois_debut = map(int, debut.split("-"))
    annee_fin, mois_fin = map(int, (fin or aujourdhui).split("-"))
    total_mois = (annee_fin - annee_debut) * 12 + (mois_fin - mois_debut) + 1
    ans, mois = divmod(total_mois, 12)

    parties = []
    if ans:
        parties.append(f"{ans} {'an' if ans == 1 else 'ans'}")
    if mois:
        parties.append(f"{mois} mois")
    return " ".join(parties)


def decouper_paragraphes(texte):
    paragraphes = []
    courant = []
    for ligne in texte.splitlines():
        if ligne.strip() == "":
            if courant:
                paragraphes.append(" ".join(courant))
                courant = []
        else:
            courant.append(ligne.strip())
    if courant:
        paragraphes.append(" ".join(courant))
    return paragraphes

def extraire_resume(texte, longueur=160):
    normalise = " ".join(texte.split())
    if len(normalise) <= longueur:
        return normalise

    retenus = []
    taille = 0
    for mot in normalise.split():
        ajout = len(mot) + (1 if retenus else 0)
        if taille + ajout > longueur:
            break
        retenus.append(mot)
        taille += ajout
    return " ".join(retenus) + "…"


def paginer(nb_elements, page, par_page):
    nb_pages = max(1, math.ceil(nb_elements / par_page))
    page = max(1, min(page, nb_pages))
    return {
        "page": page,
        "nb_pages": nb_pages,
        "decalage": (page - 1) * par_page,
        "precedente": page - 1 if page > 1 else None,
        "suivante": page + 1 if page < nb_pages else None,
    }