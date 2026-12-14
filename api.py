"""Étape 6 — L'API JSON (adresse /api/...).

Les mêmes données que les pages, mais en JSON : un autre programme (une
application mobile, un script Python avec requests, le site d'un ami…)
peut les lire sans analyser du HTML. jsonify(objet) transforme un dict ou
une liste Python en réponse JSON.

Essayez dans le navigateur :  http://127.0.0.1:5000/api/profil
ou en Python :
    import requests
    print(requests.get("http://127.0.0.1:5000/api/projets").json())

La première route est écrite : elle sert de modèle.
"""
from flask import Blueprint, jsonify, request, url_for

import db
from a_faire import AFaire
from outils import extraire_resume

api = Blueprint("api", __name__)


@api.route("/profil")
def profil():
    le_profil = db.lire_profil()
    if le_profil is None:
        return jsonify({"erreur": "profil introuvable"}), 404
    return jsonify(le_profil)


@api.route("/projets")
def projets():
    techno = request.args.get("techno")
    return jsonify(db.lister_projets(techno=techno))


@api.route("/projets/<slug>")
def projet(slug):
    le_projet = db.projet_par_slug(slug)
    if le_projet is None:
        return jsonify({"erreur": "projet introuvable"}), 404
    return jsonify(le_projet)


@api.route("/articles")
def articles():
    resultat = []
    for art in db.lister_articles():
        resultat.append({
            "titre": art["titre"],
            "slug": art["slug"],
            "cree_le": art["cree_le"],
            "resume": extraire_resume(art["contenu"]),
            "url": url_for("pages.article", slug=art["slug"], _external=True),
        })
    return jsonify(resultat)

@api.route("/cv")
def cv():
    return jsonify({
        "profil": db.lire_profil(),
        "experiences": db.lister_experiences("pro"),
        "formations": db.lister_experiences("formation"),
        "competences": db.competences_par_categorie(),
    })
