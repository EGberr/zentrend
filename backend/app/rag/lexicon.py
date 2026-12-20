"""French consumer vocabulary to English. Most studies are in English: a French question is searched in both languages.

A plain word list on purpose: instant, offline, and easy to correct."""

from __future__ import annotations

import re
import unicodedata

_PAIRS = """
achat:purchase buy|acheter achete achetent achetes:buy purchase|acheteur acheteurs acheteuses:buyers shoppers|acne:acne breakouts|ado ados adolescent adolescents adolescente adolescentes:teens teen girls|aiment aime preferent prefere prefere preferee preferees preferes:favorite prefer
alcool:alcohol|alimentation nourriture:food|allergie allergies:allergens allergy|argent:money|avis:reviews|baisse baissent recule:decline falling|barbe:beard|beaute:beauty|bien-etre:wellness wellbeing|bijou bijoux:jewelry|boire boit boivent:drink|boisson boissons:drinks beverages|boutique boutiques magasin magasins:in-store stores retailers
brume brumes:mist body mist|budget depense depenses depensent:spending spend|cache cacher cachent:hidden hide|cadeau cadeaux:gifts|cafe:coffee|cher chere chers prix:price affordability|cheveu cheveux capillaire:hair haircare|chaussures:shoes|confiance:trust|conseil conseils:advice recommendations|corps:body|cosmetique cosmetiques:cosmetics beauty products
cout coute coutent:cost|createur createurs influenceur influenceurs influenceuse influenceuses:influencers creators|creme:cream moisturizer|criteres critere:purchase driver factor|dangereuse dangereuses dangereux danger risque risques:harmful risk irritation|decouvre decouvrent decouverte decouvrir:discover discovery|deodorant:deodorant|dermatologue dermatologues:dermatologists|durable durables durabilite ecologie ecologique:sustainable sustainability
efficace efficacite:effective proven results|emballage emballages:packaging|enfant enfants preado preados:tweens kids|ete:summer|etudiant etudiants:students|etude etudes sondage:study survey|etapes etape:steps|fausses faux croient croyances:wrong misinformation myths|femme femmes fille filles:women girls|fidele fideles fidelite:loyal loyalty brands|garcon garcons homme hommes:men boys male
grandit augmente augmentent hausse monte montent progresse:growing rising increase|gras grasse:oily|importe important importante:important matters|ingredient ingredients actif actifs:ingredients actives|jeune jeunes:young Gen Z|levres levre:lips lip|longue longues:long|luxe:luxury prestige|maquillage maquillent maquiller:makeup|marche:market|marque marques:brands|medecin medecins:doctors
minceur:weight|mode:fashion|naturel naturelle naturels:natural clean|nettoyant:cleanser|ongle ongles:nails|parfum parfums parfument parfumer:fragrance perfume|payer paient:pay|peau:skin skincare|peur:fear anxiety|pharmacie:pharmacy drugstore|pourquoi:why reasons|premier premiere:top first|produit produits:products|promo promotions:discounts|qualite:quality
recharge recharges rechargeable:refill refillable|reseau reseaux:social media platform|retinol:retinol|revenu revenus:income|rides vieillissement:wrinkles aging|routine routines:routine regimen|rouge:lipstick|sain sante:health|seche seches:dry|seconde:second-hand resale|serum:serum|simple simples minimaliste:simple minimalist|soin soins:skincare|solaire solaires:sunscreen SPF|soleil bronzage bronzer:sun tan sunburn
abonne abonnes abonnement abonnements:members membership subscription|abandonne abandonnent renonce:abandon abandoned give up|animal animaux chien chiens chat chats:pets dog cat|appartement logement:apartment rent renters|apprend apprendre apprennent apprentissage:learning learn|arrete arretent arreter:stop quit dry|basket baskets:sneakers footwear|billet billets:tickets|bonbon bonbons:candy|bougie bougies:candles home fragrance|canape meuble meubles:furniture
casque ecouteur ecouteurs:headphones earbuds|chocolat:chocolate|commande commandent commander:order purchase|covoiturage:car-pooling carpooling ride sharing|crypto bourse investir investissement:investing stocks crypto|cuisine cuisiner cuisinent:cooking cuisine food|daily quotidien quotidienne:every day daily|dent dents dentifrice:teeth oral health|diamant diamants:diamond|dorment dormir:sleep|douceur douceurs sucrerie sucreries:sweet treats candy|electrique electriques:electric|emporter:takeaway takeout|energisante energisantes:energy
entrainement entrainements:workouts|epargne:savings|etranger:abroad|evite evitent:avoid|fete fetes noel:holiday|fractionne:buy now pay later|frequence souvent:how often weekly every|glace glaces:iced ice cream|grignotage grignotent grignoter:snacking snacks|jeu jeux:games gaming|joue jouent jouer:play gamers|jouet jouets peluche peluches:toys plush collectibles|lentille lentilles:contact lenses|livraison livrer:delivery|livre livres:books|location louer:rental|lunettes:glasses eyewear
maison chambre:home home furnishings|mange mangent manger:eat food|montre:watch wearable smartwatch|nouveau nouveaux nouvelle nouvelles:new|occasion:secondhand resale pre-owned|part pourcentage:percent share|periodique periodiques menstruelles regles:period products|permis:driving licence|plante plantes:houseplant plants|proteine proteines:protein|protection protections:products|regrette regrettent:regret|reservation reservations reserver:booking|restaurant restaurants:restaurants dining out
sac sacs:handbags bags|salle salles:gym|serie series film films:streaming series movies|sneakers:sneakers footwear|sortie sorties sortir:nights out social going out|sport sports:sports fitness activewear|surgele:frozen|telephone telephones:smartphone phone iPhone|ticket:ticket|tricot crochet:knitting crochet|trottinette trottinettes:scooters micromobility|vegan vegetal vegetale vegetarien vegetariens:plant-based vegan|velo velos:bikes e-bikes|vin biere:wine beer alcohol|vinyle vinyles disque disques:vinyl records|vitamine vitamines complement complements:vitamins supplements|voiture voitures auto:car vehicle|voyager voyagent voyages:travel trips
sommeil:sleep|stress stresse:stress|tendance tendances:trends|teint:foundation complexion|utilise utilisent utiliser:use|vendeur vendeurs:sellers|vente ventes:sales|vetement vetements:clothing|vitesse vite:fastest|visage:face facial|voyage:travel|coree coreen coreenne coreens coreennes:Korean K-beauty|ligne:online|etats-unis americain americaine americaines americains:US American|francais francaise france:France French|copie copies:dupes
"""  # fmt: skip


def _plain(w: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", w.lower()) if not unicodedata.combining(c))


WORDS = {
    f: en for part in re.split(r"[|\n]", _PAIRS) if ":" in part for fr, en in [part.split(":")] for f in fr.split()
}
FRENCH = re.compile(
    r"\b(?:le|la|les|des|du|une?|est|sont|que|quel(?:le)?s?|pourquoi|comment|combien|dans|sur|chez|pour|où|qui|se|(?:il|elle)s?)\b",
    re.I,
)


def to_english(q: str) -> str | None:
    """The question's content words in English, or None when it is not in French or nothing is known."""
    if len(FRENCH.findall(q)) < 2:
        return None
    out: list[str] = []
    q_ = re.sub(r"\bgen z\b|génération z", " ", q, flags=re.I)
    for w in re.findall(r"[\w-]+", re.sub(r"-(?:t-)?(?:ils?|elles?|on|ce)\b", " ", q_)):
        p = _plain(w)
        if p in WORDS:
            out += [x for x in WORDS[p].split() if x not in out]
        elif not FRENCH.fullmatch(w) and (w[0].isupper() and len(w) > 2 and not q.startswith(w) or "-" in w):
            out.append(w)  # names travel unchanged
    if re.search(r"\bgen z\b|génération z", q, re.I):
        out.insert(0, "Gen Z")
    return " ".join(out) if len(out) >= 2 else None
