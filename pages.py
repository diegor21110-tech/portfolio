"""Étapes 3 et 4 — Les pages publiques du portfolio.

Une route = une URL + une fonction qui RENVOIE la réponse. Ici, presque
toujours : render_template("gabarit.html", variable=valeur, ...).
Le gabarit (dossier templates/) est fourni : il attend des variables
précises, listées en tête de chaque fichier HTML et dans le sujet.

La route accueil() est écrite : elle sert de modèle.
"""
from flask import (Blueprint, abort, current_app, flash, redirect,
                   render_template, request, url_for)

import db
from a_faire import AFaire
from outils import paginer, temps_de_lecture, valider_contact

pages = Blueprint("pages", __name__)


@pages.route("/")
def accueil():
    return render_template(
        "accueil.html",
        projets=db.lister_projets(limite=3),
        articles=db.lister_articles(limite=3),
    )


@pages.route("/cv")
def cv():
    return render_template(
        "cv.html",
        experiences=db.lister_experiences("pro"),
        formations=db.lister_experiences("formation"),
        competences=db.competences_par_categorie(),
    )


@pages.route("/projets")
def projets():
    techno = request.args.get("techno")
    return render_template(
        "projets.html",
        projets=db.lister_projets(techno=techno),
        technologies=db.toutes_technologies(),
        techno=techno,
    )


@pages.route("/projets/<slug>")
def projet(slug):
    le_projet = db.projet_par_slug(slug)
    if le_projet is None:
        abort(404)
    return render_template("projet.html", projet=le_projet)


@pages.route("/blog")
def blog():
    page = request.args.get("page", 1, type=int)
    q = request.args.get("q", "").strip()
    par_page = current_app.config["ARTICLES_PAR_PAGE"]

    if q:
        resultats = db.rechercher_articles(q)
        pagination = paginer(len(resultats), page, par_page)
        decalage = pagination["decalage"]
        articles = resultats[decalage : decalage + par_page]
    else:
        pagination = paginer(db.compter_articles(), page, par_page)
        articles = db.lister_articles(limite=par_page, decalage=pagination["decalage"])

    return render_template("blog.html", articles=articles, pagination=pagination, q=q)


@pages.route("/blog/<slug>")
def article(slug):
    l_article = db.article_par_slug(slug)
    if l_article is None:
        abort(404)
    minutes = temps_de_lecture(l_article["contenu"])
    return render_template("article.html", article=l_article, minutes=minutes)


@pages.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        if request.form.get("site_web"):
            flash("Merci, votre message a bien été envoyé.", "succes")
            return redirect(url_for("pages.contact"))

        erreurs = valider_contact(request.form)
        if erreurs:
            return render_template(
                "contact.html", erreurs=erreurs, valeurs=request.form
            ), 400

        db.ajouter_message(
            request.form.get("nom", "").strip(),
            request.form.get("email", "").strip(),
            request.form.get("sujet", "").strip(),
            request.form.get("message", "").strip(),
        )
        flash("Merci, votre message a bien été envoyé.", "succes")
        return redirect(url_for("pages.contact"))

    return render_template("contact.html", erreurs={}, valeurs={})
