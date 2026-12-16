"""Explications en langage simple des anomalies, pour les rapports PDF/HTML."""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any

GRAVITES = {"haute": "#dc2626", "moyenne": "#d97706", "basse": "#2563eb"}


def expliquer(anomalie: dict[str, Any]) -> dict[str, str]:
    """Traduit une anomalie technique en titre, constat, impact et action."""
    type_ = str(anomalie.get("type", ""))
    message = str(anomalie.get("message", ""))
    details = anomalie.get("details") or {}
    bas = message.lower()
    cible = str(details.get("image") or details.get("url") or "")
    nom = cible.rsplit("/", 1)[-1] or cible
    if type_ == "lenteur":
        duree = details.get("duree_ms")
        secondes = f"{int(duree) / 1000:.1f} s" if isinstance(duree, (int, float)) else "trop longtemps"
        return {
            "titre": "Page trop lente",
            "constat": f"La page a mis {secondes} a s'afficher, au-dela de la limite fixee.",
            "impact": "Un visiteur risque de partir avant la fin du chargement.",
            "action": "Alleger la page (images, scripts) ou verifier la reponse du serveur.",
            "gravite": "moyenne",
        }
    if "image cassee" in bas:
        return {
            "titre": "Image cassee",
            "constat": f"L'image « {nom} » ne s'affiche pas : un cadre vide apparait a sa place.",
            "impact": "Le visiteur voit une page incomplete, le site parait mal entretenu.",
            "action": "Remettre le fichier image sur le serveur ou corriger son adresse.",
            "gravite": "haute",
        }
    if "sans attribut alt" in bas:
        return {
            "titre": "Image sans description",
            "constat": f"L'image « {nom} » n'a pas de texte de description (attribut alt).",
            "impact": "Les personnes malvoyantes et les moteurs de recherche ne savent pas ce qu'elle montre.",
            "action": "Ajouter une courte description a l'image.",
            "gravite": "basse",
        }
    if "lien mort" in bas:
        return {
            "titre": "Lien mort",
            "constat": f"Un lien de la page mene vers « {nom} », qui n'existe plus (erreur 404).",
            "impact": "Le visiteur qui clique tombe sur une page d'erreur.",
            "action": "Supprimer le lien ou le faire pointer vers une page existante.",
            "gravite": "haute",
        }
    if "ressource http" in bas:
        return {
            "titre": "Fichier introuvable",
            "constat": f"La page demande le fichier « {nom} », mais le serveur repond qu'il n'existe pas (404).",
            "impact": "Une partie de la page (image, style ou script) manque.",
            "action": "Remettre le fichier ou corriger son chemin dans la page.",
            "gravite": "moyenne",
        }
    if type_ == "erreur_http":
        statut = details.get("statut", "")
        return {
            "titre": "Page introuvable" if str(statut) == "404" else f"Erreur serveur ({statut})",
            "constat": f"Le serveur a repondu par une erreur {statut} : la page ne s'affiche pas normalement.",
            "impact": "Le visiteur voit une page d'erreur au lieu du contenu.",
            "action": "Restaurer la page ou rediriger vers la bonne adresse.",
            "gravite": "haute",
        }
    if type_ == "page_cassee":
        return {
            "titre": "Page cassee",
            "constat": "La page s'ouvre mais affiche une erreur ou un contenu vide.",
            "impact": "Le visiteur ne peut pas utiliser cette page.",
            "action": "Verifier l'erreur affichee et corriger le code de la page.",
            "gravite": "haute",
        }
    if type_ == "element_absent":
        return {
            "titre": "Element manquant",
            "constat": "Un element attendu (bouton, texte, champ) n'a pas ete trouve sur la page.",
            "impact": "Le parcours de l'utilisateur est bloque ou incomplet.",
            "action": "Verifier que l'element existe toujours et n'a pas ete renomme.",
            "gravite": "haute",
        }
    return {
        "titre": "Contenu inattendu",
        "constat": "Le contenu de la page ne correspond pas a ce qui etait attendu.",
        "impact": "L'information montree au visiteur peut etre fausse.",
        "action": "Comparer le contenu avec la specification.",
        "gravite": "moyenne",
    }


STYLE = """
.synthese { border-radius: 14px; padding: 18px 22px; margin: 1rem 0 1.5rem;
  background: #f0f9ff; border: 1px solid #bae6fd; }
.synthese.ok { background: #f0fdf4; border-color: #bbf7d0; }
.synthese p { margin: .3rem 0; font-size: 15px; }
.chiffres { display: flex; gap: 12px; margin-top: 10px; }
.chiffres div { flex: 1; background: #fff; border-radius: 10px; padding: 10px 12px;
  border: 1px solid #e5e7eb; text-align: center; }
.chiffres b { display: block; font-size: 26px; color: #0f172a; }
.chiffres span { font-size: 12px; color: #475569; }
.legende { font-size: 13px; color: #475569; }
.carte-pb { page-break-inside: avoid; border: 1px solid #e5e7eb; border-left: 6px solid #999;
  border-radius: 10px; padding: 12px 16px; margin: 12px 0; }
.carte-pb h3 { margin: 0 0 4px; font-size: 17px; }
.page { font-size: 12px; color: #64748b; margin-bottom: 8px; word-break: break-all; }
.carte-pb p { margin: 4px 0; font-size: 14px; }
.carte-pb .tech { font-size: 11px; color: #94a3b8; font-family: monospace; word-break: break-all; }
.badge { display: inline-block; color: #fff; font-size: 11px; font-weight: 700;
  padding: 2px 8px; border-radius: 999px; margin-left: 6px; vertical-align: middle; }
.bloc-page { margin: 1.2rem 0; }
.bloc-page img { max-width: 100%; max-height: 300px; border: 1px solid #d1d5db; border-radius: 8px; }
.saines li { margin: 2px 0; }
h2.annexe { margin-top: 2.5rem; border-top: 2px solid #e5e7eb; padding-top: 1rem; }
"""

LEGENDE = (
    '<p class="legende">Gravite : '
    f'<span class="badge" style="background:{GRAVITES["haute"]}">haute</span> bloque le visiteur · '
    f'<span class="badge" style="background:{GRAVITES["moyenne"]}">moyenne</span> gene le visiteur · '
    f'<span class="badge" style="background:{GRAVITES["basse"]}">basse</span> a ameliorer</p>'
)


def _t(valeur: Any) -> str:
    return html.escape(str(valeur), quote=True)


def carte(anomalie: dict[str, Any]) -> str:
    e = expliquer(anomalie)
    couleur = GRAVITES[e["gravite"]]
    return (
        f'<div class="carte-pb" style="border-left-color:{couleur}">'
        f'<h3>{_t(e["titre"])}<span class="badge" style="background:{couleur}">'
        f'{_t(e["gravite"])}</span></h3>'
        f'<p><b>Ce qui se passe :</b> {_t(e["constat"])}</p>'
        f'<p><b>Pourquoi c\'est un probleme :</b> {_t(e["impact"])}</p>'
        f'<p><b>Que faire :</b> {_t(e["action"])}</p>'
        f'<p class="tech">Detail technique : {_t(anomalie.get("type", ""))} — '
        f'{_t(anomalie.get("message", ""))}</p></div>'
    )


def _image(capture: Any, chemin: Path) -> str:
    if not capture:
        return ""
    fichier = Path(str(capture))
    if not fichier.is_absolute():
        fichier = Path.cwd() / fichier
    if not fichier.is_file():
        return ""
    return f'<p><img src="{_t(fichier.resolve().as_uri())}" alt="capture"></p>'


def section_exploration(rapport: dict[str, Any], chemin: Path) -> str:
    pages = [p for p in rapport.get("pages", []) if isinstance(p, dict)]
    avec = [p for p in pages if p.get("anomalies")]
    saines = [p for p in pages if not p.get("anomalies")]
    nb = sum(len(p.get("anomalies", [])) for p in pages)
    if avec:
        phrase = (
            f"L'agent a visite <b>{len(pages)} pages</b>. <b>{len(avec)} page(s)</b> "
            f"presentent des problemes ({nb} constats au total) ; "
            f"<b>{len(saines)} page(s)</b> fonctionnent correctement."
        )
    else:
        phrase = f"L'agent a visite <b>{len(pages)} pages</b> : aucun probleme detecte."
    graves = sum(
        1 for p in avec for a in p.get("anomalies", []) if expliquer(a)["gravite"] == "haute"
    )
    blocs = []
    for p in avec:
        cartes = "".join(carte(a) for a in p.get("anomalies", []))
        blocs.append(
            f'<div class="bloc-page"><h3>Page : {_t(p.get("titre") or p.get("url", "?"))}</h3>'
            f'<div class="page">{_t(p.get("url", ""))}</div>'
            f'{_image(p.get("capture"), chemin)}{cartes}</div>'
        )
    liste_saines = "".join(
        f"<li>✔ {_t(p.get('titre') or '')} — {_t(p.get('url', ''))}</li>" for p in saines
    )
    return (
        f'<h2>En bref</h2><div class="synthese{"" if avec else " ok"}"><p>{phrase}</p>'
        '<div class="chiffres">'
        f'<div><b>{len(pages)}</b><span>pages visitees</span></div>'
        f'<div><b>{len(avec)}</b><span>pages avec probleme</span></div>'
        f'<div><b>{nb}</b><span>constats</span></div>'
        f'<div><b>{graves}</b><span>graves (bloquants)</span></div></div>'
        '<p class="legende">Un meme defaut peut produire plusieurs constats : par exemple une '
        'image manquante est signalee comme « fichier introuvable » et comme « image cassee ».</p>'
        "</div>"
        + (f"<h2>Les problemes expliques, page par page</h2>{LEGENDE}{''.join(blocs)}" if avec else "")
        + (f'<h2>Pages sans probleme</h2><ul class="saines">{liste_saines}</ul>' if saines else "")
        + '<h2 class="annexe">Annexe technique (donnees brutes)</h2>'
    )


def section_run(rapport: dict[str, Any]) -> str:
    resultats = [r for r in rapport.get("resultats", []) if isinstance(r, dict)]
    ko = [r for r in resultats if not r.get("conforme")]
    ok = len(resultats) - len(ko)
    phrase = (
        f"<b>{len(resultats)} parcours</b> testes : <b>{ok}</b> conformes (tout s'est passe comme prevu), "
        f"<b>{len(ko)}</b> avec probleme."
    )
    blocs = []
    for r in ko:
        anomalies = r.get("anomalies") or []
        cartes = "".join(carte(a) for a in anomalies if isinstance(a, dict)) or (
            "<p>Le resultat obtenu ne correspond pas au resultat attendu.</p>"
        )
        blocs.append(
            f'<div class="bloc-page"><h3>Parcours {_t(r.get("id", ""))} — {_t(r.get("nom", ""))}</h3>'
            f'{cartes}</div>'
        )
    return (
        f'<h2>En bref</h2><div class="synthese{"" if ko else " ok"}"><p>{phrase}</p>'
        "<p class=\"legende\">« Conforme » : l'agent a fait le parcours comme un utilisateur et a "
        "obtenu exactement le resultat attendu.</p></div>"
        + (f"<h2>Les problemes expliques</h2>{LEGENDE}{''.join(blocs)}" if ko else "")
        + '<h2 class="annexe">Detail technique</h2>'
    )
