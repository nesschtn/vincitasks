"""Tests de non-régression des failles corrigées au jour 3."""
import ast
from pathlib import Path

WSGI = Path(__file__).resolve().parent.parent / "wsgi.py"


def test_recherche_injection_sql(client):
    """Une injection SQL dans ?q= ne doit renvoyer aucune tâche (Bandit B608, CodeQL)."""
    client.post("/tasks", json={"title": "Tâche confidentielle"})
    client.post("/tasks", json={"title": "Autre tâche"})
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_recherche_fonctionne_toujours(client):
    """La correction ne casse pas la recherche normale."""
    client.post("/tasks", json={"title": "Préparer la soutenance"})
    client.post("/tasks", json={"title": "Faire les courses"})
    resp = client.get("/tasks/search", query_string={"q": "soutenance"})
    assert [t["title"] for t in resp.get_json()] == ["Préparer la soutenance"]


def test_import_yaml_refuse_objet_python(client):
    """Un document YAML qui instancie un objet Python doit être refusé (Bandit B506, CodeQL)."""
    charge = "!!python/object/apply:os.system ['echo vulnerable']"
    resp = client.post("/tasks/import", data=charge, content_type="application/x-yaml")
    assert resp.status_code == 400


def test_import_yaml_valide(client):
    """Un import YAML légitime fonctionne toujours."""
    document = "- Tâche A\n- Tâche B\n"
    resp = client.post("/tasks/import", data=document, content_type="application/x-yaml")
    assert resp.status_code == 201
    assert resp.get_json() == {"imported": 2}


def _appel_app_run():
    arbre = ast.parse(WSGI.read_text(encoding="utf-8"))
    for noeud in ast.walk(arbre):
        if isinstance(noeud, ast.Call) and getattr(noeud.func, "attr", None) == "run":
            return {kw.arg: kw.value for kw in noeud.keywords}
    return {}


def test_serveur_dev_sans_debug():
    """Le serveur de développement ne doit pas activer le débogueur (CodeQL : debug mode)."""
    debug = _appel_app_run().get("debug")
    assert not (isinstance(debug, ast.Constant) and debug.value is True)


def test_serveur_dev_sans_ecoute_toutes_interfaces():
    """Le serveur de développement ne doit pas écouter sur 0.0.0.0 (Bandit B104)."""
    host = _appel_app_run().get("host")
    assert not (isinstance(host, ast.Constant) and host.value == "0.0.0.0")
