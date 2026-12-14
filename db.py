"""Étape 2 — Accès à la base de données SQLite.

Tout le SQL du site est dans ce fichier, et nulle part ailleurs : les
routes (pages.py, admin.py, api.py) appellent ces fonctions, sans jamais
écrire de requête elles-mêmes.

RÈGLE DE SÉCURITÉ, sans exception : une valeur venue de l'extérieur
(formulaire, URL) n'est JAMAIS collée dans le texte SQL avec + ou un
f-string. On écrit un « ? » et on passe la valeur à part :

    requete("SELECT * FROM projets WHERE slug = ?", (slug,), une=True)

sinon, n'importe quel visiteur peut faire exécuter son propre SQL
(« injection SQL »).

Chaque fonction RENVOIE des dict (ou une liste de dict), jamais des objets
sqlite3 : les pages et l'API JSON les utilisent directement.
"""
import sqlite3
from datetime import datetime

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash

from a_faire import AFaire
from outils import liste_technologies, slugifier


# --------------------------------------------------------------------------
# Fourni : connexion, création des tables, commandes flask
# --------------------------------------------------------------------------
def connexion():
    """La connexion à la base, ouverte une fois par requête HTTP (dans g)."""
    if "bdd" not in g:
        g.bdd = sqlite3.connect(current_app.config["BASE_DE_DONNEES"])
        g.bdd.row_factory = sqlite3.Row      # lignes lisibles par nom de colonne
        g.bdd.execute("PRAGMA foreign_keys = ON")
    return g.bdd


def fermer_connexion(exception=None):
    bdd = g.pop("bdd", None)
    if bdd is not None:
        bdd.close()


def requete(sql, parametres=(), une=False):
    """Exécute un SELECT et renvoie une liste de dict (ou UN dict / None
    si une=True)."""
    curseur = connexion().execute(sql, parametres)
    lignes = curseur.fetchall()
    curseur.close()
    if une:
        return dict(lignes[0]) if lignes else None
    return [dict(ligne) for ligne in lignes]


def executer(sql, parametres=()):
    """Exécute un INSERT / UPDATE / DELETE, l'enregistre (commit), et
    renvoie le curseur : curseur.lastrowid est l'id de la ligne insérée,
    curseur.rowcount le nombre de lignes modifiées."""
    bdd = connexion()
    curseur = bdd.execute(sql, parametres)
    bdd.commit()
    return curseur


def maintenant():
    """Date et heure actuelles, au format « AAAA-MM-JJ HH:MM »."""
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def init_db():
    with current_app.open_resource("schema.sql") as fichier:
        connexion().executescript(fichier.read().decode("utf-8"))


def creer_admin(identifiant, mot_de_passe):
    executer("DELETE FROM admin")
    executer("INSERT INTO admin (id, identifiant, mot_de_passe_hash) VALUES (1, ?, ?)",
             (identifiant, generate_password_hash(mot_de_passe)))


@click.command("init-db")
def commande_init_db():
    """Efface et recrée toutes les tables."""
    init_db()
    click.echo("Base de données initialisée.")


@click.command("creer-admin")
@click.option("--identifiant", prompt=True)
@click.password_option("--mot-de-passe", prompt="Mot de passe")
def commande_creer_admin(identifiant, mot_de_passe):
    """Crée (ou remplace) le compte administrateur."""
    creer_admin(identifiant, mot_de_passe)
    click.echo(f"Administrateur « {identifiant} » enregistré.")


def init_app(app):
    app.teardown_appcontext(fermer_connexion)
    app.cli.add_command(commande_init_db)
    app.cli.add_command(commande_creer_admin)


# --------------------------------------------------------------------------
# Profil, CV — la première fonction est écrite (modèle)
# --------------------------------------------------------------------------
def lire_profil():
    """Le profil (un dict), ou None si la table est vide."""
    return requete("SELECT * FROM profil WHERE id = 1", une=True)


def lister_experiences(categorie):
    return requete(
        "SELECT * FROM experiences WHERE categorie = ? ORDER BY debut DESC",
        (categorie,),
    )


def competences_par_categorie():
    lignes = requete(
        "SELECT categorie, nom, niveau FROM competences ORDER BY categorie, niveau DESC, nom"
    )
    resultat = {}
    for ligne in lignes:
        cat = ligne["categorie"]
        if cat not in resultat:
            resultat[cat] = []
        resultat[cat].append({"nom": ligne["nom"], "niveau": ligne["niveau"]})
    return resultat

# --------------------------------------------------------------------------
# Projets
# --------------------------------------------------------------------------
def lister_projets(limite=None, techno=None):
    projets = requete("SELECT * FROM projets ORDER BY date DESC, id DESC")
    for p in projets:
        p["technologies"] = liste_technologies(p["technologies"])
    if techno:
        cible = techno.lower()
        projets = [
            p for p in projets
            if any(t.lower() == cible for t in p["technologies"])
        ]
    if limite is not None:
        projets = projets[:limite]
    return projets

def projet_par_slug(slug):
    projet = requete("SELECT * FROM projets WHERE slug = ?", (slug,), une=True)
    if projet is not None:
        projet["technologies"] = liste_technologies(projet["technologies"])
    return projet

def toutes_technologies():
    vues = {}
    for projet in lister_projets():
        for techno in projet["technologies"]:
            cle = techno.lower()
            if cle not in vues:
                vues[cle] = techno
    return sorted(vues.values(), key=str.lower)


# --------------------------------------------------------------------------
# Articles du blog
# --------------------------------------------------------------------------
def compter_articles(publies_seulement=True):
    sql = "SELECT COUNT(*) AS n FROM articles"
    if publies_seulement:
        sql += " WHERE publie = 1"
    return requete(sql, une=True)["n"]


def lister_articles(publies_seulement=True, limite=None, decalage=0):
    sql = "SELECT * FROM articles"
    parametres = []
    if publies_seulement:
        sql += " WHERE publie = 1"
    sql += " ORDER BY cree_le DESC, id DESC"
    if limite is not None:
        sql += " LIMIT ? OFFSET ?"
        parametres.extend([limite, decalage])
    return requete(sql, parametres)


def article_par_slug(slug, publies_seulement=True):
    sql = "SELECT * FROM articles WHERE slug = ?"
    if publies_seulement:
        sql += " AND publie = 1"
    return requete(sql, (slug,), une=True)


def article_par_id(id_article):
    return requete("SELECT * FROM articles WHERE id = ?", (id_article,), une=True)

def slug_disponible(titre):
    base = slugifier(titre)
    candidat = base
    numero = 2
    while requete("SELECT id FROM articles WHERE slug = ?", (candidat,), une=True) is not None:
        candidat = f"{base}-{numero}"
        numero += 1
    return candidat


def creer_article(titre, contenu, publie):
    curseur = executer(
        """INSERT INTO articles (titre, slug, contenu, publie, cree_le)
           VALUES (?, ?, ?, ?, ?)""",
        (titre, slug_disponible(titre), contenu, int(bool(publie)), maintenant()),
    )
    return curseur.lastrowid


def modifier_article(id_article, titre, contenu, publie):
    curseur = executer(
        """UPDATE articles
           SET titre = ?, contenu = ?, publie = ?, modifie_le = ?
           WHERE id = ?""",
        (titre, contenu, int(bool(publie)), maintenant(), id_article),
    )
    return curseur.rowcount > 0


def supprimer_article(id_article):
    curseur = executer("DELETE FROM articles WHERE id = ?", (id_article,))
    return curseur.rowcount > 0


# --------------------------------------------------------------------------
# Messages reçus par le formulaire de contact
# --------------------------------------------------------------------------
def ajouter_message(nom, email, sujet, contenu):
    curseur = executer(
        """INSERT INTO messages (nom, email, sujet, contenu, recu_le, lu)
           VALUES (?, ?, ?, ?, ?, 0)""",
        (nom, email, sujet, contenu, maintenant()),
    )
    return curseur.lastrowid


def lister_messages():
    return requete("SELECT * FROM messages ORDER BY lu ASC, recu_le DESC, id DESC")


def marquer_lu(id_message):
    curseur = executer("UPDATE messages SET lu = 1 WHERE id = ?", (id_message,))
    return curseur.rowcount > 0


def compter_messages_non_lus():
    return requete("SELECT COUNT(*) AS n FROM messages WHERE lu = 0", une=True)["n"]

def slug_disponible_projet(titre, id_exclu=None):
    """Renvoie un slug unique pour un projet (ajoute -2, -3... si déjà pris)."""
    base = slugifier(titre) or "projet"
    slug = base
    compteur = 2
    while True:
        if id_exclu is None:
            existant = requete("SELECT id FROM projets WHERE slug = ?", (slug,), une=True)
        else:
            existant = requete(
                "SELECT id FROM projets WHERE slug = ? AND id != ?",
                (slug, id_exclu),
                une=True,
            )
        if existant is None:
            return slug
        slug = f"{base}-{compteur}"
        compteur += 1


def projet_par_id(id_projet):
    """Renvoie un projet par son id (dict avec technologies en texte) ou None."""
    return requete("SELECT * FROM projets WHERE id = ?", (id_projet,), une=True)


def creer_projet(titre, resume, description, technologies, lien_code, lien_demo, date):
    """Ajoute un nouveau projet en base et renvoie son identifiant."""
    slug = slug_disponible_projet(titre)
    curseur = executer(
        """INSERT INTO projets
           (titre, slug, resume, description, technologies, lien_code, lien_demo, date)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            titre,
            slug,
            resume,
            description,
            technologies,
            lien_code or None,
            lien_demo or None,
            date,
        ),
    )
    return curseur.lastrowid


def modifier_projet(id_projet, titre, resume, description, technologies, lien_code, lien_demo, date):
    """Modifie un projet existant et renvoie True si une ligne a été mise à jour."""
    slug = slug_disponible_projet(titre, id_exclu=id_projet)
    curseur = executer(
        """UPDATE projets
           SET titre = ?, slug = ?, resume = ?, description = ?,
               technologies = ?, lien_code = ?, lien_demo = ?, date = ?
           WHERE id = ?""",
        (
            titre,
            slug,
            resume,
            description,
            technologies,
            lien_code or None,
            lien_demo or None,
            date,
            id_projet,
        ),
    )
    return curseur.rowcount > 0


def supprimer_projet(id_projet):
    """Supprime un projet par son id et renvoie True s'il existait."""
    curseur = executer("DELETE FROM projets WHERE id = ?", (id_projet,))
    return curseur.rowcount > 0

def rechercher_articles(motif):
    """Renvoie les articles publiés dont le titre ou le contenu contient motif."""
    joker = f"%{motif}%"
    return requete(
        """SELECT * FROM articles
           WHERE publie = 1 AND (titre LIKE ? OR contenu LIKE ?)
           ORDER BY cree_le DESC""",
        (joker, joker),
    )