def connecter_admin(client):
    with client.session_transaction() as session:
        session["admin"] = "admin"


def test_admin_projets_protege(client):
    reponse = client.get("/admin/projets")
    assert reponse.status_code == 302
    assert "/admin/connexion" in reponse.headers["Location"]


def test_creer_modifier_supprimer_projet(client):
    connecter_admin(client)

    # 1. Formulaire invalide -> erreur 400
    rep_err = client.post("/admin/projets/nouveau", data={"titre": ""})
    assert rep_err.status_code == 400

    # 2. Création valide -> redirection et affichage public
    rep_crea = client.post(
        "/admin/projets/nouveau",
        data={
            "titre": "Simulateur Thermique",
            "resume": "Calcul de déperditions EN 12831.",
            "description": "Application Python de calcul thermique.",
            "technologies": "Python, Excel",
            "lien_code": "https://github.com/exemple/thermique",
            "lien_demo": "",
            "date": "2026-12",
        },
    )
    assert rep_crea.status_code == 302
    assert "Simulateur Thermique" in client.get("/projets").get_data(as_text=True)

    # 3. Modification
    rep_modif = client.post(
        "/admin/projets/1/modifier",
        data={
            "titre": "Projet Modifié",
            "resume": "Résumé mis à jour.",
            "description": "Description mise à jour.",
            "technologies": "Python, Flask",
            "lien_code": "",
            "lien_demo": "",
            "date": "2026-12",
        },
    )
    assert rep_modif.status_code == 302
    assert "Projet Modifié" in client.get("/projets").get_data(as_text=True)

    # 4. Suppression uniquement en POST
    assert client.get("/admin/projets/1/supprimer").status_code == 405
    rep_suppr = client.post("/admin/projets/1/supprimer")
    assert rep_suppr.status_code == 302
    assert "Projet Modifié" not in client.get("/projets").get_data(as_text=True)

import db


def test_recherche_blog(client):
    articles = db.lister_articles()
    assert len(articles) > 0
    titre_cible = articles[0]["titre"]
    mot_cle = max(titre_cible.split(), key=len)

    # 1. Recherche d'un article publié existant
    rep_trouve = client.get(f"/blog?q={mot_cle}")
    assert rep_trouve.status_code == 200
    assert titre_cible in rep_trouve.get_data(as_text=True)

    # 2. Recherche sans résultat
    rep_vide = client.get("/blog?q=motcleinexistant123")
    assert rep_vide.status_code == 200
    assert "Aucun article" in rep_vide.get_data(as_text=True)

import admin


def test_anti_bruteforce_connexion(client):
    admin._tentatives.clear()

    # 5 tentatives échouées successives
    for _ in range(5):
        rep = client.post(
            "/admin/connexion",
            data={"identifiant": "admin", "mot_de_passe": "mauvais_mdp"},
        )
        assert rep.status_code in (200, 401)

    # La 6e tentative doit être bloquée (HTTP 429)
    rep_bloquee = client.post(
        "/admin/connexion",
        data={"identifiant": "admin", "mot_de_passe": "mauvais_mdp"},
    )
    assert rep_bloquee.status_code == 429
    assert "Trop de tentatives" in rep_bloquee.get_data(as_text=True)

    admin._tentatives.clear()