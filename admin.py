"""Étape 5 — L'espace d'administration (adresse /admin/...).

Vous seul(e) devez pouvoir écrire un article ou lire vos messages.
Principe :
  1. /admin/connexion vérifie l'identifiant et le mot de passe ;
  2. s'ils sont bons, on écrit session["admin"] = identifiant. Flask range
     la session dans un cookie SIGNÉ avec la clé secrète : le visiteur peut
     le lire mais pas le falsifier ;
  3. chaque route protégée porte le décorateur @login_requis (fourni), qui
     renvoie vers /admin/connexion si session ne contient pas "admin".

Les routes qui MODIFIENT quelque chose n'acceptent que POST : un simple
lien (GET) ne doit jamais pouvoir supprimer un article.
"""
from functools import wraps

from flask import (Blueprint, abort, flash, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash

import db
from a_faire import AFaire
import time

admin = Blueprint("admin", __name__)


# --------------------------------------------------------------------------
# Fourni
# --------------------------------------------------------------------------
def login_requis(vue):
    """Décorateur : la route n'est accessible qu'une fois connecté.

    Un décorateur est une fonction qui reçoit une fonction et en renvoie
    une autre, qui « l'enveloppe ». Écrire @login_requis au-dessus d'une
    route revient à écrire  route = login_requis(route).
    """
    @wraps(vue)
    def vue_protegee(*args, **kwargs):
        if "admin" not in session:
            return redirect(url_for("admin.connexion", suivant=request.path))
        return vue(*args, **kwargs)
    return vue_protegee


@admin.route("/deconnexion", methods=["POST"])
def deconnexion():
    session.clear()
    flash("Vous êtes déconnecté(e).", "info")
    return redirect(url_for("pages.accueil"))


@admin.route("/messages")
@login_requis
def messages():
    return render_template("admin/messages.html", messages=db.lister_messages())


# --------------------------------------------------------------------------
# À écrire
# --------------------------------------------------------------------------
def verifier_admin(identifiant, mot_de_passe):
    ligne = db.requete(
        "SELECT * FROM admin WHERE identifiant = ?", (identifiant,), une=True
    )
    if ligne is None:
        return False
    return check_password_hash(ligne["mot_de_passe_hash"], mot_de_passe)



MAX_TENTATIVES = 5
DUREE_BLOCAGE = 300  # 5 minutes (en secondes)
_tentatives = {}


def est_bloque(ip):
    """Renvoie True si l'IP est encore sous le coup d'un blocage temporaire."""
    info = _tentatives.get(ip)
    if not info:
        return False
    if info["bloque_jusqua"] > time.time():
        return True
    if info["bloque_jusqua"] > 0:
        _tentatives.pop(ip, None)
    return False


def enregistrer_echec(ip):
    """Incrémente les échecs pour cette IP et active le blocage à partir de 5."""
    info = _tentatives.setdefault(ip, {"nb": 0, "bloque_jusqua": 0})
    info["nb"] += 1
    if info["nb"] >= MAX_TENTATIVES:
        info["bloque_jusqua"] = time.time() + DUREE_BLOCAGE


def reinitialiser_tentatives(ip):
    """Remet le compteur à zéro après une connexion réussie."""
    _tentatives.pop(ip, None)

@admin.route("/connexion", methods=["GET", "POST"])
def connexion():
    if request.method == "POST":
        ip = request.remote_addr or "127.0.0.1"
        if est_bloque(ip):
            flash("Trop de tentatives échouées. Réessayez dans 5 minutes.", "erreur")
            return render_template("admin/connexion.html"), 429

        identifiant = request.form.get("identifiant", "")
        mot_de_passe = request.form.get("mot_de_passe", "")
        if verifier_admin(identifiant, mot_de_passe):
            reinitialiser_tentatives(ip)
            session["admin"] = identifiant
            flash("Bienvenue !", "succes")
            suivant = request.args.get("suivant")
            if suivant and suivant.startswith("/admin/"):
                return redirect(suivant)
            return redirect(url_for("admin.tableau"))
        enregistrer_echec(ip)
        flash("Identifiant ou mot de passe incorrect.", "erreur")
        return render_template("admin/connexion.html"), 401
    return render_template("admin/connexion.html")


@admin.route("/")
@login_requis
def tableau():
    nb_publies = db.compter_articles(publies_seulement=True)
    nb_total = db.compter_articles(publies_seulement=False)
    return render_template(
        "admin/tableau.html",
        nb_publies=nb_publies,
        nb_brouillons=nb_total - nb_publies,
        nb_non_lus=db.compter_messages_non_lus(),
    )

@admin.route("/articles")
@login_requis
def articles():
    return render_template(
        "admin/articles.html",
        articles=db.lister_articles(publies_seulement=False),
    )


def lire_formulaire_article(formulaire):
    valeurs = {
        "titre": formulaire.get("titre", "").strip(),
        "contenu": formulaire.get("contenu", "").strip(),
        "publie": bool(formulaire.get("publie")),
    }
    erreurs = {}
    if not valeurs["titre"]:
        erreurs["titre"] = "Le titre est obligatoire."
    if not valeurs["contenu"]:
        erreurs["contenu"] = "Le contenu est obligatoire."
    return valeurs, erreurs


@admin.route("/articles/nouveau", methods=["GET", "POST"])
@login_requis
def nouvel_article():
    if request.method == "POST":
        valeurs, erreurs = lire_formulaire_article(request.form)
        if erreurs:
            return render_template(
                "admin/article_form.html",
                valeurs=valeurs,
                erreurs=erreurs,
                article=None,
            ), 400
        db.creer_article(valeurs["titre"], valeurs["contenu"], valeurs["publie"])
        flash("Article créé.", "succes")
        return redirect(url_for("admin.articles"))

    return render_template(
        "admin/article_form.html",
        valeurs={"titre": "", "contenu": "", "publie": False},
        erreurs={},
        article=None,
    )


@admin.route("/articles/<int:id_article>/modifier", methods=["GET", "POST"])
@login_requis
def modifier_article(id_article):
    l_article = db.article_par_id(id_article)
    if l_article is None:
        abort(404)

    if request.method == "POST":
        valeurs, erreurs = lire_formulaire_article(request.form)
        if erreurs:
            return render_template(
                "admin/article_form.html",
                valeurs=valeurs,
                erreurs=erreurs,
                article=l_article,
            ), 400
        db.modifier_article(
            id_article, valeurs["titre"], valeurs["contenu"], valeurs["publie"]
        )
        flash("Article modifié.", "succes")
        return redirect(url_for("admin.articles"))

    valeurs = {
        "titre": l_article["titre"],
        "contenu": l_article["contenu"],
        "publie": bool(l_article["publie"]),
    }
    return render_template(
        "admin/article_form.html",
        valeurs=valeurs,
        erreurs={},
        article=l_article,
    )

@admin.route("/articles/<int:id_article>/supprimer", methods=["POST"])
@login_requis
def supprimer_article(id_article):
    if not db.supprimer_article(id_article):
        abort(404)
    flash("Article supprimé.", "succes")
    return redirect(url_for("admin.articles"))


@admin.route("/messages/<int:id_message>/lu", methods=["POST"])
@login_requis
def message_lu(id_message):
    if not db.marquer_lu(id_message):
        abort(404)
    return redirect(url_for("admin.messages"))

def lire_formulaire_projet(formulaire):
    """Lit et valide le formulaire projet. Renvoie (valeurs, erreurs)."""
    valeurs = {
        "titre": formulaire.get("titre", "").strip(),
        "resume": formulaire.get("resume", "").strip(),
        "description": formulaire.get("description", "").strip(),
        "technologies": formulaire.get("technologies", "").strip(),
        "lien_code": formulaire.get("lien_code", "").strip(),
        "lien_demo": formulaire.get("lien_demo", "").strip(),
        "date": formulaire.get("date", "").strip(),
    }
    erreurs = {}
    if not valeurs["titre"]:
        erreurs["titre"] = "Le titre est obligatoire."
    if not valeurs["resume"]:
        erreurs["resume"] = "Le résumé est obligatoire."
    if not valeurs["description"]:
        erreurs["description"] = "La description est obligatoire."
    if not valeurs["technologies"]:
        erreurs["technologies"] = "Indiquez au moins une technologie (ex. Python, Flask)."
    if not valeurs["date"]:
        erreurs["date"] = "La date est obligatoire (format AAAA-MM)."
    return valeurs, erreurs


@admin.route("/projets")
@login_requis
def projets():
    liste_projets = db.lister_projets()
    return render_template("admin/projets.html", projets=liste_projets)


@admin.route("/projets/nouveau", methods=["GET", "POST"])
@login_requis
def nouveau_projet():
    if request.method == "POST":
        valeurs, erreurs = lire_formulaire_projet(request.form)
        if erreurs:
            return render_template(
                "admin/projet_form.html",
                projet=None,
                valeurs=valeurs,
                erreurs=erreurs,
            ), 400
        db.creer_projet(**valeurs)
        flash("Projet ajouté.", "succes")
        return redirect(url_for("admin.projets"))

    return render_template(
        "admin/projet_form.html",
        projet=None,
        valeurs={},
        erreurs={},
    )


@admin.route("/projets/<int:id_projet>/modifier", methods=["GET", "POST"])
@login_requis
def modifier_projet(id_projet):
    projet = db.projet_par_id(id_projet)
    if projet is None:
        abort(404)

    if request.method == "POST":
        valeurs, erreurs = lire_formulaire_projet(request.form)
        if erreurs:
            return render_template(
                "admin/projet_form.html",
                projet=projet,
                valeurs=valeurs,
                erreurs=erreurs,
            ), 400
        db.modifier_projet(id_projet, **valeurs)
        flash("Projet modifié.", "succes")
        return redirect(url_for("admin.projets"))

    return render_template(
        "admin/projet_form.html",
        projet=projet,
        valeurs=projet,
        erreurs={},
    )


@admin.route("/projets/<int:id_projet>/supprimer", methods=["POST"])
@login_requis
def supprimer_projet(id_projet):
    projet = db.projet_par_id(id_projet)
    if projet is None:
        abort(404)
    db.supprimer_projet(id_projet)
    flash("Projet supprimé.", "succes")
    return redirect(url_for("admin.projets"))